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


@pytest.mark.parametrize("realpath", ["native", "python-3.13"])
def test_dispatch_checks_the_marker_at_the_root_an_explicit_project_resolves_to(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], realpath: str
) -> None:
    """`file/../experiment`: the handler refuses at the root it resolves; where `realpath` raises
    (CPython 3.13 raises NotADirectoryError, 3.10-3.12 collapse), it fails before reading anything."""
    from pathlib import Path as RealPath

    from spec_dock import cli
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    experiment = world.worktree("experiment")
    marker = experiment / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")
    (tmp_path / "plain-file").write_text("", encoding="utf-8")
    project = f"{tmp_path}/plain-file/../experiment"
    if realpath == "python-3.13":
        resolve = RealPath.resolve

        def raising(self: RealPath, strict: bool = False) -> RealPath:
            if strict and "plain-file/.." in str(self):
                raise NotADirectoryError(20, "Not a directory", str(self))
            return resolve(self, strict=strict)

        monkeypatch.setattr(RealPath, "resolve", raising)
    try:
        RealPath(project).resolve(strict=True)
        collapses = True
    except OSError:
        collapses = False
    monkeypatch.chdir(world.main)
    for argv in (["canonical", "check"], ["canonical", "status"]):
        code = cli.main([*argv, "--project", project, "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert payload["effects"] == []
        if not collapses:
            assert code == 5, payload
            assert payload["error"]["code"] == "LOCAL_IO_FAILED"
        elif argv == ["canonical", "status"]:
            assert code == 0, payload
            assert any(item["code"] == "CANONICAL_EXPERIMENT_CHECKOUT" for item in payload["warnings"])
        else:
            assert code == 3, payload
            assert payload["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"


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


@pytest.mark.parametrize("argv", [["canonical", "check"], ["canonical", "status"], ["scope", "close", "iss-1"]])
def test_explicit_project_through_a_missing_component_keeps_the_not_found_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    """`missing/../experiment` fails like before this Issue (exit 4), even with a marked checkout at the collapsed path."""
    from spec_dock import cli
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    experiment = world.worktree("experiment")
    marker = experiment / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")
    monkeypatch.chdir(world.main)
    code = cli.main([*argv, "--project", f"{tmp_path}/missing/../experiment", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 4, payload
    assert payload["error"]["code"] == "LOCAL_TARGET_NOT_FOUND"
    assert payload["effects"] == []


@pytest.mark.parametrize("argv", [["dashboard", "list"], ["dashboard", "service", "status"], ["todo", "settings"]])
def test_repository_independent_handlers_refuse_at_the_root_they_resolve(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    """R-03 (4): a root resolved from `--project` (`file/..` collapses on 3.10-3.12) is checked before it is read."""
    from pathlib import Path as RealPath

    from spec_dock import cli
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    experiment = world.worktree("experiment")
    marker = experiment / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")
    (tmp_path / "plain-file").write_text("", encoding="utf-8")
    project = f"{tmp_path}/plain-file/../experiment"
    try:
        RealPath(project).resolve(strict=True)
    except OSError:
        pytest.skip("this Python's realpath does not collapse `file/..`; the root never resolves to the experiment")
    monkeypatch.chdir(world.main)
    code = cli.main([*argv, "--project", project, "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 3, payload
    assert payload["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
    assert payload["effects"] == []


def _experiment_behind_a_file(world: object, tmp_path: Path) -> tuple[Path, str]:
    from pathlib import Path as RealPath

    experiment = world.worktree("experiment")  # type: ignore[attr-defined]
    marker = experiment / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")
    (tmp_path / "plain-file").write_text("", encoding="utf-8")
    project = f"{tmp_path}/plain-file/../experiment"
    try:
        RealPath(project).resolve(strict=True)
    except OSError:
        pytest.skip("this Python's realpath does not collapse `file/..`; the root never resolves to the experiment")
    return experiment, project


@pytest.mark.parametrize("declaration", ["missing", "schema-3"])
@pytest.mark.parametrize("argv", [["todo", "settings"], ["scope", "close", "iss-1"], ["active", "show"]])
def test_a_resolved_experiment_with_an_old_or_missing_declaration_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    argv: list[str],
    declaration: str,
) -> None:
    """R-03: with a marker, an old or broken declaration still ends in the dedicated error, at the resolved root too."""
    from spec_dock import cli
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    experiment, project = _experiment_behind_a_file(world, tmp_path)
    workspace = experiment / "spec-dock/workspace.json"
    if declaration == "missing":
        workspace.unlink()
    else:
        workspace.write_text('{"schema_version": 3}', encoding="utf-8")
    monkeypatch.chdir(world.main)
    code = cli.main([*argv, "--project", project, "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 3, payload
    assert payload["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
    assert payload["effects"] == []


def test_an_allowed_command_from_an_experiment_may_name_the_same_experiment_through_a_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """R-03: the allow-list check compares the root the explicit path resolves to, not its spelling."""
    from spec_dock import cli
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    experiment, project = _experiment_behind_a_file(world, tmp_path)
    monkeypatch.chdir(experiment)
    code = cli.main(["canonical", "status", "--project", project, "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 0, payload
    assert any(item["code"] == "CANONICAL_EXPERIMENT_CHECKOUT" for item in payload["warnings"])


def test_an_allowed_command_from_an_experiment_naming_main_through_a_file_is_still_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from spec_dock import cli
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    experiment, _ = _experiment_behind_a_file(world, tmp_path)
    project = f"{tmp_path}/plain-file/../{world.main.name}"
    monkeypatch.chdir(experiment)
    code = cli.main(["canonical", "status", "--project", project, "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 3, payload
    assert payload["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
    assert payload["effects"] == []
