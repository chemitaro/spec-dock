"""The pytest boundary is independent of PATH and of scheduler factory replacement."""

from __future__ import annotations

import os
from pathlib import Path
import plistlib
import stat
import subprocess
import sys
from typing import TYPE_CHECKING
from xml.parsers.expat import ExpatError

from spec_dock.runtime.domain.canonical_scheduler import LAUNCHD_LABEL
from spec_dock.runtime.infra.canonical_scheduling import SchedulerError

if TYPE_CHECKING:
    from spec_dock.runtime.domain.canonical_scheduler import SchedulerSpec

DEFAULT_RUNNER = subprocess.run


def under_pytest() -> bool:
    return "pytest" in sys.modules or any(
        key in os.environ for key in ("SPEC_DOCK_PYTEST", "PYTEST_CURRENT_TEST", "PYTEST_VERSION")
    )


def blocked(runner: object) -> bool:
    return (runner is DEFAULT_RUNNER or runner is subprocess.run) and under_pytest()


class LaunchdContextMismatch(SchedulerError):
    """The process cannot use the user's fixed launchd label."""


def _directory(path: Path) -> Path:
    """Resolve existing components strictly. Only a missing suffix may be speculative."""
    if not path.is_absolute():
        raise LaunchdContextMismatch(f"expected an absolute directory: {path}")
    try:
        path.lstat()
    except FileNotFoundError:
        if path == path.parent or path.name == "..":
            raise
        return _directory(path.parent) / path.name
    resolved = path.resolve(strict=True)
    if not resolved.is_dir():
        raise LaunchdContextMismatch(f"not a directory: {path}")
    return resolved


def check_launchd_root(root: Path) -> None:
    """Reject an unverifiable state directory before registry I/O can mask the cause."""
    try:
        _directory(root)
    except (OSError, ValueError, RuntimeError) as error:
        raise LaunchdContextMismatch(f"cannot verify launchd state root: {error}") from error


def read_plist(path: Path) -> dict[str, object]:
    """Never open a FIFO, a device or a plist symlink, including during planning and status."""
    try:
        if stat.S_ISREG(path.lstat().st_mode):
            value = plistlib.loads(path.read_bytes())
            if isinstance(value, dict):
                return value
    except (
        OSError,
        ValueError,
        TypeError,
        OverflowError,
        RecursionError,
        ExpatError,
        plistlib.InvalidFileException,
        IndexError,
        AttributeError,
    ):
        pass
    return {}


def _recorded_root(args: list[str], label: str) -> Path | None:
    """Accept only the installed job's options, each with its own value."""
    dashboard = label != LAUNCHD_LABEL
    command = ("dashboard", "serve", "--service") if dashboard else ("canonical", "sync", "--registered")
    if tuple(args[1:4]) != command or not Path(args[0]).is_absolute():
        return None
    remaining = iter(args[4:])
    seen: set[str] = set()
    root = None
    for option in remaining:
        if option in seen:
            return None
        seen.add(option)
        if option == "--state-root":
            root = Path(next(remaining, ""))
            if not root.is_absolute():
                return None
        elif dashboard and option == "--port":
            port = next(remaining, "")
            if not port.isdecimal() or not 1 <= int(port) <= 65535:
                return None
        elif not dashboard or option != "--tailscale":
            return None
    return root


def require_launchd_context(spec: SchedulerSpec, uid: int, label: str, plist: Path) -> None:
    import pwd

    try:
        if uid != os.getuid():
            raise LaunchdContextMismatch("launchd target UID differs from the current UID")
        home = Path(pwd.getpwuid(uid).pw_dir)
        if not home.is_absolute() or not home.is_dir():
            raise LaunchdContextMismatch("cannot verify account home")
        home = home.resolve(strict=True)
        if _directory(Path(os.environ["HOME"])) != home or _directory(spec.home) != home:
            raise LaunchdContextMismatch("HOME does not match the account home")
        if not plist.is_absolute() or plist.name != f"{label}.plist":
            raise LaunchdContextMismatch("unexpected launchd plist name")
        if _directory(plist.parent) != home / "Library/LaunchAgents":
            raise LaunchdContextMismatch("unexpected LaunchAgents directory")
        try:
            mode = plist.lstat().st_mode
        except FileNotFoundError:
            pass
        else:
            if not stat.S_ISREG(mode):
                raise LaunchdContextMismatch("expected a regular launchd plist")
        root = _directory(spec.state_root)
        if root == _directory(home / ".local/state/spec-dock"):
            return
        record = read_plist(plist)
        args = record.get("ProgramArguments")
        if record.get("Label") == label and isinstance(args, list) and all(isinstance(arg, str) for arg in args):
            recorded = _recorded_root(args, label)
            if recorded is not None and _directory(recorded) == root:
                return
        raise LaunchdContextMismatch(f"no matching state root recorded for {label}")
    except LaunchdContextMismatch:
        raise
    except (OSError, KeyError, ValueError, TypeError, RuntimeError, OverflowError) as error:
        raise LaunchdContextMismatch(f"cannot verify launchd account or paths: {error}") from error
