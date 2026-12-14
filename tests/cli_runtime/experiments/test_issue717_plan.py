from __future__ import annotations

import hashlib
import json
import shutil
from typing import TYPE_CHECKING, Any

from spec_dock.cli import main
from spec_dock.runtime.domain.canonical_sync_state import CatalogSyncState, LastCycle, RegistryEntry
from spec_dock.runtime.infra.canonical_registry import update_registry
from spec_dock.runtime.infra.canonical_state import update_catalog_state
from spec_dock.runtime.infra.state_root import resolve_state_root
from tests.cli_runtime.experiments.test_issue716_observe import fingerprint
from tests.support.canonical_repo import git
from tests.support.cue_scopes import place_sample

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.canonical_scopes import CanonicalWorld


def test_plan_cli(world: CanonicalWorld, created: Path) -> None:
    before = fingerprint(world.main, created, world.state)
    code, p = world.run("experiment", "compare", "exp-a", "--offline")
    assert code == 0 and not p["effects"], p
    dry = world.run("experiment", "compare", "exp-a", "--dry-run")[1]
    assert dry["status"] == "planned" and dry["data"]["result"] == {
        **p["data"]["result"],
        "can_apply": True,
        "blockers": [],
    }
    for args in [
        ("compare", "exp-a", "--yes"),
        ("compare", "exp-"),
        ("compare", "exp-a", "--expect-current", "iss-1"),
        ("adopt", "exp-a"),
        ("adopt", "exp-a", "--decision", "x"),
        ("adopt", "exp-a", "--decision", "/x", "--decision", "/y"),
        ("adopt", "exp-a", "--decision", "/x", "--offline", "--yes"),
    ]:
        assert world.run("experiment", *args)[0] == 2
    for op, extra in [("compare", ()), ("adopt", ("--decision", "/x"))]:
        assert world.run("experiment", op, "exp-unknown", *extra)[0] == 4
        assert world.run("experiment", op, "exp-a", *extra, checkout=created)[0] == 3
        assert main(["experiment", op, "--help"]) == 0
        assert f"spec-dock experiment {op}" in world.capsys.readouterr().out
    assert main(["--project", str(world.main), "experiment", "compare", "exp-a"]) == 0
    assert p["data"]["result"]["comparison_sha256"] in world.capsys.readouterr().out
    assert before == fingerprint(world.main, created, world.state)


STAMP = "2026-01-01T00:00:00Z"


def private(path: Path, value: object) -> Path:
    path.write_text(json.dumps(value))
    path.chmod(0o600)
    return path


def setup_proposal(
    world: CanonicalWorld, names: tuple[str, ...] = ("requirement.cue",)
) -> tuple[Path, Path, dict[str, Any]]:
    root = resolve_state_root()
    directory = world.catalog / world.relative("issue", 2003)
    for name in ("requirement", "design", "plan"):
        (directory / (name + ".md")).unlink()
    place_sample(directory, "issue-strict-complete")
    git(world.catalog, "add", "-A")
    git(world.catalog, "commit", "-qm", "CUE")
    base = git(world.catalog, "rev-parse", "HEAD")
    entry = RegistryEntry(
        str(world.catalog), str(world.main), "github.com/example/repo", shutil.which("git") or "git", STAMP
    )
    update_registry(root, lambda reg: reg.with_entry(entry))
    update_catalog_state(
        root,
        str(world.catalog),
        lambda _: CatalogSyncState(
            str(world.catalog), STAMP, last_cycle=LastCycle(STAMP, STAMP, "ok"), head=base, remote_contains_head=True
        ),
    )
    w = world.tmp_path.resolve() / "exp-a"
    assert world.run("experiment", "create", "exp-a", "iss-2003", "--path", str(w), "--base", base, "--yes")[0] == 0
    side = w / "spec-dock/.agent/experiment-spec" / world.relative("issue", 2003)
    for name in names:
        path = side / name
        path.write_text(path.read_text().replace("そのまま読み込める", "読み込める場合がある") + "\n// proposal\n")
    result = world.run("experiment", "compare", "exp-a")[1]["data"]["result"]
    decision = {
        "version": 1,
        "experiment_id": "exp-a",
        "issue": "iss-02003",
        "comparison_sha256": result["comparison_sha256"],
        "author": "a",
        "decider": "b",
        "decided_at": STAMP,
        "items": [
            {"path": r["path"], "choice": "adopt", "reason": "private reason"}
            for r in result["rows"]
            if r["base"] != r["experiment"]
        ],
    }
    return side, private(world.tmp_path.resolve() / "decision.json", decision), decision


def review_for(plan: dict[str, Any]) -> dict[str, Any]:
    return {
        "version": 1,
        "review_key": plan["review_key"],
        "reviewer": "c",
        "reviewed_at": STAMP,
        "verdict": "pass",
        "evidence": "private review",
        "conditions": [
            {"id": r["id"], "reason": "needed", "original_result": "failed", "assessment": "verified"}
            for r in plan["acceptance_changes"]
        ],
    }


def test_plan_review(world: CanonicalWorld) -> None:
    side, file, _ = setup_proposal(world)
    args = ("experiment", "adopt", "exp-a", "--decision", str(file))
    before = fingerprint(world.main, side, resolve_state_root())
    code, p = world.run(*args, "--offline")
    assert code == 0 and p["status"] == "planned", p
    plan = p["data"]["result"]
    assert plan["review_state"] == "required" and [x["id"] for x in plan["acceptance_changes"]] == ["R-01"]
    assert len(plan["candidate"]) == 3
    for item in plan["candidate"]:
        assert item["sha256"] == hashlib.sha256((side / item["path"].split("/")[-1]).read_bytes()).hexdigest()
    assert world.run(*args, "--yes")[0] == 3
    review = review_for(plan)
    path = private(file.with_name("review.json"), review)
    assert (
        world.run(*args, "--review", str(path), "--yes", "--dry-run")[1]["data"]["result"]["review_state"] == "passed"
    )
    change: dict[str, Any]
    for change in (
        {"conditions": []},
        {"reviewer": "a"},
        {"reviewer": "b"},
        {"verdict": "fail"},
        {"review_key": "0" * 64},
        {"evidence": " "},
    ):
        private(path, {**review, **change})
        code, p = world.run(*args, "--review", str(path), "--yes")
        assert code == 3 and not p["effects"] and "private reason" not in str(p)
    assert before == fingerprint(world.main, side, resolve_state_root())


def test_plan_choices(world: CanonicalWorld) -> None:
    _side, file, decision = setup_proposal(world, ("plan.cue", "design.cue", "requirement.cue"))
    args = ("experiment", "adopt", "exp-a", "--decision", str(file))
    items = decision["items"]
    for invalid in (
        items[:-1],
        items + items,
        [{**i, "choice": "defer"} for i in items],
        [{**i, "reason": " "} for i in items],
    ):
        private(file, {**decision, "items": invalid})
        assert world.run(*args)[0] == 3
    items[0]["choice"] = "defer"
    items[2]["choice"] = "reject"
    private(file, decision)
    code, p = world.run(*args)
    assert code == 0, p
    plan = p["data"]["result"]
    assert plan["selected"] == [items[1]["path"]] and plan["acceptance_changes"] == []
    assert plan["candidate"][0]["sha256"] == hashlib.sha256((world.catalog / items[0]["path"]).read_bytes()).hexdigest()
    file.chmod(0o644)
    assert world.run(*args)[0] == 3
    file.chmod(0o600)
    file.write_text('{"version":1,' + file.read_text()[1:])
    assert world.run(*args)[0] == 3
    private(file, decision)
    (world.catalog / items[0]["path"]).write_text("separate change")
    git(world.catalog, "commit", "-qam", "conflict")
    decision["comparison_sha256"] = world.run("experiment", "compare", "exp-a")[1]["data"]["result"][
        "comparison_sha256"
    ]
    private(file, decision)
    assert world.run(*args)[0] == 3


def test_plan_conditions_and_isolation(world: CanonicalWorld) -> None:
    import pytest

    from spec_dock.runtime.application.experiment_plan import evaluate
    from spec_dock.runtime.domain.experiment_decision import acceptance_changes

    data: list[dict[str, object]] = [
        {"requirements": {"R-01": {"acceptance": ["a", "b"]}, "R-02": {}}},
        {"requirements": {"R-01": {"acceptance": ["b", "a"]}, "R-03": {}}},
        {"requirements": {"R-01": {"acceptance": ["a", "b"]}, "R-03": {}}},
    ]
    rows = acceptance_changes(data)
    assert [r["id"] for r in rows] == ["R-01", "R-02", "R-03"]
    assert rows[0]["base"] == rows[0]["candidate"] != rows[0]["current"]
    sample = place_sample(world.tmp_path / "sample", "issue-strict-complete")
    files = {f"x/{p.name}": ("100644", p.read_bytes()) for p in sample.iterdir()}
    requirement = files["x/requirement.cue"][1]
    for invalid in (
        requirement.replace(b"strict", b"light"),
        requirement.replace(b"package spec", b'package spec, import "strings"'),
        requirement + b"\n@embed(file=foo)\n",
    ):
        with pytest.raises(ValueError):
            evaluate(world.main, "x", [files, files, {**files, "x/requirement.cue": ("100644", invalid)}], 30)


def test_plan_compare_redaction(world: CanonicalWorld, created: Path) -> None:
    side = created / "spec-dock/.agent/experiment-spec" / world.relative("issue", 2003)
    for name in ("ghp_one.md", "ghp_two.md"):
        (side / name).write_text("private contents")
    before = fingerprint(world.main, created)
    for args in [("compare", "exp-a"), ("adopt", "exp-a", "--decision", "/x", "--yes")]:
        code, p = world.run("experiment", *args)
        assert code == 3 and not p["effects"] and "ghp_" not in str(p) and "private contents" not in str(p)
    assert before == fingerprint(world.main, created)
