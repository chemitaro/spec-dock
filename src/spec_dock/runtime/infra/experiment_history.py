"""Descriptor-relative publication under the existing clone lock."""

from __future__ import annotations

from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
import os
import secrets
import stat
from typing import TYPE_CHECKING

from spec_dock.runtime.domain.experiment_terms import ID, require
from spec_dock.runtime.infra import experiment_store

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path

PARTS = ("spec-dock-experiments", "v1", "history")
LIMIT = 64 * 1024**2
DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


@dataclass
class Progress:
    stage: str = "history"
    made: list[str] = field(default_factory=list)
    publication: str = ""
    residue: bool = False
    ref: str | None = None


def inspect_at(parent: int, name: str, path: Path, *, directory: bool) -> os.stat_result | None:
    try:
        info = os.stat(name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return None
    require(
        name in os.listdir(parent)
        and info.st_uid == os.geteuid()
        and not info.st_mode & 0o077
        and info.st_dev == os.fstat(parent).st_dev,
        "location",
    )
    require(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "type")
    experiment_store.check_mounts(path)
    return info


def same(a: os.stat_result | None, b: os.stat_result | None) -> bool:
    if a is None or b is None:
        return a is b
    return os.path.samestat(a, b)


@contextmanager
def directory(common: Path, progress: Progress, *, create: bool = False) -> Iterator[tuple[int | None, list[str]]]:
    with ExitStack() as stack:
        fd = os.open(common, DIR)
        stack.callback(os.close, fd)
        require(os.fstat(fd).st_uid == os.geteuid(), "common")
        path = common
        for i, name in enumerate(PARTS):
            path /= name
            info = inspect_at(fd, name, path, directory=True)
            if info is None:
                if not create:
                    yield None, ["/".join(PARTS[: j + 1]) for j in range(i, len(PARTS))]
                    return
                progress.stage = "mkdir"
                os.mkdir(name, 0o700, dir_fd=fd)
                progress.made.append("/".join(PARTS[: i + 1]))
                os.fsync(fd)
                info = inspect_at(fd, name, path, directory=True)
            child = os.open(name, DIR, dir_fd=fd)
            stack.callback(os.close, child)
            require(same(info, os.fstat(child)) and same(info, inspect_at(fd, name, path, directory=True)), "directory")
            fd = child
        yield fd, []


def read(fd: int, path: Path) -> tuple[os.stat_result | None, bytes]:
    info = inspect_at(fd, path.name, path, directory=False)
    if info is None:
        return None, b""
    require(info.st_size <= LIMIT, "size")
    handle = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    with os.fdopen(handle, "rb") as stream:
        require(same(info, os.fstat(handle)), "identity")
        raw = stream.read(LIMIT + 1)
        require(len(raw) <= LIMIT and same(info, inspect_at(fd, path.name, path, directory=False)), "history")
        return info, raw


@dataclass
class Snapshot:
    path: Path
    info: os.stat_result | None
    raw: bytes
    missing: list[str]
    parent: os.stat_result | None


def snapshot(common: Path, experiment_id: str, progress: Progress) -> Snapshot:
    require(bool(ID.fullmatch(experiment_id)), "id")
    path = common.joinpath(*PARTS, experiment_id + ".jsonl")
    with directory(common, progress) as (fd, missing):
        if fd is None:
            return Snapshot(path, None, b"", missing, None)
        return Snapshot(path, *read(fd, path), [], os.fstat(fd))


def publish(common: Path, old: Snapshot, data: bytes, progress: Progress, recheck: Callable[[], None]) -> None:
    with directory(common, progress, create=True) as (fd, _):
        if fd is None or (old.parent and not same(old.parent, os.fstat(fd))):
            raise ValueError("directory")
        progress.stage = "temporary"
        temp = old.path.with_name(".pending-" + secrets.token_hex(16))
        handle = os.open(temp.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
        owned = os.fstat(handle)
        try:
            with os.fdopen(handle, "wb") as stream:
                if stream.write(data) != len(data):
                    raise OSError("short write")
                stream.flush()
                os.fsync(handle)
            progress.stage = "verify"
            identity, raw = read(fd, temp)
            require(same(owned, identity) and raw == data, "temporary")
            recheck()
            with directory(common, progress) as (current, _missing):
                require(current is not None and same(os.fstat(fd), os.fstat(current)), "directory")
            info, raw = read(fd, old.path)
            require(same(info, old.info) and raw == old.raw, "destination")
            require(same(owned, inspect_at(fd, temp.name, temp, directory=False)), "temporary")
            progress.stage = "rename"
            try:
                os.replace(temp.name, old.path.name, src_dir_fd=fd, dst_dir_fd=fd)
            except OSError:
                progress.publication = "unknown"
                if same(owned, inspect_at(fd, temp.name, temp, directory=False)):
                    progress.publication = ""
                raise
            progress.publication = "unknown"
            progress.stage = "sync"
            os.fsync(fd)
            info, raw = read(fd, old.path)
            if not same(info, owned) or raw != data:
                raise OSError("publication")
            progress.publication = "succeeded"
        finally:
            if not progress.publication:
                progress.residue = True
                if same(owned, inspect_at(fd, temp.name, temp, directory=False)):
                    os.unlink(temp.name, dir_fd=fd)
                    progress.residue = False
