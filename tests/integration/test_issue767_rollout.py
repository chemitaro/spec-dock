"""iss-00767: operator decisions in disposable repositories. No new CLI policy."""

from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock import __version__
from tests.integration.test_cue_schema_wheel import _clean_source
from tests.integration.test_issue413_assets import uninitialized_worktree
from tests.integration.test_issue748_distribution import Console, installed as installed
from tests.integration.test_issue756_release_0_9_17 import CHANGED
from tests.support.canonical_repo import add_worktree, clone, configure, git, isolate_user_state
from tests.support.dashboard_site import register, sample, write_snapshot
from tests.support.legacy_contracts_g1 import chain_world, select_record
from tests.unit.infra.test_issue767_docs import ASSETS_767

if TYPE_CHECKING:
    from collections.abc import Iterator

MARKER = "spec-dock/system/spec-dock-version"
NORMAL = "github.com/example/repo"
FROZEN = "github.com/example/frozen-app"
PAUSED = "github.com/example/paused-tool"
PLAN = ("installation", "update", "--dry-run")
STATIC_FILES = 101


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


@contextmanager
def prohibited(drill: Exercise, phase: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Independently observe every launch during a hold, even if the CLI rejects it."""
    start = len(drill.events)
    launch = subprocess.Popen

    def record(args: Any, *rest: Any, **kwargs: Any) -> Any:
        argv = tuple(map(str, args))
        if argv[1:2] == ("--project",) and Path(argv[0]).name == "spec-dock":
            root = Path(argv[2])
            if argv[3:] != ("installation", "show", "--json"):
                drill.events.append((phase, root, "execute", argv, "on-hold"))
        else:
            drill.events.append((phase, Path(kwargs.get("cwd") or Path.cwd()), "execute", argv, "on-hold"))
        return launch(args, *rest, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(subprocess, "Popen", record)
        yield
    if drill.events[start:]:
        raise AssertionError(f"{phase}: prohibited {drill.events[start][2]} {drill.events[start:]}")


@pytest.mark.parametrize("action", ["request", "assign", "execute"])
def test_detect_stale_approval(tmp_path: Path, action: str, monkeypatch: pytest.MonkeyPatch) -> None:
    drill = Exercise()
    with pytest.raises(AssertionError, match=action), prohibited(drill, "frozen", monkeypatch):
        assert drill.issue("before", tmp_path, action, PLAN, "owner-checked")


def test_detect_unreported_console(isolated: Path, installed: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = seed(isolated, installed, "frozen")
    drill = Exercise()
    for argv in (PLAN, ("branch", "create", "iss-3", "--dry-run")):
        with pytest.raises(AssertionError, match="execute"), prohibited(drill, "frozen", monkeypatch):
            code, _ = Console(installed, root)(*argv)
        assert (code == 0) == (argv == PLAN)
        assert drill.events[-1][1] == root and drill.events[-1][3][3:-1] == argv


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
    project.write_text(project.read_text().replace(f'version = "{__version__}"', 'version = "0.9.16"'))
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
        assert result["target"] == str(path) and result["package_version"] == __version__
        assert git(path, "branch", "--show-current") and git(path, "rev-parse", "HEAD")
        table[path] = (repo, result["relation"], result["reason"], dict(counts(result)))
    return len(rows), table


def classify(
    table: dict[Path, Any], entries: list[dict[str, str]], approvals: dict[str, tuple[str, bool]]
) -> tuple[set[Path], set[Path], set[Path]]:
    held, unconfirmed, action = set(), set(), set()
    for path, (repo, relation, _, assets) in table.items():
        decision, shared = approvals.get(repo, (None, False))
        basis = permission(repo, entries, decision, shared)
        if basis == "frozen":
            held.add(path)
        if not repo or relation == "unreadable" or basis == "unconfirmed":
            unconfirmed.add(path)
        elif basis in {"owner-checked", "released-shared"} and (
            relation != "match" or assets != {"current": STATIC_FILES}
        ):
            action.add(path)
    return held, unconfirmed, action


def test_survey(isolated: Path, installed: Path, previous: Path) -> None:
    assert wheel_id(installed, __version__) != wheel_id(previous, "0.9.16")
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
        expected[path] = ("github.com/example/" + name, relation, reason, {"current": STATIC_FILES - 1, kind: 1})
    unknown = clone(current, isolated / "unknown")
    lost = isolated / "lost"
    expected[current] = (FROZEN, "match", None, {"current": STATIC_FILES})
    expected[unknown] = (None, "match", None, {"current": STATIC_FILES})
    expected[lost] = ("github.com/example/lost", "unreadable", None, {})
    for root in (old, other, linked, reported):
        expected[root] = (
            NORMAL if root == reported else PAUSED,
            "checkout_older",
            None,
            {"current": STATIC_FILES - 9, "known-old": 9},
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
    entries = ledger(current)[:2]
    approvals = {r["repository"]: (r["decision"], True) for r in entries}
    approvals.update({
        NORMAL: ("never-frozen", True),
        "github.com/example/future": ("never-frozen", True),
        "github.com/example/invalid": ("never-frozen", True),
        "github.com/example/missing": ("never-frozen", True),
        "github.com/example/edited": ("never-frozen", True),
    })
    older = {p for p, row in table.items() if row[1] == "checkout_older"}
    held, unconfirmed, action = classify(table, entries, approvals)
    assert (len(older), len(held), len(held & older), len(action), len(unconfirmed)) == (4, 4, 3, 5, 2)
    assert action == {reported, *(isolated / name for name in ("future", "invalid", "missing", "edited"))}
    assert held == {current, old, other, linked}
    assert unconfirmed == {unknown, lost}
    del approvals[NORMAL]
    approvals["github.com/example/edited"] = ("never-frozen", False)
    approvals["github.com/example/future"] = ("conflict", True)
    held, unconfirmed, action = classify(table, entries, approvals)
    assert held == {current, old, other, linked}
    assert action == {isolated / "invalid", isolated / "missing"}
    assert unconfirmed == {unknown, lost, reported, isolated / "edited", isolated / "future"}
    (state / "canonical-registry.json").write_text("{")
    assert observe(installed, current, {}) == (None, {})
    assert not (isolated / "home/requests").exists()


def permission(repository: str, entries: list[dict[str, str]], decision: str | None, shared: bool) -> str:
    history = [item for item in entries if item["repository"] == repository]
    if not shared:
        return "unconfirmed"
    if not history:
        return "owner-checked" if decision in (None, "never-frozen") else "unconfirmed"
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


def test_freeze_boundaries(isolated: Path, installed: Path, previous: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    current = seed(isolated, installed, "current")
    old = seed(isolated, previous, "old")
    entries = ledger(current)
    assert permission(PAUSED, entries[:1], None, True) == "owner-checked"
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
            assert drill.issue("before", root, action, PLAN, permission(PAUSED, [], None, True))
        start = len(drill.events)
        for phase, rows, decision, shared in [
            ("frozen", entries[:2], entries[1]["decision"], True),
            ("unverified-absence", [], None, False),
            ("missing-evidence", entries, None, True),
            ("conflict", entries, entries[1]["decision"], True),
            ("decision-only", entries[:2], entries[2]["decision"], True),
            ("unshared", entries, entries[2]["decision"], False),
        ]:
            with prohibited(drill, phase, monkeypatch):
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


def verify_sample(root: Path, available: dict[str, Path], expected: Path, scratch: Path) -> str:
    from tests.integration.test_issue434_workflow_sample import _run_step, _step_commands

    commands = _step_commands()
    scratch.mkdir()
    stub = scratch / "pipx"
    record = scratch / "request"
    stub.write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > "{record}"\n')
    if not available:
        with stub.open("a") as script:
            script.write("exit 1\n")
    stub.chmod(0o755)
    path = f"{scratch}:/usr/bin:/bin"
    install = _run_step(commands["Install SpecDock"], root, path)
    action, spec = record.read_text().splitlines()
    tag = "v" + (root / MARKER).read_text().strip()
    assert action == "install" and spec == f"spec-dock @ git+https://github.com/chemitaro/spec-dock@{tag}"
    cli = available.get(tag)
    if cli is None:
        assert install.returncode == 1
        return "unavailable"
    assert install.returncode == 0
    if (
        next((cli.parent / "wheels").glob("*.whl")).read_bytes()
        != next((expected.parent / "wheels").glob("*.whl")).read_bytes()
    ):
        return "hold"
    result = _run_step(commands["Check"], root, f"{cli}/bin:{path}")
    assert result.returncode == 0, result.stdout
    payload = json.loads(result.stdout)
    data = payload["data"]["result"]
    assert data["commit"] == git(root, "rev-parse", "HEAD")
    assert data["valid"] and not payload["warnings"] and data["package_version"] == tag[1:]
    return data["commit"]


def test_wrong_tag(isolated: Path, installed: Path, previous: Path) -> None:
    root = seed(isolated, installed, "candidate")
    assert verify_sample(root, {}, installed, isolated / "absent") == "unavailable"
    assert verify_sample(root, {f"v{__version__}": previous}, installed, isolated / "wrong") == "hold"


def external(
    venv: Path, cwd: Path, root: Path, argv: tuple[str, ...], *, shim: bool, as_json: bool = True
) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PATH=f"{venv}/bin:{os.environ['PATH']}", CI="true")
    entry = cwd / "spec-dock/scripts/spec-dock" if shim else venv / "bin/spec-dock"
    return subprocess.run(
        [entry, "--project", root, *argv, *(["--json"] if as_json else [])],
        env=env,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def envelope(proc: subprocess.CompletedProcess[str], code: int) -> dict[str, Any]:
    assert proc.returncode == code and not proc.stderr, (proc.stdout[:1200], proc.stderr)
    payload = json.loads(proc.stdout)
    assert payload["schema_version"] == "specdock.cli/v2" and payload["exit_code"] == code
    return payload


def authorize(drill: Exercise, phase: str, root: Path, argv: tuple[str, ...], basis: str) -> None:
    for action in ("request", "assign", "execute"):
        assert drill.issue(phase, root, action, argv, basis)


def test_explicit_root_and_refusals(isolated: Path, installed: Path) -> None:
    base = seed(isolated, installed, "base")
    remote = clone(base, isolated / "origin.git", "--bare")
    cwd = clone(remote, isolated / "cwd")
    root = clone(remote, isolated / "target")
    for checkout in (cwd, root):
        code, linked = Console(installed, checkout)("canonical", "link", "--no-schedule")
        assert code == 0, linked
        git(checkout, "remote", "set-url", "origin", f"https://{NORMAL}.git")
    write_snapshot(
        isolated / "state/spec-dock",
        sample(NORMAL),
    )
    hook = root / ".git/hooks/post-checkout"
    hook.write_text('#!/bin/sh\ntouch "$HOME/hook"\n')
    hook.chmod(0o755)
    drill = Exercise()
    basis = permission(NORMAL, [], "never-frozen", True)
    read = ("active", "show", "--offline")
    finish = ("work", "finish", "iss-00003", "--yes")
    argv: tuple[str, ...]
    for version, relation, reason, next_step in [
        ("0.9.16", "checkout_older", None, "installation update"),
        ("1.0.0", "package_older", None, "wheel"),
        ("?", "undetermined", "invalid", "installation show"),
    ]:
        (root / MARKER).write_text(version + "\n")
        before = snapshot(root), snapshot(cwd), git(root, "show-ref")
        warning = "SPEC_DOCK_VERSION_UNVERIFIED" if reason else "SPEC_DOCK_VERSION_MISMATCH"
        for shim in (False, True):
            ok = envelope(external(installed, root, cwd, read, shim=shim), 0)
            assert [w["code"] for w in ok["warnings"]] == ["GITHUB_SNAPSHOT_STALE"]
            result = envelope(external(installed, cwd, root, read, shim=shim), 0)
            assert [w for w in result["warnings"] if w["code"] != warning] == ok["warnings"]
            (notice,) = [w for w in result["warnings"] if w["code"] == warning]
            assert notice["code"] == warning and result["data"] == ok["data"]
            assert notice["details"]["target"] == str(root)
            assert notice["details"]["relation"] == relation and notice["details"]["reason"] == reason
            assert next_step in notice["details"]["next_step"]
            human = external(installed, cwd, root, read, shim=shim, as_json=False)
            assert human.returncode == 0 and human.stderr.count(warning) == 1
            assert notice["message"] in human.stderr
            for argv in (finish, (*finish, "--dry-run")):
                authorize(drill, version, root, argv, basis)
                stopped = envelope(external(installed, cwd, root, argv, shim=shim), 3)
                assert stopped["status"] == "failed" and not stopped["effects"]
                assert stopped["error"]["code"] == warning and stopped["error"]["details"]["target"] == str(root)
                assert stopped["error"]["details"]["relation"] == relation and stopped["recovery"]
            authorize(drill, version, root, finish, basis)
            text_stop = external(installed, cwd, root, finish, shim=shim, as_json=False)
            assert text_stop.returncode == 3 and text_stop.stderr.count(warning) == 1
            assert stopped["error"]["message"] in text_stop.stderr
        if relation == "package_older":
            for argv in (PLAN, ("installation", "update", "--yes", "--backup-dir", str(isolated / "reverse"))):
                authorize(drill, version, root, argv, basis)
                refused = envelope(external(installed, cwd, root, argv, shim=True), 3)
                assert refused["error"]["details"]["relation"] == relation and not refused["effects"]
            assert not (isolated / "reverse").exists()
        assert before == (snapshot(root), snapshot(cwd), git(root, "show-ref"))
    (root / MARKER).write_bytes(b"0.9.16\n")
    for case in ("backup", "edit"):
        backup = root / "inside" if case == "backup" else isolated / "external"
        if case == "edit":
            (root / "spec-dock/docs/README.md").write_bytes(b"private edit")
        before = snapshot(root)
        argv = ("installation", "update", "--yes", "--backup-dir", str(backup))
        authorize(drill, case, root, argv, basis)
        refused = envelope(external(installed, cwd, root, argv, shim=False), 3)
        assert not refused["effects"] and not backup.exists() and before == snapshot(root)
    assert not (isolated / "home/hook").exists() and not (isolated / "home/requests").exists()
    drill.audit()


def resume(root: Path, venv: Path, version: str, drill: Exercise, basis: str) -> None:
    env = dict(os.environ, PATH=f"{venv}/bin:{os.environ['PATH']}")
    assert shutil.which("spec-dock", path=env["PATH"]) == str(venv / "bin/spec-dock")
    for command in ("spec-dock", "./spec-dock/scripts/spec-dock"):
        output = subprocess.check_output([command, "--version", "--json"], cwd=root, env=env)
        assert json.loads(output)["data"]["version"] == version
    data = show(venv, root)
    assert data["relation"] == "match" and data["version_file"] == data["package_version"] == version
    assert counts(data) == {"current": STATIC_FILES}
    authorize(drill, version, root, PLAN, basis)
    plan = envelope(external(venv, root, root, PLAN, shim=True), 0)
    assert plan["status"] == "planned" and not plan["effects"]
    for key in ("planned_paths", "planned_retired_paths"):
        assert not plan["data"]["result"].get(key)
    read = envelope(external(venv, root, root, ("active", "show", "--offline"), shim=True), 0)
    assert [w["code"] for w in read["warnings"]] == ["GITHUB_SNAPSHOT_STALE"]
    create = ("branch", "create", "iss-00003", "--base", "HEAD", "--dry-run")
    authorize(drill, version, root, create, basis)
    result = envelope(external(venv, root, root, create, shim=True), 0)
    assert result["status"] == "planned" and result["data"]["result"]["can_apply"]
    assert not git(root, "branch", "--list", "iss-00003")


@pytest.mark.parametrize("repository", [NORMAL, PAUSED])
def test_delivery_and_revert(
    isolated: Path, installed: Path, previous: Path, repository: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.support.fake_github import FakeGithub, install_fake_gh

    candidate = seed(isolated, installed, "guide")
    entries = ledger(candidate)
    decision = entries[-1]["decision"] if repository == PAUSED else "never-frozen"
    basis = permission(repository, entries, decision, True)
    assert basis == ("released-shared" if repository == PAUSED else "owner-checked")
    drill = Exercise()
    source = seed(isolated, previous, "source")
    remote = clone(source, isolated / "origin.git", "--bare")
    main = clone(remote, isolated / "main")
    other = clone(remote, isolated / "other")
    frozen = clone(remote, isolated / "frozen")
    code, link = Console(previous, main)("canonical", "link", "--no-schedule")
    assert code == 0, link
    git(main, "remote", "set-url", "origin", f"https://{repository}.git")
    fake = FakeGithub(repository.split("/", 1)[1])
    for kind, number, parent in (("initiative", 1, None), ("epic", 2, 1), ("issue", 3, 2)):
        fake.scope(kind, number=number, parent=parent, title="Rollout")
        (main / "spec-dock/.canonical/00000-00999" / f"{kind[:3] if kind == 'issue' else kind[:4]}-{number:05}").mkdir(
            parents=True
        )
    install_fake_gh(isolated, monkeypatch, fake)
    assert Console(previous, main)("scope", "show", "iss-00003")[0] == 0
    update = add_worktree(main, isolated / "update", "upgrade")
    before = snapshot(main)
    untouched = snapshot(other), snapshot(frozen)
    changes = set(CHANGED) | set(ASSETS_767)
    shown = show(installed, update)
    assert shown["relation"] == "checkout_older" and shown["version_file"] == "0.9.16"
    assert counts(shown) == {"known-old": 9, "current": STATIC_FILES - 9}
    assert {r["path"] for r in shown["assets"] if r["classification"] == "known-old"} == changes
    saved = {name: ((update / name).read_bytes(), (update / name).stat().st_mode) for name in changes}
    backup = isolated / "preserved"
    args = ("installation", "update", "--target", str(update))
    steps = []
    for flags in (("--dry-run",), ("--backup-dir", str(backup), "--yes")):
        assert permission(repository, entries, decision, True) == basis
        authorize(drill, "upgrade", update, (*args, *flags), basis)
        result = envelope(external(installed, main, update, (*args, *flags), shim=False), 0)
        steps.append([effect["target"] for effect in result["effects"][1:]])
        assert steps[-1][-1] == MARKER and set(steps[-1]) == changes
        if "--dry-run" in flags:
            assert result["status"] == "planned" and not backup.exists()
            assert not git(update, "status", "--porcelain")
        else:
            data = result["data"]["result"]
            assert data["backup_verified"] and data["restore_verified"] and not data["retired_paths"]
    assert steps[0] == steps[1]
    for name, original in saved.items():
        path = backup / "static" / name
        assert (path.read_bytes(), path.stat().st_mode) == original
    assert set(git(update, "diff", "--name-only").splitlines()) == changes
    tags = {f"v{__version__}": installed, "v0.9.16": previous}
    print(repository, "wheel", wheel_id(installed, __version__), wheel_id(previous, "0.9.16"))
    for phase, cli, version in (("forward", installed, __version__), ("rollback", previous, "0.9.16")):
        assert permission(repository, entries, decision, True) == basis
        commands = (
            [("add", "--", *sorted(changes)), ("commit", "-qm", "upgrade")]
            if phase == "forward"
            else [("revert", "--no-edit", "HEAD")]
        )
        prior = snapshot(main)
        for command in commands:
            authorize(drill, phase, update, ("git", *command), basis)
            git(update, *command)
        assert set(git(update, "diff", "--name-only", "HEAD^", "HEAD").splitlines()) == changes
        checked = verify_sample(update, tags, cli, isolated / phase)
        assert checked == git(update, "rev-parse", "HEAD")
        print(phase, checked, "exit 0")
        assert snapshot(main) == prior
        if phase == "forward":
            assert prior == before
        merge = ("merge", "--ff-only", checked)
        authorize(drill, phase, main, ("git", *merge), basis)
        git(main, *merge)
        assert git(main, "rev-parse", "HEAD") == checked
        resume(main, cli, version, drill, basis)
        for held in (other, frozen):
            code, observed = Console(installed, held)("installation", "show")
            assert code == 0 and [w["code"] for w in observed["warnings"]] == ["SPEC_DOCK_VERSION_MISMATCH"]
        assert untouched == (snapshot(other), snapshot(frozen))
    assert git(main, "rev-parse", "HEAD^{tree}") == git(main, "rev-parse", f"{before[0]}^{{tree}}")
    assert not git(main, "status", "--porcelain")
    assert not git(update, "status", "--porcelain")
    assert snapshot(main)[1] == before[1]
    assert not (main / "spec-dock/.agent/work-target").exists()
    for name, original in saved.items():
        path = main / name
        assert (path.read_bytes(), path.stat().st_mode) == original
    assert counts(show(installed, main)) == {"known-old": 9, "current": STATIC_FILES - 9}
    drill.audit()
    assert {event[1] for event in drill.events} == {main, update}
    assert Counter(event[2] for event in drill.events) == {"request": 11, "assign": 11, "execute": 11}
