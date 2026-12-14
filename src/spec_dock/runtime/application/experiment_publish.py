"""Publish under both locks. Keep the first failure even when finalization fails."""

from __future__ import annotations

from contextlib import ExitStack
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from spec_dock.runtime.application.canonical_catalog import catalog_changes
from spec_dock.runtime.application.experiment_compare import observe_locked
from spec_dock.runtime.application.experiment_plan import build_plan
from spec_dock.runtime.infra.experiment_git import git_timeout, head
from spec_dock.runtime.infra.experiment_replace import Replacement
from spec_dock.runtime.infra.experiment_store import locked
from spec_dock.runtime.presentation.envelope import Effect

if TYPE_CHECKING:
    import argparse

    from spec_dock.runtime.application.experiment_plan import Plan
    from spec_dock.runtime.application.project_context import ProjectContext


@dataclass
class Journal:
    stage: str = "compare"
    effects: list[Effect] = field(default_factory=list)
    changeset: str | None = None
    saved_head: str | None = None
    secondary: list[str] = field(default_factory=list)
    remaining: list[str] = field(default_factory=list)

    def complete(self, plan: Plan) -> tuple[Effect, ...]:
        if not self.effects:
            return ()
        ordered = [
            *(Effect("catalog.replace", "not_attempted", p) for p in plan.selected),
            Effect("catalog.changeset", "not_attempted", None),
            Effect("catalog.save_confirm", "not_attempted", None),
        ]
        for effect in self.effects:
            index = (
                plan.selected.index(str(effect.target))
                if effect.kind == "catalog.replace"
                else -2
                if effect.kind == "catalog.changeset"
                else -1
            )
            ordered[index] = effect
        return tuple(ordered)


def publish(args: argparse.Namespace, context: ProjectContext, plan: Plan, journal: Journal) -> None:
    if not args.yes or args.dry_run or args.offline or not args.review or plan.result["review_state"] != "passed":
        raise ValueError("Explicit approval required")
    journal.stage = "recheck"
    previous = plan.comparison
    primary = None
    changes = None
    try:
        with (
            git_timeout(args.timeout),
            locked(context.common_dir),
            catalog_changes(previous.catalog, command="experiment adopt", origin="command", timeout=10) as changes,
        ):
            try:
                fresh = observe_locked(context, args.experiment_id, args.timeout, previous.catalog, previous.identity)
                if fresh != previous or build_plan(args, context, fresh) != plan:
                    raise ValueError("Inputs changed")
                journal.stage = "prepare"
                with ExitStack() as stack:
                    batch = Replacement(
                        stack,
                        previous.catalog,
                        plan.place,
                        previous.identity,
                        previous.current,
                        plan.candidate,
                        changes.staging(),
                    )
                    try:
                        for path in plan.selected:
                            batch.prepare(path)
                        journal.stage = "recheck"
                        check = observe_locked(
                            context, args.experiment_id, args.timeout, previous.catalog, previous.identity
                        )
                        if check != previous or build_plan(args, context, check) != plan:
                            raise ValueError("Inputs changed during staging")
                        for path in plan.selected:
                            journal.stage = "verify"
                            if head(previous.catalog) != previous.result["current"]:
                                raise ValueError("Catalog advanced")
                            batch.verify()
                            journal.stage = "replace"
                            journal.effects.append(Effect("catalog.replace", "unknown", path))
                            batch.replace(path)
                            journal.effects[-1] = Effect("catalog.replace", "succeeded", path)
                            changes.add(path)
                            journal.stage = "confirm_replace"
                            batch.confirm(path)
                    finally:
                        journal.remaining = batch.cleanup()
                        if journal.remaining:
                            journal.secondary.append("staging_cleanup")
                journal.stage = "changeset"
            except Exception as error:
                primary = error
                raise
    except Exception as error:
        if changes is not None and changes.paths and changes.written is None:
            journal.effects.append(Effect("catalog.changeset", "unknown", None))
        if primary is not None and primary is not error:
            journal.secondary.append("changeset_or_unlock")
            raise primary from error
        raise
    finally:
        if changes is not None and changes.written is not None:
            journal.changeset = changes.written.name
            journal.effects.append(Effect("catalog.changeset", "succeeded", journal.changeset))
