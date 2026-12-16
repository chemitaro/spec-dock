"""Run nested pytest only under tests/, always behind independent service-manager stand-ins."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

TESTS = Path(__file__).resolve().parent
COMMANDS = ("launchctl", "systemctl", "loginctl")


def guarded_env(root: Path) -> dict[str, str]:
    env = {key: os.environ[key] for key in ("PATH", "LANG", "TMPDIR") if key in os.environ}
    if not (root / "fake-gh-bin/gh").exists():
        (root / "gh").write_text("#!/bin/sh\nexit 1\n")
        (root / "gh").chmod(0o755)
    env.update(HOME=str(root), PATH=f"{root}:{env['PATH']}", OUTER=str(root), XDG_STATE_HOME=str(root / "state"))
    for name in COMMANDS:
        script = root / name
        script.write_text('#!/bin/sh\necho "$0" >&2\necho "$0" >> "$OUTER/calls"\nexit 1\n')
        script.chmod(0o755)
        assert subprocess.check_output(["sh", "-c", f"command -v {name}"], env=env, text=True).strip() == str(script)
    return env


@pytest.mark.parametrize("phase", ["none", "collect", "run", "finish"])
def test_collection_guard(issue791_sandbox: Path, phase: str) -> None:
    env = guarded_env(issue791_sandbox)
    source = TESTS.parent / "conftest.py"
    shutil.copy(source, issue791_sandbox)
    target = issue791_sandbox / "repro/test_example.py"
    target.write_text("""
import os, subprocess, pytest
def attempt(phase):
    if phase == os.environ["PHASE"]:
        for cmd in ("launchctl", "systemctl", "loginctl"):
            subprocess.run([cmd, phase])
attempt("collect")
@pytest.fixture
def cleanup():
    yield
    attempt("finish")
def test_probe(cleanup):
    attempt("run")
""")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--confcutdir", str(issue791_sandbox), "-s", str(target)],
        cwd=issue791_sandbox / "tests",
        env=dict(env, PHASE=phase),
        capture_output=True,
        text=True,
        check=False,
    )
    output = result.stdout + result.stderr
    assert not (issue791_sandbox / "calls").exists(), output
    assert "1 passed" in output
    assert (result.returncode == 0) == (phase == "none"), output
    if phase != "none":
        for name in COMMANDS:
            assert f"{name} {phase}" in output


@pytest.mark.parametrize("early_mock", [False, True])
def test_without_conftest(issue791_sandbox: Path, early_mock: bool) -> None:
    env = guarded_env(issue791_sandbox)
    if early_mock:
        env["EARLY_MOCK"] = "1"
    target = issue791_sandbox / "repro/test_adapters.py"
    target.write_text("""
import os, pytest, subprocess, sys
from pathlib import Path
if os.environ.get("EARLY_MOCK"):
    from unittest.mock import patch
    with patch("subprocess.run"):
        from spec_dock.runtime.infra import runtime_environment
from spec_dock.runtime.infra.canonical_scheduler_launchd import LaunchdScheduler
from spec_dock.runtime.infra.canonical_scheduler_systemd import SystemdScheduler
from spec_dock.runtime.infra.dashboard_service import DashboardLaunchdService, DashboardSystemdService
from spec_dock.runtime.infra.canonical_scheduling import SchedulerError
from spec_dock.runtime.infra.runtime_environment import RuntimeEnvironment, GitInstallation, detect_service_manager
from spec_dock.runtime.domain.dashboard_service import DashboardServiceSpec

def check(phase):
    assert "SPEC_DOCK_PYTEST" not in os.environ
    home = Path(os.environ["HOME"])
    os.environ["PATH"] = str(home) + ":" + os.environ["PATH"]
    root = home / phase
    spec = DashboardServiceSpec(Path("/bin/false"), root, root, home)
    for name in ("launchctl", "loginctl", "systemctl"):
        assert subprocess.check_output(["sh", "-c", "command -v " + name], text=True).strip() == str(home / name)
    env = RuntimeEnvironment("linux", (), GitInstallation(None,None,None), dict(os.environ, USER="tester"))
    detect_service_manager(env, root=root)
    (root / "run/systemd/system").mkdir(parents=True)
    detect_service_manager(env, root=root)
    for adapter in (LaunchdScheduler(agents_dir=root), DashboardLaunchdService(agents_dir=root),
                    SystemdScheduler(unit_dir=root), DashboardSystemdService(unit_dir=root)):
        for path in (None, getattr(adapter, "plist", None) or root / adapter.service):
            if path:
                path.write_bytes(b"original")
            before = {p:p.read_bytes() for p in root.iterdir() if p.is_file()}
            assert adapter.observe(spec).active is None
            adapter.needs_change(spec)
            for operation in (adapter.ensure, adapter.kick, adapter.remove):
                with pytest.raises(SchedulerError):
                    operation(spec)
                assert before == {p:p.read_bytes() for p in root.iterdir() if p.is_file()}
    child = subprocess.run([sys.executable, "-c", '''
import sys, os, shutil, pwd, types
pwd.getpwuid = lambda uid: types.SimpleNamespace(pw_dir=os.environ["HOME"])
os.environ.pop("XDG_STATE_HOME", None)
assert "pytest" not in sys.modules
assert shutil.which("launchctl") == os.environ["OUTER"] + "/launchctl"
from spec_dock.cli import main
sys.platform = "darwin"
raise SystemExit(main(["dashboard","service","install","--json"]))
'''], capture_output=True, text=True)
    assert child.returncode == 3 and "LAUNCHD_CONTEXT_MISMATCH" in child.stdout, child
    assert not (home / "Library").exists()
    assert not (home / "calls").exists()
check("collection")
@pytest.fixture
def finish():
    yield
    check("finish")
def test_run(finish):
    check("run")
""")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--noconftest", str(target)],
        cwd=issue791_sandbox,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert not (issue791_sandbox / "calls").exists()
