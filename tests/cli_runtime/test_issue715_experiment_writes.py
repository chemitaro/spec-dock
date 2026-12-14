from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from spec_dock import cli
from spec_dock.runtime.cli.catalog import LEAF_ARGUMENTS, LEAF_PATHS
from spec_dock.runtime.cli.options import accepts_common_option
from tests.support.canonical_scopes import CanonicalWorld

if TYPE_CHECKING:
    from pathlib import Path

_ALLOWED = {"canonical status", "workspace doctor", "worktree list", "worktree show", "help", "completion"}
_WRITES = (
    "work start",
    "work finish",
    "scope close",
    "scope reopen",
    "scope edit",
    "scope move",
    "scope create issue",
    "dependency add",
    "dependency remove",
    "active set",
    "active clear",
    "artifact create",
    "todo add",
    "branch create",
    "canonical sync",
    "installation update",
    "dashboard service install",
    "dashboard summary",
)


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> CanonicalWorld:
    return CanonicalWorld.create(tmp_path, monkeypatch, capsys)


@pytest.fixture
def gh_calls(world: CanonicalWorld) -> Path:
    """Record every start of the `gh` executable, before the fake parses its arguments (T-03, T-05)."""
    log = world.tmp_path / "gh-calls.log"
    executable = world.gh.bin_dir / "gh"
    script = executable.read_text(encoding="utf-8")
    entry = f"open({str(log)!r}, 'a', encoding='utf-8').write(repr(sys.argv[1:]) + '\\n')\n"
    executable.write_text(script.replace("import sys\n", "import sys\n" + entry, 1), encoding="utf-8")
    return log


def _no_gh_calls(log: Path) -> bool:
    return not log.exists() or log.read_text(encoding="utf-8") == ""


@pytest.fixture
def experiment(world: CanonicalWorld) -> Path:
    checkout = world.worktree("experiment")
    marker = checkout / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    marker.write_text('{"experiment_id":"exp-a","base":"fixture","sidecar":"/fixture/sidecar"}', encoding="utf-8")
    return checkout


def _args(path: str, experiment: Path) -> list[str]:
    args = path.split()
    for argument in LEAF_ARGUMENTS.get(path, ()):
        name = argument.names[0]
        options = argument.options
        if name.startswith("-"):
            if not options.get("required"):
                continue
            args.append(name)
            if options.get("action") == "store_true":
                continue
        elif options.get("nargs") in ("?", "*"):
            continue
        choices = options.get("choices")
        if choices:
            value = next(iter(choices))
        elif name in {"--parent", "--from", "--to", "--scope", "target"}:
            value = "iss-00001"
        elif name == "--catalog":
            value = str(experiment / "spec-dock/.canonical")
        elif name == "--decision":
            value = str(experiment.parent / "decision.json")
        elif name == "experiment_id":
            value = "exp-a"
        elif name == "issue":
            value = "iss-716"
        elif name in {"path", "worktree_ref", "--path"}:
            value = str(experiment)
        else:
            value = "fixture"
        args.append(value)

    if path == "active clear":
        args.append("--all")
    if path == "canonical accept":
        args.append("--deletions")
    if path == "branch create":
        args += ["--base", "HEAD"]
    return args


def _assert_refused(world: CanonicalWorld, *args: str) -> None:
    code = cli.main([*args, "--json"])
    output = world.capsys.readouterr()
    payload = json.loads(output.out)
    assert code == payload["exit_code"] == 3, payload
    assert payload["status"] == "failed"
    assert payload["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
    assert payload["effects"] == []


def _inventory(root: Path) -> dict[str, tuple[int, str | int | bytes]]:
    entries = {}
    for path in (root, *root.rglob("*")):
        info = path.lstat()
        if path.is_symlink():
            state: str | int | bytes = str(path.readlink())
        elif path.is_dir():
            state = info.st_mtime_ns
        else:
            state = path.read_bytes()
        entries[str(path)] = (info.st_mode, state)
    return entries


def test_dispatch_blocks_the_18_commands_without_side_effects(
    world: CanonicalWorld, experiment: Path, monkeypatch: pytest.MonkeyPatch, gh_calls: Path
) -> None:
    world.select("iss-00001", 1, checkout=experiment)
    active = experiment / "spec-dock/active"
    active.symlink_to("system/active-none", target_is_directory=True)
    roots = (world.state, world.main / ".git", world.catalog, experiment)
    before = [_inventory(root) for root in roots]
    assert not world.requests()
    assert _no_gh_calls(gh_calls)
    monkeypatch.chdir(experiment)
    for path in _WRITES:
        _assert_refused(world, *_args(path, experiment))
    assert not world.requests()
    assert _no_gh_calls(gh_calls)
    assert [_inventory(root) for root in roots] == before


def test_dispatch_defaults_to_refusing_every_other_leaf(
    world: CanonicalWorld, experiment: Path, monkeypatch: pytest.MonkeyPatch, gh_calls: Path
) -> None:
    monkeypatch.chdir(experiment)
    for path in LEAF_PATHS:
        if path in _ALLOWED:
            continue
        args = _args(path, experiment)
        _assert_refused(world, *args)
        if accepts_common_option(path, "--dry-run"):
            _assert_refused(world, *args, "--dry-run")
    assert not world.requests()
    assert _no_gh_calls(gh_calls)


def test_dispatch_checks_execution_and_explicit_roots(
    world: CanonicalWorld, experiment: Path, monkeypatch: pytest.MonkeyPatch, gh_calls: Path
) -> None:
    monkeypatch.chdir(experiment / "spec-dock")
    for args in (("scope", "close", "iss-1"), ("canonical", "status"), ("workspace", "doctor")):
        _assert_refused(world, "--project", str(world.main), *args)

    monkeypatch.chdir(world.main)
    _assert_refused(world, "--project", str(experiment), "scope", "close", "iss-1")
    _assert_refused(world, "--project", str(experiment), "canonical", "sync", "--registered")
    _assert_refused(world, "installation", "update", "--target", str(experiment))
    _assert_refused(world, "installation", "init", str(experiment))
    (experiment / "spec-dock/workspace.json").unlink()
    _assert_refused(world, "--project", str(experiment), "scope", "list")
    monkeypatch.chdir(world.tmp_path)
    _assert_refused(world, "--project", str(experiment), "scope", "close", "iss-1")
    assert not world.requests()
    assert _no_gh_calls(gh_calls)


def test_gh_calls_sees_a_start_that_the_fake_does_not_record(world: CanonicalWorld, gh_calls: Path) -> None:
    import subprocess

    subprocess.run(["gh", "--version"], capture_output=True, check=False)
    assert not world.requests()
    assert not _no_gh_calls(gh_calls)


@pytest.mark.parametrize("state", ["current", "absent", "old", "invalid", "denied"])
def test_subdirectory_is_refused_before_any_declaration(
    world: CanonicalWorld, experiment: Path, gh_calls: Path, monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    monkeypatch.chdir(world.main)
    declaration = experiment / "spec-dock/workspace.json"
    if state == "absent":
        declaration.unlink()
    elif state == "old":
        declaration.write_text('{"schema_version":3}', encoding="utf-8")
    elif state == "invalid":
        declaration.write_text("!", encoding="utf-8")
    elif state == "denied":
        declaration.chmod(0)
    try:
        for command in ("scope close iss-1", "todo settings", "dashboard service status", "dashboard list"):
            _assert_refused(world, *command.split(), "--project", str(declaration.parent))
        assert _no_gh_calls(gh_calls)
    finally:
        if state == "denied":
            declaration.chmod(0o644)


def test_diagnostic_from_experiment_requires_marker_at_spelled_target(
    world: CanonicalWorld, experiment: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(experiment)
    (world.tmp_path / "file").touch()
    code, _ = world.run("canonical", "status", checkout=experiment)
    assert code == 0
    for project in (
        f"{world.tmp_path}/file/../experiment",
        f"{world.tmp_path}/missing/../experiment",
        "~unknown-specdock-715/x",
        str(world.main),
        f"{world.tmp_path}/file/../main",
    ):
        _assert_refused(world, "canonical", "status", "--project", project)


@pytest.mark.parametrize("component", ["file", "missing"])
def test_odd_spelling_from_main_cannot_read_or_change_an_experiment(
    world: CanonicalWorld,
    experiment: Path,
    monkeypatch: pytest.MonkeyPatch,
    gh_calls: Path,
    dashboard_services,
    component: str,
) -> None:
    from spec_dock.runtime.application import project_context

    def unexpected(*args, **kwargs):
        pytest.fail("read an experiment declaration")

    monkeypatch.chdir(world.main)
    dashboard_services.system = "darwin"
    (world.tmp_path / "file").touch()
    project = f"{world.tmp_path}/{component}/../experiment"
    before = _inventory(experiment)
    times = {p: p.lstat().st_mtime_ns for p in experiment.rglob("*")}
    for name in ("read_workspace_declaration", "require_migrated", "declares_schema_4"):
        monkeypatch.setattr(project_context, name, unexpected)
    for command in ("scope close iss-1", "canonical status", "dashboard service install"):
        code = cli.main([*command.split(), "--project", project, "--json"])
        payload = json.loads(world.capsys.readouterr().out)
        if code == 3 and payload["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT":
            assert payload["effects"] == []
        elif command == "dashboard service install":
            assert code == 0 and payload["data"]["result"]["outcome"] == "created", payload
            assert (dashboard_services.agents_dir / "io.github.chemitaro.spec-dock.dashboard.plist").is_file()
        else:
            assert (code, payload["error"]["code"]) in {
                (4, "LOCAL_TARGET_NOT_FOUND"),
                (5, "LOCAL_IO_FAILED"),
                (3, "PRECONDITION_FAILED"),
            }
            assert payload["effects"] == []
        assert _no_gh_calls(gh_calls)
        assert _inventory(experiment) == before
        assert {p: p.lstat().st_mtime_ns for p in experiment.rglob("*")} == times
