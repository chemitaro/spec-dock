from __future__ import annotations

import json
import os
from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.domain.work_target import PhysicalIdentity, WorkTarget
from spec_dock.runtime.infra.experiment_marker import read_experiment_marker
from spec_dock.runtime.infra.work_target_store import WorkTargetStore

if TYPE_CHECKING:
    from pathlib import Path

MARKER = "spec-dock/.agent/experiment.json"


def test_marker_reports_only_the_three_string_fields(tmp_path: Path) -> None:
    path = tmp_path / MARKER
    path.parent.mkdir(parents=True)
    contents = {"experiment_id": "exp-a", "base": "a" * 40, "sidecar": "/tmp/spec"}
    path.write_text(json.dumps({**contents, "other": "ignored"}), encoding="utf-8")
    marker = read_experiment_marker(tmp_path)
    assert marker is not None
    assert marker.details() == {"checkout": str(tmp_path), "marker": str(path), "marker_state": "valid", **contents}

    path.write_text(json.dumps({"experiment_id": 1, "base": {}, "sidecar": None}), encoding="utf-8")
    marker = read_experiment_marker(tmp_path)
    assert marker is not None
    assert marker.details() == {"checkout": str(tmp_path), "marker": str(path), "marker_state": "valid"}


def test_marker_missing_at_each_path_level(tmp_path: Path) -> None:
    path = tmp_path / MARKER
    assert read_experiment_marker(tmp_path) is None
    path.parent.parent.mkdir()
    assert read_experiment_marker(tmp_path) is None
    path.parent.mkdir()
    assert read_experiment_marker(tmp_path) is None


def test_marker_permissions_are_fail_closed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / MARKER
    path.parent.mkdir(parents=True)
    path.write_text("{}", encoding="utf-8")
    real_lstat = os.lstat
    real_open = os.open

    def deny_search(candidate, *args, **kwargs):
        if candidate == path:
            raise PermissionError("cannot search .agent")
        return real_lstat(candidate, *args, **kwargs)

    def deny_read(name, *args, **kwargs):
        if name == path.name:
            raise PermissionError("cannot read the marker")
        return real_open(name, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(os, "lstat", deny_search)
        marker = read_experiment_marker(tmp_path)
    assert marker is not None
    assert marker.details() == {"checkout": str(tmp_path), "marker": str(path), "marker_state": "unknown"}

    with monkeypatch.context() as patch:
        patch.setattr(os, "open", deny_read)
        marker = read_experiment_marker(tmp_path)
    assert marker is not None
    assert marker.details() == {"checkout": str(tmp_path), "marker": str(path), "marker_state": "unreadable"}


@pytest.mark.parametrize(
    "contents",
    [
        b"invalid JSON",
        b"[]",
        b" " * (64 * 1024 + 1),
        b'{"experiment_id":"\xff"}',
        b'{"base":"fixture","other":NaN}',
        b'{"experiment_id":"exp-a","base":Infinity}',
        b'{"experiment_id":"\\ud800"}',
        b'{"sidecar":"/x","other":"\\udfff"}',
    ],
)
def test_invalid_payload_still_marks_an_experiment(tmp_path: Path, contents: bytes) -> None:
    path = tmp_path / MARKER
    path.parent.mkdir(parents=True)
    path.write_bytes(contents)
    marker = read_experiment_marker(tmp_path)
    assert marker is not None
    assert marker.details() == {"checkout": str(tmp_path), "marker": str(path), "marker_state": "unreadable"}


@pytest.mark.parametrize("kind", ["directory", "broken-link", "link", "hardlink"])
def test_nonregular_path_still_marks_an_experiment(tmp_path: Path, kind: str) -> None:
    path = tmp_path / MARKER
    path.parent.mkdir(parents=True)
    if kind == "directory":
        path.mkdir()
    else:
        other = tmp_path / "other"
        if kind != "broken-link":
            other.write_text('{"experiment_id": "outside"}', encoding="utf-8")
        if kind == "hardlink":
            os.link(other, path)
        else:
            path.symlink_to(other)
    marker = read_experiment_marker(tmp_path)
    assert marker is not None
    assert marker.details() == {"checkout": str(tmp_path), "marker": str(path), "marker_state": "unreadable"}


def test_marker_does_not_change_the_worktree_selection(tmp_path: Path) -> None:
    path = tmp_path / MARKER
    path.parent.parent.mkdir()
    with WorkTargetStore(tmp_path) as store:
        handle = store.publish(
            WorkTarget(
                "specdock.work-target/v1",
                "iss-00715",
                "gh:example/repo#715",
                "experiment",
                "2026-12-12T00:00:00Z",
                PhysicalIdentity("posix", "1", "2"),
                PhysicalIdentity("posix", "1", "3"),
            )
        )
        before = store.read()
        assert before.handle == handle
        path.write_text("{}", encoding="utf-8")
        assert read_experiment_marker(tmp_path) is not None
        assert store.read() == before
