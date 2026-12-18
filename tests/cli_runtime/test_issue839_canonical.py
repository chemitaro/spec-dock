"""Catalog Git interruption and recovery against isolated linked worktrees."""

from __future__ import annotations

import subprocess
from typing import TYPE_CHECKING, Any

import pytest

from tests.support.canonical_repo import git
from tests.support.canonical_sync import SyncPair, catalog_result

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def pair(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> SyncPair:
    return SyncPair.create(tmp_path, monkeypatch, capsys)


class InterruptedGit:
    """Substitute only the selected Popen, without starting a real mutation."""

    def __init__(self, argv: tuple[str, ...], *, forced: bool = False) -> None:
        self.args = argv
        self.returncode: int | None = None
        self.forced = forced
        self.deadlines: list[float] = []
        self.signals: list[str] = []

    def __enter__(self) -> InterruptedGit:
        return self

    def __exit__(self, *exc: object) -> None:
        assert self.returncode is not None

    def communicate(self, input: bytes | None = None, timeout: float = 0) -> tuple[bytes, bytes]:
        self.deadlines.append(timeout)
        if len(self.deadlines) == 2:
            assert input is None
            if not self.forced:
                self.returncode = 0
                return b"private-body", b"private-stderr"
        raise subprocess.TimeoutExpired(self.args, timeout, output=b"private-body", stderr=b"private-stderr")

    def poll(self) -> int | None:
        return self.returncode

    def terminate(self) -> None:
        self.signals.append("term")

    def kill(self) -> None:
        self.signals.append("kill")

    def wait(self) -> int:
        self.returncode = -9
        return self.returncode


def interrupt(
    monkeypatch: pytest.MonkeyPatch, command: str, *, occurrence: int = 1, forced: bool = False
) -> list[InterruptedGit]:
    original = subprocess.Popen
    calls: list[InterruptedGit] = []
    count = 0

    def start(argv: Any, *args: Any, **kwargs: Any) -> Any:
        nonlocal count
        if isinstance(argv, tuple) and "maintenance.auto=false" in argv and command in argv:
            count += 1
            if count == occurrence:
                child = InterruptedGit(argv, forced=forced)
                calls.append(child)
                return child
        return original(argv, *args, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", start)
    return calls


def test_interruption_after_update_ref_does_not_duplicate_save(pair: SyncPair, monkeypatch: pytest.MonkeyPatch) -> None:
    base = pair.remote_head()
    pair.write(pair.a, "note.md", "once\n")
    pair.advance(31)
    calls = interrupt(monkeypatch, "reset", occurrence=2, forced=True)
    _, result = pair.sync(pair.a)
    assert catalog_result(result)["error"]["code"] == "GIT_FAILED"
    assert calls[0].deadlines == [30, 2] and calls[0].signals == ["term", "kill"]
    catalog = pair.catalog(pair.a)
    saved = git(catalog, "rev-parse", "HEAD")
    assert git(catalog, "rev-parse", "HEAD^") == base
    assert pair.sync(pair.a)[0] == 0
    assert pair.remote_head() == saved and pair.remote_file("note.md") == "once"


def test_lock_stops_manual_and_registered_until_exclusive_recovery(pair: SyncPair) -> None:
    import os

    from spec_dock.runtime.infra.canonical_git import read_gitdir

    assert pair.run(pair.a, "canonical", "link")[0] == 0
    catalog = pair.catalog(pair.a)
    admin = read_gitdir(catalog)
    assert admin is not None
    lock = admin / "index.lock"
    index = admin / "index"
    base = pair.remote_head()
    before = index.read_bytes()
    note = pair.write(pair.a, "note.md", "original\nadded\n")
    held = pair.write(pair.a, "held.md", "ghp_" + "X" * 36)
    pair.advance(31)

    def check() -> None:
        identity = lock.lstat()
        contents = None if lock.is_symlink() else lock.read_bytes()
        for options in ((), ("--registered",)):
            _, result = pair.sync(pair.a, *options)
            error = catalog_result(result)["error"]
            assert error["code"] == "CANONICAL_GIT_IN_PROGRESS"
            assert str(lock) in error["message"]
            assert os.path.samestat(identity, lock.lstat())
            assert (str(lock.readlink()) == "missing") if contents is None else lock.read_bytes() == contents
            assert index.read_bytes() == before and git(catalog, "rev-parse", "HEAD") == base
            assert note.read_text() == "original\nadded\n" and held.read_text() == "ghp_" + "X" * 36

    lock.symlink_to("missing")
    check()
    lock.unlink()
    with lock.open("xb") as writer:
        os.utime(lock, (1, 1))
        check()
        writer.write(b"in progress")
        writer.flush()
        check()
    lock.rename(pair.tmp_path / "previous")
    lock.touch()
    os.utime(lock, (1, 1))
    check()
    lock.rename(pair.tmp_path / "quarantined")
    pair.sync(pair.a)
    assert git(catalog, "rev-parse", "HEAD^") == base
    assert pair.remote_file("note.md") == "original\nadded" and pair.remote_file("held.md") is None
    assert git(catalog, "rev-parse", "HEAD") == pair.remote_head()


def test_unreadable_lock_and_merge_precedence(pair: SyncPair, monkeypatch: pytest.MonkeyPatch) -> None:
    import os

    from spec_dock.runtime.infra.canonical_git import read_gitdir

    admin = read_gitdir(pair.catalog(pair.a))
    assert admin is not None
    lock = admin / "index.lock"
    lock.touch()
    merge = admin / "MERGE_HEAD"
    merge.write_text(pair.remote_head())
    error = catalog_result(pair.sync(pair.a)[1])["error"]
    assert "MERGE_HEAD" in error["message"] and "index.lock" not in str(error)
    merge.unlink()
    original = os.lstat

    def denied(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        if path == lock:
            raise PermissionError("inspection denied")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", denied)
    assert catalog_result(pair.sync(pair.a)[1])["error"]["code"] == "OS_ACCESS_DENIED"


def test_status_replaces_legacy_advice_without_writing_state(pair: SyncPair) -> None:
    from dataclasses import replace
    import json

    from spec_dock.cli import main
    from spec_dock.runtime.infra.canonical_git import read_gitdir
    from spec_dock.runtime.infra.canonical_state import catalog_state_dir, update_catalog_state

    catalog = str(pair.catalog(pair.a).resolve())
    admin = read_gitdir(pair.catalog(pair.a))
    assert admin is not None
    lock = admin / "index.lock"
    lock.touch()
    pair.sync(pair.a)
    lock.unlink()
    state = pair.state(pair.a)
    assert state and state.last_error
    path = catalog_state_dir(pair.state_root, catalog) / "state.json"

    def set_legacy(operation: str) -> None:
        assert state and state.last_error
        legacy = replace(state.last_error, message=operation, next_step="For index.lock: delete that file.")
        update_catalog_state(pair.state_root, catalog, lambda _: state.evolve(last_error=legacy))

    for operation in ("current", "(index.lock)", "(MERGE_HEAD)", "unknown"):
        if operation != "current":
            set_legacy(operation)
        before = path.read_bytes()
        _, result = pair.run(pair.a, "canonical", "status")
        main(["--project", str(pair.a), "canonical", "status"])
        output = pair.capsys.readouterr()
        for view in (json.dumps(result), output.out + output.err):
            assert "delete that file" not in view
            if operation == "current":
                assert str(lock) in view
            if operation in ("current", "(index.lock)"):
                for phrase in ("Owner unverified", "Stop all writers", "ps", "lsof", "untouched", "canonical sync"):
                    assert phrase in view
            else:
                assert "catalog administrator" in view and "move just the lock" not in view
        assert path.read_bytes() == before
