"""Exercise the ordinary CLI in a non-pytest process with synthetic Darwin account information."""

from __future__ import annotations

import json
from pathlib import Path
import plistlib
import subprocess
import sys
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock.runtime.domain.canonical_scheduler import LAUNCHD_LABEL
from spec_dock.runtime.domain.dashboard_service import DASHBOARD_LAUNCHD_LABEL
from spec_dock.runtime.infra.canonical_state import read_catalog_state
from spec_dock.runtime.infra.work_target_store import WorkTargetStore
from tests.support.canonical_repo import bare_remote, clone, isolate_user_state
from tests.test_issue791_guard import guarded_env

if TYPE_CHECKING:
    from collections.abc import Sequence

DARWIN = """
import os, pwd, sys, shutil, types
from spec_dock.cli import main
assert "pytest" not in sys.modules and "SPEC_DOCK_PYTEST" not in os.environ
assert not any(key.startswith("PYTEST_") for key in os.environ)
for cmd in ("launchctl", "systemctl", "loginctl"):
    assert shutil.which(cmd) == os.environ["OUTER"] + "/" + cmd
from spec_dock.runtime.infra import json_store
_rename = json_store._no_replace_rename_function()
json_store._no_replace_rename_function = lambda: _rename
sys.platform = "darwin"
def account(uid):
    if not os.environ["ACCOUNT"]:
        raise KeyError(uid)
    return types.SimpleNamespace(pw_dir=os.environ["ACCOUNT"])
pwd.getpwuid = account
"""
CLI = DARWIN + "\nraise SystemExit(main(sys.argv[1:]))"
MISMATCH = "LAUNCHD_CONTEXT_MISMATCH"


def invoke(
    checkout: Path, env: dict[str, str], *args: str, code: int = 0, program: Sequence[str] = (sys.executable, "-c", CLI)
) -> dict[str, Any]:
    result = subprocess.run(
        [*program, *args, "--json"], env=env, cwd=checkout, text=True, capture_output=True, check=False
    )
    assert result.returncode == code, (args, result.stdout, result.stderr)
    return json.loads(result.stdout)


@pytest.fixture
def repo(issue791_sandbox: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    isolate_user_state(monkeypatch, issue791_sandbox)
    return clone(bare_remote(issue791_sandbox / "origin.git"), issue791_sandbox / "main")


def context(repo: Path) -> dict[str, str]:
    env = guarded_env(repo.parent)
    env.update(ACCOUNT=str(repo.parent), XDG_STATE_HOME=str(repo.parent / ".local/state"))
    return env


def refused(payload: dict[str, Any]) -> None:
    assert payload["error"]["code"] == MISMATCH and payload["recovery"]["instructions"]
    assert not payload["effects"]


@pytest.mark.parametrize("case", ["home", "unknown", "custom", "parent", "symlink"])
def test_refuse_before_any_effect(repo: Path, case: str) -> None:
    home = repo.parent
    env = context(repo)
    agents = home / "Library/LaunchAgents"
    agents.mkdir(parents=True)
    if case == "home":
        env["ACCOUNT"] = str(repo)
    elif case == "unknown":
        env["ACCOUNT"] = ""
    elif case == "custom":
        env["XDG_STATE_HOME"] = str(home / "other")
    elif case == "parent":
        agents.rmdir()
        agents.symlink_to(repo)
    else:
        for name in (LAUNCHD_LABEL, DASHBOARD_LAUNCHD_LABEL):
            (agents / f"{name}.plist").symlink_to(repo / ".git/config")
    config = (repo / ".git/config").read_bytes()
    for args in (
        ("canonical", "link", "--dry-run"),
        ("canonical", "link"),
        ("dashboard", "service", "install"),
        ("dashboard", "service", "uninstall"),
    ):
        refused(invoke(repo, env, *args, code=3))
    assert (repo / ".git/config").read_bytes() == config
    assert not (repo / "spec-dock/initiatives").is_symlink()
    assert not (repo / "spec-dock/.canonical").exists()
    assert not (Path(env["XDG_STATE_HOME"]) / "spec-dock").exists()
    assert not (home / "calls").exists()
    assert all(p.is_symlink() for p in agents.glob("*.plist"))


@pytest.mark.skipif(sys.platform != "darwin", reason="real Darwin detection with an isolated wheel")
def test_wheel_temporary_home(repo: Path) -> None:
    root = repo.parent
    env = guarded_env(root)
    env.pop("PYTHONPATH", None)
    dist = root / "dist"
    subprocess.run(["uv", "build", "--wheel", "--out-dir", str(dist)], check=True, capture_output=True)
    venv = root / "venv"
    subprocess.run(["uv", "venv", str(venv), "--python", sys.executable], check=True)
    subprocess.run(
        ["uv", "pip", "install", "--python", str(venv / "bin/python"), "--no-deps", str(next(dist.glob("*.whl")))],
        check=True,
    )
    for args in (("canonical", "link"), ("dashboard", "service", "install")):
        refused(invoke(repo, env, *args, code=3, program=[str(venv / "bin/spec-dock")]))
    assert not (root / "calls").exists() and not (root / "Library").exists()


def recording_env(repo: Path) -> dict[str, str]:
    env = context(repo)
    (repo.parent / "launchctl").write_text('#!/bin/sh\necho "$1" >> "$OUTER/verbs"\n[ "$1" != kickstart ]\n')
    return env


@pytest.mark.parametrize("custom", [False, True])
def test_registered_jobs(repo: Path, custom: bool) -> None:
    home = repo.parent
    env = recording_env(repo)
    agents = home / "Library/LaunchAgents"
    agents.mkdir(parents=True)
    verbs = home / "verbs"
    if custom:
        env["XDG_STATE_HOME"] = str(home / "old")
        (home / "old").mkdir()
        (home / "alias").symlink_to(home / "old")
    root = Path(env["XDG_STATE_HOME"]) / "spec-dock"
    for label, command, args in (
        (LAUNCHD_LABEL, ["canonical", "sync", "--registered"], ["canonical", "link"]),
        (
            DASHBOARD_LAUNCHD_LABEL,
            ["dashboard", "serve", "--service"],
            ["dashboard", "service", "install", "--port", "48123"],
        ),
    ):
        plist = agents / f"{label}.plist"
        if custom:
            argv = ["/missing", *command, "--state-root", str(home / "alias/spec-dock")]
            plist.write_bytes(plistlib.dumps({"Label": label, "ProgramArguments": argv}))
        verbs.unlink(missing_ok=True)
        invoke(repo, env, *args)
        payload = plistlib.loads(plist.read_bytes())
        assert payload["Label"] == label and payload["ProgramArguments"][-2:] == ["--state-root", str(root)]
        assert verbs.read_text().splitlines()[:3] == ["print", "bootout", "bootstrap"]
        if label == DASHBOARD_LAUNCHD_LABEL:
            assert "48123" in payload["ProgramArguments"]
        else:
            assert str(repo / "spec-dock/.canonical") in (root / "canonical-registry.json").read_text()
        verbs.unlink()
        invoke(repo, env, *args)
        assert verbs.read_text().splitlines() == ["print"]
        payload["RunAtLoad"] = False
        plist.write_bytes(plistlib.dumps(payload))
        verbs.unlink()
        invoke(repo, env, *args)
        assert verbs.read_text().splitlines()[:3] == ["print", "bootout", "bootstrap"]
    verbs.unlink()
    registry = root / "canonical-registry.json"
    before = registry.read_bytes()
    other = dict(env, XDG_STATE_HOME=str(home / "other"))
    assert invoke(repo, other, "canonical", "link", code=3)["error"]["code"] == "CANONICAL_STATE_ROOT_MISMATCH"
    wrong = dict(env, ACCOUNT=str(repo))
    refused(invoke(repo, wrong, "canonical", "remove", "--yes", code=3))
    assert registry.read_bytes() == before and (repo / "spec-dock/initiatives").is_symlink()
    log = root / "dashboard/service.log"
    log.write_bytes(b"keep")
    refused(invoke(repo, wrong, "dashboard", "service", "uninstall", code=3))
    assert log.read_bytes() == b"keep"
    subprocess.run(
        [
            sys.executable,
            "-c",
            DARWIN
            + """
from pathlib import Path
from spec_dock.runtime.application.canonical_schedule import request_sync_now
assert not request_sync_now(Path(os.environ["XDG_STATE_HOME"]) / "spec-dock")
""",
        ],
        env=wrong,
        cwd=repo,
        check=True,
    )
    assert not verbs.exists()


def test_no_schedule_follow_up_and_sync(repo: Path) -> None:
    env = guarded_env(repo.parent)
    env["ACCOUNT"] = str(repo)
    invoke(repo, env, "canonical", "link", "--no-schedule")
    invoke(repo, env, "worktree", "create", "feature", "--base", "HEAD", "--root", str(repo.parent / "wt"), "--yes")
    invoke(repo, env, "canonical", "sync")
    root = Path(env["XDG_STATE_HOME"]) / "spec-dock"
    state = read_catalog_state(root, str(repo / "spec-dock/.canonical"))
    assert state and state.schedule == "none" and state.last_seen_remote
    assert not (root / "canonical-registry.json").exists() and not (repo.parent / "calls").exists()


def test_context_checked_again_before_job_write(repo: Path) -> None:
    env = context(repo)
    # The account disappears after planning but before the job can be written.
    script = (
        DARWIN
        + """
from spec_dock.runtime.application import canonical_schedule
apply = canonical_schedule.apply_schedule
def changed(*args, **kwargs):
    os.environ["ACCOUNT"] = ""
    return apply(*args, **kwargs)
canonical_schedule.apply_schedule = changed
from spec_dock.runtime.application import canonical_link
canonical_link.apply_schedule = changed
raise SystemExit(main(sys.argv[1:]))
"""
    )
    result = invoke(repo, env, "canonical", "link", code=6, program=[sys.executable, "-c", script])
    assert result["status"] == "partial"
    assert any(e["kind"] == "canonical.registry" and e["status"] == "succeeded" for e in result["effects"])
    assert not (repo.parent / "calls").exists() and not (repo.parent / "Library").exists()


def test_direct_operations(repo: Path) -> None:
    env = context(repo)
    script = (
        DARWIN
        + """
import plistlib
from pathlib import Path
from spec_dock.runtime.infra.canonical_scheduler_launchd import LaunchdScheduler
from spec_dock.runtime.infra.dashboard_service import DashboardLaunchdService
from spec_dock.runtime.infra.canonical_scheduling import SchedulerError
from spec_dock.runtime.domain.canonical_scheduler import SchedulerSpec
from spec_dock.runtime.domain.dashboard_service import DashboardServiceSpec
home = Path.home()
agents = home / "Library/LaunchAgents"
agents.mkdir(parents=True)
root = home / "custom"
for cls, spec_type in ((LaunchdScheduler, SchedulerSpec), (DashboardLaunchdService, DashboardServiceSpec)):
    job = cls(agents_dir=agents)
    spec = spec_type(Path("/bin/false"), root, home, home)
    args = list(spec.arguments())
    for label, argv in ((job.label, args[:-2] + ["--", *args[-2:]]),
                        (job.label, args[:-2] + ["--unknown", *args[-2:]]),
                        (job.label, args[:-2] + ["--port", *args[-2:]]),
                        ("other", args), (job.label, args + ["--state-root", str(root)]),
                        (job.label, args + ["--state-root=/other"]), (job.label, args[:-1]+["relative"]),
                        (job.label, [args[0], "wrong", *args[2:]]), (job.label, [])):
        original = plistlib.dumps({"Label": label, "ProgramArguments":argv})
        job.plist.write_bytes(original)
        assert job.observe(spec).active is None
        for action in (job.ensure, job.kick, job.remove):
            try:
                action(spec)
            except SchedulerError:
                pass
            else:
                raise AssertionError(action)
            assert job.plist.read_bytes() == original
        assert not (home / "calls").exists()
"""
    )
    subprocess.run([sys.executable, "-c", script], env=env, cwd=repo, check=True)


def test_start_warns_and_keeps_selection(
    issue791_sandbox: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.support.canonical_repo import add_worktree
    from tests.support.canonical_writes import WriteWorld

    world = WriteWorld.create(issue791_sandbox, monkeypatch, capsys)
    world.scope("initiative", 1, "plan")
    world.scope("epic", 2, "core", parent=1)
    world.scope("issue", 3, "test", parent=2)
    plain = add_worktree(world.main, issue791_sandbox / "plain", "plain")
    env = guarded_env(issue791_sandbox)
    env["ACCOUNT"] = str(plain)
    result = invoke(plain, env, "work", "start", "iss-3", "--base", "HEAD")
    assert MISMATCH in {w["code"] for w in result["warnings"]}, result

    with WorkTargetStore(plain) as store:
        selected = store.read()
    assert selected.record and selected.record.scope_id == "iss-00003"
    assert not (plain / "spec-dock/initiatives").is_symlink()
    assert not (issue791_sandbox / "calls").exists()


@pytest.mark.parametrize("case", ["missing", "loop"])
def test_unresolvable_schedule_root(repo: Path, case: str) -> None:
    env = context(repo)
    if case == "missing":
        del env["HOME"], env["XDG_STATE_HOME"]
    else:
        loop = repo.parent / "loop"
        loop.symlink_to(loop)
        env["XDG_STATE_HOME"] = str(loop)
    for args in (("canonical", "link", "--dry-run"), ("canonical", "link")):
        refused(invoke(repo, env, *args, code=3))
    assert not (repo / "spec-dock/initiatives").is_symlink()
    assert not (repo.parent / "calls").exists()


def test_account_lost_after_bootstrap_is_partial(repo: Path) -> None:
    env = recording_env(repo)
    script = (
        DARWIN
        + """
from pathlib import Path
def current_account(uid):
    verbs = Path(os.environ["OUTER"]) / "verbs"
    if verbs.exists() and "bootstrap" in verbs.read_text().splitlines():
        raise KeyError(uid)
    return account(uid)
pwd.getpwuid = current_account
raise SystemExit(main(sys.argv[1:]))
"""
    )
    result = invoke(repo, env, "canonical", "link", code=6, program=[sys.executable, "-c", script])
    assert result["status"] == "partial"
    assert any(e["kind"] == "canonical.scheduler" and e["status"] == "succeeded" for e in result["effects"])
    assert (repo.parent / "verbs").read_text().splitlines() == ["print", "bootout", "bootstrap"]
