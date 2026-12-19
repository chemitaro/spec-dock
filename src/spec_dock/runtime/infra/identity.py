"""Physical directory handles shared by project admission and Start."""

from __future__ import annotations

import ctypes
import os
from pathlib import Path
import stat
import struct
import sys
from typing import TYPE_CHECKING
from uuid import UUID

from spec_dock.runtime.domain.work_target import PhysicalIdentity
from spec_dock.runtime.infra.json_store import open_guarded_directory

if TYPE_CHECKING:
    from types import TracebackType


class DirectoryIdentity:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.descriptor: int | None = None

    def __enter__(self) -> DirectoryIdentity:
        if self.descriptor is not None:
            raise RuntimeError("physical directory handle is already open")
        self.descriptor = open_guarded_directory(self.path)
        return self

    @property
    def identity(self) -> PhysicalIdentity:
        if self.descriptor is None:
            raise RuntimeError("physical directory handle is not open")
        observed = os.fstat(self.descriptor)
        return PhysicalIdentity("posix", str(observed.st_dev), str(observed.st_ino))

    def volume_uuid(self) -> str | None:
        if self.descriptor is None:
            raise RuntimeError("directory is closed")
        try:
            if sys.platform == "darwin":
                return _darwin_uuid(self.descriptor)
            return _linux_uuid(Path("/dev/disk/by-uuid"), os.fstat(self.descriptor).st_dev)
        except (AttributeError, OSError, ValueError, ctypes.ArgumentError, struct.error):
            return None

    def verify(self) -> None:
        with DirectoryIdentity(self.path) as current:
            if current.identity != self.identity:
                raise ValueError("directory physical identity changed")

    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None:
        if self.descriptor is not None:
            descriptor, self.descriptor = self.descriptor, None
            os.close(descriptor)


def _darwin_uuid(fd: int) -> str:
    # attrlist and attribute_set_t use 32-bit masks, packed on 4-byte boundaries.
    request = struct.pack("=HH5I", 5, 0, 0x80000000, 0x80040000, 0, 0, 0)
    buffer = ctypes.create_string_buffer(40)
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.fgetattrlist(fd, request, buffer, len(buffer), ctypes.c_ulong(0)):
        raise OSError(ctypes.get_errno(), "volume UUID unavailable")
    return _decode_volume(buffer.raw)


def _decode_volume(data: bytes) -> str:
    length, common, volume, _, _, _, raw = struct.unpack("=6I16s", data)
    if length != 40 or not common & 0x80000000 or not volume & 0x40000 or not any(raw):
        raise ValueError("invalid volume attributes")
    return str(UUID(bytes=raw))


def _linux_uuid(directory: Path, device: int) -> str | None:
    try:
        entries = list(directory.iterdir())
    except FileNotFoundError:
        return None
    result = None
    for entry in entries:
        try:
            value = UUID(entry.name)
        except ValueError:
            continue
        if str(value) != entry.name.lower():
            continue
        info = entry.stat()
        if stat.S_ISBLK(info.st_mode) and info.st_rdev == device:
            if result is not None or not value.int:
                raise ValueError("ambiguous volume UUID")
            result = str(value)
    return result
