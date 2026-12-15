"""Bounded observation of a checkout marker without following links."""

from __future__ import annotations

from contextlib import ExitStack
from dataclasses import dataclass
import errno
import os
from pathlib import Path
import stat

from spec_dock.runtime.domain.installation_version import MAX_MARKER_BYTES, ObservationFailure
from spec_dock.runtime.infra.file_publication import FileSnapshot
from spec_dock.runtime.infra.json_store import open_guarded_directory

VERSION_FILE = "spec-dock/system/spec-dock-version"


@dataclass(frozen=True)
class MarkerObservation:
    snapshot: FileSnapshot | None
    reason: ObservationFailure | None = None
    error: OSError | None = None


def _key(info: os.stat_result) -> tuple[int, ...]:
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _same_parent(path: Path, held: int) -> bool:
    fresh = open_guarded_directory(path)
    try:
        return os.path.samestat(os.fstat(held), os.fstat(fresh))
    finally:
        os.close(fresh)


def observe_marker(root: Path, *, name: str = Path(VERSION_FILE).name) -> MarkerObservation:
    """The optional basename is for the same-directory publication candidate."""
    if not name or name in (".", "..") or Path(name).name != name:
        raise ValueError("expected a single marker name")
    try:
        with ExitStack() as stack:
            directory = root
            parent = open_guarded_directory(root)
            stack.callback(os.close, parent)
            for part in (*Path(VERSION_FILE).parent.parts, name):
                try:
                    visible = os.stat(part, dir_fd=parent, follow_symlinks=False)
                except FileNotFoundError:
                    if not _same_parent(directory, parent):
                        return MarkerObservation(None, "changed")
                    try:
                        os.stat(part, dir_fd=parent, follow_symlinks=False)
                    except FileNotFoundError:
                        return MarkerObservation(None, "missing")
                    return MarkerObservation(None, "changed")
                if directory == root / Path(VERSION_FILE).parent:
                    return _read_marker(directory, parent, part, visible, stack)
                if not stat.S_ISDIR(visible.st_mode):
                    return MarkerObservation(None, "unsafe")
                parent = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
                stack.callback(os.close, parent)
                if not os.path.samestat(os.fstat(parent), visible):
                    return MarkerObservation(None, "changed")
                directory /= part
    except OSError as error:
        if isinstance(error, (FileNotFoundError, NotADirectoryError)) or error.errno == errno.ELOOP:
            return MarkerObservation(None, "changed", error)
        return MarkerObservation(None, "unreadable", error)
    raise AssertionError("empty marker path")


def _read_marker(
    directory: Path, parent: int, name: str, visible: os.stat_result, stack: ExitStack
) -> MarkerObservation:
    if not stat.S_ISREG(visible.st_mode) or visible.st_nlink != 1:
        return MarkerObservation(None, "unsafe")
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    stack.callback(os.close, fd)
    before = os.fstat(fd)
    if _key(before) != _key(visible):
        return MarkerObservation(None, "changed")
    payload = bytearray()
    while len(payload) <= MAX_MARKER_BYTES:
        chunk = os.read(fd, MAX_MARKER_BYTES + 1 - len(payload))
        if not chunk:
            break
        payload.extend(chunk)
    if (
        _key(os.fstat(fd)) != _key(before)
        or _key(os.stat(name, dir_fd=parent, follow_symlinks=False)) != _key(before)
        or not _same_parent(directory, parent)
        or len(payload) != min(before.st_size, MAX_MARKER_BYTES + 1)
    ):
        return MarkerObservation(None, "changed")
    if len(payload) > MAX_MARKER_BYTES:
        return MarkerObservation(None, "invalid")
    return MarkerObservation(
        FileSnapshot(
            bytes(payload),
            (before.st_dev, before.st_ino),
            stat.S_IMODE(before.st_mode),
            before.st_size,
            before.st_mtime_ns,
            before.st_ctime_ns,
        )
    )
