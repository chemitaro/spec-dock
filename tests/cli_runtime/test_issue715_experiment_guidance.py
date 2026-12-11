from __future__ import annotations

import json
import subprocess
from typing import TYPE_CHECKING

import pytest

from spec_dock.cli import main
from spec_dock.runtime.application.canonical_errors import EXPERIMENT_RECOVERY
from spec_dock.runtime.infra.tree_backup import tree_digest
from tests.support.canonical_scopes import CanonicalWorld

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path
    from typing import Any

_CODE = "CANONICAL_EXPERIMENT_CHECKOUT"
_OLD_GUIDANCE = "spec-dock canonical link"
_MARKER = "spec-dock/.agent/experiment.json"
_LINK = "spec-dock/initiatives"


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> CanonicalWorld:
    return CanonicalWorld.create(tmp_path, monkeypatch, capsys)


@pytest.fixture
def experiment(world: CanonicalWorld) -> Path:
    root = world.worktree("experiment")
    marker = root / _MARKER
    marker.parent.mkdir(parents=True)
    marker.write_text('{"experiment_id":"exp-a","base":"fixture","sidecar":"/fixture/sidecar"}', encoding="utf-8")
    return root


def _sweep_links(world: CanonicalWorld, experiment: Path) -> Iterator[str]:
    link = experiment / _LINK
    yield "correct"
    link.unlink()
    yield "absent"
    sidecar = world.tmp_path / "sidecar"
    sidecar.mkdir()
    link.symlink_to(sidecar, target_is_directory=True)
    yield "wrong_link"


def _run(world: CanonicalWorld, root: Path, *argv: str, json_output: bool = True) -> tuple[int, str]:
    code = main(["--project", str(root), *argv, *(["--json"] if json_output else [])])
    stdout, stderr = world.capsys.readouterr()
    report = stdout + stderr
    assert _OLD_GUIDANCE not in report, report
    return code, report


def _assert_warning(payload: dict[str, Any], root: Path) -> None:
    (warning,) = [item for item in payload["warnings"] if item["code"] == _CODE]
    assert warning["details"]["marker"] == str(root / _MARKER)
    assert warning["details"]["next_step"] == EXPERIMENT_RECOVERY


def test_canonical_status_shows_the_marker_for_each_link_state(world: CanonicalWorld, experiment: Path) -> None:
    for state in _sweep_links(world, experiment):
        for flags in ((), ("--structure",)):
            code, report = _run(world, experiment, "canonical", "status", *flags)
            payload = json.loads(report)
            assert code == 0, payload
            assert payload["status"] == "succeeded"
            _assert_warning(payload, experiment)
            link = payload["data"]["link"]
            assert link["status"] == "problem"
            assert link["next_step"] == EXPERIMENT_RECOVERY
            assert link["experiment"] == {
                "checkout": str(experiment),
                "marker": str(experiment / _MARKER),
                "marker_state": "valid",
                "experiment_id": "exp-a",
                "base": "fixture",
                "sidecar": "/fixture/sidecar",
            }
            assert any(item["checkout"] == str(experiment) and item["state"] == state for item in link["links"])
            if flags:
                assert payload["data"]["structure"]["next_step"] == EXPERIMENT_RECOVERY
            text_code, text = _run(world, experiment, "canonical", "status", *flags, json_output=False)
            assert text_code == 0
            assert f"warning [{_CODE}]" in text


def test_doctor_and_refusals_do_not_suggest_relinking(world: CanonicalWorld, experiment: Path) -> None:
    for state in _sweep_links(world, experiment):
        for args in (("active", "show"), ("scope", "show", "iss-1"), ("work", "finish", "iss-1", "--yes")):
            code, report = _run(world, experiment, *args)
            payload = json.loads(report)
            assert code == 3, (state, payload)
            assert payload["error"]["code"] == _CODE
            assert payload["recovery"]["instructions"] == [EXPERIMENT_RECOVERY]
            code, text = _run(world, experiment, *args, json_output=False)
            assert code == 3
            assert f"error [{_CODE}]" in text and EXPERIMENT_RECOVERY in text

        for flags in ((), ("--raw",)):
            code, report = _run(world, experiment, "workspace", "doctor", *flags)
            payload = json.loads(report)
            assert code == 7, payload
            _assert_warning(payload, experiment)
            assert _CODE in {item["code"] for item in payload["data"]["findings"]}
            code, text = _run(world, experiment, "workspace", "doctor", *flags, json_output=False)
            assert code == 7
            assert f"warning [{_CODE}]" in text
            assert f'"code": "{_CODE}"' in text


def test_the_four_diagnostics_only_observe_the_experiment_and_raw_doctor_warns_without_declaration(
    world: CanonicalWorld, experiment: Path
) -> None:
    world.select("iss-00001", 1, checkout=experiment)
    targets = experiment / "spec-dock/.agent/work-target"
    active = experiment / "spec-dock/active"
    active.symlink_to("system/active-none", target_is_directory=True)
    link = experiment / _LINK
    main_link = world.main / _LINK

    def catalog_git(*args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(world.catalog), *args], check=True, capture_output=True, text=True
        ).stdout

    def fingerprint() -> tuple[object, ...]:
        return (
            tree_digest(world.catalog),
            catalog_git("status", "--porcelain", "--ignored"),
            catalog_git("rev-parse", "HEAD"),
            world.fake().writes(),
            tree_digest(targets),
            active.readlink(),
            link.readlink(),
            main_link.readlink(),
        )

    before = fingerprint()
    for args in (
        ("worktree", "list"),
        ("worktree", "show", str(experiment)),
        ("canonical", "status"),
        ("workspace", "doctor"),
    ):
        code, report = _run(world, experiment, *args)
        assert code == (7 if args[0] == "workspace" else 0), report
        _assert_warning(json.loads(report), experiment)
        code, text = _run(world, experiment, *args, json_output=False)
        assert code == (7 if args[0] == "workspace" else 0), text
        assert f"warning [{_CODE}]" in text
        assert fingerprint() == before

    (experiment / "spec-dock/workspace.json").unlink()
    code, report = _run(world, experiment, "workspace", "doctor", "--raw")
    payload = json.loads(report)
    assert code == 7
    _assert_warning(payload, experiment)
    assert _CODE not in {item["code"] for item in payload["data"]["findings"]}
    code, text = _run(world, experiment, "workspace", "doctor", "--raw", json_output=False)
    assert code == 7 and f"warning [{_CODE}]" in text
    assert fingerprint() == before


def test_unmarked_main_and_worktree_keep_their_diagnostics_payload_keys(world: CanonicalWorld) -> None:
    status_keys = {
        "kind",
        "catalog",
        "link",
        "exclude",
        "access",
        "tools",
        "sync",
        "changes",
        "format",
        "git",
        "snapshot",
        "structure",
    }
    link_keys = {"status", "next_step", "links"}
    observed_link_keys = {"checkout", "path", "expected", "actual", "state", "entries"}
    doctor_keys = {"kind", "findings", "unverified", "canonical"}
    for root in (world.main, world.worktree("unmarked")):
        code, status = world.run("canonical", "status", checkout=root)
        assert code == 0, status
        code, doctor = world.run("workspace", "doctor", checkout=root)
        assert code == 0, doctor
        assert set(doctor["data"]) == doctor_keys
        for data in (status["data"], doctor["data"]["canonical"]):
            assert set(data) == status_keys
            assert set(data["link"]) == link_keys
            assert data["link"]["links"]
            assert all(set(link) == observed_link_keys for link in data["link"]["links"])
        for result in (status, doctor):
            assert _CODE not in {warning["code"] for warning in result["warnings"]}
