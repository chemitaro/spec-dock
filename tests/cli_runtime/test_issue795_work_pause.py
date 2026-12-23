"""Pause an open Scope without finishing it or requesting a save."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.canonical_repo import git
from tests.support.canonical_writes import WriteWorld

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.canonical_sync import FakeScheduler

MARK = "spec-dock:in-progress"


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> WriteWorld:
    world = WriteWorld.create(tmp_path, monkeypatch, capsys)
    world.scope("initiative", 1)
    world.scope("epic", 2, parent=1)
    world.scope("issue", 3, parent=2)
    return world


@pytest.mark.parametrize(("scope", "number"), [("init-00001", 1), ("epic-00002", 2), ("iss-00003", 3)])
@pytest.mark.parametrize("selected", [True, False])
@pytest.mark.parametrize("marked", [True, False])
def test_pause(
    world: WriteWorld, scope: str, number: int, selected: bool, marked: bool, periodic_jobs: dict[str, FakeScheduler]
) -> None:
    calls = {kind: list(job.calls) for kind, job in periodic_jobs.items()}
    if selected:
        world.select(scope, number)
    fake = world.fake()
    other = 3 if number != 3 else 2
    fake.issue(other).labels.append(MARK)
    issue = fake.issue(number)
    issue.labels.append("keep")
    issue.assignees.append("owner")
    labels = list(issue.labels)
    if marked:
        issue.labels.append(MARK)
    world.gh.save(fake)
    design = world.find(scope) / "design.md"
    design.write_text("unsaved")
    head = git(world.main, "rev-parse", "HEAD")
    branch = git(world.main, "branch", "--show-current")
    args = ("work", "pause", scope.upper())
    for dry in (True, False):
        code, result = world.run(*args, "--dry-run" if dry else "--yes")
        assert code == 0, result
        assert result["schema_version"] == "specdock.cli/v2" and result["command"] == "work pause"
        assert result["data"] == {"kind": "work-pause", "scope_id": scope}
        changed = "planned" if dry else "succeeded"
        assert result["status"] == (changed if dry or selected or marked else "unchanged")
        effects = {item["kind"]: item["status"] for item in result["effects"]}
        assert effects["github.issue.label"] == (changed if marked else "unchanged")
        assert effects["selection.clear"] == (changed if selected else "unchanged")
        assert bool(list((world.main / "spec-dock/.agent/work-target").glob("target-*.json"))) == (selected and dry)
        assert bool(world.writes()) == (marked and not dry)
        assert (MARK in world.fake().issue(number).labels) == (marked and dry)
    assert world.write(*args)[1]["status"] == "unchanged"
    assert len(world.writes()) == int(marked)
    assert calls == {kind: job.calls for kind, job in periodic_jobs.items()}
    assert world.fake().issue(other) == fake.issue(other)
    after = world.fake().issue(number)
    assert (after.state, after.labels, after.assignees) == ("open", labels, ["owner"])
    assert design.read_text() == "unsaved" and not world.changesets()
    assert git(world.main, "rev-parse", "HEAD") == head
    assert git(world.main, "branch", "--show-current") == branch


def _states(world: WriteWorld) -> dict[str, str]:
    from spec_dock.runtime.domain.dashboard_model import build_model
    from spec_dock.runtime.infra.github_snapshot import SnapshotStore
    from spec_dock.runtime.infra.github_structure import GithubRepository
    from spec_dock.runtime.infra.state_root import resolve_state_root
    from tests.support.canonical_scopes import REPOSITORY

    snapshot, _ = SnapshotStore(resolve_state_root(), GithubRepository.parse(REPOSITORY)).load()
    assert snapshot
    return {key: item.state for key, item in build_model(snapshot, now=world.clock.now()).scopes.items()}


def test_resume_after_clear(world: WriteWorld) -> None:
    for role in ("initiative", "epic", "issue"):
        (world.main / "spec-dock/system/active-none" / role).mkdir(parents=True)
    link = world.main / "spec-dock/active/issue"
    assert world.run("work", "start", "iss-3", "--base", "HEAD")[0] == 0
    assert link.resolve() == world.find("iss-00003").resolve()
    writes = world.writes()
    assert world.write("active", "clear", "--all")[0] == 0
    assert world.writes() == writes and MARK in world.fake().issue(3).labels
    assert str(link.readlink()) == "../system/active-none/issue"
    assert _states(world)["iss-00003"] == "doing"
    assert world.write("work", "pause", "iss-3")[0] == 0
    assert world.run("active", "show")[1]["data"]["selection"]["status"] == "empty"
    assert not world.run("scope", "show", "iss-3")[1]["data"]["result"]["scope"]["in_progress"]
    assert _states(world)["iss-00003"] == "ready"
    assert world.run("work", "start", "iss-3", "--branch", "iss-00003")[0] == 0
    assert world.run("active", "show")[1]["data"]["selection"]["scope_id"] == "iss-00003"
    assert world.run("scope", "show", "iss-3")[1]["data"]["result"]["scope"]["in_progress"]
    assert MARK in world.fake().issue(3).labels and link.resolve() == world.find("iss-00003").resolve()
    assert _states(world)["iss-00003"] == "doing"
    assert world.write("work", "pause", "iss-3")[0] == 0
    assert str(link.readlink()) == "../system/active-none/issue"


def test_blocked_leaf_and_busy_parent(world: WriteWorld) -> None:
    world.scope("issue", 4, parent=2)
    fake = world.fake()
    fake.block(3, by=4)
    for number in (3, 4):
        fake.issue(number).labels.append(MARK)
    world.gh.save(fake)
    assert world.write("work", "pause", "iss-3")[0] == 0
    states = _states(world)
    assert states["iss-00003"] == "blocked"
    assert states["epic-00002"] == states["iss-00004"] == "doing"
    assert world.fake().issue(3).blocked_by == fake.issue(3).blocked_by


def test_refusals(world: WriteWorld) -> None:
    world.edit(lambda fake: fake.issue(3).labels.append(MARK))
    for args in (
        ("@current", "--yes"),
        ("gh:example/repo#3", "--yes"),
        ("iss-3",),
        ("iss-3", "--offline", "--yes"),
        ("iss-3", "--expect-current", "epic-2", "--yes"),
        ("iss-3", "--expect-backend", "local", "--yes"),
    ):
        code, result = world.run("work", "pause", *args)
        assert (code, result["status"]) == (3, "failed"), result
    assert world.run("work", "pause")[0] == 2
    world.select("epic-00002", 2)
    assert world.write("work", "pause", "iss-3")[0] == 3
    assert world.run("work", "pause", "init-1", "--dry-run")[0] == 3
    assert world.run("active", "show")[1]["data"]["selection"]["scope_id"] == "epic-00002"
    assert not world.writes()


@pytest.mark.parametrize("case", ["closed", "corrupt", "other", "version", "kind"])
def test_guard(world: WriteWorld, case: str) -> None:
    from tests.support.canonical_repo import add_worktree

    world.edit(lambda fake: fake.issue(3).labels.append(MARK))
    if case == "closed":
        world.edit(lambda fake: setattr(fake.issue(3), "state", "closed"))
    elif case == "other":
        other = add_worktree(world.main, world.tmp_path / "other", "other")
        world.select("iss-00003", 3, checkout=other)
    elif case == "corrupt":
        world.select("iss-00003", 3)
        next((world.main / "spec-dock/.agent/work-target").glob("target-*.json")).write_text("{")
    elif case == "version":
        (world.main / "spec-dock/system/spec-dock-version").write_text("0.0.1\n")
    else:
        world.edit(lambda fake: setattr(fake.issue(3), "labels", [*fake.issue(2).labels, MARK]))
    code, result = world.write("work", "pause", "iss-3")
    assert (code, result["status"]) == (3, "failed"), result
    assert not world.writes() and MARK in world.fake().issue(3).labels


@pytest.mark.parametrize(("lost", "exit_code", "status"), [(False, 5, "failed"), (True, 6, "unknown")])
def test_failed_delete(world: WriteWorld, lost: bool, exit_code: int, status: str) -> None:
    world.select("iss-00003", 3)
    world.edit(lambda fake: fake.issue(3).labels.append(MARK))
    world.edit(lambda fake: fake.inject(method="DELETE", timeout=lost, status=None if lost else 403))
    code, result = world.write("work", "pause", "iss-3")
    assert code == exit_code, result
    assert result["effects"][0]["status"] == status and result["recovery"]["instructions"]
    if lost:
        assert result["effects"][1]["status"] == "not_attempted"
    assert world.run("active", "show")[1]["data"]["selection"]["scope_id"] == "iss-00003"


def test_unreadable_delete_response(world: WriteWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.infra.github_structure import GithubStructureClient

    world.select("iss-00003", 3)
    world.edit(lambda fake: fake.issue(3).labels.append(MARK))
    remove_label = GithubStructureClient.remove_label

    def truncated_response(client, number, name):
        remove_label(client, number, name)
        b"\xe3".decode("utf-8")

    monkeypatch.setattr(GithubStructureClient, "remove_label", truncated_response)
    code, result = world.write("work", "pause", "iss-3")
    assert (code, result["status"]) == (6, "partial"), result
    assert [effect["status"] for effect in result["effects"]] == ["unknown", "not_attempted"]
    assert result["recovery"]["instructions"]
    assert len(world.writes()) == 1 and MARK not in world.fake().issue(3).labels
    assert world.run("active", "show")[1]["data"]["selection"]["scope_id"] == "iss-00003"


@pytest.mark.parametrize("case", ["before", "after", "skipped", "missing", "memory", "denied", "link"])
def test_races_and_incomplete_effects(world: WriteWorld, monkeypatch: pytest.MonkeyPatch, case: str) -> None:
    from spec_dock.runtime.infra.github_snapshot import Reflection, StructureSnapshotService
    from spec_dock.runtime.infra.github_structure import GithubStructureClient
    from spec_dock.runtime.infra.work_target_store import WorkTargetStore

    world.select("iss-00003", 3)
    world.edit(lambda fake: fake.issue(3).labels.append(MARK))
    directory = world.main / "spec-dock/.agent/work-target"
    if case in ("before", "after"):
        get_issue = GithubStructureClient.get_issue

        def replace_record(client, number):
            issue = get_issue(client, number)
            if (MARK in issue.labels) == (case == "before"):
                next(directory.glob("target-*.json")).unlink()
                world.select("epic-00002", 2)
            return issue

        monkeypatch.setattr(GithubStructureClient, "get_issue", replace_record)
    elif case in ("skipped", "missing"):

        def fail_reflection(service, changes, *, command):
            return Reflection(service.store.load()[0], tuple(changes)) if case == "skipped" else Reflection(None, ())

        monkeypatch.setattr(StructureSnapshotService, "reflect_writes", fail_reflection)
    elif case == "memory":
        from spec_dock.runtime.infra import github_snapshot

        write_json = github_snapshot._write_json

        def disk_full(descriptor, name, data):
            if name == github_snapshot.SNAPSHOT_FILE and MARK not in world.fake().issue(3).labels:
                raise OSError("disk full")
            write_json(descriptor, name, data)

        monkeypatch.setattr(github_snapshot, "_write_json", disk_full)
    elif case == "denied":

        def deny(store, handle):
            raise PermissionError("cannot clear")

        monkeypatch.setattr(WorkTargetStore, "remove_observed", deny)
    else:
        link = world.main / "spec-dock/active/issue"
        link.parent.mkdir(exist_ok=True)
        link.write_text("occupied")
    code, result = world.write("work", "pause", "iss-3")
    if case == "link":
        assert code == 0 and any(w["code"] == "ACTIVE_LINK_NOT_UPDATED" for w in result["warnings"])
        assert link.read_text() == "occupied"
        return
    assert result["recovery"]["instructions"]
    if case == "before":
        assert code == 3 and not world.writes()
    else:
        assert (code, result["status"]) == (6, "partial"), result
        assert [e["status"] for e in result["effects"]] == [
            "succeeded",
            "failed" if case == "denied" else "not_attempted",
        ]
        assert MARK not in world.fake().issue(3).labels
    expected = "epic-00002" if case in ("before", "after") else "iss-00003"
    assert world.run("active", "show")[1]["data"]["selection"]["scope_id"] == expected


def test_text_and_help(world: WriteWorld, capsys: pytest.CaptureFixture[str]) -> None:
    from spec_dock.cli import main

    assert main(["help", "work", "pause"]) == 0
    help_text = " ".join(capsys.readouterr().out.split())
    for term in ("active clear", "work finish", "another PC", "work start ID --branch", "scope show", "active show"):
        assert term in help_text
    assert main(["--project", str(world.main), "work", "pause", "iss-3", "--yes"]) == 0
    text = capsys.readouterr().out
    assert "scope_id=iss-00003" in text and "unchanged" in text


def test_new_selection_before_link_write(world: WriteWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.infra.start_lock import StartLock

    for role in ("initiative", "epic", "issue"):
        (world.main / "spec-dock/system/active-none" / role).mkdir(parents=True)
    world.select("iss-00003", 3)
    assert world.write("active", "set", "iss-3")[0] == 0
    enter = StartLock.__enter__

    def new_selection(lock: StartLock) -> StartLock:
        if not list((world.main / "spec-dock/.agent/work-target").glob("target-*.json")):
            world.select("epic-00002", 2)
        return enter(lock)

    monkeypatch.setattr(StartLock, "__enter__", new_selection)
    assert world.write("work", "pause", "iss-3")[0] == 0
    assert (world.main / "spec-dock/active/epic").resolve() == world.find("epic-00002").resolve()
    assert world.run("active", "show")[1]["data"]["selection"]["scope_id"] == "epic-00002"


def test_other_worktree_acquires_target_during_live_read(world: WriteWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.infra.github_structure import GithubStructureClient
    from tests.support.canonical_repo import add_worktree

    other = add_worktree(world.main, world.tmp_path / "other", "other")
    world.edit(lambda fake: fake.issue(3).labels.append(MARK))
    get_issue = GithubStructureClient.get_issue

    def acquire(client, number):
        issue = get_issue(client, number)
        if MARK in issue.labels:
            world.select("iss-00003", 3, checkout=other)
        return issue

    monkeypatch.setattr(GithubStructureClient, "get_issue", acquire)
    code, result = world.write("work", "pause", "iss-3")
    assert code == 3 and not world.writes(), result
    assert MARK in world.fake().issue(3).labels


@pytest.mark.parametrize("location", ["unrelated", "same", "current"])
def test_pause_with_old_device(world: WriteWorld, location: str) -> None:
    import json

    from tests.support.canonical_repo import add_worktree
    from tests.support.legacy_contracts_g1 import records

    checkout = world.main if location == "current" else add_worktree(world.main, world.tmp_path / "old", "old")
    number = 4 if location == "unrelated" else 3
    world.scope("issue", 4, parent=2)
    world.select(f"iss-{number:05d}", number, checkout=checkout)
    (path,) = records(checkout)
    data = json.loads(path.read_bytes())
    data["clone_identity"]["device"] = "999999"
    path.write_text(json.dumps(data))
    before = path.read_bytes()
    fake = world.fake()
    fake.issue(3).labels.append(MARK)
    world.gh.save(fake)

    code, result = world.run("work", "pause", "iss-3", "--yes")
    assert (code == 0) == (location == "unrelated"), result
    assert (MARK in world.fake().issue(3).labels) == (location != "unrelated")
    assert path.read_bytes() == before


def test_pause_allows_sibling_commit(world: WriteWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application import canonical_pause
    from tests.support.canonical_repo import add_worktree

    world.select("iss-00003", 3)
    peer = add_worktree(world.main, tmp_path / "peer", "peer")
    observe = canonical_pause.canonical_worktree_rows

    def observe_then_commit(*args, **kwargs):
        rows = observe(*args, **kwargs)
        git(peer, "commit", "--allow-empty", "-qm", "advance")
        return rows

    monkeypatch.setattr(canonical_pause, "canonical_worktree_rows", observe_then_commit)
    code, payload = world.write("work", "pause", "iss-3")
    assert code == 0, payload
