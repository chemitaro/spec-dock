"""Descriptor-relative publication of verified existing Issue documents."""

from __future__ import annotations

import os
from pathlib import Path
import secrets
import stat
from typing import TYPE_CHECKING

from spec_dock.runtime.infra.identity import DirectoryIdentity

if TYPE_CHECKING:
    from contextlib import ExitStack

    from spec_dock.runtime.infra.experiment_git import Files


def verify_owner(info: os.stat_result, device: int) -> None:
    if info.st_uid != os.geteuid() or info.st_dev != device or info.st_mode & 0o7022 or not info.st_mode & 0o200:
        raise ValueError("Unsafe owner, permission or device")


def file_info(fd: int, name: str, expected: tuple[str, bytes], device: int) -> os.stat_result:
    info = os.stat(name, dir_fd=fd, follow_symlinks=False)
    verify_owner(info, device)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or name not in os.listdir(fd):
        raise ValueError("Unsafe file")
    mode = "100755" if info.st_mode & 0o100 else "100644"
    with os.fdopen(os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd), "rb") as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())) or (mode, stream.read()) != expected:
            raise ValueError("File differs")
    return info


class Replacement:
    def __init__(
        self,
        stack: ExitStack,
        catalog: Path,
        place: str,
        identity: tuple[int, int],
        current: Files,
        candidate: Files,
        staging: Path,
    ) -> None:
        self.device = identity[0]
        self.handles = []
        for path in (catalog, catalog / Path(place).parent, catalog / place, staging.parent, staging):
            handle = stack.enter_context(DirectoryIdentity(path))
            self.handles.append(handle)
            assert handle.descriptor is not None
            info = os.fstat(handle.descriptor)
            verify_owner(info, self.device)
            if path.is_mount() or (path == catalog and (info.st_dev, info.st_ino) != identity):
                raise ValueError("Catalog changed")
        issue = self.handles[2].descriptor
        stage = self.handles[-1].descriptor
        assert issue is not None and stage is not None
        self.issue = issue
        self.stage = stage
        self.expected = {path: current[path] for path in candidate}
        self.candidate = candidate
        self.original = {
            path: file_info(issue, Path(path).name, value, self.device) for path, value in self.expected.items()
        }
        self.pending: dict[str, tuple[str, os.stat_result]] = {}

    def prepare(self, path: str) -> None:
        name = "adopt-" + secrets.token_hex(16)
        fd = os.open(name, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=self.stage)
        with os.fdopen(fd, "w+b") as stream:
            self.pending[path] = (name, os.fstat(fd))
            stream.write(self.candidate[path][1])
            stream.flush()
            os.fchmod(fd, stat.S_IMODE(self.original[path].st_mode))
            self.pending[path] = (name, os.fstat(fd))
            os.fsync(fd)
            stream.seek(0)
            if stream.read() != self.candidate[path][1]:
                raise OSError("Staging verification failed")

    def verify(self) -> None:
        for handle in self.handles:
            handle.verify()
            assert handle.descriptor is not None
            verify_owner(os.fstat(handle.descriptor), self.device)
        for path, value in self.expected.items():
            info = file_info(self.issue, Path(path).name, value, self.device)
            if not os.path.samestat(info, self.original[path]) or info.st_mode != self.original[path].st_mode:
                raise ValueError("Changed target")
        for path, (name, original) in self.pending.items():
            info = file_info(self.stage, name, self.candidate[path], self.device)
            if not os.path.samestat(info, original) or info.st_mode != self.original[path].st_mode:
                raise ValueError("Changed staging")

    def replace(self, path: str) -> None:
        name, _ = self.pending[path]
        os.replace(name, Path(path).name, src_dir_fd=self.stage, dst_dir_fd=self.issue)

    def confirm(self, path: str) -> None:
        _, self.original[path] = self.pending.pop(path)
        self.expected[path] = self.candidate[path]
        os.fsync(self.issue)
        self.verify()

    def cleanup(self) -> list[str]:
        remaining = []
        for name, original in self.pending.values():
            try:
                info = os.stat(name, dir_fd=self.stage, follow_symlinks=False)
                if not os.path.samestat(info, original):
                    raise ValueError("Staging identity changed")
                os.unlink(name, dir_fd=self.stage)
            except FileNotFoundError:
                continue
            except (OSError, ValueError):
                remaining.append(".runtime/staging/" + name)
        return remaining
