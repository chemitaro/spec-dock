from __future__ import annotations

import socket
from typing import TYPE_CHECKING

import pytest

from tests.support.canonical_repo import git
from tests.support.canonical_scopes import CanonicalWorld

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path


@pytest.fixture
def world(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Iterator[CanonicalWorld]:
    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    world.scope("initiative", 1)
    world.scope("epic", 1002, parent=1)
    world.scope("issue", 2003, parent=1002)
    world.scope("issue", 2004, parent=1002)
    git(world.catalog, "add", "-A")
    git(world.catalog, "commit", "-qm", "Base")
    assert world.run("scope", "show", "iss-2003")[0] == 0
    calls = world.requests()
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")

    def offline(*args: object, **kwargs: object) -> None:
        pytest.fail("network access")

    monkeypatch.setattr(socket.socket, "connect", offline)
    yield world
    assert world.requests() == calls


@pytest.fixture
def base(world: CanonicalWorld) -> str:
    return git(world.catalog, "rev-parse", "HEAD")


@pytest.fixture
def created(world: CanonicalWorld, base: str) -> Path:
    path = world.tmp_path.resolve() / "exp-a"
    code, payload = world.run("experiment", "create", "exp-a", "iss-2003", "--path", str(path), "--base", base, "--yes")
    assert code == 0, payload
    return path
