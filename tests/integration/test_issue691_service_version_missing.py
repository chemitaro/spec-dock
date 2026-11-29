"""Exercise the dashboard service with real package metadata in an isolated interpreter (iss-00691)."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import pytest

import spec_dock
from spec_dock.runtime.infra.dashboard_files import DASHBOARD_DIRECTORY, SERVER_FILE
from spec_dock.runtime.infra.dashboard_store import read_server_record

SERVE = """
import argparse
from pathlib import Path
import sys

site, state = map(Path, sys.argv[1:])
sys.path.insert(0, str(site))

from spec_dock.runtime.application.dashboard_commands import ServeTiming, serve

arguments = argparse.Namespace(command_path="dashboard serve", project=None, timeout=5, port=0,
                               tailscale=False, service=True)
serve(arguments, Path.cwd(), state_root=state,
      timing=ServeTiming(version_check=0.2, version_confirm=0.2, tick=0.05))
"""


def _write_distribution(parent: Path, version: str) -> Path:
    info = parent / f"spec_dock-{version}.dist-info"
    info.mkdir()
    (info / "METADATA").write_text(f"Metadata-Version: 2.1\nName: spec-dock\nVersion: {version}\n", encoding="utf-8")
    return info


@pytest.mark.parametrize("replace_site", [True, False], ids=["missing-site", "updated-metadata"])
def test_service_exits_75_after_package_replacement(tmp_path: Path, replace_site: bool) -> None:
    site = tmp_path / "site"
    state = tmp_path / "state"
    assert spec_dock.__file__ is not None
    shutil.copytree(Path(spec_dock.__file__).parent, site / "spec_dock", ignore=shutil.ignore_patterns("__pycache__"))
    old_info = _write_distribution(site, "1.0.0")
    new_info = _write_distribution(tmp_path, "1.0.1")
    env = {"PATH": os.environ.get("PATH", os.defpath)}
    for key in ("HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_RUNTIME_DIR"):
        directory = tmp_path / key.lower()
        directory.mkdir()
        env[key] = str(directory)

    stderr = tmp_path / "serve.stderr"
    with stderr.open("wb") as log:
        process = subprocess.Popen(
            [sys.executable, "-I", "-S", "-c", SERVE, str(site), str(state)],
            cwd=tmp_path,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=log,
        )
        try:
            deadline = time.monotonic() + 15
            record = read_server_record(state)
            while record is None and process.poll() is None and time.monotonic() < deadline:
                time.sleep(0.02)
                record = read_server_record(state)
            assert record is not None, stderr.read_text(encoding="utf-8")
            assert (record["pid"], record["version"]) == (process.pid, "1.0.0")

            if replace_site:
                site.rename(tmp_path / "moved-site")
            else:
                new_info.rename(site / new_info.name)
                shutil.rmtree(old_info)

            assert process.wait(timeout=15) == 75, stderr.read_text(encoding="utf-8")
            assert not (state / DASHBOARD_DIRECTORY / SERVER_FILE).exists()
        except subprocess.TimeoutExpired:
            pytest.fail(f"service did not exit within 15 seconds:\n{stderr.read_text(encoding='utf-8')}")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)
