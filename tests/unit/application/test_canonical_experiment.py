from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import Diagnostic, OperationResult, RecoveryInstructions

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.parametrize("protected", [False, True])
def test_experiment_diagnostic_includes_marker_and_coordinator_recovery(tmp_path: Path, protected: bool) -> None:
    from spec_dock.runtime.application.canonical_errors import EXPERIMENT_PROTECTED_RECOVERY, EXPERIMENT_RECOVERY
    from spec_dock.runtime.application.canonical_experiment import experiment_error, protected_error
    from spec_dock.runtime.infra.experiment_marker import ExperimentMarker

    path = tmp_path / "spec-dock/.agent/experiment.json"
    marker = ExperimentMarker(tmp_path, path, "valid", "exp-a", "a" * 40, "/tmp/sidecar")
    error = (protected_error if protected else experiment_error)(marker)
    recovery = EXPERIMENT_PROTECTED_RECOVERY if protected else EXPERIMENT_RECOVERY
    assert error.code == ("CANONICAL_EXPERIMENT_PROTECTED" if protected else "CANONICAL_EXPERIMENT_CHECKOUT")
    assert error.exit_code == 3
    assert error.recovery == (recovery,)
    assert error.details == {**marker.details(), "next_step": recovery}
    assert "coordinator" in recovery
    assert "spec-dock canonical link" not in recovery


def test_find_experiment_checks_distinct_roots_in_order(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application import canonical_experiment
    from spec_dock.runtime.infra.experiment_marker import ExperimentMarker

    normal = tmp_path / "normal"
    first = tmp_path / "first"
    marker = ExperimentMarker(first, first / "spec-dock/.agent/experiment.json", "unreadable")
    visited: list[Path] = []

    def read(checkout: Path) -> ExperimentMarker | None:
        visited.append(checkout)
        return marker if checkout == first else None

    monkeypatch.setattr(canonical_experiment, "read_experiment_marker", read)
    assert canonical_experiment.find_experiment(None, normal, normal, None, first, tmp_path / "second") is marker
    assert visited == [normal, first]


def test_redirect_link_guidance_preserves_result_shape_and_deduplicates_recovery() -> None:
    from spec_dock.runtime.application.canonical_errors import EXPERIMENT_RECOVERY
    from spec_dock.runtime.application.canonical_experiment import redirect_link_guidance

    old = "Run spec-dock canonical link here."
    result = OperationResult(
        "canonical status",
        "failed",
        FamilyData("example", {"nested": [{"next_step": old}, ("unchanged", old)]}),
        3,
        error=Diagnostic("ERROR", old, {}),
        warnings=(Diagnostic("WARNING", f"link broken; next: {old}", {}),),
        recovery=RecoveryInstructions((old, EXPERIMENT_RECOVERY, "Keep this.")),
    )
    redirected = redirect_link_guidance(result)
    assert redirected.data == FamilyData(
        "example", {"nested": [{"next_step": EXPERIMENT_RECOVERY}, ("unchanged", EXPERIMENT_RECOVERY)]}
    )
    assert redirected.error == Diagnostic("ERROR", EXPERIMENT_RECOVERY, {})
    assert redirected.warnings == (Diagnostic("WARNING", f"link broken; next: {EXPERIMENT_RECOVERY}", {}),)
    assert redirected.recovery == RecoveryInstructions((EXPERIMENT_RECOVERY, "Keep this."))
