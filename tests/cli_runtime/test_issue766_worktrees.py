from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.infra.version_marker import VERSION_FILE
from tests.support.canonical_repo import git
from tests.support.legacy_contracts_g3 import make_world

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.canonical_scopes import CanonicalWorld


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> CanonicalWorld:
    return make_world(tmp_path, monkeypatch, capsys)


@pytest.mark.parametrize("version", ["0.1.0", "99.0.0", None])
@pytest.mark.parametrize("operation", ["create", "bootstrap", "remove"])
def test_other_version(world: CanonicalWorld, tmp_path: Path, operation: str, version: str | None) -> None:
    root = world.main
    other = world.worktree("other")
    marker = other / VERSION_FILE
    if version:
        marker.write_text(version + "\n")
    else:
        marker.unlink()
    git(other, "commit", "-qam", "different")
    tip = git(other, "rev-parse", "HEAD")
    container = tmp_path / "new"
    if operation == "create":
        args = ["next", "--root", str(container), "--base", tip]
    elif operation == "remove":
        git(root, "worktree", "lock", str(other))
        args = [str(other), "--unlock", "--discard-ignored"]
    else:
        (other / "Makefile").write_text("init:\n\ttouch started\n")
        args = [str(other)]
    before = git(root, "worktree", "list", "--porcelain")
    refs = git(root, "show-ref")
    for flag in ["--dry-run", "--yes"]:
        code, out = world.run("worktree", operation, *args, flag)
        assert code == 3 and out["effects"] == [], out
        details = out["error"]["details"]
        assert details["location"] == ("commit" if operation == "create" else operation)
        assert details["target"] == str(root if operation == "create" else other)
        assert not (other / "started").exists() and not container.exists()
        assert git(root, "worktree", "list", "--porcelain") == before and git(root, "show-ref") == refs


@pytest.mark.parametrize("operation", ["add", "unlock", "bootstrap", "branch"])
def test_version_changes_during_operation(
    world: CanonicalWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, operation: str
) -> None:
    from spec_dock.runtime.application import direct_bootstrap, direct_worktrees

    root = world.main
    original = direct_worktrees.run_git
    container = tmp_path / "placement"
    if operation in ("add", "branch"):
        other = container / "next"
        args = ["create", "next", "--root", str(container), "--base", "HEAD"]
    else:
        other = world.worktree("other")
        if operation == "unlock":
            git(root, "worktree", "lock", str(other))
            args = ["remove", str(other), "--unlock", "--discard-ignored"]
        else:
            (other / "Makefile").write_text("init:\n\ttouch started\n")
            args = ["bootstrap", str(other)]

    def run(path, *argv, **kwargs):
        result = original(path, *argv, **kwargs)
        if argv[:2] == ("worktree", operation):
            (other / VERSION_FILE).unlink()
        if operation == "branch" and argv[0] == "branch":
            git(root, "update-ref", "-d", "refs/heads/worktree/next")
            git(root, "tag", "refs/heads/worktree/next")
            git(root, "tag", "worktree/next")
        return result

    capture = direct_bootstrap._capture_makefile

    def changed(path):
        result = capture(path)
        (path / VERSION_FILE).unlink(missing_ok=True)
        return result

    monkeypatch.setattr(direct_worktrees, "run_git", run)
    monkeypatch.setattr(direct_bootstrap, "_capture_makefile", changed)
    code, out = world.run("worktree", *args, "--yes")
    if operation == "bootstrap":
        assert code == 3 and not (other / "started").exists() and out["effects"] == [], out
        assert out["error"]["details"]["location"] == "bootstrap"
        return
    assert code == 6 and out["status"] == "partial", out
    states = {e["kind"]: e["status"] for e in out["effects"]}
    if operation == "branch":
        assert not other.exists() and states["git.worktree.add"] == "not_attempted"
        return
    assert other.exists() and str(other) in git(root, "worktree", "list", "--porcelain")
    assert states["git.worktree." + operation] == "succeeded"
    assert out["error"]["details"]["target"] == str(other)
    if operation == "unlock":
        assert states["git.worktree.remove"] == "not_attempted"
    else:
        assert not (other / "spec-dock/initiatives").is_symlink()
        assert out["error"]["details"]["commit"] == git(other, "rev-parse", "HEAD")


@pytest.mark.parametrize("operation", ["bootstrap", "remove"])
def test_protection_rechecked(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch, operation: str) -> None:
    from spec_dock.runtime.application import canonical_worktrees

    other = world.worktree("other")
    original = canonical_worktrees.resolve_native_target
    count = 0

    def exchange(reference, context, *, timeout):
        nonlocal count
        count += 1
        return original(reference if count == 1 else str(world.catalog), context, timeout=timeout)

    monkeypatch.setattr(canonical_worktrees, "resolve_native_target", exchange)
    code, out = world.run("worktree", operation, str(other), "--dry-run")
    assert code == 3 and out["error"]["code"] == "CANONICAL_CATALOG_PROTECTED", out


@pytest.mark.parametrize("as_json", [True, False])
def test_partial_branch(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch, as_json: bool) -> None:
    from spec_dock.cli import main
    from spec_dock.runtime.application import direct_worktrees

    other = world.worktree("other")
    git(other, "branch", "-m", "token=sensitive-value")
    git(world.main, "worktree", "lock", str(other))
    original = direct_worktrees.run_git

    def run(path, *argv, **kwargs):
        result = original(path, *argv, **kwargs)
        if argv[:2] == ("worktree", "unlock"):
            (other / VERSION_FILE).unlink()
        return result

    monkeypatch.setattr(direct_worktrees, "run_git", run)
    args = ["--project", str(world.main), "worktree", "remove", str(other), "--unlock", "--discard-ignored", "--yes"]
    code = main(args + (["--json"] if as_json else []))
    captured = world.capsys.readouterr()
    assert code == 6 and other.exists()
    output = (captured.out + captured.err).encode()
    assert b"sensitive-value" not in output
    assert b"git.worktree.unlock" in output and b"not_attempted" in output
    assert b"[redacted]" in output
