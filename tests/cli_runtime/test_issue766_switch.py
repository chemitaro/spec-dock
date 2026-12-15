from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.infra.version_marker import VERSION_FILE
from tests.support.canonical_repo import git
from tests.support.legacy_contracts_g1 import chain_world, records

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.canonical_writes import WriteWorld


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> WriteWorld:
    return chain_world(tmp_path, monkeypatch, capsys, write=True, sibling=True)  # type: ignore[return-value]


START = ("work", "start", "iss-00003", "--branch", "next")
SWITCH = ("branch", "switch", "iss-00003", "--name", "next")


@pytest.mark.parametrize("version", ["0.1.0", "99.0.0", None])
@pytest.mark.parametrize("args", [START, (*START, "--base", "old"), SWITCH])
def test_different_tip(world: WriteWorld, version: str | None, args: tuple[str, ...]) -> None:
    root = world.main
    git(root, "checkout", "-qb", "old")
    marker = root / VERSION_FILE
    if version:
        marker.write_text(version + "\n")
    else:
        marker.unlink()
    git(root, "commit", "-qam", "different")
    tip = git(root, "rev-parse", "HEAD")
    git(root, "checkout", "-q", "main")
    if "--base" not in args:
        git(root, "branch", "next", tip)
    before = git(root, "show-ref")
    for flags in [("--dry-run",), ()]:
        code, out = world.run(*args, *flags)
        assert code == 3 and out["effects"] == [], out
        assert out["error"]["details"]["commit"] == tip
        assert out["error"]["details"]["location"] == "commit"
        assert git(root, "show-ref") == before and git(root, "branch", "--show-current") == "main"
        assert not records(root) and not world.writes()
    if args == SWITCH:
        assert world.run("branch", "create", "iss-00003", "--name", "copy", "--base", "old")[0] == 0


@pytest.mark.parametrize("args", [START, SWITCH])
@pytest.mark.parametrize("body", [f"rm {VERSION_FILE}", f"echo 0.1.0 > {VERSION_FILE}"])
def test_changed_after_checkout(world: WriteWorld, args: tuple[str, ...], body: str) -> None:
    root = world.main
    tip = git(root, "rev-parse", "HEAD")
    git(root, "branch", "next")
    hook = root / ".git/hooks/post-checkout"
    hook.write_text("#!/bin/sh\n" + body + "\n")
    hook.chmod(0o755)
    code, out = world.run(*args)
    assert code == 6 and out["status"] == "partial", out
    assert out["error"]["details"]["location"] == "after_checkout"
    assert out["error"]["details"]["commit"] == tip == git(root, "rev-parse", "HEAD")
    states = {e["kind"]: e["status"] for e in out["effects"]}
    assert states["git.checkout"] == "succeeded"
    if args == START:
        assert states["selection.publish"] == "not_attempted"
    assert not records(root) and not world.writes()


@pytest.mark.parametrize("stage", ["before_clear", "after_clear", "published"])
def test_change_during_selection(world: WriteWorld, monkeypatch: pytest.MonkeyPatch, stage: str) -> None:
    from spec_dock.runtime.infra.work_target_store import WorkTargetStore
    from tests.support.legacy_contracts_g1 import select_record, token

    root = world.main
    old = select_record(world, "iss-00003", 3)
    method = {"before_clear": "__enter__", "after_clear": "remove_observed", "published": "publish"}[stage]
    original = getattr(WorkTargetStore, method)

    def changed(self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        if git(root, "branch", "--show-current") == "next":
            (root / VERSION_FILE).unlink(missing_ok=True)
        return result

    monkeypatch.setattr(WorkTargetStore, method, changed)
    code, out = world.run(*START, "--base", "HEAD", "--switch-active")
    assert code == 6 and out["error"]["details"]["location"] == "after_checkout", out
    states = {e["kind"]: e["status"] for e in out["effects"]}
    assert states["selection.clear"] == ("not_attempted" if stage == "before_clear" else "succeeded")
    assert states["selection.publish"] == ("succeeded" if stage == "published" else "not_attempted")
    assert out["data"]["started"] == (stage == "published")
    assert not world.writes()
    if stage == "published":
        assert out["data"]["selection_token"] == token(records(root)[0])
    else:
        assert records(root) == ([old] if stage == "before_clear" else [])


@pytest.mark.parametrize("args", [START, SWITCH])
@pytest.mark.parametrize("alias", [False, True])
def test_switch_moved_under_lock(
    world: WriteWorld, monkeypatch: pytest.MonkeyPatch, args: tuple[str, ...], alias: bool
) -> None:
    from spec_dock.runtime.infra.start_lock import StartLock

    root = world.main
    git(root, "branch", "next")
    if alias:
        git(root, "tag", "refs/heads/next")
        git(root, "tag", "next")
    original = StartLock.__enter__

    def changed(self):
        lock = original(self)
        git(root, "branch", "-D", "next")
        return lock

    monkeypatch.setattr(StartLock, "__enter__", changed)
    code, out = world.run(*args)
    assert code == 3 and out["effects"] == [], out
    assert git(root, "branch", "--show-current") == "main"


@pytest.mark.parametrize("args", [(*START, "--base", "HEAD"), SWITCH])
def test_source_changes_under_lock(world: WriteWorld, monkeypatch: pytest.MonkeyPatch, args: tuple[str, ...]) -> None:
    from spec_dock.runtime.infra.start_lock import StartLock

    root = world.main
    if args == SWITCH:
        git(root, "branch", "next")
    original = StartLock.__enter__

    def changed(self):
        lock = original(self)
        (root / VERSION_FILE).unlink()
        return lock

    monkeypatch.setattr(StartLock, "__enter__", changed)
    before = git(root, "show-ref")
    code, out = world.run(*args)
    assert code == 3 and out["effects"] == [], out
    assert out["error"]["details"]["location"] == "source"
    assert git(root, "show-ref") == before and not records(root)


def test_new_start_pins_moving_base(world: WriteWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.infra.start_lock import StartLock

    root = world.main
    git(root, "checkout", "-qb", "base")
    git(root, "commit", "--allow-empty", "-qm", "base")
    tip = git(root, "rev-parse", "HEAD")
    git(root, "checkout", "-q", "main")
    original = StartLock.__enter__

    def changed(self):
        lock = original(self)
        git(root, "branch", "-f", "base", "main")
        return lock

    monkeypatch.setattr(StartLock, "__enter__", changed)
    code, out = world.run(*START, "--base", "base")
    assert code == 0, out
    assert git(root, "rev-parse", "HEAD") == tip != git(root, "rev-parse", "base")
