from __future__ import annotations

from typing import TYPE_CHECKING

from spec_dock.runtime.infra.tree_backup import tree_digest
from tests.support.canonical_repo import git
from tests.support.canonical_scopes import CanonicalWorld

if TYPE_CHECKING:
    from pathlib import Path

    import pytest


def _mark(root: Path) -> Path:
    marker = root / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")
    return marker


def test_remove_and_bootstrap_protect_an_experiment_before_changing_anything(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    experiment = world.worktree("experiment")
    marker = _mark(experiment)

    def footprint() -> tuple[str, str, str, bytes]:
        return (
            git(world.main, "worktree", "list", "--porcelain"),
            git(world.main, "rev-parse", "refs/heads/experiment"),
            tree_digest(experiment),
            marker.read_bytes(),
        )

    for command, flags in (
        ("remove", ("--yes", "--discard-ignored")),
        ("remove", ("--yes", "--unlock")),
        ("remove", ("--dry-run",)),
        ("bootstrap", ("--yes",)),
        ("bootstrap", ()),
    ):
        if "--unlock" in flags:
            git(world.main, "worktree", "lock", "--reason", "experiment fixture", str(experiment))
        before = footprint()
        code, result = world.run("worktree", command, str(experiment), *flags)
        assert code == 3
        assert result["error"]["code"] == "CANONICAL_EXPERIMENT_PROTECTED"
        assert result["error"]["details"]["marker"] == str(marker)
        assert result["effects"] == []
        assert footprint() == before

    other = world.worktree("other")
    _mark(other)
    before = footprint()
    for command in ("remove", "bootstrap"):
        code, result = world.run("worktree", command, str(experiment), "--yes", checkout=other)
        assert code == 3
        assert result["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
        assert result["error"]["details"]["checkout"] == str(other)
        assert result["effects"] == []
        assert footprint() == before


def test_protected_refusal_replaces_link_guidance_in_copied_marker_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import json

    from spec_dock.runtime.application.canonical_errors import EXPERIMENT_PROTECTED_RECOVERY, EXPERIMENT_RECOVERY

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    experiment = world.worktree("experiment")
    marker = _mark(experiment)
    marker.write_text(
        json.dumps({"experiment_id": "exp-a", "sidecar": "run spec-dock canonical link"}), encoding="utf-8"
    )
    for command in ("remove", "bootstrap"):
        code, result = world.run("worktree", command, str(experiment), "--yes")
        assert code == 3
        assert result["error"]["code"] == "CANONICAL_EXPERIMENT_PROTECTED"
        assert result["effects"] == []
        assert result["error"]["details"]["sidecar"] == EXPERIMENT_RECOVERY
        assert result["error"]["details"]["experiment_id"] == "exp-a"
        assert result["recovery"]["instructions"] == [EXPERIMENT_PROTECTED_RECOVERY]
        assert "spec-dock canonical link" not in json.dumps(result)
