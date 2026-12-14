from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.application.project_context import resolve_context
from spec_dock.runtime.cli.options import parse_vnext
from tests.cli_runtime.experiments.test_issue716_observe import fingerprint
from tests.cli_runtime.experiments.test_issue717_plan import private, review_for, setup_proposal

if TYPE_CHECKING:
    import argparse

    from spec_dock.runtime.application.experiment_plan import Plan
    from spec_dock.runtime.application.project_context import ProjectContext
    from tests.support.canonical_scopes import CanonicalWorld


def reviewed(world: CanonicalWorld, count: int = 2) -> tuple[argparse.Namespace, ProjectContext, Plan]:
    from spec_dock.runtime.application.experiment_compare import compare
    from spec_dock.runtime.application.experiment_plan import build_plan

    _, decision, _ = setup_proposal(world, ("design.cue", "plan.cue", "requirement.cue")[:count])
    argv = ["experiment", "adopt", "exp-a", "--decision", str(decision)]
    code, p = world.run(*argv)
    assert code == 0, p
    review = private(decision.with_name("review.json"), review_for(p["data"]["result"]))
    context = resolve_context(str(world.main), world.main)
    args = parse_vnext([*argv, "--review", str(review), "--yes"])
    return args, context, build_plan(args, context, compare(context, "exp-a", 30))


@pytest.mark.parametrize("count", [1, 2, 3])
def test_publish_files(world: CanonicalWorld, count: int) -> None:
    from spec_dock.runtime.application.experiment_publish import Journal, publish

    args, context, plan = reviewed(world, count)
    other = world.catalog / world.relative("issue", 2004) / "report.md"
    other.write_bytes(b"other")
    side = world.tmp_path / "exp-a"
    before = fingerprint(side, world.catalog / world.relative("epic", 1002))
    journal = Journal()
    publish(args, context, plan, journal)
    assert journal.changeset
    record = json.loads((world.catalog / ".runtime/changesets" / journal.changeset).read_text())
    assert record["origin"] == "command" and record["command"] == "experiment adopt"
    assert record["paths"] == plan.selected and not record["deletions"] and len(record["paths"]) == count
    for path, (_, raw) in plan.candidate.items():
        assert (world.catalog / path).read_bytes() == raw
    assert before == fingerprint(side, world.catalog / world.relative("epic", 1002)) and other.read_bytes() == b"other"


def test_publish_recheck(world: CanonicalWorld) -> None:
    from pathlib import Path

    from spec_dock.runtime.application.experiment_publish import Journal, publish
    from spec_dock.runtime.infra.experiment_store import locked

    args, context, plan = reviewed(world)
    before = fingerprint(world.catalog)
    with locked(context.common_dir), pytest.raises(ValueError):
        publish(args, context, plan, Journal())
    for path in (
        Path(args.review),
        Path(args.decision),
        world.tmp_path / "exp-a/spec-dock/initiatives" / plan.selected[0],
    ):
        raw = path.read_bytes()
        path.write_bytes(raw + b" ")
        journal = Journal()
        with pytest.raises(ValueError):
            publish(args, context, plan, journal)
        assert not journal.effects and before == fingerprint(world.catalog)
        path.write_bytes(raw)
    external = world.tmp_path / "external"
    external.hardlink_to(world.catalog / plan.selected[1])
    with pytest.raises(ValueError):
        publish(args, context, plan, Journal())
    assert external.read_bytes() == plan.comparison.current[plan.selected[1]][1]
    assert before == fingerprint(world.catalog)


@pytest.mark.parametrize("fault", ["prepare", "first", "second", "double", "after"])
def test_publish_failure(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    from spec_dock.runtime.application import canonical_catalog
    from spec_dock.runtime.application.experiment_publish import Journal, publish
    from spec_dock.runtime.infra.experiment_replace import Replacement

    args, context, plan = reviewed(world)
    journal = Journal()
    first, second = plan.selected

    def fail(*args: object, **kwargs: object) -> None:
        raise OSError("injected")

    if fault == "prepare":
        monkeypatch.setattr(Replacement, "prepare", fail)
    elif fault == "first":
        monkeypatch.setattr(Replacement, "replace", fail)
    else:
        confirm = Replacement.confirm

        def interrupt(batch: Replacement, path: str) -> None:
            if fault == "after":
                fail()
            confirm(batch, path)
            (world.catalog / second).write_bytes(b"concurrent")

        monkeypatch.setattr(Replacement, "confirm", interrupt)
        if fault == "double":
            monkeypatch.setattr(canonical_catalog, "write_changeset", fail)
    with pytest.raises(ValueError if fault in ("second", "double") else OSError):
        publish(args, context, plan, journal)
    effects = journal.complete(plan)
    if fault == "prepare":
        assert not effects
    elif fault == "first":
        assert [e.status for e in effects] == ["unknown", "not_attempted", "not_attempted", "not_attempted"]
    else:
        assert effects[0].status == "succeeded" and effects[1].status == "not_attempted"
        assert (world.catalog / first).read_bytes() == plan.candidate[first][1]
        if fault == "double":
            assert journal.secondary and effects[2].status == "unknown"
        else:
            assert journal.changeset
            record = json.loads((world.catalog / ".runtime/changesets" / journal.changeset).read_text())
            assert record["paths"] == [first]
    assert not list((world.catalog / ".runtime/staging").iterdir())


def test_publish_head_moves_during_staging(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application.experiment_publish import Journal, publish
    from spec_dock.runtime.infra.experiment_replace import Replacement
    from tests.support.canonical_repo import git

    args, context, plan = reviewed(world, 1)
    prepare = Replacement.prepare

    def advance(batch: Replacement, path: str) -> None:
        prepare(batch, path)
        git(world.catalog, "commit", "--allow-empty", "-qm", "advanced")

    monkeypatch.setattr(Replacement, "prepare", advance)
    journal = Journal()
    with pytest.raises(ValueError):
        publish(args, context, plan, journal)
    assert not journal.effects
