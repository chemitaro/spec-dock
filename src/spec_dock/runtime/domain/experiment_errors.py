"""Only these experiment failures carry fixed public messages."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator


class Blocked(ValueError):
    pass


class GitFailure(OSError):
    pass


class BackupFailure(OSError):
    pass


@contextmanager
def checking(reason: str) -> Iterator[None]:
    try:
        yield
    except Blocked:
        raise
    except ValueError as exc:
        raise Blocked(reason) from exc
