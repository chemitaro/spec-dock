"""Experiment checkout admission and recovery guidance."""

from __future__ import annotations

from dataclasses import fields, is_dataclass, replace
from typing import TYPE_CHECKING, Final, TypeVar, cast

from spec_dock.runtime.application.canonical_errors import (
    CANONICAL_EXPERIMENT_CHECKOUT,
    CANONICAL_EXPERIMENT_PROTECTED,
    EXPERIMENT_PROTECTED_RECOVERY,
    EXPERIMENT_RECOVERY,
    CanonicalCommandError,
)
from spec_dock.runtime.infra.experiment_marker import read_experiment_marker
from spec_dock.runtime.presentation.envelope import Diagnostic, RecoveryInstructions

if TYPE_CHECKING:
    from pathlib import Path

    from spec_dock.runtime.infra.experiment_marker import ExperimentMarker
    from spec_dock.runtime.presentation.envelope import OperationResult

EXPERIMENT_ALLOWED_PATHS: Final = frozenset({"canonical status", "workspace doctor", "worktree list", "worktree show"})
_LINK_GUIDANCE: Final = "spec-dock canonical link"
T = TypeVar("T")


def experiment_error(marker: ExperimentMarker) -> CanonicalCommandError:
    return CanonicalCommandError(
        CANONICAL_EXPERIMENT_CHECKOUT,
        f"{marker.checkout} is an experiment worktree; SpecDock does not link it, read the shared catalog from it or write from it",
        recovery=(EXPERIMENT_RECOVERY,),
        details={**marker.details(), "next_step": EXPERIMENT_RECOVERY},
    )


def protected_error(marker: ExperimentMarker) -> CanonicalCommandError:
    return CanonicalCommandError(
        CANONICAL_EXPERIMENT_PROTECTED,
        f"{marker.checkout} is a protected experiment worktree",
        recovery=(EXPERIMENT_PROTECTED_RECOVERY,),
        details={**marker.details(), "next_step": EXPERIMENT_PROTECTED_RECOVERY},
    )


def find_experiment(*checkouts: Path | None) -> ExperimentMarker | None:
    for checkout in dict.fromkeys(checkouts):
        if checkout is not None and (marker := read_experiment_marker(checkout)) is not None:
            return marker
    return None


def refuse_experiment(*checkouts: Path | None) -> None:
    if (marker := find_experiment(*checkouts)) is not None:
        raise experiment_error(marker)


def experiment_warning(details: dict[str, object]) -> Diagnostic:
    return Diagnostic(
        CANONICAL_EXPERIMENT_CHECKOUT,
        f"{details['checkout']} is an experiment worktree; next: {EXPERIMENT_RECOVERY}",
        {**details, "next_step": EXPERIMENT_RECOVERY},
    )


def redirect_link_guidance(result: OperationResult[T]) -> OperationResult[T]:
    recovery = _redirect(result.recovery)
    if isinstance(recovery, RecoveryInstructions):
        recovery = replace(recovery, instructions=tuple(dict.fromkeys(recovery.instructions)))
    return replace(
        result,
        error=_redirect(result.error),
        warnings=_redirect(result.warnings),
        recovery=recovery,
        data=_redirect(result.data),
    )


def _redirect(value: T) -> T:
    if isinstance(value, str) and _LINK_GUIDANCE in value:
        prefix, separator, _ = value.partition("; next: ")
        if separator and _LINK_GUIDANCE not in prefix:
            return cast("T", f"{prefix}{separator}{EXPERIMENT_RECOVERY}")
        return cast("T", EXPERIMENT_RECOVERY)
    if isinstance(value, dict):
        return cast("T", {key: _redirect(item) for key, item in value.items()})
    if isinstance(value, list):
        return cast("T", [_redirect(item) for item in value])
    if isinstance(value, tuple):
        return cast("T", tuple(_redirect(item) for item in value))
    if is_dataclass(value) and not isinstance(value, type):
        return replace(value, **{field.name: _redirect(getattr(value, field.name)) for field in fields(value)})
    return value
