"""One real resident cycle against a local bare origin, no service manager."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import time
from typing import TYPE_CHECKING

from spec_dock.runtime.domain.canonical_scheduler import LOG_FILE
from spec_dock.runtime.infra.canonical_registry import read_registry
from spec_dock.runtime.infra.state_root import resolve_state_root
from tests.cli_runtime.experiments.test_issue716_observe import fingerprint
from tests.support.canonical_repo import configure, git

if TYPE_CHECKING:
    from tests.support.canonical_scopes import CanonicalWorld


def test_isolation_registered_runner(world: CanonicalWorld, base: str, created: Path) -> None:
    second = created.parent / "exp-b"
    assert (
        world.run("experiment", "create", "exp-b", "iss-2003", "--path", str(second), "--base", base, "--yes")[0] == 0
    )
    state = resolve_state_root().resolve()
    assert state.is_relative_to(world.tmp_path.resolve())
    registered = read_registry(state).catalogs
    assert [item.catalog for item in registered] == [str(world.catalog)]
    sides = [root / "spec-dock/.agent/experiment-spec" for root in (created, second)]
    relative = world.relative("issue", 2003) / "report.md"
    for side, text in zip(sides, ("experiment-only-A", "experiment-only-B"), strict=True):
        configure(side)
        (side / relative).write_text(text)
    git(sides[0], "commit", "-qam", "isolated")
    remote = world.tmp_path.resolve() / "remote.git"
    git(world.main, "remote", "set-url", "origin", str(remote))
    (world.catalog / relative).write_text("canonical-only")
    old = time.time() - 120
    os.utime(world.catalog / relative, (old, old))
    before = fingerprint(*sides)

    def observed() -> list[tuple[str, str]]:
        return [(git(s, "rev-parse", "HEAD"), git(s, "--no-optional-locks", "status", "--porcelain")) for s in sides]

    status = observed()
    assert not status[0][1] and status[1][1]
    log = state / LOG_FILE
    previous = log.stat().st_size if log.exists() else 0
    runner = Path(sys.executable).parent / "spec-dock"
    process = subprocess.Popen(
        [str(runner), "canonical", "sync", "--registered", "--loop", "--state-root", str(state)],
        cwd=world.tmp_path,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.monotonic() + 90
        output = ""
        while time.monotonic() < deadline and process.poll() is None:
            output = log.read_bytes()[previous:].decode() if log.exists() else ""
            if "catalog=" in output and (
                "pushed=True" in output or "result=error" in output or "result=paused" in output
            ):
                break
            time.sleep(1)
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            stdout, stderr = process.communicate(timeout=45)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise
    assert process.returncode == 0, (stdout, stderr)
    assert f"catalog={world.catalog} result=ok" in output and "pushed=True" in output, output
    assert read_registry(state).catalogs == registered
    assert observed() == status and fingerprint(*sides) == before
    assert git(remote, "show", f"spec-dock/canonical:{relative}") == "canonical-only"
    assert git(world.catalog, "rev-parse", "HEAD") == git(remote, "rev-parse", "spec-dock/canonical")
    assert not git(remote, "grep", "experiment-only", "spec-dock/canonical", check=False)
    assert not git(world.catalog, "grep", "experiment-only", check=False)
