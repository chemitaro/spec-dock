"""Normal-checkout comparison and adoption commands."""

from __future__ import annotations

from typing import TYPE_CHECKING

from spec_dock.runtime.application.canonical_errors import CANONICAL_SAVE_UNCONFIRMED, CanonicalCommandError
from spec_dock.runtime.application.experiment_compare import compare
from spec_dock.runtime.application.experiment_plan import build_plan
from spec_dock.runtime.application.experiment_publish import Journal, publish
from spec_dock.runtime.application.experiment_save import confirm_save
from spec_dock.runtime.application.experiments import NotFound
from spec_dock.runtime.infra.catalog_lock import CatalogLockBusy
from spec_dock.runtime.infra.git_process import GitProcessError
from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import Diagnostic, Effect, OperationResult, RecoveryInstructions

if TYPE_CHECKING:
    import argparse

    from spec_dock.runtime.application.project_context import ProjectContext


def failure(exc: Exception, stage: str) -> tuple[str, int]:
    if isinstance(exc, NotFound):
        return "EXPERIMENT_NOT_FOUND", 4
    if isinstance(exc, CanonicalCommandError):
        return exc.code, exc.exit_code
    if stage == "sync":
        return CANONICAL_SAVE_UNCONFIRMED, 3
    if isinstance(exc, (OSError, GitProcessError)) and not isinstance(exc, (CatalogLockBusy, FileNotFoundError)):
        return "EXPERIMENT_IO_FAILED", 5
    return "EXPERIMENT_BLOCKED", 3


def run_adoption(args: argparse.Namespace, context: ProjectContext) -> OperationResult[object]:
    command = args.command_path
    journal = Journal()
    plan = None
    result: dict[str, object] = {"experiment_id": args.experiment_id}
    try:
        observation = compare(context, args.experiment_id, args.timeout)
        result = observation.result
        if command == "experiment compare":
            return OperationResult(
                command, "planned" if args.dry_run else "succeeded", FamilyData("experiment", result), 0
            )
        journal.stage = "plan"
        plan = build_plan(args, context, observation)
        result = plan.result
        if args.dry_run or not args.yes:
            effects = (
                *(Effect("catalog.replace", "planned", p) for p in plan.selected),
                Effect("catalog.changeset", "planned", None),
                Effect("catalog.save_confirm", "planned", None),
            )
            return OperationResult(command, "planned", FamilyData("experiment", result), 0, effects=effects)
        context.require_writer()
        publish(args, context, plan, journal)
        confirm_save(context, plan, journal, args.timeout)
        return OperationResult(
            command,
            "succeeded",
            FamilyData("experiment", {**result, "changeset": journal.changeset, "saved_head": journal.saved_head}),
            0,
            effects=journal.complete(plan),
        )
    except Exception as exc:
        code, exit_code = failure(exc, journal.stage)
        effects = journal.complete(plan) if plan else ()
        partial = any(e.status in ("succeeded", "unknown") for e in effects)
        details = {
            "experiment_id": args.experiment_id,
            "stage": journal.stage,
            "comparison_sha256": result.get("comparison_sha256"),
            "selected": result.get("selected"),
            "changeset": journal.changeset,
            "saved_head": journal.saved_head,
            "remaining": journal.remaining,
        }
        return OperationResult(
            command,
            "partial" if partial else "failed",
            FamilyData("experiment", {**result, **details}),
            6 if partial else exit_code,
            effects=effects,
            error=Diagnostic(code, "Experiment verification stopped.", details),
            warnings=tuple(
                Diagnostic("EXPERIMENT_IO_FAILED", "Additional failure.", {"stage": s}) for s in journal.secondary
            ),
            recovery=RecoveryInstructions((
                "Preserve both trees. Check canonical status, changeset, saved contents, conflict copies and private records before any further action. Do not replay or roll back automatically.",
            )),
        )
