from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.application.canonical_link import link_after_command
from spec_dock.runtime.infra.state_root import resolve_state_root
from spec_dock.runtime.infra.tree_backup import tree_digest
from tests.support.canonical_scopes import CanonicalWorld
from tests.support.legacy_contracts_g1 import chain_world

if TYPE_CHECKING:
    from pathlib import Path

_LINK = "spec-dock/initiatives"
_MARKER = "spec-dock/.agent/experiment.json"
_CHECKOUT = "CANONICAL_EXPERIMENT_CHECKOUT"


def _mark(root: Path) -> None:
    marker = root / _MARKER
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("{}", encoding="utf-8")


def test_canonical_link_refuses_a_marked_checkout_with_a_wrong_or_missing_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    experiment = world.worktree("experiment")
    _mark(experiment)
    link = experiment / _LINK
    link.unlink()
    sidecar = tmp_path / "sidecar"
    sidecar.mkdir()
    exclude = world.main / ".git/info/exclude"
    registry = resolve_state_root() / "canonical-registry.json"
    before = (exclude.read_bytes(), tree_digest(world.catalog), registry.read_bytes())
    for wrong_link in (False, True):
        if wrong_link:
            link.symlink_to(sidecar)
        for flags in ((), ("--dry-run",)):
            code, result = world.run("canonical", "link", *flags, checkout=experiment)
            assert code == 3
            assert result["status"] == "failed"
            assert result["error"]["code"] == _CHECKOUT
            assert result["effects"] == []
            if wrong_link:
                assert link.readlink() == sidecar
            else:
                assert not link.exists() and not link.is_symlink()
            assert (exclude.read_bytes(), tree_digest(world.catalog), registry.read_bytes()) == before


@pytest.mark.parametrize("declared", [False, True])
def test_link_after_command_skips_even_an_undeclared_experiment(tmp_path: Path, declared: bool) -> None:
    _mark(tmp_path)
    if declared:
        (tmp_path / "spec-dock/workspace.json").write_text(
            '{"schema_version":4,"writer_protocol":"specdock.worktree-writer/v1"}', encoding="utf-8"
        )
    result = link_after_command(tmp_path)
    assert result.effects == ()
    assert result.link == {"path": str(tmp_path / _LINK), "state": "skipped"}
    (warning,) = result.warnings
    assert warning.code == _CHECKOUT
    assert warning.details["marker"] == str(tmp_path / _MARKER)
    assert "spec-dock canonical link" not in warning.message
    assert "spec-dock canonical link" not in str(warning.details["next_step"])


def test_other_checkout_cannot_relink_a_marked_main(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    other = world.worktree("other")
    _mark(world.main)
    link = world.main / _LINK
    link.unlink()
    link.symlink_to(tmp_path / "sidecar")
    before = link.readlink()
    code, result = world.run("canonical", "link", checkout=other)
    assert code == 3
    assert result["error"]["code"] == _CHECKOUT
    assert result["error"]["details"]["checkout"] == str(world.main)
    assert result["effects"] == []
    follow = link_after_command(other)
    assert follow.effects == ()
    assert follow.link["state"] == "skipped"
    assert follow.warnings[0].code == _CHECKOUT
    assert "spec-dock canonical link" not in follow.warnings[0].message
    assert link.readlink() == before


def test_link_and_follow_ups_in_normal_checkouts_leave_the_experiment_link_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = chain_world(tmp_path, monkeypatch, capsys, write=True)
    experiment = world.worktree("experiment")
    other = world.worktree("other")
    _mark(experiment)
    link = experiment / _LINK
    link.unlink()
    link.symlink_to(tmp_path / "sidecar")
    before = link.readlink()
    operations = (
        (world.main, ("canonical", "link")),
        (other, ("canonical", "link")),
        (world.main, ("worktree", "create", "feature", "--base", "HEAD", "--root", str(tmp_path / "trees"), "--yes")),
        (other, ("work", "start", "iss-00003", "--branch", "other")),
    )
    for checkout, argv in operations:
        code, result = world.run(*argv, checkout=checkout)
        assert code == 0, result
        assert link.readlink() == before


@pytest.mark.parametrize("guidance_in", ["checkout", "sidecar"])
def test_link_after_command_warning_never_carries_link_guidance(tmp_path: Path, guidance_in: str) -> None:
    old_guidance = "spec-dock canonical link"
    checkout = tmp_path / (old_guidance if guidance_in == "checkout" else "experiment")
    marker = checkout / _MARKER
    marker.parent.mkdir(parents=True)
    sidecar = f"/fixture/{old_guidance}" if guidance_in == "sidecar" else "/fixture/sidecar"
    marker.write_text(f'{{"experiment_id":"exp-a","base":"fixture","sidecar":"{sidecar}"}}', encoding="utf-8")
    result = link_after_command(checkout)
    (warning,) = result.warnings
    assert warning.code == _CHECKOUT
    assert old_guidance not in warning.message
    assert old_guidance not in repr(warning.details)
