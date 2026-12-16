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

from spec_dock.runtime.domain.canonical_scheduler import LAUNCHD_LABEL, state_root_argument
from spec_dock.runtime.infra.canonical_scheduling import SchedulerError

if TYPE_CHECKING:
    from spec_dock.runtime.domain.canonical_scheduler import SchedulerSpec

_DEFAULT_RUNNER = subprocess.run


def under_pytest() -> bool:
    return "pytest" in sys.modules or any(
        key in os.environ for key in ("SPEC_DOCK_PYTEST", "PYTEST_CURRENT_TEST", "PYTEST_VERSION")
    )


def blocked(runner: object) -> bool:
    return runner is _DEFAULT_RUNNER and under_pytest()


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
        command = (
            ("canonical", "sync", "--registered") if label == LAUNCHD_LABEL else ("dashboard", "serve", "--service")
        )
        if (
            record.get("Label") == label
            and isinstance(args, list)
            and all(isinstance(arg, str) for arg in args)
            and tuple(args[1:4]) == command
            and args.count("--state-root") == 1
            and not any(arg.startswith("--state-root=") for arg in args)
        ):
            recorded = state_root_argument(args)
            if recorded is not None and _directory(recorded) == root:
                return
        raise LaunchdContextMismatch(f"no matching state root recorded for {label}")
    except LaunchdContextMismatch:
        raise
    except (OSError, KeyError, ValueError, TypeError, RuntimeError, OverflowError) as error:
        raise LaunchdContextMismatch(f"cannot verify launchd account or paths: {error}") from error
