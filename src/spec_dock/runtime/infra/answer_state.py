"""Private dashboard state. Pin the directory across each read or publication."""

from __future__ import annotations

from contextlib import contextmanager, suppress
import json
import os
from pathlib import Path
import secrets
import stat
from typing import TYPE_CHECKING

from spec_dock.runtime.domain.answer_notification import valid_sender

if TYPE_CHECKING:
    from collections.abc import Iterator

SENDER = Path("dashboard/orca-sender.json")


@contextmanager
def _directory(path: Path, *, create: bool = False) -> Iterator[int]:
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.mkdir(mode=0o700, exist_ok=True)
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if info.st_uid != os.geteuid() or info.st_mode & 0o022:
            raise PermissionError
        # Existing dashboard directories also hold the server lock and may be 0755.
        if create and stat.S_IMODE(info.st_mode) != 0o700:
            os.fchmod(fd, 0o700)
        yield fd
    finally:
        os.close(fd)


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def _read(path: Path) -> dict[str, object]:
    with _directory(path.parent) as directory:
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(fd)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.geteuid()
                or info.st_nlink != 1
                or stat.S_IMODE(info.st_mode) != 0o600
                or stat.S_IMODE(os.fstat(directory).st_mode) != 0o700
            ):
                raise PermissionError
            raw = stream.read(4097)
    if len(raw) > 4096:
        raise ValueError
    result = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    if not isinstance(result, dict):
        raise ValueError
    return result


def _write(path: Path, value: dict[str, str]) -> None:
    with _directory(path.parent, create=True) as directory:
        name = "." + secrets.token_hex(16)
        fd = os.open(name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(json.dumps(value).encode())
                stream.flush()
                os.fsync(fd)
            os.replace(name, path.name, src_dir_fd=directory, dst_dir_fd=directory)
        finally:
            with suppress(FileNotFoundError):
                os.unlink(name, dir_fd=directory)


def configure_sender(root: Path, sender: str | None) -> None:
    path = root / SENDER
    if sender is None:
        with suppress(FileNotFoundError), _directory(path.parent) as directory:
            os.unlink(path.name, dir_fd=directory)
    else:
        _write(path, {"sender": sender})


def read_sender(root: Path) -> str | None:
    try:
        data = _read(root / SENDER)
    except FileNotFoundError:
        return None
    value = data.get("sender")
    if data.keys() != {"sender"} or not isinstance(value, str) or not valid_sender(value):
        raise ValueError
    return value
