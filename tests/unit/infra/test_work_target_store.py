"""Immutable publication and exact observed-name removal (Issue #413 D-03)."""

from __future__ import annotations

from dataclasses import replace
import json
import os
import struct
import sys
from typing import TYPE_CHECKING
from uuid import UUID

import pytest

from spec_dock.runtime.domain.work_target import PhysicalIdentity, WorkTarget
from spec_dock.runtime.infra import identity
from spec_dock.runtime.infra.identity import DirectoryIdentity
from spec_dock.runtime.infra.work_target_store import SelectionPublicationUnknown, WorkTargetStore

if TYPE_CHECKING:
    from pathlib import Path


def test_publish_one_immutable_record_without_scope_uuid_or_git_control(tmp_path: Path) -> None:
    (tmp_path / "spec-dock").mkdir()
    record = WorkTarget(
        "specdock.work-target/v1",
        "iss-00413",
        "gh:example/repo#413",
        "fix/issue-413",
        "2026-09-30T00:00:00Z",
        PhysicalIdentity("posix", "1", "2"),
        PhysicalIdentity("posix", "1", "3"),
    )
    with WorkTargetStore(tmp_path) as store:
        assert store.read().status == "empty"
        handle = store.publish(record)
        observation = store.read()
        assert observation.status == "selected"
        assert observation.record == record
        assert observation.handle == handle
        assert store.remove_observed(handle) == "removed"
        assert store.read().status == "empty"
    assert not (tmp_path / ".git").exists()


def _record() -> WorkTarget:
    return WorkTarget(
        "specdock.work-target/v1",
        "iss-00413",
        "gh:example/repo#413",
        "fix/issue-413",
        "2026-09-30T00:00:00Z",
        PhysicalIdentity("posix", "1", "2"),
        PhysicalIdentity("posix", "1", "3"),
    )


def test_publish_bound_to_held_root_rejects_replacement_before_opening_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "original"
    replacement = tmp_path / "replacement"
    displaced = tmp_path / "displaced"
    for path in (root, replacement):
        (path / "spec-dock").mkdir(parents=True)
    real_open = os.open
    switched = False
    with DirectoryIdentity(root) as held:

        def replace_root_before_open(path, flags, mode=0o777, *, dir_fd=None):
            nonlocal switched
            if path == root.name and dir_fd is not None and not switched:
                root.rename(displaced)
                replacement.rename(root)
                switched = True
            return real_open(path, flags, mode, dir_fd=dir_fd)

        monkeypatch.setattr(os, "open", replace_root_before_open)
        with WorkTargetStore(root, root_handle=held) as store, pytest.raises(ValueError, match="identity"):
            store.publish(replace(_record(), worktree_identity=held.identity))
    assert switched
    assert not (root / "spec-dock/.agent").exists()
    assert not (displaced / "spec-dock/.agent").exists()


def test_late_removal_does_not_delete_new_selection_even_for_same_scope(tmp_path: Path) -> None:
    (tmp_path / "spec-dock").mkdir()
    with WorkTargetStore(tmp_path) as store:
        old = store.publish(_record())
        assert store.remove_observed(old) == "removed"
        new = store.publish(_record())
        assert new.basename != old.basename
        before = (store.path / new.basename).read_bytes()
        assert store.remove_observed(old) == "already_absent"
        assert (store.path / new.basename).read_bytes() == before
        assert store.read().handle == new
        with pytest.raises(FileExistsError):
            store.publish(replace(_record(), scope_id="iss-00414", github_ref="gh:example/repo#414"))


def test_changed_observed_bytes_are_not_deleted_and_bad_json_is_not_empty(tmp_path: Path) -> None:
    (tmp_path / "spec-dock").mkdir()
    with WorkTargetStore(tmp_path) as store:
        handle = store.publish(_record())
        path = store.path / handle.basename
        path.write_bytes(b"not json")
        assert store.read().status == "invalid"
        assert store.remove_observed(handle) == "conflict"
        assert path.read_bytes() == b"not json"
        # Explicit clear can capture a fresh handle without interpreting broken JSON.
        observed = store.read().observed_handles
        assert len(observed) == 1
        assert store.remove_observed(observed[0]) == "removed"


def test_multiple_final_records_are_invalid_instead_of_selecting_one(tmp_path: Path) -> None:
    (tmp_path / "spec-dock").mkdir()
    with WorkTargetStore(tmp_path) as store:
        handle = store.publish(_record())
        original = store.path / handle.basename
        other = store.path / ("target-" + "0" * 32 + ".json")
        other.write_bytes(original.read_bytes())
        observation = store.read()
        assert observation.status == "invalid"
        assert observation.record is None
        assert len(observation.observed_handles) == 2


def test_redirected_parent_cannot_read_or_publish_outside_worktree(tmp_path: Path) -> None:
    (tmp_path / "spec-dock").mkdir()
    external = tmp_path / "external"
    external.mkdir()
    (tmp_path / "spec-dock/.agent").symlink_to(external, target_is_directory=True)
    with WorkTargetStore(tmp_path) as store:
        assert store.read().status == "unavailable"
        with pytest.raises(OSError):
            store.publish(_record())
    assert list(external.iterdir()) == []


def test_failed_sync_does_not_publish_half_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "spec-dock/.agent/work-target").mkdir(parents=True)
    with WorkTargetStore(tmp_path) as store:

        def reject_sync(fd: int) -> None:
            raise OSError("injected disk sync failure")

        monkeypatch.setattr("os.fsync", reject_sync)
        with pytest.raises(SelectionPublicationUnknown, match="injected"):
            store.publish(_record())
        assert not list(store.path.glob("target-*.json"))
        assert store.read().record is None
        assert len(list(store.path.glob(".stage-*"))) == 1


def test_unknown_record_field_is_invalid_and_scope_id_never_changes(tmp_path: Path) -> None:
    (tmp_path / "spec-dock").mkdir()
    with WorkTargetStore(tmp_path) as store:
        record = replace(_record(), scope_id="iss-local-00413")
        handle = store.publish(record)
        assert store.read().record == record
        path = store.path / handle.basename
        data = json.loads(path.read_text())
        data["uuid"] = "obsolete"
        path.write_text(json.dumps(data))
        assert store.read().status == "invalid"
        assert store.read().record is None


@pytest.mark.parametrize("timestamp", ["2026-09-30Z", "2026-09-30 00:00:00Z", "2026-09-30T00:00Z"])
def test_non_rfc3339_record_is_invalid_instead_of_selected(tmp_path: Path, timestamp: str) -> None:
    (tmp_path / "spec-dock").mkdir()
    with WorkTargetStore(tmp_path) as store:
        handle = store.publish(_record())
        path = store.path / handle.basename
        payload = json.loads(path.read_bytes())
        payload["selected_at"] = timestamp
        before = json.dumps(payload).encode()
        path.write_bytes(before)
        assert store.read().status == "invalid"
        assert path.read_bytes() == before


def test_publish_confirms_its_record_where_a_drained_directory_stream_hides_new_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """iss-00436: on btrfs, listing a directory fd that was already read to its end shows no new entry.

    The stand-in reproduces that: a descriptor once listed lists nothing until it is closed.
    """
    real_listdir, real_close = os.listdir, os.close
    drained: set[int] = set()

    def listdir(path: object = ".") -> list[str]:
        if isinstance(path, int):
            if path in drained:
                return []
            drained.add(path)
        return real_listdir(path)  # type: ignore[call-overload,no-any-return]

    def close(fd: int) -> None:
        drained.discard(fd)
        real_close(fd)

    monkeypatch.setattr(os, "listdir", listdir)
    monkeypatch.setattr(os, "close", close)
    (tmp_path / "spec-dock").mkdir()
    with WorkTargetStore(tmp_path) as store:
        assert store.read().status == "empty"
        handle = store.publish(_record())
        observation = store.read()
        assert observation.status == "selected" and observation.handle == handle
        assert store.remove_observed(handle) == "removed"
        assert store.read().status == "empty"


_UUID = "12345678-1234-1234-1234-123456789abc"


@pytest.mark.parametrize("volumes", [(_UUID, None), (None, _UUID), (_UUID, _UUID)])
def test_volume_codec(volumes: tuple[str | None, str | None]) -> None:
    record = replace(
        _record(),
        schema_version="specdock.work-target/v2",
        clone_volume_uuid=volumes[0],
        worktree_volume_uuid=volumes[1],
    )
    assert WorkTarget.from_payload(record.payload()) == record
    assert len(_record().payload()) == 7
    for bad in ("", _UUID.upper(), "00000000-0000-0000-0000-000000000000", 1):
        with pytest.raises(ValueError):
            WorkTarget.from_payload(dict(record.payload(), clone_volume_uuid=bad))
    for key in record.payload():
        with pytest.raises(ValueError):
            WorkTarget.from_payload({k: v for k, v in record.payload().items() if k != key})
    for field, volume in zip(("clone_identity", "worktree_identity"), volumes, strict=True):
        original = getattr(record, field)
        assert record.matches_side(original, replace(original, device="99"), volume, volume) == bool(volume)
        assert not record.matches_side(original, replace(original, file_id="99"), volume, volume)
        if volume:
            assert not record.matches_side(original, original, volume, "other")
            with pytest.raises(ValueError):
                record.matches_side(original, original, volume, None)


def test_volume_fd(tmp_path: Path) -> None:
    with DirectoryIdentity(tmp_path) as handle:
        value = handle.volume_uuid()
        assert value == handle.volume_uuid()
        if sys.platform == "darwin":
            assert value


def test_volume_attributes() -> None:
    raw = UUID(_UUID).bytes
    for length, common, volume, value in [
        (39, 2**31, 0x40000, raw),
        (40, 0, 0x40000, raw),
        (40, 2**31, 0, raw),
        (40, 2**31, 0x40000, bytes(16)),
    ]:
        with pytest.raises(ValueError):
            identity._decode_volume(struct.pack("=6I16s", length, common, volume, 0, 0, 0, value))


def test_linux_mapping(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert identity._linux_uuid(tmp_path, 0) is None
    (tmp_path / _UUID).touch()
    monkeypatch.setattr(identity.stat, "S_ISBLK", lambda mode: True)
    assert identity._linux_uuid(tmp_path, 0) == _UUID
    (tmp_path / _UUID.replace("1", "2")).touch()
    with pytest.raises(ValueError):
        identity._linux_uuid(tmp_path, 0)
    (tmp_path / _UUID).unlink()
    (tmp_path / _UUID).symlink_to("missing")
    with pytest.raises(OSError):
        identity._linux_uuid(tmp_path, 0)


def test_missing_darwin_volume_symbol(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(identity.ctypes, "CDLL", lambda *args, **kwargs: object())
    with DirectoryIdentity(tmp_path) as handle:
        assert handle.volume_uuid() is None
