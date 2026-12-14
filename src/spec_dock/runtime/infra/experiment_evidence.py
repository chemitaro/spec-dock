"""Private inputs outside managed trees. Never follow symlinks to evidence."""

from __future__ import annotations

import os
from pathlib import Path
import stat


def read_evidence(value: str, excluded: tuple[Path, ...]) -> bytes:
    path = Path(value)
    if (
        not path.is_absolute()
        or path.resolve() != path
        or str(path) != value
        or any(path.is_relative_to(root) for root in excluded)
    ):
        raise ValueError("Invalid evidence location")
    info = path.lstat()
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or info.st_uid != os.geteuid()
        or info.st_mode & 0o077
        or not info.st_mode & 0o400
    ):
        raise ValueError("Unsafe evidence")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        if info != os.fstat(stream.fileno()):
            raise ValueError("Evidence changed")
        return stream.read()
