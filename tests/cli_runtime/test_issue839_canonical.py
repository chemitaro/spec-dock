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

    stdout = stderr = None

    def __init__(self, argv: tuple[str, ...], *, forced: bool = False) -> None:
        self.args = argv
        self.returncode: int | None = None
        self.forced = forced
        self.ordinary = False
        self.deadlines: list[float] = []
        self.signals: list[str] = []

    def __enter__(self) -> InterruptedGit:
        return self

    def __exit__(self, *exc: object) -> None:
        assert self.returncode is not None

    def communicate(self, input: bytes | None = None, timeout: float = 0) -> tuple[bytes, bytes]:
        self.deadlines.append(timeout)
        if self.ordinary:
            self.returncode = 128
            return b"private-body", b"private-stderr"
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
    monkeypatch: pytest.MonkeyPatch, command: str, *, occurrence: int = 1, forced: bool = False, ordinary: bool = False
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
                child.ordinary = ordinary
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
    log = (pair.state_root / "canonical-sync.log").read_text()
    assert log.count("operation=index.lock next=canonical_status spec-dock canonical status") == 8
    assert "timed_out=true" not in log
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


@pytest.mark.parametrize("ordinary", [True, False])
@pytest.mark.parametrize(
    ("route", "command", "code"),
    [
        ("save", "reset", "GIT_FAILED"),
        ("probe", "ls-remote", "GITHUB_UNAVAILABLE"),
        ("fetch", "fetch", "GITHUB_UNAVAILABLE"),
        ("forward", "merge", "CANONICAL_SYNC_BLOCKED"),
        ("adopt", "--keep", "CANONICAL_SYNC_BLOCKED"),
        ("conflict", "--index-info", "merge_failed"),
        ("baseline", "rev-parse", None),
        ("descends", "merge-base", "remote_rewritten"),
        ("publish", "push", "GIT_FAILED"),
        ("auth", "--dry-run", "GIT_FAILED"),
    ],
)
def test_timeout_log_routes(
    pair: SyncPair, monkeypatch: pytest.MonkeyPatch, route: str, command: str, code: str | None, ordinary: bool
) -> None:
    import re

    from spec_dock.runtime.infra.canonical_state import catalog_state_dir, update_catalog_state

    catalog = str(pair.catalog(pair.a).resolve())
    if route in {"forward", "adopt", "conflict", "descends"}:
        pair.write(pair.b, "note.md", "remote")
        pair.advance(31)
        assert pair.sync(pair.b)[0] == 0
    if route in {"publish", "conflict", "adopt"}:
        pair.write(pair.a, "note.md" if route != "adopt" else "local.md", "local")
        pair.advance(31)
    if route == "adopt":
        update_catalog_state(
            pair.state_root,
            catalog,
            lambda state: state.evolve(adopt_remote_pending=True),  # type: ignore[union-attr]
        )
    if route == "baseline":
        (catalog_state_dir(pair.state_root, catalog) / "state.json").unlink()
    forced = route == "save"
    pushes = interrupt(monkeypatch, "push") if route in {"forward", "adopt"} and not ordinary else []
    calls = interrupt(monkeypatch, command, forced=forced, ordinary=ordinary)
    item = catalog_result(pair.sync(pair.a)[1])
    assert len(calls) == 1
    if ordinary:
        assert calls[0].returncode == 128
        assert "timed_out=true" not in (pair.state_root / "canonical-sync.log").read_text()
        return
    assert not pushes
    assert (item["error"]["code"] if item["error"] else None) == code
    if route in {"forward", "adopt"}:
        assert "timed out" in item["error"]["message"] and "unknown" in item["error"]["message"]
        assert "canonical status" in item["error"]["next_step"] and "sync log" in item["error"]["next_step"]
    if route in {"descends", "conflict"}:
        assert item["result"] == "paused"
    if route == "baseline":
        assert item["result"] == "ok"
    operation = {"--keep": "reset", "--index-info": "update-index", "--dry-run": "push"}.get(command, command)
    deadline = 60 if operation == "push" else 30
    assert calls[0].deadlines == [deadline, 2]
    log = (pair.state_root / "canonical-sync.log").read_text()
    (line,) = [row for row in log.splitlines() if "timed_out=true" in row]
    assert re.fullmatch(
        rf"\S+Z catalog={re.escape(catalog)} timed_out=true git={operation} timeout_s={deadline} "
        rf"elapsed_s=\d+\.\d+ forced={str(forced).lower()}",
        line,
    )
    assert "private-" not in log


def test_concurrent_cycles_keep_timeout_logs_separate(pair: SyncPair, monkeypatch: pytest.MonkeyPatch) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from spec_dock.runtime.application.canonical_sync import SyncContext, sync_catalog
    from spec_dock.runtime.domain.canonical_sync_state import RegistryEntry

    barrier = Barrier(2, timeout=10)
    original = subprocess.Popen
    catalogs = [str(pair.catalog(checkout).resolve()) for checkout in (pair.a, pair.b)]

    def start(argv: Any, *args: Any, **kwargs: Any) -> Any:
        if isinstance(argv, tuple) and "maintenance.auto=false" in argv and ("ls-remote" in argv or "reset" in argv):
            barrier.wait()
            return InterruptedGit(argv, forced=argv[2] == catalogs[0])
        return original(argv, *args, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", start)

    def cycle(catalog: str) -> None:
        entry = RegistryEntry(catalog, str(pair.a), None, "git", "2026-10-26T00:00:00Z")
        assert sync_catalog(entry, SyncContext(pair.state_root)).result == "error"

    with ThreadPoolExecutor(max_workers=2) as executor:
        list(executor.map(cycle, catalogs))
    lines = (pair.state_root / "canonical-sync.log").read_text().splitlines()
    for catalog, forced in zip(catalogs, ("true", "false"), strict=True):
        events = [line for line in lines if catalog in line and "timed_out=true" in line]
        assert len(events) == 2 and all(line.endswith(f"forced={forced}") for line in events)
        assert "git=ls-remote" in events[0] and "git=reset" in events[1]


def test_timeout_context_resets_after_exception(pair: SyncPair, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application import canonical_sync
    from spec_dock.runtime.domain.canonical_sync_state import RegistryEntry
    from spec_dock.runtime.infra.canonical_git import run_catalog_git
    from spec_dock.runtime.infra.git_process import GitProcessError

    catalog = pair.catalog(pair.a).resolve()
    entry = RegistryEntry(str(catalog), str(pair.a), None, "git", "2026-10-26T00:00:00Z")
    secret = "https://private-argument.invalid"

    def fail(*args: object) -> None:
        run_catalog_git(catalog, secret, "push", timeout=0.125)

    monkeypatch.setattr(canonical_sync, "read_catalog_state", fail)
    interrupt(monkeypatch, secret)
    with pytest.raises(GitProcessError):
        canonical_sync.sync_catalog(entry, canonical_sync.SyncContext(pair.state_root))
    interrupt(monkeypatch, secret)
    with pytest.raises(GitProcessError):
        fail()
    log = (pair.state_root / "canonical-sync.log").read_text()
    assert log.count("timed_out=true") == 1 and "git=other timeout_s=0.125" in log and "private-" not in log


def test_log_failure_keeps_git_error(pair: SyncPair, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application import canonical_sync

    def unavailable(*args: object) -> None:
        raise OSError("cannot write log")

    monkeypatch.setattr(canonical_sync, "append_log", unavailable)
    interrupt(monkeypatch, "reset")
    assert catalog_result(pair.sync(pair.a)[1])["error"]["code"] == "GIT_FAILED"


@pytest.mark.parametrize("registered_first", [False, True])
def test_same_catalog_contention(pair: SyncPair, monkeypatch: pytest.MonkeyPatch, registered_first: bool) -> None:
    import os

    from spec_dock.runtime.infra import canonical_git

    assert pair.run(pair.a, "canonical", "link")[0] == 0
    catalog = pair.catalog(pair.a)
    admin = canonical_git.read_gitdir(catalog)
    assert admin is not None
    lock = admin / "index.lock"
    note = pair.write(pair.a, "note.md", "pending")
    pair.advance(31)
    index = (admin / "index").read_bytes()
    head = git(catalog, "rev-parse", "HEAD")
    first, second = (("--registered",), ()) if registered_first else ((), ("--registered",))
    original = canonical_git.operation_in_progress
    contenders = []

    def overlap(directory: Path) -> str | None:
        # Enter the other CLI while the first cycle is inspecting this very lock.
        monkeypatch.setattr(canonical_git, "operation_in_progress", original)
        contenders.append(catalog_result(pair.sync(pair.a, *second)[1]))
        return original(directory)

    monkeypatch.setattr(canonical_git, "operation_in_progress", overlap)
    with lock.open("xb") as owner:
        owner.write(b"busy")
        owner.flush()
        result = catalog_result(pair.sync(pair.a, *first)[1])
        assert result["error"]["code"] == "CANONICAL_GIT_IN_PROGRESS"
        (other,) = contenders
        assert other["result"] == "skipped" and other["skipped_reason"] == "cycle_busy"
        assert os.path.samestat(os.fstat(owner.fileno()), lock.lstat()) and lock.read_bytes() == b"busy"
        assert (admin / "index").read_bytes() == index and git(catalog, "rev-parse", "HEAD") == head
        assert note.read_text() == "pending"
