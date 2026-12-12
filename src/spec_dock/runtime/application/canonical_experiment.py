"""Experiment checkout admission and recovery guidance."""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass, replace
import os
from pathlib import Path
from typing import TYPE_CHECKING, Final, TypeVar, cast

from spec_dock.runtime.application.canonical_errors import (
    CANONICAL_EXPERIMENT_CHECKOUT,
    CANONICAL_EXPERIMENT_PROTECTED,
    EXPERIMENT_PROTECTED_RECOVERY,
    EXPERIMENT_RECOVERY,
    CanonicalCommandError,
)
from spec_dock.runtime.infra.experiment_marker import (
    EXPERIMENT_MARKER_RELATIVE,
    ExperimentMarker,
    read_experiment_marker,
)
from spec_dock.runtime.presentation.envelope import Diagnostic, RecoveryInstructions

if TYPE_CHECKING:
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


def find_experiment_in_ancestors(*paths: Path | None) -> ExperimentMarker | None:
    """Check both the supplied path and its physical location when no Git root is known."""
    seen: set[Path] = set()
    for path in paths:
        if path is None:
            continue
        # The lexical ancestors matter even when a symlink leads to a different tree.
        absolute = Path(os.path.abspath(path))  # noqa: PTH100
        try:
            physical = path.resolve(strict=False)
        except (OSError, RuntimeError):
            return ExperimentMarker(absolute, absolute / EXPERIMENT_MARKER_RELATIVE, "unknown")
        for candidate in (absolute, physical):
            for checkout in (candidate, *candidate.parents):
                if checkout in seen:
                    continue
                seen.add(checkout)
                if (marker := read_experiment_marker(checkout)) is not None:
                    return marker
    return None


def refuse_experiment(*checkouts: Path | None) -> None:
    if (marker := find_experiment(*checkouts)) is not None:
        raise experiment_error(marker)


@dataclass
class ExperimentAdmission:
    command: str
    marker: ExperimentMarker | None

    def check_root(self, root: Path) -> None:
        target = read_experiment_marker(root)
        observed = self.marker or target
        if observed is not None and (
            self.command not in EXPERIMENT_ALLOWED_PATHS or target is None or self.marker is None
        ):
            raise experiment_error(observed)
        self.marker = observed


def experiment_warning(details: dict[str, object]) -> Diagnostic:
    # Callers outside the experiment (link_after_command) render this as is, so redirect it here (R-02).
    return _redirect(
        Diagnostic(
            CANONICAL_EXPERIMENT_CHECKOUT,
            f"{details['checkout']} is an experiment worktree; next: {EXPERIMENT_RECOVERY}",
            {**details, "next_step": EXPERIMENT_RECOVERY},
        )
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


def redirect_experiment_guidance(result: OperationResult[T]) -> OperationResult[T]:
    recovery = result.recovery
    if result.error is not None or recovery is not None:
        recovery = RecoveryInstructions((EXPERIMENT_RECOVERY,))
    return replace(
        result,
        error=_redirect(result.error, steps=True),
        warnings=_redirect(result.warnings, steps=True),
        recovery=recovery,
        data=_redirect(result.data, steps=True),
    )


def _redirect(value: T, *, steps: bool = False) -> T:
    if isinstance(value, Diagnostic):
        # The tail is "; next: " and the original next_step; the body before it may contain the separator (R-04).
        step = value.details.get("next_step")
        if isinstance(step, str) and (steps or _LINK_GUIDANCE in step) and value.message.endswith(f"; next: {step}"):
            prefix = value.message.removesuffix(f"; next: {step}")
            message = f"{prefix}; next: {EXPERIMENT_RECOVERY}"
            value = replace(value, message=EXPERIMENT_RECOVERY if _LINK_GUIDANCE in prefix else message)
    if not steps and isinstance(value, str) and _LINK_GUIDANCE in value:
        prefix, separator, _ = value.rpartition("; next: ")
        if separator and _LINK_GUIDANCE not in prefix:
            return cast("T", f"{prefix}{separator}{EXPERIMENT_RECOVERY}")
        return cast("T", EXPERIMENT_RECOVERY)

    def child(item: object, key: object = None) -> object:
        if steps and key == "next_step" and item is not None:
            return EXPERIMENT_RECOVERY
        return _redirect(item, steps=steps)

    if isinstance(value, dict):
        return cast("T", {key: child(item, key) for key, item in value.items()})
    if isinstance(value, list):
        return cast("T", [child(item) for item in value])
    if isinstance(value, tuple):
        return cast("T", tuple(child(item) for item in value))
    if is_dataclass(value) and not isinstance(value, type):
        return replace(value, **{field.name: child(getattr(value, field.name), field.name) for field in fields(value)})
    return value
