from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.application import canonical_work
from spec_dock.runtime.infra.canonical_state import read_catalog_state
from spec_dock.runtime.infra.state_root import resolve_state_root
from tests.cli_runtime.experiments.test_issue716_observe import fingerprint
from tests.cli_runtime.experiments.test_issue717_publish import reviewed
from tests.support.canonical_repo import configure, git

if TYPE_CHECKING:
    from tests.support.canonical_scopes import CanonicalWorld


@pytest.mark.parametrize("conflict", [False, True])
def test_save_runner(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch, conflict: bool) -> None:
    args, _, plan = reviewed(world, 3)
    remote = world.tmp_path.resolve() / "remote.git"
    if conflict:
        git(world.catalog, "push", str(remote), "HEAD:refs/heads/spec-dock/canonical")
        peer = world.tmp_path / "peer"
        git(world.tmp_path, "clone", "-q", "--branch", "spec-dock/canonical", str(remote), str(peer))
        configure(peer)
        (peer / plan.selected[0]).write_text("remote version")
        git(peer, "commit", "-qam", "concurrent edit")
        git(peer, "push", "origin", "spec-dock/canonical")
    other = world.tmp_path.resolve() / "exp-b"
    assert (
        world.run(
            "experiment",
            "create",
            "exp-b",
            "iss-2003",
            "--path",
            str(other),
            "--base",
            str(plan.result["current"]),
            "--yes",
        )[0]
        == 0
    )
    before = fingerprint(other, world.tmp_path / "exp-a")
    state = resolve_state_root()
    assert state.is_relative_to(world.tmp_path)
    home = world.tmp_path / "runner"
    home.mkdir()
    (home / ".gitconfig").write_text(
        f'[url "{remote}"]\n  insteadOf = https://github.com/example/repo.git\n[protocol]\n  allow = never\n[protocol "file"]\n  allow = always\n'
    )
    gh = home / "gh"
    gh.write_text("#!/bin/sh\nexit 1\n")
    gh.chmod(0o755)
    processes: list[subprocess.Popen[bytes]] = []

    def kick(root: Path) -> bool:
        assert root == state and not processes
        env = {**os.environ, "HOME": str(home), "PATH": str(home) + os.pathsep + os.environ["PATH"]}
        processes.append(
            subprocess.Popen(
                [
                    str(Path(sys.executable).parent / "spec-dock"),
                    "canonical",
                    "sync",
                    "--registered",
                    "--loop",
                    "--state-root",
                    str(root),
                ],
                cwd=world.tmp_path,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        )
        return False

    monkeypatch.setattr(canonical_work, "request_sync_now", kick)
    monkeypatch.setattr(canonical_work, "SAVE_TIMEOUT", 45)
    argv = ("experiment", "adopt", "exp-a", "--decision", args.decision, "--review", args.review, "--yes")
    try:
        code, p = world.run(*argv)
    finally:
        for process in processes:
            process.terminate()
            try:
                output = process.communicate(timeout=45)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise
            assert process.returncode == 0, output
    saved = read_catalog_state(state, str(world.catalog))
    if conflict:
        assert code == 6 and p["error"]["code"] == "EXPERIMENT_BLOCKED", (p, saved)
        assert saved and saved.conflicts
        assert (world.catalog / plan.selected[0]).read_text() == "remote version"
        assert (world.catalog / saved.conflicts[0].copy).read_bytes() == plan.candidate[plan.selected[0]][1]
        assert before == fingerprint(other, world.tmp_path / "exp-a")
        return
    assert code == 0 and p["status"] == "succeeded", (p, saved)
    result = p["data"]["result"]
    assert saved and result["changeset"] in saved.consumed_changesets
    assert (
        result["saved_head"]
        == git(remote, "rev-parse", "spec-dock/canonical")
        == git(world.catalog, "rev-parse", "HEAD")
    )
    assert [e["status"] for e in p["effects"]] == ["succeeded"] * 5
    for path, (_, raw) in plan.candidate.items():
        assert (world.catalog / path).read_bytes() == raw
        assert subprocess.check_output(["git", "-C", str(remote), "show", f"spec-dock/canonical:{path}"]) == raw
    assert before == fingerprint(other, world.tmp_path / "exp-a")
    assert world.run("scope", "check", "iss-2003", "--offline")[0] == 0
    assert world.run(*argv)[0] == 3


def test_save_timeout(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    from tests.cli_runtime.test_issue432_work_finish import _Clock

    args, _, plan = reviewed(world, 1)
    clock = _Clock()
    monkeypatch.setattr(canonical_work, "SAVE_CLOCK", clock)
    monkeypatch.setattr(canonical_work, "request_sync_now", lambda root: False)
    code, p = world.run("experiment", "adopt", "exp-a", "--decision", args.decision, "--review", args.review, "--yes")
    assert (
        code == p["exit_code"] == 6 and p["status"] == "partial" and p["error"]["code"] == "CANONICAL_SAVE_UNCONFIRMED"
    ), p
    assert [item["status"] for item in p["effects"]] == ["succeeded", "succeeded", "unknown"]
    assert clock.offset == 180 and p["error"]["details"]["stage"] == "sync"
    assert (world.catalog / plan.selected[0]).read_bytes() == plan.candidate[plan.selected[0]][1]


def test_save_after_replacement_failure(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.infra.experiment_replace import Replacement

    args, _, plan = reviewed(world)

    def fail(*args: object) -> None:
        raise OSError("private contents")

    argv = ("experiment", "adopt", "exp-a", "--decision", args.decision, "--review", args.review, "--yes")
    for method, expected in [("prepare", 5), ("replace", 6)]:
        with monkeypatch.context() as patch:
            patch.setattr(Replacement, method, fail)
            code, p = world.run(*argv)
            assert code == p["exit_code"] == expected and p["error"]["code"] == "EXPERIMENT_IO_FAILED"
            assert "private contents" not in str(p)
            assert [e["status"] for e in p["effects"]] == (
                [] if expected == 5 else ["unknown", "not_attempted", "not_attempted", "not_attempted"]
            )
    assert (world.catalog / plan.selected[0]).read_bytes() == plan.comparison.current[plan.selected[0]][1]


def test_save_wrong_content(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import datetime, timezone

    from spec_dock.runtime.domain.canonical_sync_state import CatalogSyncState, LastCycle
    from spec_dock.runtime.infra.canonical_state import update_catalog_state

    args, _, plan = reviewed(world, 1)

    def kick(root: Path) -> bool:
        path = world.catalog / plan.selected[0]
        path.write_bytes(b"remote changed it")
        git(world.catalog, "commit", "-qam", "another version")
        saved = git(world.catalog, "rev-parse", "HEAD")
        names = tuple(p.name for p in (world.catalog / ".runtime/changesets").glob("*.json"))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        update_catalog_state(
            root,
            str(world.catalog),
            lambda _: CatalogSyncState(
                str(world.catalog),
                now,
                last_cycle=LastCycle(now, now, "ok"),
                head=saved,
                remote_contains_head=True,
                consumed_changesets=names,
            ),
        )
        return True

    monkeypatch.setattr(canonical_work, "request_sync_now", kick)
    code, p = world.run("experiment", "adopt", "exp-a", "--decision", args.decision, "--review", args.review, "--yes")
    assert code == 6 and p["error"]["code"] == "EXPERIMENT_BLOCKED" and p["error"]["details"]["stage"] == "postcheck"
    assert p["effects"][-1]["status"] == "failed"


@pytest.mark.parametrize("problem", ["held", "paused", "unreadable", "stale", "different", "unpushed"])
def test_save_unconfirmed(world: CanonicalWorld, monkeypatch: pytest.MonkeyPatch, problem: str) -> None:
    from datetime import datetime, timezone

    from spec_dock.runtime.domain.canonical_sync_state import CatalogSyncState, Hold, LastCycle
    from spec_dock.runtime.infra.canonical_state import catalog_state_dir, update_catalog_state
    from tests.cli_runtime.test_issue432_work_finish import _Clock

    args, _, plan = reviewed(world, 1)

    def kick(root: Path) -> bool:
        if problem == "unreadable":
            (catalog_state_dir(root, str(world.catalog)) / "state.json").write_text("{")
            return False
        git(world.catalog, "commit", "-qam", "saved locally")
        current = git(world.catalog, "rev-parse", "HEAD")
        names = tuple(p.name for p in (world.catalog / ".runtime/changesets").glob("*.json"))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        cycle = LastCycle("2000-01-01T00:00:00Z" if problem == "stale" else now, now, "ok")
        update_catalog_state(
            root,
            str(world.catalog),
            lambda _: CatalogSyncState(
                str(world.catalog),
                now,
                last_cycle=cycle,
                head=current,
                remote_contains_head=problem != "unpushed",
                consumed_changesets=() if problem == "different" else names,
                holds=(Hold(plan.selected[0], "secret", now),) if problem == "held" else (),
                paused="merge_failed" if problem == "paused" else None,
            ),
        )
        return False

    monkeypatch.setattr(canonical_work, "request_sync_now", kick)
    monkeypatch.setattr(canonical_work, "SAVE_CLOCK", _Clock())
    code, p = world.run("experiment", "adopt", "exp-a", "--decision", args.decision, "--review", args.review, "--yes")
    assert code == 6 and p["status"] == "partial", p
    assert p["error"]["code"] == ("CANONICAL_SAVE_HELD" if problem == "held" else "CANONICAL_SAVE_UNCONFIRMED")
    assert [item["status"] for item in p["effects"]] == ["succeeded", "succeeded", "unknown"]
