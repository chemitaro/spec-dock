"""Reconnection and physical-only recovery at observation and mutation boundaries."""

from __future__ import annotations

import argparse
from typing import TYPE_CHECKING

import pytest

import spec_dock
from spec_dock.runtime.application.canonical_worktrees import _capture_source_selection
from spec_dock.runtime.application.direct_worktrees import create_native_worktree
from spec_dock.runtime.application.project_context import resolve_context
from spec_dock.runtime.infra.identity import DirectoryIdentity
from spec_dock.runtime.infra.start_lock import StartLock
from spec_dock.runtime.infra.work_target_store import WorkTargetStore
from tests.support.canonical_repo import git
from tests.support.legacy_contracts_g1 import chain_world, records, select_record

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.canonical_scopes import CanonicalWorld

import json

UUID_A = "12345678-1234-1234-1234-123456789abc"
UUID_B = "22345678-1234-1234-1234-123456789abc"


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> CanonicalWorld:
    return chain_world(tmp_path, monkeypatch, capsys, write=True, sibling=True)


def mismatch(world: CanonicalWorld, *, v2: bool = False) -> Path:
    path = select_record(world, "iss-00003", 3)
    data = json.loads(path.read_bytes())
    data["clone_identity"]["device"] = "999999"
    if v2:
        data.update(schema_version="specdock.work-target/v2", clone_volume_uuid=UUID_A, worktree_volume_uuid=UUID_A)
    path.write_text(json.dumps(data))
    return path


def test_stored_snapshot_cannot_authorize_recovery(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    assert world.run("scope", "list")[0] == 0
    path = mismatch(world)
    before = path.read_bytes()
    world.age_probe()
    world.edit(lambda fake: fake.inject(timeout=True, times=20))
    monkeypatch.setattr(spec_dock, "__version__", "0.9.20")
    for flag in ("--dry-run", "--yes"):
        code, result = world.run("active", "clear", "--all", flag)
        assert code == 3 and result["error"]["code"] == "SPEC_DOCK_VERSION_MISMATCH"
        assert path.read_bytes() == before


def test_change_after_lock(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    volume = UUID_A
    monkeypatch.setattr(DirectoryIdentity, "volume_uuid", lambda self: volume)
    enter = StartLock.__enter__

    def change(lock: StartLock) -> StartLock:
        nonlocal volume
        result = enter(lock)
        volume = UUID_B
        return result

    monkeypatch.setattr(StartLock, "__enter__", change)
    before = git(world.main, "show-ref")
    code, result = world.run("work", "start", "iss-00003", "--base", "HEAD")
    assert code == 3 and result["effects"] == []
    assert git(world.main, "show-ref") == before and not records(world.main)


def test_capture_and_clear(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    volume = UUID_A
    monkeypatch.setattr(DirectoryIdentity, "volume_uuid", lambda self: volume)
    path = mismatch(world, v2=True)
    context = resolve_context(str(world.main), world.main)
    args = argparse.Namespace(
        command_path="worktree create",
        expect_backend=None,
        name="probe",
        root=str(tmp_path),
        base="HEAD",
        timeout=30,
        dry_run=True,
    )
    assert _capture_source_selection(context, "probe").record
    assert create_native_worktree(args, context).status == "planned"
    volume = UUID_B
    with pytest.raises(ValueError, match="physical identity"):
        _capture_source_selection(context, "probe")
    with pytest.raises(ValueError, match="physical identity"):
        create_native_worktree(args, context)
    assert world.run("active", "clear", "--all")[0] == 3 and path.exists()
    volume = UUID_A
    assert world.run("active", "clear", "--all")[0] == 0 and not path.exists()


def test_replacement_before_remove(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    path = mismatch(world)
    monkeypatch.setattr(spec_dock, "__version__", "0.9.20")
    remove = WorkTargetStore.remove_observed

    def swap(self, handle):
        path.write_bytes(b"replacement")
        return remove(self, handle)

    monkeypatch.setattr(WorkTargetStore, "remove_observed", swap)
    code, result = world.run("active", "clear", "--all", "--yes")
    assert code == 3 and result["effects"][0]["status"] == "failed"
    assert path.read_bytes() == b"replacement"


def test_start_elsewhere_after_clear(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    from tests.support.legacy_contracts_g1 import commit

    linked = world.worktree("current")
    marker = "spec-dock/system/spec-dock-version"
    (linked / marker).write_text("0.9.20\n")
    commit(linked, "current", marker)
    path = mismatch(world)
    monkeypatch.setattr(spec_dock, "__version__", "0.9.20")
    assert world.run("active", "clear", "--all", "--yes")[0] == 0 and not path.exists()
    assert world.run("work", "start", "iss-00004", "--branch", "main")[0] == 3
    code, result = world.run("work", "start", "iss-00004", "--branch", "current", checkout=linked)
    assert code == 0, result


def test_publish_rechecks_root_volume(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.domain.work_target import WorkTarget

    path = mismatch(world, v2=True)
    record = WorkTarget.from_payload(json.loads(path.read_bytes()))
    path.unlink()
    monkeypatch.setattr(DirectoryIdentity, "volume_uuid", lambda self: UUID_B)
    with DirectoryIdentity(world.main) as root, WorkTargetStore(world.main, root_handle=root) as store:
        with pytest.raises(ValueError, match="volume mismatch"):
            store.publish(record)
        assert store.read().status == "empty"
