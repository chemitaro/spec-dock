"""iss-00767: operator decisions in disposable repositories. No new CLI policy."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

import pytest

from tests.integration.test_cue_schema_wheel import _clean_source
from tests.integration.test_issue413_assets import uninitialized_worktree
from tests.integration.test_issue748_distribution import Console, installed as installed
from tests.integration.test_issue756_release_0_9_17 import CHANGED
from tests.support.canonical_repo import add_worktree, clone, configure, git, isolate_user_state
from tests.support.dashboard_site import register
from tests.support.legacy_contracts_g1 import chain_world, select_record
from tests.unit.infra.test_issue767_docs import ASSETS_767

MARKER = "spec-dock/system/spec-dock-version"
NORMAL = "github.com/example/repo"
FROZEN = "github.com/example/frozen-app"
PAUSED = "github.com/example/paused-tool"
PLAN = ("installation", "update", "--dry-run")


@dataclass
class Exercise:
    events: list[tuple[str, Path, str, tuple[str, ...], str]] = field(default_factory=list)

    def issue(self, phase: str, root: Path, action: str, argv: tuple[str, ...], basis: str) -> bool:
        if basis not in {"owner-checked", "released-shared"}:
            return False
        self.events.append((phase, root, action, argv, basis))
        return True

    def audit(self) -> None:
        for phase, root, action, argv, basis in self.events:
            assert basis in {"owner-checked", "released-shared"}, (phase, root, action, argv)


def test_detect_even_rejected_emissions(tmp_path: Path) -> None:
    drill = Exercise()
    for action in ("request", "assign", "execute"):
        drill.events.append(("frozen", tmp_path, action, PLAN, "unconfirmed"))
        with pytest.raises(AssertionError, match=action):
            drill.audit()
        drill.events.clear()


def wheel_id(venv: Path, version: str) -> str:
    (wheel,) = (venv.parent / "wheels").glob("*.whl")
    assert wheel.name.startswith(f"spec_dock-{version}-")
    (assets,) = venv.glob("lib/python*/site-packages/spec_dock/assets")
    (metadata,) = assets.parents[1].glob("spec_dock-*.dist-info/METADATA")
    assert f"Version: {version}" in metadata.read_text().splitlines()
    assert (assets / "spec_dock/system/spec-dock-version").read_bytes() == f"{version}\n".encode()
    for row in json.loads((assets / "static-inventory.json").read_text())["files"]:
        assert hashlib.sha256((assets / row["source"]).read_bytes()).hexdigest() == row["sha256"]
        assert row["sha256"] not in row["known_old_sha256"]
    return hashlib.sha256(wheel.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def previous(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Synthetic matching CLI, not a historical release."""
    work = tmp_path_factory.mktemp("issue767-old")
    source = _clean_source(work)
    project = source / "pyproject.toml"
    project.write_text(project.read_text().replace('version = "0.9.17"', 'version = "0.9.16"'))
    assets = source / "src/spec_dock/assets"
    inventory = assets / "static-inventory.json"
    data = json.loads(inventory.read_text())
    originals = {key: value[1] for key, value in ASSETS_767.items()}
    originals.update({key: value[1] for key, value in CHANGED.items()})
    for row in data["files"]:
        if row["path"] in originals:
            content = originals[row["path"]].read_bytes()
            (assets / row["source"]).write_bytes(content)
            row["sha256"] = hashlib.sha256(content).hexdigest()
            history = row["known_old_sha256"]
            row["known_old_sha256"] = history[: history.index(row["sha256"])]
    inventory.write_text(json.dumps(data))
    wheels = work / "wheels"
    subprocess.run(["uv", "build", "--wheel", "--out-dir", wheels], cwd=source, check=True, capture_output=True)
    venv = work / "venv"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", venv], check=True)
    (wheel,) = wheels.glob("*.whl")
    subprocess.run(["uv", "pip", "install", "--no-index", "--python", venv / "bin/python", wheel], check=True)
    return venv


@pytest.fixture
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    isolate_user_state(monkeypatch, tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PYTHONPATH", raising=False)
    monkeypatch.delenv("PYTHONHOME", raising=False)
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    trap = tmp_path / "gh"
    trap.write_text('#!/bin/sh\necho called >> "$HOME/requests"\nexit 81\n')
    trap.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    return tmp_path


def seed(base: Path, venv: Path, name: str) -> Path:
    root = uninitialized_worktree(base / name)
    configure(root)
    assert Console(venv, root)("installation", "init", str(root), "--yes")[0] == 0
    git(root, "add", "-A")
    git(root, "commit", "-qm", "installed")
    return root


def show(venv: Path, root: Path) -> dict[str, Any]:
    code, payload = Console(venv, root)("installation", "show")
    assert code == 0, payload
    result = payload["data"]["result"]
    assert result["target"] == str(root)
    return result


def counts(result: dict[str, Any]) -> Counter[str]:
    return Counter(row["classification"] for row in result["assets"])


def ledger(root: Path) -> list[dict[str, str]]:
    guide = (root / "spec-dock/docs/migration.md").read_text().split("#### 1. 凍結の台帳を確かめる")[1]
    return json.loads(guide.split("```json")[1].split("```")[0])


def observe(venv: Path, root: Path, reported: dict[Path, str]) -> tuple[int | None, dict[Path, Any]]:
    code, payload = Console(venv, root)("dashboard", "list")
    assert code == 0, payload
    listing = payload["data"]["result"]
    if listing["registry_error"]:
        return None, {}
    rows = listing["repositories"]
    roots = {Path(row["main_checkout"]): row["repository"] for row in rows}
    for main, repo in list(roots.items()):
        if main.is_dir():
            for line in git(main, "worktree", "list", "--porcelain").splitlines():
                if line.startswith("worktree "):
                    roots[Path(line.removeprefix("worktree "))] = repo
    roots.update(reported)
    table: dict[Path, Any] = {}
    for path, repo in roots.items():
        code, payload = Console(venv, path)("installation", "show")
        if code:
            table[path] = (repo, "unreadable", None, {})
            continue
        result = payload["data"]["result"]
        assert result["target"] == str(path) and result["package_version"] == "0.9.17"
        assert git(path, "branch", "--show-current") and git(path, "rev-parse", "HEAD")
        table[path] = (repo, result["relation"], result["reason"], dict(counts(result)))
    return len(rows), table


def test_survey(isolated: Path, installed: Path, previous: Path) -> None:
    assert wheel_id(installed, "0.9.17") != wheel_id(previous, "0.9.16")
    state = isolated / "state/spec-dock"
    current = seed(isolated, installed, "current")
    old = seed(isolated, previous, "old")
    other = clone(old, isolated / "other")
    linked = add_worktree(old, isolated / "linked", "feature")
    reported = clone(old, isolated / "reported")
    expected: dict[Path, Any] = {}
    for name, value, relation, reason, kind in [
        ("future", b"1.0.0\n", "package_older", None, "unknown"),
        ("invalid", b"?\n", "undetermined", "invalid", "unknown"),
        ("missing", None, "undetermined", "missing", "missing"),
        ("edited", b"local", "match", None, "unknown"),
    ]:
        path = clone(current, isolated / name)
        target = path / ("spec-dock/docs/README.md" if name == "edited" else MARKER)
        target.unlink()
        if value:
            target.write_bytes(value)
        expected[path] = ("github.com/example/" + name, relation, reason, {"current": 97, kind: 1})
    unknown = clone(current, isolated / "unknown")
    lost = isolated / "lost"
    expected[current] = (FROZEN, "match", None, {"current": 98})
    expected[unknown] = (None, "match", None, {"current": 98})
    expected[lost] = ("github.com/example/lost", "unreadable", None, {})
    for root in (old, other, linked, reported):
        expected[root] = (
            NORMAL if root == reported else PAUSED,
            "checkout_older",
            None,
            {"current": 89, "known-old": 9},
        )
    for root, (repo, *_) in expected.items():
        if root not in (linked, reported):
            register(state, repo, root / "catalog")
    shutil.rmtree(lost)
    dashboard = Console(installed, current)
    assert dashboard("dashboard", "hide", "example/frozen-app")[0] == 0
    assert any(
        row["hidden"] and row["repository"] == FROZEN
        for row in dashboard("dashboard", "list")[1]["data"]["result"]["repositories"]
    )
    registrations, table = observe(installed, current, {reported: NORMAL, old: PAUSED})
    assert table == expected
    assert (registrations, len({row[0] for row in table.values()} - {None}), len(table)) == (9, 8, 11)
    frozen = {r["repository"] for r in ledger(current)[:2]}
    older = {p for p, row in table.items() if row[1] == "checkout_older"}
    held = {p for p, row in table.items() if row[0] in frozen}
    unconfirmed = {p for p, row in table.items() if not row[0] or row[1] == "unreadable"}
    action = {p for p, row in table.items() if row[3] != {"current": 98}} - held - unconfirmed
    assert (len(older), len(held), len(held & older), len(action), len(unconfirmed)) == (4, 4, 3, 5, 2)
    (state / "canonical-registry.json").write_text("{")
    assert observe(installed, current, {}) == (None, {})
    assert not (isolated / "home/requests").exists()


def permission(repository: str, entries: list[dict[str, str]], decision: str | None, shared: bool) -> str:
    history = [item for item in entries if item["repository"] == repository]
    if not shared or not decision:
        return "unconfirmed"
    if not history:
        return "owner-checked" if decision == "never-frozen" else "unconfirmed"
    latest = history[-1]
    if not latest["owner"] or latest["decision"] != decision:
        return "unconfirmed"
    return "released-shared" if latest["state"] == "released" else "frozen"


def snapshot(root: Path) -> tuple[Any, ...]:
    files = {
        p.relative_to(root): (p.read_bytes(), p.stat().st_mode)
        for p in root.rglob("*")
        if ".git" not in p.relative_to(root).parts and p.is_file()
    }
    return git(root, "rev-parse", "HEAD"), git(root, "branch", "--show-current"), files


def test_freeze_boundaries(isolated: Path, installed: Path, previous: Path) -> None:
    current = seed(isolated, installed, "current")
    old = seed(isolated, previous, "old")
    entries = ledger(current)
    drill = Exercise()
    for root in (current, old):
        copies = (
            root,
            clone(root, isolated / (root.name + "-copy")),
            add_worktree(root, isolated / (root.name + "-linked"), "feature"),
        )
        before = [snapshot(p) for p in copies]
        # A previously authorized assignment does not survive a new freeze.
        for action in ("request", "assign"):
            assert drill.issue("before", root, action, PLAN, permission(PAUSED, [], "never-frozen", True))
        start = len(drill.events)
        for phase, rows, decision, shared in [
            ("frozen", entries[:2], entries[1]["decision"], True),
            ("unknown", [], None, True),
            ("conflict", entries, entries[1]["decision"], True),
            ("decision-only", entries[:2], entries[2]["decision"], True),
            ("unshared", entries, entries[2]["decision"], False),
        ]:
            for path in copies:
                assert show(installed, path)["relation"] == ("match" if root == current else "checkout_older")
                for argv in (
                    PLAN,
                    ("installation", "update", "--yes"),
                    ("installation", "uninstall", "--yes"),
                    ("branch", "create", "iss-3", "--dry-run"),
                    ("edit",),
                    ("git", "merge"),
                ):
                    for action in ("request", "assign", "execute"):
                        basis = permission(PAUSED, rows, decision, shared)
                        assert not drill.issue(phase, path, action, argv, basis)
        assert drill.events[start:] == []
        assert [snapshot(p) for p in copies] == before
        for action in ("request", "assign", "execute"):
            assert drill.issue("shared", root, action, PLAN, permission(PAUSED, entries, entries[2]["decision"], True))
        code, plan = Console(installed, root)(*PLAN)
        assert code == 0 and bool(plan["effects"]) == (root == old)
        assert [snapshot(p) for p in copies] == before
    drill.audit()
    assert Counter(e[2] for e in drill.events) == {"request": 4, "assign": 4, "execute": 2}
    assert not (isolated / "home/requests").exists()


def test_unfinished_worker(
    installed: Path, previous: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = chain_world(tmp_path, monkeypatch, capsys)
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    record = select_record(world, "iss-00003", 3)
    git(world.catalog, "add", "-A")
    git(world.catalog, "commit", "-qm", "save pending work")
    assert not git(world.catalog, "status", "--porcelain")
    (world.main / MARKER).write_bytes(b"0.9.16\n")
    before = record.read_bytes(), world.requests(), git(world.catalog, "rev-parse", "HEAD")
    candidate = Console(installed, world.main)
    drill = Exercise()
    finish = ("work", "finish", "iss-00003", "--yes")
    for action in ("request", "assign", "execute"):
        assert drill.issue("worker", world.main, action, finish, permission(NORMAL, [], "never-frozen", True))
    code, result = candidate(*finish)
    assert code == 3 and not result["effects"] and result["error"]["code"] == "SPEC_DOCK_VERSION_MISMATCH"
    assert before == (record.read_bytes(), world.requests(), git(world.catalog, "rev-parse", "HEAD"))

    def can_continue(cli: Path | None) -> bool:
        if not cli or show(cli, world.main)["relation"] != "match":
            return False
        code, active = Console(cli, world.main)("active", "show", "--offline")
        assert code == 0 and [w["code"] for w in active["warnings"]] == ["GITHUB_SNAPSHOT_STALE"], active
        return active["data"]["selection"]["scope_id"] == "iss-00003"

    assert not can_continue(None) and not can_continue(installed)
    assert world.run("scope", "show", "iss-00003")[0] == 0
    assert can_continue(previous)
    assert record.read_bytes() == before[0]
    drill.audit()
