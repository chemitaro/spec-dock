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
