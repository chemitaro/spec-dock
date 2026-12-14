"""Coordinator operations for local specification experiments."""

from __future__ import annotations

from typing import TYPE_CHECKING

from spec_dock.runtime.application.experiment_source import prepare
from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import Diagnostic, Effect, OperationResult, RecoveryInstructions

if TYPE_CHECKING:
    import argparse

    from spec_dock.runtime.application.project_context import ProjectContext


def perform(
    namespace: argparse.Namespace, context: ProjectContext, *, apply: bool
) -> tuple[dict[str, object], tuple[Effect, ...]]:
    if namespace.command_path == "experiment create" and not apply:
        source = prepare(namespace, context)
        return source.record, (
            Effect("experiment.reserve", "planned", namespace.experiment_id),
            Effect("git.worktree.add", "planned", str(source.worktree)),
            Effect("experiment.sidecar", "planned", str(source.sidecar)),
        )
    raise ValueError(
        f"{namespace.command_path} cannot {'apply' if apply else 'inspect'} an unverified experiment in {context.root}"
    )


def run_experiment(namespace: argparse.Namespace, context: ProjectContext) -> OperationResult[object]:
    command = namespace.command_path
    changing = command in ("experiment create", "experiment remove")
    planned = namespace.dry_run or (changing and not namespace.yes)
    try:
        result, effects = perform(namespace, context, apply=changing and not planned)
    except (OSError, ValueError) as exc:
        io_failure = isinstance(exc, OSError)
        details = {"experiment_id": getattr(namespace, "experiment_id", None), "stage": "preflight"}
        return OperationResult(
            command,
            "failed",
            FamilyData("experiment", {}),
            5 if io_failure else 3,
            error=Diagnostic("EXPERIMENT_IO_FAILED" if io_failure else "EXPERIMENT_BLOCKED", str(exc), details),
            recovery=RecoveryInstructions((
                "Have the coordinator inspect the records, worktree inventory and markers. Preserve remaining files before cleanup.",
            )),
        )
    return OperationResult(
        command, "planned" if planned else "succeeded", FamilyData("experiment", result), 0, effects=effects
    )
