from __future__ import annotations

import json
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
        error=Diagnostic("ERROR", old, {"user_text": f"{old}; next: old step"}),
        warnings=(Diagnostic("WARNING", f"link broken; next: {old}", {}),),
        recovery=RecoveryInstructions((old, EXPERIMENT_RECOVERY, "Keep this.")),
    )
    redirected = redirect_link_guidance(result)
    assert redirected.data == FamilyData(
        "example", {"nested": [{"next_step": EXPERIMENT_RECOVERY}, ("unchanged", EXPERIMENT_RECOVERY)]}
    )
    assert redirected.error == Diagnostic("ERROR", EXPERIMENT_RECOVERY, {"user_text": EXPERIMENT_RECOVERY})
    assert redirected.warnings == (Diagnostic("WARNING", f"link broken; next: {EXPERIMENT_RECOVERY}", {}),)
    assert redirected.recovery == RecoveryInstructions((EXPERIMENT_RECOVERY, "Keep this."))


def test_dispatch_checks_marker_before_context_repository_independent_and_write_boundaries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.application import direct_installation, project_context
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands import canonical_dispatch, runtime_dispatch
    from spec_dock.runtime.infra.catalog_lock import CatalogLock
    from spec_dock.runtime.infra.github_snapshot import StructureSnapshotService
    from spec_dock.runtime.infra.start_lock import StartLock
    from tests.support.canonical_repo import bare_remote, clone, isolate_user_state

    isolate_user_state(monkeypatch, tmp_path)
    root = clone(bare_remote(tmp_path / "remote.git"), tmp_path / "main")
    marker = root / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir()
    marker.write_text("{}", encoding="utf-8")

    def unexpected(*args, **kwargs):
        pytest.fail("the command entered a boundary before checking the experiment marker")

    monkeypatch.setattr(project_context, "resolve_context", unexpected)
    monkeypatch.setattr(canonical_dispatch, "dispatch_repository_independent", unexpected)
    monkeypatch.setattr(direct_installation, "installation_context", unexpected)
    monkeypatch.setattr(StartLock, "__enter__", unexpected)
    monkeypatch.setattr(CatalogLock, "__enter__", unexpected)
    monkeypatch.setattr(StructureSnapshotService, "__init__", unexpected)
    for argv in (
        ("work", "start", "iss-1"),
        ("canonical", "sync", "--registered"),
        ("dashboard", "summary"),
        ("installation", "update"),
    ):
        namespace = parse_vnext([*argv, "--json"])
        code, stdout, stderr = runtime_dispatch.dispatch(namespace, root)
        assert code == 3
        assert stderr == ""
        assert json.loads(stdout)["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"


@pytest.mark.parametrize("installation", [False, True])
def test_dispatch_rechecks_the_resolved_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, installation: bool
) -> None:
    from spec_dock.runtime.application import direct_installation, project_context
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands import canonical_dispatch, runtime_dispatch
    from spec_dock.runtime.domain.work_target import PhysicalIdentity

    root = tmp_path / "resolved"
    marker = root / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")
    identity = PhysicalIdentity("posix", "1", "2")
    context = project_context.ProjectContext(root, root / ".git", identity, identity, None, None, {})

    def unexpected(*args, **kwargs):
        pytest.fail("dispatch reached a handler after the resolved root was marked")

    if installation:
        monkeypatch.setattr(direct_installation, "installation_context", lambda *_: context)
        monkeypatch.setattr(direct_installation, "install_static_assets", unexpected)
        argv = ["installation", "update"]
    else:
        monkeypatch.setattr(project_context, "resolve_context", lambda *args, **kwargs: context)
        monkeypatch.setattr(canonical_dispatch, "dispatch_canonical", unexpected)
        argv = ["work", "start", "iss-1"]

    code, stdout, _ = runtime_dispatch.dispatch(parse_vnext([*argv, "--json"]), tmp_path)
    assert code == 3
    error = json.loads(stdout)["error"]
    assert error["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
    assert error["details"]["marker"] == str(marker)


@pytest.mark.parametrize("link", [False, True])
def test_open_write_session_checks_a_late_marker_before_reading(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, link: bool
) -> None:
    from argparse import Namespace

    from spec_dock.runtime.application import canonical_writes
    from spec_dock.runtime.application.canonical_errors import CanonicalCommandError
    from spec_dock.runtime.application.project_context import ProjectContext
    from spec_dock.runtime.domain.work_target import PhysicalIdentity

    identity = PhysicalIdentity("posix", "1", "2")
    context = ProjectContext(tmp_path, tmp_path / ".git", identity, identity, "a" * 40, "experiment", {})
    marker = tmp_path / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")

    def unexpected(*args, **kwargs):
        pytest.fail("a marked worktree must be refused before the link or structure is read")

    monkeypatch.setattr(canonical_writes, "require_linked", unexpected)
    monkeypatch.setattr(canonical_writes, "repository_for_checkout", unexpected)
    with pytest.raises(CanonicalCommandError) as caught:
        canonical_writes.open_write_session(
            context, Namespace(offline=False, timeout=30), link=link, service_factory=unexpected
        )
    assert caught.value.code == "CANONICAL_EXPERIMENT_CHECKOUT"


def test_open_write_session_keeps_a_refusal_from_the_link_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from argparse import Namespace

    from spec_dock.runtime.application import canonical_catalog, canonical_writes
    from spec_dock.runtime.application.canonical_errors import CanonicalCommandError
    from spec_dock.runtime.application.project_context import ProjectContext
    from spec_dock.runtime.domain.work_target import PhysicalIdentity
    from tests.support.canonical_repo import environment

    common = tmp_path / ".git"
    common.mkdir()
    identity = PhysicalIdentity("posix", "1", "2")
    context = ProjectContext(tmp_path, common, identity, identity, None, None, {})
    marker = tmp_path / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)

    def mark_then_require_linked(context: ProjectContext, *, timeout: float):
        marker.write_text("{}", encoding="utf-8")
        return canonical_catalog.require_linked(context, environment=environment(), timeout=timeout)

    def unexpected(*args, **kwargs):
        pytest.fail("a late experiment refusal must stop before the catalog or structure is read")

    monkeypatch.setattr(canonical_writes, "require_linked", mark_then_require_linked)
    monkeypatch.setattr(canonical_writes, "repository_for_checkout", unexpected)
    monkeypatch.setattr(canonical_catalog, "observe_catalog", unexpected)
    with pytest.raises(CanonicalCommandError) as caught:
        canonical_writes.open_write_session(
            context, Namespace(offline=False, timeout=30), link=False, service_factory=unexpected
        )
    assert caught.value.code == "CANONICAL_EXPERIMENT_CHECKOUT"


@pytest.mark.parametrize("returncode", [None, 128])
def test_dispatch_checks_the_marker_when_the_root_probe_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, returncode: int | None
) -> None:
    from spec_dock.runtime.application import project_context
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands import canonical_dispatch, runtime_dispatch
    from spec_dock.runtime.infra.git_process import GitProcessError
    from tests.support.canonical_repo import bare_remote, clone, isolate_user_state

    isolate_user_state(monkeypatch, tmp_path)
    root = clone(bare_remote(tmp_path / "remote.git"), tmp_path / "main")
    cwd = root / "src"
    cwd.mkdir()
    stderr = b"" if returncode is None else b"fatal: detected dubious ownership in repository\n"
    independent: list[str] = []

    def failed_probe(directory, *args, **kwargs):
        raise GitProcessError(("git", *args), stderr, returncode, timed_out=returncode is None)

    def record(namespace, _cwd):
        independent.append(namespace.command_path)
        raise RuntimeError("stop after the boundary")

    monkeypatch.setattr(project_context, "_git", failed_probe)
    monkeypatch.setattr(canonical_dispatch, "dispatch_repository_independent", record)
    argv = ("dashboard", "service", "install", "--json")
    runtime_dispatch.dispatch(parse_vnext(list(argv)), cwd)
    assert independent == ["dashboard service install"]

    marker = root / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir()
    marker.write_text("{}", encoding="utf-8")
    code, stdout, _ = runtime_dispatch.dispatch(parse_vnext(list(argv)), cwd)
    assert code == 3
    assert json.loads(stdout)["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
    assert independent == ["dashboard service install"]


def test_git_checkout_root_is_none_only_outside_git(tmp_path: Path) -> None:
    from spec_dock.runtime.application.project_context import git_checkout_root

    assert git_checkout_root(tmp_path, timeout=30) is None
