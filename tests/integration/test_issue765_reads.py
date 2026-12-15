from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from spec_dock import __version__
from spec_dock.runtime.application import version_guidance
from tests.cli_runtime.test_issue765_reads import MISMATCH, marker
from tests.integration.test_issue764_installation import checkout
from tests.support.canonical_scopes import CanonicalWorld


def test_external_console_and_shim(tmp_path: Path) -> None:
    provider = Path(__file__).resolve().parents[2]
    wheels = tmp_path / "wheels"
    subprocess.run(["uv", "build", "--wheel", "--out-dir", str(wheels)], cwd=provider, check=True, capture_output=True)
    (wheel,) = wheels.glob("*.whl")
    prefix = tmp_path / "installed"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(prefix)], check=True)
    binaries = prefix / "bin"
    subprocess.run(["uv", "pip", "install", "--no-deps", "--python", str(binaries / "python"), str(wheel)], check=True)
    root = checkout(tmp_path / "repo")
    env = {"HOME": str(tmp_path), "PATH": str(binaries) + os.pathsep + os.environ["PATH"]}
    console = binaries / "spec-dock"
    shim = root / "spec-dock/scripts/spec-dock"
    for version, relation in [("0.9.16", "checkout_older"), (__version__, None), ("99.0.0", "package_older")]:
        marker(root, version)
        for executable in (console, shim):
            result = subprocess.run(
                [str(executable), "worktree", "list", "--offline", "--json"],
                cwd=root,
                env=env,
                text=True,
                capture_output=True,
                check=False,
                timeout=30,
            )
            value = json.loads(result.stdout)
            assert result.returncode == value["exit_code"] == 0 and not result.stderr
            notices = [w for w in value["warnings"] if w["code"].startswith("SPEC_DOCK_VERSION_")]
            if relation:
                (notice,) = notices
                assert notice["code"] == MISMATCH
                details = notice["details"]
                assert (details["target"], details["expected"], details["actual"], details["relation"]) == (
                    str(root),
                    __version__,
                    version,
                    relation,
                )
            else:
                assert notices == []


def test_installation_keeps_its_own_diagnostics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    world.scope("initiative", 1, "Plan")
    world.select("init-00001", 1)
    marker(world.main, "99.0.0")
    monkeypatch.setattr(version_guidance, "read_guidance", lambda *_: pytest.fail("duplicate observation"))
    for expectation in ([], ["--expect-current", "init-00001"]):
        for verb in ("show", "update"):
            code, value = world.run("installation", verb, "--dry-run", *expectation)
            diagnostics = [*value["warnings"], *([value["error"]] if value["error"] else [])]
            assert [item["code"] for item in diagnostics].count(MISMATCH) == 1
            assert code == (0 if verb == "show" else 3)
    _, value = world.run("installation", "init", str(tmp_path / "new"), "--dry-run")
    assert MISMATCH not in str(value)
    code, value = world.run("installation", "uninstall", "--dry-run")
    assert code == 3 and value["error"]["code"] == MISMATCH and not value["warnings"]
