"""Normal-checkout comparison and adoption commands."""

from __future__ import annotations

from typing import TYPE_CHECKING

from spec_dock.runtime.application.canonical_errors import CanonicalCommandError
from spec_dock.runtime.application.experiment_compare import compare
from spec_dock.runtime.application.experiment_plan import build_plan
from spec_dock.runtime.application.experiments import NotFound
from spec_dock.runtime.infra.catalog_lock import CatalogLockBusy
from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import Diagnostic, Effect, OperationResult, RecoveryInstructions

if TYPE_CHECKING:
    import argparse

    from spec_dock.runtime.application.project_context import ProjectContext


def run_adoption(args: argparse.Namespace, context: ProjectContext) -> OperationResult[object]:
    command = args.command_path
    try:
        observation = compare(context, args.experiment_id, args.timeout)
        if command == "experiment adopt":
            plan = build_plan(args, context, observation)
            if args.yes and not args.dry_run:
                raise ValueError("Execution not enabled")
            effects = (
                *(Effect("catalog.replace", "planned", p) for p in plan.selected),
                Effect("catalog.changeset", "planned", None),
                Effect("catalog.save_confirm", "planned", None),
            )
            return OperationResult(command, "planned", FamilyData("experiment", plan.result), 0, effects=effects)
        return OperationResult(
            command, "planned" if args.dry_run else "succeeded", FamilyData("experiment", observation.result), 0
        )
    except (ValueError, OSError, CanonicalCommandError) as exc:
        code, exit_code = "EXPERIMENT_BLOCKED", 3
        if isinstance(exc, NotFound):
            code, exit_code = "EXPERIMENT_NOT_FOUND", 4
        elif isinstance(exc, CanonicalCommandError):
            code, exit_code = exc.code, exc.exit_code
        elif isinstance(exc, OSError) and not isinstance(exc, (CatalogLockBusy, FileNotFoundError)):
            code, exit_code = "EXPERIMENT_IO_FAILED", 5
        return OperationResult(
            command,
            "failed",
            FamilyData("experiment", {}),
            exit_code,
            error=Diagnostic(
                code, "Experiment verification stopped.", {"experiment_id": args.experiment_id, "stage": "compare"}
            ),
            recovery=RecoveryInstructions((
                "Preserve both trees and check the private records and canonical status before proceeding.",
            )),
        )
