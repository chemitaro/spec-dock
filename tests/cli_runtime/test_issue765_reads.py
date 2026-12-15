from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from spec_dock import __version__
from spec_dock.runtime.application import version_guidance
from spec_dock.runtime.application.canonical_errors import CanonicalCommandError
from spec_dock.runtime.commands import canonical_dispatch as routes
from spec_dock.runtime.commands.runtime_dispatch import dispatch
from spec_dock.runtime.infra.git_process import GitProcessError
from spec_dock.runtime.infra.version_marker import VERSION_FILE
from spec_dock.runtime.presentation.command_data import DiagnosticData, FamilyData
from spec_dock.runtime.presentation.envelope import Diagnostic, Effect, OperationResult
from tests.unit.commands.test_canonical_dispatch import _namespace, _repository
from tests.unit.commands.test_issue765_routes import CHANGES, READS

if TYPE_CHECKING:
    from pathlib import Path

MISMATCH = "SPEC_DOCK_VERSION_MISMATCH"
UNKNOWN = "SPEC_DOCK_VERSION_UNVERIFIED"


@pytest.mark.parametrize("command", sorted(READS | CHANGES))
def test_checkout_boundary(command: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _repository(tmp_path / "repo", 4)
    if command in CHANGES:
        marker(root, __version__)
    ns = _namespace(command, root, repository=None, registered=False, all_repositories=False, id="t-abcd", raw=False)
    calls: list[object] = []
    original = version_guidance.read_guidance

    def observe(target: Path) -> Diagnostic | None:
        calls.append(target)
        return original(target)

    def handle(*args: object) -> OperationResult[object]:
        calls.append(command)
        return OperationResult(command, "succeeded", DiagnosticData(), 0)

    monkeypatch.setattr(version_guidance, "read_guidance", observe)
    monkeypatch.setitem(routes.CANONICAL_HANDLERS, command, handle)
    code, out, err = dispatch(ns, root)
    assert (code, err) == (0, "")
    assert calls == ([root, command] if command in READS else [command])
    assert [w["code"] for w in json.loads(out)["warnings"]] == ([UNKNOWN] if command in READS else [])


def marker(root: Path, version: str) -> None:
    path = root / VERSION_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(version + "\n")


@pytest.mark.parametrize("case", ["success", "failure", "partial", "canonical", "git", "io", "protected", "experiment"])
@pytest.mark.parametrize("dry", [False, True])
def test_result_preserved(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str, dry: bool) -> None:
    root = _repository(tmp_path / "repo", 4)
    ns = _namespace("scope list", root, dry_run=dry)

    def handle(*args: object) -> OperationResult[object]:
        if case == "git":
            raise GitProcessError(("git", "status"), b"native error\n", 1)
        if case == "io":
            raise OSError("unreadable")
        if case in ("canonical", "protected", "experiment"):
            code = {
                "canonical": "CANONICAL_FAILURE",
                "protected": "CANONICAL_EXPERIMENT_PROTECTED",
                "experiment": "CANONICAL_EXPERIMENT_CHECKOUT",
            }[case]
            raise CanonicalCommandError(code, "failed", recovery=("recover",))
        first = Diagnostic("FIRST", "before", {})
        second = Diagnostic("SECOND", "later", {})
        return OperationResult(
            ns.command_path,
            "partial" if case == "partial" else "failed" if case == "failure" else "succeeded",
            FamilyData("scope", {"kept": True}),
            {"failure": 3, "partial": 6}.get(case, 0),
            warnings=(first, second),
            effects=(
                (Effect("test", "succeeded", "target"),)
                if case == "partial"
                else ()
                if dry and case == "success"
                else (Effect("test", "planned" if dry else "unchanged", "target"),)
            ),
            error=None if case == "success" else first,
        )

    monkeypatch.setitem(routes.CANONICAL_HANDLERS, ns.command_path, handle)
    for ns.json in (True, False):
        marker(root, __version__)
        baseline = dispatch(ns, root)
        if ns.json and case in ("success", "partial", "failure"):
            expected_status, expected_exit, effect = {
                "success": ("planned" if dry else "succeeded", 0, None if dry else "unchanged"),
                "partial": ("partial", 6, "succeeded"),
                "failure": ("failed", 3, "planned" if dry else "unchanged"),
            }[case]
            expected_effects = [] if effect is None else [{"kind": "test", "status": effect, "target": "target"}]
            original = json.loads(baseline[1])
            assert (baseline[0], original["status"], original["exit_code"], original["effects"]) == (
                expected_exit,
                expected_status,
                expected_exit,
                expected_effects,
            )
            assert [w["code"] for w in original["warnings"]] == ["FIRST", "SECOND"]
        marker(root, "0.1.0")
        code, out, err = dispatch(ns, root)
        if case in ("protected", "experiment"):
            assert (code, out, err) == baseline and MISMATCH not in out + err
            continue
        assert code == baseline[0]
        if ns.json:
            value = json.loads(out)
            assert err == "" and value["warnings"].pop()["code"] == MISMATCH
            assert value == json.loads(baseline[1])
        else:
            assert out == baseline[1] and err.count(MISMATCH) == 1
            assert "".join(line for line in err.splitlines(True) if MISMATCH not in line) == baseline[2]
            if case == "git":
                assert "native error\n" in err


def test_root_and_freshness(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from spec_dock.cli import main
    from spec_dock.runtime.infra.tree_backup import tree_digest
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    other = world.worktree("other")

    def state() -> tuple[bytes, str, str, str]:
        return (world.gh.state.read_bytes(), tree_digest(world.main), tree_digest(other), tree_digest(world.state))

    monkeypatch.chdir(world.main / "spec-dock")
    monkeypatch.setenv("CI", "true")
    (world.main / VERSION_FILE).unlink(missing_ok=True)
    for target, version, relation in [
        (world.main, None, "undetermined"),
        (world.main, __version__, None),
        (world.main, "0.1.0", "checkout_older"),
        (other, "99.0.0", "package_older"),
        (other, "0.1.0", "checkout_older"),
    ]:
        if target == other:
            marker(world.main, "99.0.0" if version == "0.1.0" else "0.1.0")
        if version:
            marker(target, version)
        for argv in (["active", "show"], ["worktree", "list"], ["experiment", "list"]):
            selection = ["--project", str(other)] if target == other else []
            before = state()
            code = main([*argv, *selection, "--offline", "--json"])
            assert state() == before
            out, err = capsys.readouterr()
            value = json.loads(out)
            assert code == value["exit_code"] and not err
            versions = [w["details"] for w in value["warnings"] if w["code"] in (UNKNOWN, MISMATCH)]
            assert [(v["target"], v["relation"]) for v in versions] == ([(str(target), relation)] if relation else [])


def test_admission_before_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from spec_dock.cli import main
    from tests.support.canonical_repo import isolate_user_state

    isolate_user_state(monkeypatch, tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(version_guidance, "read_guidance", lambda *_: pytest.fail("early observation"))
    for argv in (
        "-V",
        "--version",
        "-h",
        "--help",
        "help",
        "completion bash",
        "completion zsh",
        "completion fish",
        "bad-verb",
    ):
        assert main(argv.split()) == (2 if argv == "bad-verb" else 0)
        capsys.readouterr()
    for schema in (3, 4):
        root = _repository(tmp_path / str(schema), schema)
        declaration = root / "spec-dock/workspace.json"
        assert main(["active", "show", "--project", str(root / "spec-dock")]) != 0
        if schema == 3:
            assert main(["active", "show", "--project", str(root)]) == 3
        for invalid in (False, True):
            if invalid:
                declaration.write_text("bad")
            else:
                declaration.unlink()
            assert main(["active", "show", "--project", str(root)]) != 0
            main(["workspace", "doctor", "--raw", "--project", str(root)])
    monkeypatch.setattr("sys.platform", "win32")
    assert main(["active", "show"]) == 3


def test_raw_declared_and_catalog(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    marker(world.main, "0.1.0")
    _, doctor = world.run("workspace", "doctor", "--raw")
    assert [w["code"] for w in doctor["warnings"]].count(MISMATCH) == 1
    _, catalog = world.run("active", "show", checkout=world.catalog)
    assert catalog["error"]["code"] == "CANONICAL_INSIDE_CATALOG"
    assert not any(w["code"] in (UNKNOWN, MISMATCH) for w in catalog["warnings"])


@pytest.mark.parametrize(
    "case", ["outside", "legacy", "undeclared", "broken", "settings", "match", "old", "error", "experiment"]
)
def test_settings_resolution(
    case: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from spec_dock.runtime.application import project_context, todo_settings
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    root = world.main
    marker(root, "0.1.0" if case != "match" else __version__)
    if case == "outside":
        root = tmp_path
    elif case == "legacy":
        root = _repository(tmp_path / "legacy", 3)
    elif case == "undeclared":
        (root / "spec-dock/workspace.json").unlink()
    elif case == "broken":
        (root / "spec-dock/initiatives").unlink()
    elif case == "settings":
        config = world.catalog / "todos/settings.json"
        config.parent.mkdir(exist_ok=True)
        config.write_text("invalid")
    elif case == "experiment":
        path = root / "spec-dock/.agent/experiment.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text('{"experiment_id":"exp-a","base":"fixture","sidecar":"/fixture/sidecar"}')
    events: list[object] = []
    resolve = project_context.resolve_context
    observe = version_guidance.read_guidance
    opened = todo_settings.open_repository

    def resolving(*args, **kwargs):
        events.append("resolve")
        return resolve(*args, **kwargs)

    def observing(target: Path) -> Diagnostic | None:
        events.append(target)
        return observe(target)

    def opening(*args, **kwargs):
        events.append("open")
        if case == "error":
            raise OSError("failed")
        return opened(*args, **kwargs)

    monkeypatch.setattr(project_context, "resolve_context", resolving)
    monkeypatch.setattr(version_guidance, "read_guidance", observing)
    monkeypatch.setattr(todo_settings, "open_repository", opening)
    monkeypatch.chdir(tmp_path)
    code, value = world.run("todo", "settings", checkout=root)
    versions = [w for w in value["warnings"] if w["code"] in (MISMATCH, UNKNOWN)]
    if case in ("outside", "legacy", "undeclared", "experiment"):
        assert not versions and events == (["resolve"] if case != "experiment" else [])
        if case in ("outside", "undeclared"):
            assert code == 0 and "not_applicable" in str(value["data"])
        else:
            assert code == 3
    else:
        assert events == ["resolve", root, "open"]
        assert code == {"error": 5, "broken": 3}.get(case, 0)
        if case == "match":
            assert not versions
        else:
            assert versions == [value["warnings"][-1]] and versions[0]["details"]["target"] == str(root)
        if case == "settings":
            assert len(value["warnings"]) > 1


@pytest.mark.parametrize("command", [("active", "show"), ("todo", "settings")])
def test_missing_package_version(
    command: tuple[str, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import spec_dock
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    marker(world.main, __version__)
    code, expected = world.run(*command)
    # Python 3.11 can return None for an installed distribution without a Version header.
    monkeypatch.setattr(spec_dock, "__version__", None)
    actual_code, actual = world.run(*command)
    warning = actual["warnings"].pop()
    assert (actual_code, actual) == (code, expected)
    assert warning["code"] == UNKNOWN
    assert warning["details"]["reason"] == "package_invalid"
    assert warning["details"]["expected"] is None
    assert warning["details"]["actual"] == __version__
