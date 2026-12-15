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
            for name in status_keys - {"kind"}:
                step = data[name]["next_step"]
                if name == "tools" and root != world.main:
                    assert json.loads(step) == {"permissions": {"additionalDirectories": [str(world.catalog)]}}
                else:
                    assert step is None
            assert set(data["link"]) == link_keys
            assert data["link"]["links"]
            assert all(set(link) == observed_link_keys for link in data["link"]["links"])
        for result in (status, doctor):
            assert _CODE not in {warning["code"] for warning in result["warnings"]}


def _check_steps(value: Any) -> None:
    if isinstance(value, dict):
        assert value.get("next_step") in (None, EXPERIMENT_RECOVERY)
        if value.get("recovery") is not None:
            assert value["recovery"]["instructions"] == [EXPERIMENT_RECOVERY]
        if (
            isinstance(value.get("details"), dict)
            and "next_step" in value["details"]
            and "; next: " in value.get("message", "")
        ):
            assert value["message"].endswith(f"; next: {EXPERIMENT_RECOVERY}")
        for item in value.values():
            _check_steps(item)
    elif isinstance(value, list):
        for item in value:
            _check_steps(item)


def _diagnostics(root: Path) -> tuple[tuple[str, ...], ...]:
    return (
        ("canonical", "status"),
        ("canonical", "status", "--structure"),
        ("workspace", "doctor"),
        ("workspace", "doctor", "--raw"),
        ("worktree", "list"),
        ("worktree", "show", str(root)),
    )


@pytest.mark.parametrize("schema", ["old", "current", "absent"])
def test_all_experiment_diagnostics_redirect_guidance_even_on_failure(
    world: CanonicalWorld, experiment: Path, schema: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(experiment)
    declaration = experiment / "spec-dock/workspace.json"
    if schema == "old":
        declaration.write_text('{"schema_version":3}', encoding="utf-8")
    elif schema == "absent":
        declaration.unlink()
    for argv in _diagnostics(experiment):
        code, report = _run(world, experiment, *argv)
        payload = json.loads(report)
        _assert_warning(payload, experiment)
        _check_steps(payload)
        if schema == "old":
            assert code == 3 and payload["error"]["code"] == "CANONICAL_NOT_MIGRATED"
            assert payload["recovery"]["instructions"] == [EXPERIMENT_RECOVERY]
            text_code, text = _run(world, experiment, *argv, json_output=False)
            assert text_code == code
            assert "reinstall SpecDock 0.4.2" not in report + text


def test_unmarked_diagnostics_keep_migration_guidance(world: CanonicalWorld) -> None:
    from spec_dock.runtime.application.canonical_errors import NOT_MIGRATED_RECOVERY

    root = world.worktree("unmarked")
    (root / "spec-dock/workspace.json").write_text('{"schema_version":3}', encoding="utf-8")
    for argv in _diagnostics(root):
        code, payload = world.run(*argv, checkout=root)
        assert code == 3 and payload["error"]["code"] == "CANONICAL_NOT_MIGRATED"
        assert payload["recovery"]["instructions"] == [NOT_MIGRATED_RECOVERY]


def test_experiment_never_suggests_expanding_catalog_access(
    world: CanonicalWorld, experiment: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    normal = world.worktree("normal")
    monkeypatch.setenv("CODEX_SANDBOX", "seatbelt")
    mode = world.catalog.stat().st_mode
    world.catalog.chmod(0o555)
    try:
        for argv in (("canonical", "status"), ("workspace", "doctor")):
            code, report = _run(world, experiment, *argv)
            payload = json.loads(report)
            data = payload["data"] if argv[0] == "canonical" else payload["data"]["canonical"]
            assert data["link"]["experiment"]["checkout"] == str(experiment)
            skipped = {"status": "skipped", "next_step": EXPERIMENT_RECOVERY, "experiment": True}
            assert data["tools"] == skipped
            assert data["access"] == {**skipped, "readable": None, "writable": None}
            text_code, text = _run(world, experiment, *argv, json_output=False)
            assert text_code == code
            for phrase in (
                "CANONICAL_TOOL_SETTING_",
                "OS_ACCESS_DENIED",
                "writable_roots",
                "additionalDirectories",
                "Codex configuration",
                "Check the permissions of",
            ):
                assert phrase not in report + text
        code, normal_status = world.run("canonical", "status", checkout=normal)
        assert code == 0
        warnings = {(w["code"], w["details"].get("item")) for w in normal_status["warnings"]}
        assert ("OS_ACCESS_DENIED", "access") in warnings
        assert ("CANONICAL_TOOL_SETTING_MISSING", "tools") in warnings
    finally:
        world.catalog.chmod(mode)


def test_next_separator_in_checkout_path_is_preserved(world: CanonicalWorld) -> None:
    from tests.support.canonical_repo import add_worktree

    root = add_worktree(world.main, world.tmp_path / "trial; next: archive", "trial")
    marker = root / _MARKER
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")
    code, payload = world.run("canonical", "status", checkout=root)
    assert code == 0
    assert payload["data"]["link"]["experiment"]["marker"] == str(marker)
    (warning,) = [w for w in payload["warnings"] if w["code"] == _CODE]
    assert warning["message"] == f"{root} is an experiment worktree; next: {EXPERIMENT_RECOVERY}"
    (link_warning,) = [w for w in payload["warnings"] if w["code"] == "CANONICAL_NOT_LINKED"]
    link = root / "spec-dock" / "initiatives"
    assert link_warning["message"] == f"{link} is absent; next: {EXPERIMENT_RECOVERY}"
    assert link_warning["details"]["path"] == str(link)
    code, refusal = world.run("scope", "close", "iss-1", checkout=root)
    assert code == 3 and refusal["error"]["code"] == _CODE
    for diagnostic in (warning, refusal["error"]):
        assert diagnostic["details"]["checkout"] == str(root)
        assert diagnostic["details"]["marker"] == str(marker)


def test_experiment_admission_skips_version(
    world: CanonicalWorld, experiment: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.application import version_guidance

    monkeypatch.setattr(version_guidance, "read_guidance", lambda *_: pytest.fail("version in experiment"))
    for cwd, target in [(world.main, experiment), (experiment, experiment), (experiment, world.main)]:
        monkeypatch.chdir(cwd)
        for argv in ("workspace doctor", "canonical status", "worktree list", "worktree show .", "active show"):
            _, report = _run(world, target, *argv.split())
            assert "SPEC_DOCK_VERSION_" not in report
