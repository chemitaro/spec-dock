from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from tests.support.canonical_repo import git

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.canonical_scopes import CanonicalWorld


def test_gate_redaction(world: CanonicalWorld, created: Path) -> None:
    side = created / "spec-dock/.agent/experiment-spec"
    issue = side / world.relative("issue", 2003)
    (issue / "ordinary.md").write_text("ok")
    code, data = world.run("experiment", "diff", "exp-a")
    assert code == 0 and data["data"]["result"]["patch"][0]["path"].endswith("/ordinary.md")
    names = ["ghp_one.md", "ghp_two.md"]
    for name in names:
        (issue / name).write_text(name)
    code, data = world.run("experiment", "diff", "exp-a")
    assert code == 3 and not data["effects"] and data["error"]["code"] == "EXPERIMENT_BLOCKED"
    assert "remove --save" in data["error"]["message"]
    assert world.run("experiment", "remove", "exp-a", "--path", str(created), "--save", "--yes")[0] == 0
    saved = world.main / ".git/spec-dock-experiments/v1/saved/exp-a/patch.json"
    assert all(name in saved.read_text() for name in names)


def test_gate_unreadable(world: CanonicalWorld, created: Path) -> None:
    issue = created / "spec-dock/.agent/experiment-spec" / world.relative("issue", 2003)
    issue.chmod(0)
    try:
        code, data = world.run("experiment", "diff", "exp-a")
        assert code == 5 and not data["effects"]
        assert not world.run("experiment", "show", "exp-a")[1]["data"]["result"]["editable"]
    finally:
        issue.chmod(0o700)


@pytest.mark.parametrize("target", ["objects", "refs", "worktree"])
def test_gate_independence(world: CanonicalWorld, created: Path, target: str) -> None:
    side = created / "spec-dock/.agent/experiment-spec"
    if target == "worktree":
        git(side, "config", "core.worktree", str(world.main))
    else:
        storage = side / ".git" / target
        outside = world.tmp_path / target
        storage.rename(outside)
        storage.symlink_to(outside)
    assert not world.run("experiment", "show", "exp-a")[1]["data"]["result"]["editable"]
    assert world.run("experiment", "list")[1]["data"]["result"]["items"][0]["state"] == "invalid"
    assert world.run("experiment", "diff", "exp-a")[0] == 3


def test_gate_excludes(world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    side = created / "spec-dock/.agent/experiment-spec"
    issue = side / world.relative("issue", 2003)
    home = world.tmp_path / "private-home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    (home / ".gitconfig").write_text("[core]\n excludesFile = ~/custom-ignore\n")
    (home / "custom-ignore").write_text("personal.*\n")
    (issue / "personal.txt").write_text("private")
    (issue / "normal.txt").write_text("public")
    assert git(side, "check-ignore", str(issue / "personal.txt"))
    code, data = world.run("experiment", "diff", "exp-a")
    assert code == 0 and data["data"]["result"]["changes"]["ignored"]
    assert [op["path"] for op in data["data"]["result"]["patch"]] == [str((issue / "normal.txt").relative_to(side))]


def test_gate_ready_sync(world: CanonicalWorld, base: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.infra import experiment_store as store

    sync = store.sync_dir

    def fail_ready(directory: Path) -> None:
        record = directory / "exp-a.json"
        if record.exists() and json.loads(record.read_text())["phase"] == "ready":
            raise OSError("ready sync")
        sync(directory)

    monkeypatch.setattr(store, "sync_dir", fail_ready)
    w = world.tmp_path.resolve() / "exp-a"
    code, data = world.run("experiment", "create", "exp-a", "iss-2003", "--path", str(w), "--base", base, "--yes")
    assert code == 6 and data["error"]["code"] == "EXPERIMENT_IO_FAILED"
    item = world.run("experiment", "show", "exp-a")[1]["data"]["result"]
    assert item["state"] == "creating" and not item["editable"]
    assert world.run("experiment", "diff", "exp-a")[0] == 3


def test_gate_interrupted(world: CanonicalWorld, created: Path, base: str) -> None:
    records = world.main / ".git/spec-dock-experiments/v1/records"
    temporary = records / ".pending-abcdefgh"
    temporary.write_bytes(b"{")
    temporary.chmod(0o600)
    assert world.run("experiment", "show", "exp-a")[0] == 0
    w = world.tmp_path.resolve() / "exp-b"
    assert world.run("experiment", "create", "exp-b", "iss-2003", "--path", str(w), "--base", base, "--yes")[0] == 0
    assert temporary.read_bytes() == b"{"
    (records / ".pending-ijklmnop").symlink_to(temporary)
    assert world.run("experiment", "list")[0] == 3


def test_gate_reserve(world: CanonicalWorld, base: str) -> None:
    records = world.main / ".git/spec-dock-experiments/v1/records"
    for directory in (records.parent.parent, records.parent, records):
        directory.mkdir(mode=0o700)
    records.chmod(0o500)
    w = world.tmp_path.resolve() / "exp-a"
    try:
        code, data = world.run("experiment", "create", "exp-a", "iss-2003", "--path", str(w), "--base", base, "--yes")
        assert code == 5 and data["status"] == "failed" and data["effects"] == []
        assert data["error"]["code"] == "EXPERIMENT_IO_FAILED"
        assert not w.exists() and not list(records.iterdir())
    finally:
        records.chmod(0o700)


@pytest.mark.parametrize("namespace", ["worktree", "rewritten", "bisect"])
def test_gate_product_ref(world: CanonicalWorld, created: Path, namespace: str) -> None:
    ref = f"refs/{namespace}/proposal"
    git(created, "update-ref", ref, "HEAD")
    for mode in ([], ["--save"], ["--discard"]):
        code, data = world.run("experiment", "remove", "exp-a", "--path", str(created), *mode, "--yes")
        assert code == 3 and not data["effects"]
        assert git(created, "rev-parse", ref) == git(created, "rev-parse", "HEAD")


def test_gate_declaration(world: CanonicalWorld, base: str) -> None:
    declaration = world.main / "spec-dock/workspace.json"
    original = declaration.read_bytes()
    declaration.write_bytes(b'{"schema_version": 3,' + original[1:])
    git(world.main, "commit", "-qam", "ambiguous declaration")
    declaration.write_bytes(original)
    w = world.tmp_path.resolve() / "exp-a"
    code, data = world.run("experiment", "create", "exp-a", "iss-2003", "--path", str(w), "--base", base, "--yes")
    assert code == 3 and not data["effects"] and not w.exists()


def test_gate_timeout(world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess
    from typing import Any

    run = subprocess.run
    seen = []

    def capture(args: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        if "rev-list" in args and str(created / "spec-dock/.agent/experiment-spec") in args:
            seen.append(kwargs.get("timeout"))
        return run(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", capture)
    for seconds in ("120", "8"):
        assert world.run("experiment", "show", "exp-a", "--timeout", seconds)[0] == 0
    assert seen == [120, 8]
