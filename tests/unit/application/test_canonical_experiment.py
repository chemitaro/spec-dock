from __future__ import annotations

import json
import os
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


def test_redirect_link_guidance_keeps_the_body_before_the_next_step_tail() -> None:
    from spec_dock.runtime.application.canonical_errors import EXPERIMENT_RECOVERY
    from spec_dock.runtime.application.canonical_experiment import redirect_link_guidance

    path = "/tmp/trial; next: archive/catalog"
    step = f"Another spec-dock canonical link is still creating {path}; wait. Then remove {path} and spec-dock canonical link."
    body = f"Git did not finish creating {path} (it has no index yet)"
    result = OperationResult(
        "canonical status",
        "succeeded",
        FamilyData("example", {}),
        0,
        warnings=(
            Diagnostic("CANONICAL_CATALOG_UNFINISHED", f"{body}; next: {step}", {"next_step": step, "path": path}),
        ),
    )
    (warning,) = redirect_link_guidance(result).warnings
    assert warning == Diagnostic(
        "CANONICAL_CATALOG_UNFINISHED",
        f"{body}; next: {EXPERIMENT_RECOVERY}",
        {"next_step": EXPERIMENT_RECOVERY, "path": path},
    )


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


def test_admission_runs_once_before_project_matching_and_common_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.application import project_context
    from tests.support.canonical_repo import bare_remote, clone, isolate_user_state

    isolate_user_state(monkeypatch, tmp_path)
    root = clone(bare_remote(tmp_path / "remote.git"), tmp_path / "main")
    events: list[object] = []
    git = project_context._git

    def record(path, *args, **kwargs):
        events.append(args)
        return git(path, *args, **kwargs)

    monkeypatch.setattr(project_context, "_git", record)
    with pytest.raises(ValueError, match="exact Git worktree root"):
        project_context.resolve_context(str(root / "spec-dock"), root, admit_root=events.append)
    assert events == [("rev-parse", "--show-toplevel"), root]
    events.clear()
    project_context.resolve_context(str(root), root, admit_root=events.append)
    assert events[:3] == [("rev-parse", "--show-toplevel"), root, ("rev-parse", "--git-common-dir")]
    assert events.count(root) == 1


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


@pytest.mark.parametrize(
    ("returncode", "stderr"),
    [(None, b""), (128, b"fatal: detected dubious ownership"), (128, b"fatal: not a git repository")],
)
@pytest.mark.parametrize(
    "argv",
    [("dashboard", "hide", "example"), ("dashboard", "service", "install"), ("canonical", "status")],
)
def test_dispatch_checks_the_marker_when_the_root_probe_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, returncode: int | None, stderr: bytes, argv: tuple[str, ...]
) -> None:
    from spec_dock.runtime.application import project_context
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands import canonical_dispatch, runtime_dispatch
    from spec_dock.runtime.infra.git_process import GitProcessError
    from tests.support.canonical_repo import bare_remote, clone, isolate_user_state

    isolate_user_state(monkeypatch, tmp_path)
    root = clone(bare_remote(tmp_path / "remote.git"), tmp_path / "main")
    cwd = root / "sub/deeper"
    (root / "sub/.git").mkdir(parents=True)
    cwd.mkdir()
    assert project_context.git_checkout_root(cwd, timeout=30) == root
    independent: list[str] = []

    def failed_probe(directory, *args, **kwargs):
        raise GitProcessError(("git", *args), stderr, returncode, timed_out=returncode is None)

    def record(namespace, _cwd):
        independent.append(namespace.command_path)
        raise RuntimeError("stop after the boundary")

    def unexpected(*args, **kwargs):
        pytest.fail("dispatch resolved context after finding an experiment")

    monkeypatch.setattr(project_context, "_git", failed_probe)
    monkeypatch.setattr(canonical_dispatch, "dispatch_repository_independent", record)
    monkeypatch.setattr(project_context, "resolve_context", unexpected)
    namespace = parse_vnext([*argv, "--json"])
    runtime_dispatch.dispatch(namespace, cwd)
    assert independent == [namespace.command_path]

    marker = root / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir()
    marker.write_text("{}", encoding="utf-8")
    code, stdout, _ = runtime_dispatch.dispatch(namespace, cwd)
    assert code == 3
    payload = json.loads(stdout)
    assert payload["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
    assert payload["error"]["details"]["checkout"] == str(root)
    assert payload["effects"] == []
    assert independent == [namespace.command_path]


@pytest.mark.parametrize("source", ["cwd", "project", "symlink", "installation-path", "installation-target"])
def test_dispatch_checks_ancestors_outside_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, source: str) -> None:
    from spec_dock.runtime.application.project_context import git_checkout_root
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands import canonical_dispatch, runtime_dispatch

    root = tmp_path / "root"
    nested = root / "sub/deeper"
    nested.mkdir(parents=True)
    cwd = nested
    argv = ["dashboard", "hide", "example"]
    if source == "symlink":
        alias = tmp_path / "alias"
        alias.symlink_to(nested, target_is_directory=True)
        cwd = alias
    elif source != "cwd":
        cwd = tmp_path
        if source == "project":
            argv.extend(("--project", str(nested)))
        elif source == "installation-path":
            argv = ["installation", "init", str(nested)]
        else:
            argv = ["installation", "update", "--target", str(nested)]
    assert git_checkout_root(cwd, timeout=30) is None

    calls: list[str] = []

    def independent(namespace, cwd):
        calls.append(namespace.command_path)
        return OperationResult(namespace.command_path, "succeeded", FamilyData("example", {}), 0)

    monkeypatch.setattr(canonical_dispatch, "dispatch_repository_independent", independent)
    namespace = parse_vnext([*argv, "--json"])
    assert runtime_dispatch.dispatch(namespace, cwd)[0] == 0
    assert calls == [namespace.command_path]

    marker = root / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")
    code, stdout, _ = runtime_dispatch.dispatch(namespace, cwd)
    assert code == 3
    error = json.loads(stdout)["error"]
    assert error["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
    assert error["details"]["checkout"] == str(root)
    assert calls == [namespace.command_path]


@pytest.mark.parametrize("state", ["unreadable", "unknown"])
def test_dispatch_refuses_when_an_ancestor_marker_cannot_be_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    from spec_dock.runtime.application import project_context
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands import canonical_dispatch, runtime_dispatch
    from spec_dock.runtime.infra.git_process import GitProcessError

    cwd = tmp_path / "sub/deeper"
    (tmp_path / "sub/.git").mkdir(parents=True)
    cwd.mkdir()
    marker = tmp_path / "spec-dock/.agent/experiment.json"
    marker.mkdir(parents=True)
    real_lstat = os.lstat

    def deny_search(path, *args, **kwargs):
        if path == marker:
            raise PermissionError("cannot search .agent")
        return real_lstat(path, *args, **kwargs)

    def failed_probe(directory, *args, **kwargs):
        raise GitProcessError(("git", *args), b"", None, timed_out=True)

    def unexpected(*args, **kwargs):
        pytest.fail("dispatch crossed an application boundary despite an ancestor marker")

    monkeypatch.setattr(project_context, "_git", failed_probe)
    monkeypatch.setattr(canonical_dispatch, "dispatch_repository_independent", unexpected)
    monkeypatch.setattr(project_context, "resolve_context", unexpected)
    if state == "unknown":
        monkeypatch.setattr(os, "lstat", deny_search)
    code, stdout, _ = runtime_dispatch.dispatch(parse_vnext(["canonical", "status", "--json"]), cwd)
    assert code == 3
    error = json.loads(stdout)["error"]
    assert error["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
    assert error["details"]["checkout"] == str(tmp_path)
    assert error["details"]["marker_state"] == state


@pytest.mark.parametrize("git_root_available", [False, True])
@pytest.mark.parametrize("marked", [False, True])
def test_registered_sync_keeps_its_handling_of_an_unexpandable_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, git_root_available: bool, marked: bool
) -> None:
    from spec_dock.runtime.application import project_context
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands import canonical_dispatch, runtime_dispatch
    from spec_dock.runtime.infra.git_process import GitProcessError

    def probe(directory, *args, **kwargs):
        if git_root_available:
            return f"{tmp_path}\n"
        raise GitProcessError(("git", *args), b"fatal: not a git repository", 128)

    calls: list[str] = []

    def independent(namespace, cwd):
        calls.append(namespace.command_path)
        return OperationResult(namespace.command_path, "succeeded", FamilyData("example", {}), 0)

    monkeypatch.setattr(project_context, "_git", probe)
    monkeypatch.setattr(canonical_dispatch, "dispatch_repository_independent", independent)
    if marked:
        marker = tmp_path / "spec-dock/.agent/experiment.json"
        marker.parent.mkdir(parents=True)
        marker.write_text("{}", encoding="utf-8")

    project = "~specdock-test-missing-user-23896/x"
    namespace = parse_vnext(["canonical", "sync", "--registered", "--project", project, "--json"])
    code, stdout, _ = runtime_dispatch.dispatch(namespace, tmp_path)
    if marked:
        assert code == 3
        assert json.loads(stdout)["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
        assert calls == []
    else:
        assert code == 0
        assert calls == ["canonical sync"]


@pytest.mark.parametrize("guidance_in", ["sidecar", "checkout"])
def test_experiment_output_removes_link_guidance_from_marker_values_and_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], guidance_in: str
) -> None:
    from spec_dock.runtime.application.canonical_errors import EXPERIMENT_RECOVERY
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands.runtime_dispatch import dispatch
    from tests.support.canonical_repo import add_worktree
    from tests.support.canonical_scopes import CanonicalWorld

    old_guidance = "spec-dock canonical link"
    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    name = old_guidance if guidance_in == "checkout" else "experiment"
    root = add_worktree(world.main, tmp_path / name, "experiment")
    marker = root / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    fields = {
        "experiment_id": "exp-a",
        "base": "fixture",
        "sidecar": f"/fixture/{old_guidance}" if guidance_in == "sidecar" else "/fixture/sidecar",
    }
    marker.write_text(json.dumps(fields), encoding="utf-8")

    for argv, expected_code in [(["scope", "close", "iss-1"], 3), (["canonical", "status"], 0)]:
        code, stdout, stderr = dispatch(parse_vnext([*argv, "--json"]), root)
        assert code == expected_code, stdout
        assert old_guidance not in stdout + stderr
        payload = json.loads(stdout)
        if expected_code == 3:
            diagnostic = payload["error"]
            assert payload["recovery"]["instructions"] == [EXPERIMENT_RECOVERY]
        else:
            (diagnostic,) = [item for item in payload["warnings"] if item["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"]
            assert payload["data"]["link"]["experiment"]["experiment_id"] == fields["experiment_id"]
        assert diagnostic["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
        assert diagnostic["details"]["experiment_id"] == fields["experiment_id"]
        assert diagnostic["details"]["base"] == fields["base"]
        assert diagnostic["details"]["sidecar"] == (
            EXPERIMENT_RECOVERY if guidance_in == "sidecar" else fields["sidecar"]
        )
        assert diagnostic["details"]["checkout"] == (EXPERIMENT_RECOVERY if guidance_in == "checkout" else str(root))
        if guidance_in == "checkout":
            assert diagnostic["message"] == EXPERIMENT_RECOVERY
        code, stdout, stderr = dispatch(parse_vnext(argv), root)
        assert code == expected_code
        assert old_guidance not in stdout + stderr


@pytest.mark.parametrize("git_version", [(2, 34, 0), (2, 54, 0)])
def test_require_linked_names_the_experiment_before_the_git_version(
    tmp_path: Path, git_version: tuple[int, int, int]
) -> None:
    from spec_dock.runtime.application import canonical_catalog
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
    marker.write_text("{}", encoding="utf-8")
    with pytest.raises(CanonicalCommandError) as caught:
        canonical_catalog.require_linked(context, environment=environment(git_version=git_version))
    assert caught.value.code == "CANONICAL_EXPERIMENT_CHECKOUT"


def test_dispatch_checks_the_marker_at_the_root_an_explicit_project_resolves_to(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], dashboard_services
) -> None:
    from spec_dock.runtime.application import dashboard_service, project_context, todo_settings
    from spec_dock.runtime.application.canonical_errors import CanonicalCommandError
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands.runtime_dispatch import dispatch
    from spec_dock.runtime.infra.git_process import GitProcessError
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    experiment = world.worktree("trial")
    marker = experiment / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")
    project = experiment / "spec-dock"
    assert not issubclass(CanonicalCommandError, (ValueError, OSError, GitProcessError))
    calls = []
    git = project_context._git

    def record(root, *args, **kwargs):
        calls.append(args)
        if "--git-common-dir" in args:
            raise GitProcessError(args, b"unavailable", 1)
        return git(root, *args, **kwargs)

    def unexpected(*args, **kwargs):
        pytest.fail("read declaration or fell back to user settings before refusing the root")

    monkeypatch.setattr(project_context, "_git", record)
    for name in ("read_workspace_declaration", "require_migrated", "declares_schema_4"):
        monkeypatch.setattr(project_context, name, unexpected)
    monkeypatch.setattr(todo_settings, "read_user_todo_settings", unexpected)
    monkeypatch.setattr(dashboard_service, "detect_environment", unexpected)
    for command in (
        "scope close iss-1",
        "active show",
        "todo settings",
        "canonical check",
        "dashboard service status",
        "dashboard list",
        "dashboard service install",
        "installation update",
        "canonical status",
        "workspace doctor",
        "workspace doctor --raw",
    ):
        namespace = parse_vnext([*command.split(), "--project", str(project), "--json"])
        code, output, _ = dispatch(namespace, world.main)
        payload = json.loads(output)
        assert code == 3 and payload["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT", payload
        assert payload["error"]["details"]["checkout"] == str(experiment)
        assert payload["effects"] == []
    assert all("--git-common-dir" not in args for args in calls)
    assert not (dashboard_services.agents_dir / "io.github.chemitaro.spec-dock.dashboard.plist").exists()


@pytest.mark.parametrize(
    "argv",
    [
        ["canonical", "check", "--project", "{project}"],
        ["scope", "close", "iss-1", "--project", "{project}"],
        ["installation", "update", "--target", "{project}"],
    ],
)
def test_entry_resolves_no_explicit_path_on_the_normal_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, argv: list[str]
) -> None:
    """R-06 / D-09: without a marker the entry reads marker `lstat`s only; resolving paths is F-06's failure path."""
    from pathlib import Path as RealPath

    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands import runtime_dispatch

    main = tmp_path / "main"
    project = tmp_path / "other"
    main.mkdir()
    project.mkdir()

    def forbidden(self: RealPath, strict: bool = False) -> RealPath:
        raise AssertionError(f"the entry resolved {self}")

    namespace = parse_vnext([*(item.format(project=project) for item in argv), "--json"])
    monkeypatch.setattr(RealPath, "resolve", forbidden)
    assert runtime_dispatch._entry_experiment(namespace, main, main) is None


def test_experiment_entry_checks_only_the_spelling_of_explicit_targets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from pathlib import Path as RealPath

    from spec_dock.runtime.application.canonical_errors import CanonicalCommandError
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands.runtime_dispatch import _entry_experiment

    root = tmp_path / "trial"
    marker = root / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")
    (tmp_path / "file").touch()

    def forbidden(*args, **kwargs):
        pytest.fail("the entry attempted physical resolution")

    def check(value: str):
        namespace = parse_vnext(["canonical", "status", "--project", value, "--json"])
        with monkeypatch.context() as patch:
            patch.setattr(RealPath, "resolve", forbidden)
            patch.setattr(os.path, "realpath", forbidden)
            return _entry_experiment(namespace, root, root)

    assert check(str(root)) is not None
    for value in (f"{tmp_path}/file/../trial", f"{tmp_path}/missing/../trial", "~unknown-specdock-715/x"):
        with pytest.raises(CanonicalCommandError) as caught:
            check(value)
        assert caught.value.code == "CANONICAL_EXPERIMENT_CHECKOUT"


def test_unmarked_dispatch_keeps_baseline_git_and_resolution_counts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from pathlib import Path as RealPath
    from unittest.mock import patch

    from spec_dock.runtime.application import project_context
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands.runtime_dispatch import dispatch
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    # Measured on a7d90989 with this CanonicalWorld and explicit --project, counting only dispatch.
    # All six cases made the four calls below and four resolves. Only the entry probe is new.
    baseline = [
        ("rev-parse", "--show-toplevel"),
        ("rev-parse", "--git-common-dir"),
        ("rev-parse", "--verify", "--quiet", "HEAD"),
        ("symbolic-ref", "--quiet", "--short", "HEAD"),
    ]
    for root in (world.main, world.worktree("linked")):
        for command in ("scope list", "canonical status", "todo settings"):
            namespace = parse_vnext([*command.split(), "--project", str(root), "--json"])
            with (
                patch.object(project_context, "_git", wraps=project_context._git) as git,
                patch.object(RealPath, "resolve", autospec=True, side_effect=RealPath.resolve) as resolve,
            ):
                code, output, _ = dispatch(namespace, root)
            assert code == 0, output
            assert [call.args[1:] for call in git.call_args_list] == [("rev-parse", "--show-toplevel"), *baseline]
            assert resolve.call_count == 4


def test_unmarked_declaration_failures_keep_baseline_results(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from spec_dock.runtime.application.canonical_errors import NOT_MIGRATED_RECOVERY
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.commands.runtime_dispatch import dispatch
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    root = world.worktree("linked")
    declaration = root / "spec-dock/workspace.json"
    for state in ("absent", "old", "denied"):
        if state == "absent":
            declaration.unlink()
        elif state == "old":
            declaration.write_text('{"schema_version":3}', encoding="utf-8")
        else:
            declaration.chmod(0)
        try:
            for command in ("todo settings", "dashboard service status", "scope close iss-1"):
                namespace = parse_vnext([*command.split(), "--project", str(root), "--json"])
                code, output, _ = dispatch(namespace, root)
                payload = json.loads(output)
                actual = payload["status"], code, (payload["error"] or {}).get("code"), payload["recovery"]
                if state == "old":
                    assert actual == (
                        "failed",
                        3,
                        "CANONICAL_NOT_MIGRATED",
                        {
                            "instructions": [NOT_MIGRATED_RECOVERY],
                            "can_resume": False,
                            "can_rollback": False,
                        },
                    )
                elif command != "scope close iss-1":
                    assert actual == ("succeeded", 0, None, None)
                elif state == "absent":
                    assert actual == ("failed", 3, "PRECONDITION_FAILED", None)
                else:
                    assert actual == ("failed", 5, "LOCAL_IO_FAILED", None)
        finally:
            if state == "denied":
                declaration.chmod(0o644)


def test_experiment_guidance_changes_only_next_steps_and_matching_diagnostic_suffixes() -> None:
    from dataclasses import dataclass, replace

    from spec_dock.runtime.application.canonical_errors import EXPERIMENT_RECOVERY
    from spec_dock.runtime.application.canonical_experiment import redirect_experiment_guidance

    @dataclass(frozen=True)
    class Finding:
        next_step: str

    path = "/trial; next: archive"
    finding = Diagnostic("CHECK", f"{path}; next: inspect", {"next_step": "inspect", "checkout": path})
    warning = Diagnostic("WARN", path, {"next_step": "inspect"})
    data = FamilyData("example", {"nested": [Finding("inspect"), (finding, {"next_step": None})]})
    result = OperationResult("canonical status", "failed", data, 3, error=finding, warnings=(warning,))
    redirected = redirect_experiment_guidance(result)
    expected = Diagnostic(
        "CHECK", f"{path}; next: {EXPERIMENT_RECOVERY}", {"next_step": EXPERIMENT_RECOVERY, "checkout": path}
    )
    assert redirected == replace(
        result,
        error=expected,
        warnings=(Diagnostic("WARN", path, {"next_step": EXPERIMENT_RECOVERY}),),
        data=FamilyData("example", {"nested": [Finding(EXPERIMENT_RECOVERY), (expected, {"next_step": None})]}),
        recovery=RecoveryInstructions((EXPERIMENT_RECOVERY,)),
    )
    success = OperationResult("canonical status", "succeeded", FamilyData("example", {}), 0)
    assert redirect_experiment_guidance(success) == success
    assert redirect_experiment_guidance(
        replace(success, recovery=RecoveryInstructions(("one", "two")))
    ).recovery == RecoveryInstructions((EXPERIMENT_RECOVERY,))
