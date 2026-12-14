"""Local-only Git plumbing for the coordinator's experiments."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import os
from pathlib import Path
import subprocess
from typing import TYPE_CHECKING
import unicodedata

from spec_dock.runtime.domain.experiment_errors import GitFailure

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence


_timeout: ContextVar[float] = ContextVar("experiment_git_timeout", default=30)


@contextmanager
def git_timeout(seconds: float) -> Iterator[None]:
    token = _timeout.set(seconds)
    try:
        yield
    finally:
        _timeout.reset(token)


def git(root: Path, *args: str, data: bytes | None = None, allowed: Sequence[int] = (0,)) -> bytes:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_OPTIONAL_LOCKS="0",
        GIT_NO_LAZY_FETCH="1",
        GIT_NO_REPLACE_OBJECTS="1",
        GIT_ALLOW_PROTOCOL="",
        GIT_TERMINAL_PROMPT="0",
        LC_ALL="C",
    )
    if args == ("config", "--null", "--path", "--get", "core.excludesFile"):
        # Read only the effective ignore path, never run plumbing under user configuration.
        del env["GIT_CONFIG_GLOBAL"], env["GIT_CONFIG_NOSYSTEM"]
    command = ["git", "-C", str(root)]
    for setting in (
        "core.hooksPath=/dev/null",
        "core.fsmonitor=false",
        "maintenance.auto=false",
        "gc.auto=0",
        "submodule.recurse=false",
        "core.untrackedCache=false",
        "commit.gpgsign=false",
    ):
        command.extend(("-c", setting))
    try:
        result = subprocess.run(
            [*command, *args], env=env, input=data, capture_output=True, timeout=_timeout.get(), check=False
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        raise GitFailure("Git execution failed") from exc
    if result.returncode not in allowed:
        raise GitFailure("Git execution failed")
    return result.stdout


def head(root: Path) -> str:
    return git(root, "rev-parse", "--verify", "HEAD^{commit}").decode("ascii").strip()


Files = dict[str, tuple[str, bytes]]
Tree = dict[str, tuple[str, str]]


def tree(root: Path, commit: str, *prefixes: str) -> Tree:
    entries: Tree = {}
    seen: dict[str, str] = {}
    for entry in git(root, "ls-tree", "-rz", "--full-tree", commit, "--", *prefixes).split(b"\0"):
        if not entry:
            continue
        info, raw = entry.split(b"\t", 1)
        mode, kind, oid = info.decode("ascii").split()
        name = raw.decode()
        prefix = ""
        for part in name.split("/"):
            prefix += part + "/"
            normalized = unicodedata.normalize("NFD", prefix.casefold())
            if (
                part in ("", ".", "..")
                or part.casefold().rstrip(" .") in (".git", "git~1")
                or seen.setdefault(normalized, prefix) != prefix
            ):
                raise ValueError(f"Unsafe or ambiguous tree path: {name}")
        if kind != "blob" or mode not in ("100644", "100755", "120000"):
            raise ValueError(f"Unsupported Git entry {name}")
        entries[name] = mode, oid
    return entries


def blobs(root: Path, entries: Tree) -> Files:
    from io import BytesIO

    stream = BytesIO(
        git(root, "cat-file", "--batch", data=b"".join(oid.encode() + b"\n" for _, oid in entries.values()))
    )
    files: Files = {}
    for name, (mode, oid) in entries.items():
        header = stream.readline().split()
        if len(header) != 3 or header[:2] != [oid.encode(), b"blob"]:
            raise OSError(f"Cannot read local blob for {name}")
        content = stream.read(int(header[2]))
        if stream.read(1) != b"\n":
            raise OSError(f"Incomplete blob for {name}")
        files[name] = (mode, content)
    return files


def check_configuration(root: Path) -> None:
    keys = git(root, "config", "--name-only", "--list", "-z").decode().lower().split("\0")
    if any(
        key.startswith((
            "filter.",
            "extensions.partialclone",
            "core.sparsecheckout",
            "core.worktree",
            "include.",
            "includeif.",
        ))
        or key.endswith((".promisor", ".partialclonefilter"))
        for key in keys
    ):
        raise ValueError("Unsupported clone, filter, include or sparse checkout")
    if git(root, "config", "--bool", "--get", "core.sparseCheckout", allowed=(0, 1)).strip() == b"true":
        raise ValueError("Sparse checkout is unsupported")


def inventory(root: Path) -> dict[Path, list[bytes]]:
    result = {}
    for group in git(root, "worktree", "list", "--porcelain", "-z").split(b"\0\0"):
        if group:
            line, *fields = group.split(b"\0")
            if not line.startswith(b"worktree "):
                raise ValueError("Malformed worktree inventory")
            result[Path(line[9:].decode())] = fields
    return result


def destination(root: Path, value: str, state: Path) -> Path:
    path = Path(value)
    if (
        not path.is_absolute()
        or str(path) != value
        or ".." in path.parts
        or path.anchor != "/"
        or not path.parent.is_dir()
        or path.parent.resolve() != path.parent
        or os.path.lexists(path)
    ):
        raise ValueError("Expected a new path below a physical directory")
    for other in (*inventory(root), state.resolve()):
        if path.is_relative_to(other) or other.is_relative_to(path):
            raise ValueError(f"Destination overlaps {other}")
    for parent in path.parents:
        if os.path.lexists(parent / ".git") or ((parent / "HEAD").is_file() and (parent / "objects").is_dir()):
            raise ValueError("Destination inside another Git repository")
    return path
