"""Structure snapshot store and freshness levels, with an injected clock and the shared fake GitHub."""

from __future__ import annotations

import fcntl
import json
import os
import stat
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock.runtime.infra.github_snapshot import (
    SnapshotStore,
    StructureSnapshotService,
    clear_memory,
    ensure_fresh,
)
from spec_dock.runtime.infra.github_structure import (
    GithubApi,
    GithubRepository,
    GithubStructureClient,
    GithubStructureError,
)
from spec_dock.runtime.infra.state_root import resolve_state_root
from tests.support.fake_github import FakeGithub

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from spec_dock.runtime.domain.canonical_structure import FetchedIssue
    from spec_dock.runtime.infra.github_structure import ProbeResult

REPOSITORY = GithubRepository.parse("example/repo")


def _world(tmp_path: Path) -> tuple[FakeGithub, StructureSnapshotService, SnapshotStore]:
    fake = FakeGithub()
    initiative = fake.scope("initiative", title="計画")
    epic = fake.scope("epic", title="core", parent=initiative.number)
    fake.scope("issue", title="leaf", parent=epic.number)
    clear_memory()
    store = SnapshotStore(tmp_path / "state", REPOSITORY)
    client = GithubStructureClient(REPOSITORY, GithubApi(runner=fake, clock=fake.clock))
    return fake, StructureSnapshotService(REPOSITORY, store=store, client=client, clock=fake.clock), store


def _requests_since(fake: FakeGithub, start: int) -> list[tuple[str, int]]:
    return [(request.endpoint.split("?")[0], request.status) for request in fake.requests[start:]]


def test_state_root_follows_xdg_state_home_only_when_absolute(tmp_path: Path) -> None:
    assert resolve_state_root({"XDG_STATE_HOME": str(tmp_path), "HOME": "/nowhere"}) == tmp_path / "spec-dock"
    assert (
        resolve_state_root({"XDG_STATE_HOME": "relative", "HOME": str(tmp_path)}) == tmp_path / ".local/state/spec-dock"
    )
    assert resolve_state_root({"HOME": str(tmp_path)}) == tmp_path / ".local/state/spec-dock"


def test_first_display_read_probes_fetches_and_stores_both_files(tmp_path: Path) -> None:
    fake, service, store = _world(tmp_path)
    fresh = service.ensure_fresh("display")
    assert (fresh.probe, fresh.refreshed, fresh.stale, fresh.warning) == ("changed", True, False, None)
    assert [scope.id for scope in fresh.require().scopes] == ["init-00001", "epic-00002", "iss-00003"]
    assert fresh.payload() == {"fetched_at": "2026-10-26T00:00:00Z", "stale": False}
    assert store.directory == tmp_path / "state/github/github.com/example/repo"
    assert stat.S_IMODE(store.directory.stat().st_mode) == 0o700
    snapshot = json.loads((store.directory / "snapshot.json").read_text(encoding="utf-8"))
    probe = json.loads((store.directory / "probe.json").read_text(encoding="utf-8"))
    assert snapshot["version"] == 2 and snapshot["issues"]["1"]["title"] == "計画"
    assert probe["version"] == 1 and probe["checked_at"] == "2026-10-26T00:00:00Z" and probe["last_error"] is None
    assert set(probe["etags"]) == {"spec-dock:initiative", "spec-dock:epic", "spec-dock:issue"}
    assert sorted(path.name for path in store.directory.iterdir()) == ["probe.json", "snapshot.json"]
    assert len(fake.graphql_requests()) == 1 and len(fake.requests) == 4


@pytest.mark.parametrize(("elapsed", "probed"), [(59, False), (60, False), (61, True)])
def test_display_probes_only_after_sixty_seconds_and_a_304_sends_nothing_metered(
    tmp_path: Path, elapsed: int, probed: bool
) -> None:
    fake, service, _ = _world(tmp_path)
    service.ensure_fresh("display")
    start, metered = len(fake.requests), len(fake.metered_requests())
    fake.clock.advance(elapsed)
    fresh = service.ensure_fresh("display")
    assert fresh.probe == ("unchanged" if probed else "skipped") and not fresh.refreshed
    assert len(fake.requests) - start == (3 if probed else 0)
    assert len(fake.metered_requests()) == metered and len(fake.graphql_requests()) == 1


@pytest.mark.parametrize(
    ("level", "age", "refetched"),
    [
        ("display", 30 * 60, False),
        ("display", 30 * 60 + 1, True),
        ("cycle", 30 * 60, False),
        ("cycle", 30 * 60 + 1, True),
        ("decision", 5 * 60, False),
        ("decision", 5 * 60 + 1, True),
    ],
)
def test_age_limits_force_a_full_refetch_after_the_level_window(
    tmp_path: Path, level: str, age: int, refetched: bool
) -> None:
    fake, service, _ = _world(tmp_path)
    service.ensure_fresh("display")
    fake.clock.advance(age)
    fresh = service.ensure_fresh(level)  # type: ignore[arg-type]
    assert fresh.refreshed is refetched and fresh.probe == "unchanged"
    structure = [request for request in fake.graphql_requests() if "pullRequests(" not in str(request.payload)]
    assert len(structure) == (2 if refetched else 1)


def test_decision_and_cycle_always_probe_even_right_after_a_fetch(tmp_path: Path) -> None:
    fake, service, _ = _world(tmp_path)
    service.ensure_fresh("display")
    for level in ("decision", "cycle"):
        start = len(fake.requests)
        assert service.ensure_fresh(level).probe == "unchanged"  # type: ignore[arg-type]
        probes = [status for endpoint, status in _requests_since(fake, start) if endpoint != "graphql"]
        assert probes == [304, 304, 304]


def test_a_changed_list_triggers_a_refetch_that_shows_the_new_title(tmp_path: Path) -> None:
    fake, service, _ = _world(tmp_path)
    service.ensure_fresh("display")
    fake.issue(2).title = "新しい題名"
    fake.touch(2)
    fake.clock.advance(61)
    fresh = service.ensure_fresh("display")
    assert fresh.probe == "changed" and fresh.refreshed and fresh.require().issues[2].title == "新しい題名"


def test_failed_refetch_keeps_old_etags_so_the_next_probe_sees_the_change_again(tmp_path: Path) -> None:
    fake, service, store = _world(tmp_path)
    service.ensure_fresh("display")
    before = json.loads((store.directory / "probe.json").read_text())["etags"]
    fake.touch(3)
    fake.inject(status=502, body={"message": "down"}, method="POST", times=4)
    fake.clock.advance(61)
    stale = service.ensure_fresh("display")
    assert stale.stale is True and stale.warning is not None and stale.warning.code == "GITHUB_SNAPSHOT_STALE"
    assert stale.warning.details["fetched_at"] == "2026-10-26T00:00:00Z"
    probe = json.loads((store.directory / "probe.json").read_text())
    assert probe["etags"] == before and probe["checked_at"] == "2026-10-26T00:00:00Z"
    assert probe["last_error"]["code"] == "GITHUB_UNAVAILABLE"
    retried = service.ensure_fresh("display")
    assert retried.probe == "changed" and retried.refreshed and not retried.stale


def test_unreachable_github_degrades_by_level(tmp_path: Path) -> None:
    fake, service, _ = _world(tmp_path)
    fake.inject(status=503, body={"message": "down"}, times=100)
    with pytest.raises(GithubStructureError) as caught:
        service.ensure_fresh("display")
    assert caught.value.code == "GITHUB_UNAVAILABLE"
    cycle = service.ensure_fresh("cycle")
    assert (cycle.snapshot, cycle.stale, cycle.probe) == (None, True, "failed")
    fake.clear_faults()
    service.ensure_fresh("display")
    fake.inject(status=403, headers={"retry-after": "600"}, body={"message": "secondary rate limit"}, times=100)
    with pytest.raises(GithubStructureError) as caught:
        service.ensure_fresh("decision")
    assert caught.value.code == "GITHUB_RATE_LIMITED" and caught.value.retry_at is not None
    fake.clock.advance(61)
    shown = service.ensure_fresh("display")
    assert shown.stale and shown.require().issues[1].title == "計画"


@pytest.mark.parametrize("content", [b"{broken", b'{"version": 2}', b"[]"])
def test_unreadable_or_unknown_snapshot_versions_are_refetched(tmp_path: Path, content: bytes) -> None:
    fake, service, store = _world(tmp_path)
    service.ensure_fresh("display")
    (store.directory / "snapshot.json").write_bytes(content)
    clear_memory()
    fresh = service.ensure_fresh("display")
    assert fresh.refreshed and len(fake.graphql_requests()) == 2


def test_a_version_one_snapshot_that_still_carries_slug_is_refetched(tmp_path: Path) -> None:
    """The slug field was dropped without a version bump (iss-00455); an old file is not read but refetched."""
    import json

    fake, service, store = _world(tmp_path)
    service.ensure_fresh("display")
    path = store.directory / "snapshot.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["version"] == 2 and all("slug" not in item for item in payload["issues"].values())
    payload["version"] = 1
    for name in ("pull_requests", "pull_requests_fetched_at", "pull_requests_error"):
        del payload[name]
    for item in payload["issues"].values():
        item["slug"] = "old-name"
    path.write_text(json.dumps(payload), encoding="utf-8")
    clear_memory()
    fresh = service.ensure_fresh("display")
    assert fresh.refreshed and len(fake.graphql_requests()) == 2
    rewritten = json.loads(path.read_text(encoding="utf-8"))
    assert rewritten["version"] == 2 and all("slug" not in item for item in rewritten["issues"].values())


def test_refetch_merge_keeps_a_write_reflected_while_the_fetch_was_running(tmp_path: Path) -> None:
    from dataclasses import replace

    from spec_dock.runtime.domain.canonical_structure import UpsertIssue

    fake, service, store = _world(tmp_path)
    service.ensure_fresh("display")
    client = service.client
    original = client.fetch_structure

    def fetch_with_concurrent_write() -> tuple[FetchedIssue, ...]:
        fetched = original()
        facts = replace(client.get_issue(3), title="Written during the fetch")
        fake.clock.advance(1)
        store.reflect([UpsertIssue(facts)], command="scope edit", at="2026-10-26T00:30:02Z")
        return fetched

    client.fetch_structure = fetch_with_concurrent_write  # type: ignore[method-assign]
    fake.clock.advance(30 * 60 + 1)
    fresh = service.ensure_fresh("display")
    assert fresh.refreshed and fresh.require().issues[3].title == "Written during the fetch"
    stored = json.loads((store.directory / "snapshot.json").read_text())
    assert stored["issues"]["3"]["title"] == "Written during the fetch"
    assert [write["command"] for write in stored["local_writes"]] == ["scope edit"]


def test_reflect_and_reread_update_the_snapshot_without_a_refetch(tmp_path: Path) -> None:
    from spec_dock.runtime.domain.canonical_structure import SetParent

    fake, service, _ = _world(tmp_path)
    service.ensure_fresh("display")
    reflected = service.reflect([SetParent(3, 1)], command="scope move")
    assert reflected is not None and reflected.issues[3].parent == 1
    fake.issue(3).title = "Edited on GitHub"
    reread = service.reread([3], command="work start")
    assert reread.issues[3].title == "Edited on GitHub" and reread.issues[3].parent == 1
    assert [write.command for write in reread.local_writes] == ["scope move", "work start (reread)"]
    assert service.ensure_fresh("display").require().issues[3].title == "Edited on GitHub"
    assert len(fake.graphql_requests()) == 1


def test_refresh_refetches_without_waiting_for_a_change(tmp_path: Path) -> None:
    fake, service, _ = _world(tmp_path)
    service.ensure_fresh("display")
    assert service.refresh().refreshed and len(fake.graphql_requests()) == 2


def test_unwritable_state_root_keeps_the_snapshot_in_memory(tmp_path: Path) -> None:
    fake, service, store = _world(tmp_path)
    (tmp_path / "state").mkdir()
    (tmp_path / "state").chmod(0o555)
    try:
        fresh = service.ensure_fresh("display")
        assert fresh.refreshed and not fresh.stale and store.persisted is False
        assert not (tmp_path / "state/github").exists()
        fake.clock.advance(30)
        start = len(fake.requests)
        again = SnapshotStore(tmp_path / "state", REPOSITORY).load()
        assert again[0] is not None and again[0].issues[1].title == "計画"
        assert service.ensure_fresh("display").probe == "skipped" and len(fake.requests) == start
    finally:
        (tmp_path / "state").chmod(0o755)


def test_a_busy_directory_lock_falls_back_to_memory(tmp_path: Path) -> None:
    fake, service, store = _world(tmp_path)
    service.ensure_fresh("display")
    held = os.open(store.directory, os.O_RDONLY)
    try:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        busy = SnapshotStore(tmp_path / "state", REPOSITORY, lock_timeout=0.05)
        busy_service = StructureSnapshotService(REPOSITORY, store=busy, client=service.client, clock=fake.clock)
        assert busy_service.refresh().refreshed and busy.persisted is False
    finally:
        os.close(held)


def test_module_entry_uses_the_xdg_state_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeGithub()
    fake.scope("initiative", title="plan")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "xdg"))
    fresh = ensure_fresh(REPOSITORY, "display", api=GithubApi(runner=fake, clock=fake.clock))
    assert fresh.require().find("init-00001") is not None
    assert (tmp_path / "xdg/spec-dock/github/github.com/example/repo/snapshot.json").is_file()


def test_state_root_override_uses_the_same_value_the_environment_gives(tmp_path: Path) -> None:
    from pathlib import Path

    environment = {"HOME": str(tmp_path)}
    computed = resolve_state_root(environment)
    assert resolve_state_root(environment, override=computed) == computed
    assert resolve_state_root({}, override=tmp_path / "explicit") == tmp_path / "explicit"
    with pytest.raises(ValueError):
        resolve_state_root(environment, override=Path("relative/root"))


def test_display_without_a_snapshot_keeps_the_original_failure_code(tmp_path: Path) -> None:
    fake, service, _ = _world(tmp_path)
    fake.inject(status=401, body={"message": "Bad credentials"}, times=10)
    with pytest.raises(GithubStructureError) as caught:
        service.ensure_fresh("display")
    assert caught.value.code == "GITHUB_ACCESS_DENIED"


def test_an_older_refetch_never_replaces_a_newer_one(tmp_path: Path) -> None:
    from spec_dock.runtime.domain.canonical_structure import build_snapshot
    from spec_dock.runtime.infra.github_snapshot import ProbeRecord

    _, service, store = _world(tmp_path)
    service.ensure_fresh("display")
    newer = json.loads((store.directory / "snapshot.json").read_text())
    older = build_snapshot(
        REPOSITORY.key, [], fetched_at="2026-10-25T23:59:59Z", fetch_started_at="2026-10-25T23:59:58Z"
    )
    kept = store.commit_refresh(older, ProbeRecord("2026-10-25T23:59:58Z", {}, None))
    assert kept.fetched_at == newer["fetched_at"] and 1 in kept.issues
    assert json.loads((store.directory / "snapshot.json").read_text()) == newer
    assert json.loads((store.directory / "probe.json").read_text())["checked_at"] == "2026-10-26T00:00:00Z"


def test_a_memory_reflection_wins_over_a_file_with_the_same_fetch_time(tmp_path: Path) -> None:
    from spec_dock.runtime.domain.canonical_structure import SetParent

    _, service, store = _world(tmp_path)
    service.ensure_fresh("display")
    held = os.open(store.directory, os.O_RDONLY)
    try:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        busy = SnapshotStore(tmp_path / "state", REPOSITORY, lock_timeout=0.05)
        reflected = busy.reflect([SetParent(3, 1)], command="scope move", at="2026-10-26T00:00:01Z")
        assert reflected is not None and busy.persisted is False
    finally:
        os.close(held)
    loaded, _ = SnapshotStore(tmp_path / "state", REPOSITORY).load()
    assert loaded is not None and loaded.issues[3].parent == 1


def test_a_refetch_reports_its_graphql_cost(tmp_path: Path) -> None:
    fake, service, _ = _world(tmp_path)
    assert service.ensure_fresh("display").graphql_cost == 1
    fake.clock.advance(61)
    assert service.ensure_fresh("display").graphql_cost is None


def test_reread_of_a_plain_blocker_updates_external_only(tmp_path: Path) -> None:
    fake, service, _ = _world(tmp_path)
    plain = fake.add_issue(title="Vendor", state="open")
    fake.block(3, by=plain.number)
    fake.touch(3)
    service.ensure_fresh("decision")
    fake.issue(plain.number).state = "closed"
    reread = service.reread([plain.number], command="work start")
    assert plain.number not in reread.issues and reread.external[plain.number].state == "closed"


def test_a_probe_only_cycle_rewrites_probe_json_but_never_snapshot_json(tmp_path: Path) -> None:
    """Within the pull request interval a cycle only probes (iss-00537 writes pull requests every 2 minutes)."""
    fake, service, store = _world(tmp_path)
    service.ensure_fresh("cycle")
    before = (store.directory / "snapshot.json").stat()
    fake.clock.advance(61)
    assert service.ensure_fresh("cycle").probe == "unchanged"
    after = (store.directory / "snapshot.json").stat()
    assert (after.st_ino, after.st_mtime_ns) == (before.st_ino, before.st_mtime_ns)
    assert json.loads((store.directory / "probe.json").read_text())["checked_at"] == "2026-10-26T00:01:01Z"
    for name in ("snapshot.json", "probe.json"):
        assert stat.S_IMODE((store.directory / name).stat().st_mode) == 0o600


def test_a_failure_record_keeps_a_newer_probe_written_by_another_process(tmp_path: Path) -> None:
    from spec_dock.runtime.infra.github_snapshot import ProbeRecord

    fake, service, store = _world(tmp_path)
    service.ensure_fresh("display")
    newer = ProbeRecord("2026-10-26T00:05:00Z", {"spec-dock:epic": 'W/"newer"'}, None)
    original = service.client.probe

    def probe_then_fail(etags: Mapping[str, str | None]) -> ProbeResult:
        store.save_probe(newer)
        raise GithubStructureError("GITHUB_UNAVAILABLE", "down")

    service.client.probe = probe_then_fail  # type: ignore[method-assign]
    fake.clock.advance(61)
    assert service.ensure_fresh("display").stale
    recorded = json.loads((store.directory / "probe.json").read_text())
    assert recorded["checked_at"] == "2026-10-26T00:05:00Z" and recorded["etags"]["spec-dock:epic"] == 'W/"newer"'
    assert recorded["last_error"]["code"] == "GITHUB_UNAVAILABLE"
    service.client.probe = original  # type: ignore[method-assign]
    store.save_probe(ProbeRecord("2026-10-26T00:01:00Z", {}, None))
    assert json.loads((store.directory / "probe.json").read_text())["checked_at"] == "2026-10-26T00:05:00Z"


def test_a_failed_second_file_write_keeps_one_reflection_in_memory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.domain.canonical_structure import SetParent
    from spec_dock.runtime.infra import github_snapshot

    fake, service, store = _world(tmp_path)
    other = fake.scope("initiative", title="別の計画")
    service.ensure_fresh("display")
    store.reflect([SetParent(3, 1)], command="scope move", at="2026-10-26T01:00:00Z")
    fake.issue(other.number).title = "改名した計画"
    fake.touch(other.number)
    real = github_snapshot._write_json
    calls: list[str] = []

    def failing(directory: int, name: str, payload: object) -> None:
        calls.append(name)
        if name == "probe.json":
            raise OSError("disk full")
        real(directory, name, payload)

    monkeypatch.setattr(github_snapshot, "_write_json", failing)
    refreshed = service.refresh()
    assert calls == ["snapshot.json", "probe.json"]
    assert store.persisted is False
    in_memory, probe = store.load()
    assert in_memory is not None and probe is not None
    assert in_memory == refreshed.snapshot and in_memory.issues[other.number].title == "改名した計画"
    assert [write.command for write in in_memory.local_writes] == ["scope move"]
    assert in_memory.issues[3].parent == 1


def test_malformed_github_values_degrade_like_any_github_failure(tmp_path: Path) -> None:
    fake, service, _ = _world(tmp_path)
    fake.issue(2).state = "merged"
    assert service.ensure_fresh("cycle").probe == "failed"
    with pytest.raises(GithubStructureError) as caught:
        service.ensure_fresh("display")
    assert caught.value.code == "GITHUB_RESPONSE_INVALID"


def test_lock_timeout_must_be_finite_and_bounded(tmp_path: Path) -> None:
    for invalid in (float("nan"), -1.0, 301.0):
        with pytest.raises(ValueError):
            SnapshotStore(tmp_path, REPOSITORY, lock_timeout=invalid)


def test_an_explicit_environment_without_home_never_falls_back_to_the_real_home() -> None:
    with pytest.raises(ValueError):
        resolve_state_root({})


def test_a_reflection_naming_an_unknown_number_is_skipped_and_forces_the_next_refetch(tmp_path: Path) -> None:
    from spec_dock.runtime.domain.canonical_structure import AddBlockedBy, SetParent

    fake, service, store = _world(tmp_path)
    service.ensure_fresh("display")
    reflection = service.reflect_writes([AddBlockedBy(3, 77), SetParent(3, 1)], command="dependency add")
    assert reflection.skipped == (AddBlockedBy(3, 77),)
    assert reflection.snapshot is not None and reflection.snapshot.issues[3].parent == 1
    probe = json.loads((store.directory / "probe.json").read_text(encoding="utf-8"))
    assert probe["checked_at"] is None and probe["etags"] == {
        "spec-dock:initiative": None,
        "spec-dock:epic": None,
        "spec-dock:issue": None,
    }
    assert service.reflect([AddBlockedBy(3, 76)], command="dependency add") is not None
    before = len(fake.graphql_requests())
    fresh = service.ensure_fresh("display")
    assert fresh.refreshed and len(fake.graphql_requests()) == before + 1


def test_a_complete_reflection_keeps_the_probe_record(tmp_path: Path) -> None:
    from spec_dock.runtime.domain.canonical_structure import SetParent

    _fake, service, store = _world(tmp_path)
    service.ensure_fresh("display")
    before = (store.directory / "probe.json").read_bytes()
    assert service.reflect_writes([SetParent(3, 1)], command="scope move").skipped == ()
    assert (store.directory / "probe.json").read_bytes() == before


def test_a_full_read_records_when_each_issue_was_created_and_closed(tmp_path: Path) -> None:
    """iss-00438: created_at and closed_at (epic-00427's time axis) cost no extra request."""
    fake, service, store = _world(tmp_path)
    fake.scope("issue", parent=2, state="closed", state_reason="completed")
    fresh = service.ensure_fresh("display")
    open_issue, closed_issue = fresh.require().issues[3], fresh.require().issues[4]
    assert (open_issue.created_at, open_issue.closed_at) == (fake.issue(3).created_at, None)
    assert closed_issue.created_at == fake.issue(4).created_at and closed_issue.closed_at == fake.issue(4).closed_at
    assert closed_issue.closed_at is not None
    stored = json.loads((store.directory / "snapshot.json").read_text(encoding="utf-8"))
    assert stored["issues"]["4"]["created_at"] == closed_issue.created_at
    assert stored["issues"]["4"]["closed_at"] == closed_issue.closed_at
    assert stored["issues"]["3"]["closed_at"] is None
    assert len(fake.graphql_requests()) == 1 and len(fake.requests) == 4
    query = fake.graphql_requests()[0].payload["query"]  # type: ignore[index]
    assert "createdAt" in query and "closedAt" in query


def test_a_version_one_snapshot_without_the_time_fields_is_refetched(tmp_path: Path) -> None:
    fake, service, store = _world(tmp_path)
    service.ensure_fresh("display")
    path = store.directory / "snapshot.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    for item in document["issues"].values():
        del item["created_at"], item["closed_at"]
    path.write_text(json.dumps(document), encoding="utf-8")
    clear_memory()
    fresh = service.ensure_fresh("display")
    assert fresh.refreshed and len(fake.graphql_requests()) == 2
    assert "created_at" in json.loads(path.read_text(encoding="utf-8"))["issues"]["1"]


def test_reread_and_reflection_carry_the_time_fields(tmp_path: Path) -> None:
    fake, service, _ = _world(tmp_path)
    service.ensure_fresh("display")
    fake.issue(3).state, fake.issue(3).closed_at = "closed", "2026-10-26T05:00:00Z"
    reread = service.reread([3], command="scope close")
    assert reread.issues[3].created_at == fake.issue(3).created_at
    assert reread.issues[3].closed_at == "2026-10-26T05:00:00Z"


# iss-00537: pull request state of the periodic sync (Epic D-19).


def _pull_queries(fake: FakeGithub) -> list[object]:
    return [request for request in fake.graphql_requests() if "pullRequests(" in str(request.payload)]


def _stored(store: SnapshotStore) -> dict[str, Any]:
    return json.loads((store.directory / "snapshot.json").read_text(encoding="utf-8"))


def test_a_cycle_writes_the_pull_requests_of_one_query_into_the_snapshot(tmp_path: Path) -> None:
    fake, service, store = _world(tmp_path)
    fake.add_pull_request(30, "chemitaro/iss-00003", checks="FAILURE")
    service.ensure_fresh("display")
    assert _stored(store)["pull_requests_fetched_at"] is None and _pull_queries(fake) == []
    fake.clock.advance(61)
    fresh = service.ensure_fresh("cycle")
    assert fresh.pull_requests == "fetched" and len(_pull_queries(fake)) == 1
    stored = _stored(store)
    assert stored["version"] == 2
    assert stored["pull_requests_fetched_at"] == "2026-10-26T00:01:01Z" and stored["pull_requests_error"] is None
    assert stored["pull_requests"]["30"]["checks"] == "failure"  # type: ignore[index]
    assert fresh.require().pull_requests[30].head_ref_name == "chemitaro/iss-00003"


def test_pull_requests_are_read_only_after_the_two_minute_interval_and_never_by_commands(tmp_path: Path) -> None:
    fake, service, _ = _world(tmp_path)
    fake.add_pull_request(30, "iss-00003")
    service.ensure_fresh("cycle")
    for seconds in (61, 59):
        fake.clock.advance(seconds)
        assert service.ensure_fresh("cycle").pull_requests == "skipped"
    assert len(_pull_queries(fake)) == 1
    fake.clock.advance(1)
    assert service.ensure_fresh("cycle").pull_requests == "fetched" and len(_pull_queries(fake)) == 2
    fake.clock.advance(600)
    for fresh in (service.ensure_fresh("display"), service.ensure_fresh("decision"), service.refresh()):
        assert fresh.pull_requests is None
    assert len(_pull_queries(fake)) == 2


@pytest.mark.parametrize(
    ("fault", "code"),
    [
        ({"timeout": True}, "GITHUB_UNAVAILABLE"),
        (
            {"status": 200, "body": {"data": None, "errors": [{"type": "NOT_FOUND", "message": "x"}]}},
            "GITHUB_ACCESS_DENIED",
        ),
        ({"status": 200, "body": {"data": {"repository": {"open": None, "closed": None}}}}, "GITHUB_RESPONSE_INVALID"),
        (
            {"status": 200, "body": {"data": None, "errors": [{"type": "RATE_LIMITED", "message": "rate limit"}]}},
            "GITHUB_RATE_LIMITED",
        ),
        (
            {"status": 403, "headers": {"retry-after": "30"}, "body": {"message": "secondary rate limit"}},
            "GITHUB_RATE_LIMITED",
        ),
    ],
)
def test_a_failed_pull_request_read_keeps_the_structure_and_the_previous_pull_requests(
    tmp_path: Path, fault: dict[str, object], code: str
) -> None:
    fake, service, store = _world(tmp_path)
    fake.add_pull_request(30, "iss-00003")
    service.ensure_fresh("cycle")
    fake.issue(3).title = "renamed"
    fake.touch(3)
    fake.add_pull_request(31, "iss-00003-next")
    fake.clock.advance(121)
    sleeps = len(fake.clock.sleeps)

    real = fake.handle

    def pull_request_fault(argv: list[str], stdin: str | None) -> tuple[str, int]:
        if stdin is not None and "pullRequests(" in stdin:
            fake.inject(**fault)  # type: ignore[arg-type]
        return real(argv, stdin)

    fake.handle = pull_request_fault  # type: ignore[method-assign]
    fresh = service.ensure_fresh("cycle")
    assert fresh.probe == "changed" and fresh.refreshed and fresh.pull_requests == "failed"
    stored = _stored(store)
    assert stored["fetched_at"] == "2026-10-26T00:02:01Z" and stored["issues"]["3"]["title"] == "renamed"  # type: ignore[index]
    assert list(stored["pull_requests"]) == ["30"]  # type: ignore[arg-type]
    assert stored["pull_requests_fetched_at"] == "2026-10-26T00:00:00Z"
    error = stored["pull_requests_error"]
    assert isinstance(error, dict) and error["code"] == code and error["at"].startswith("2026-10-26T00:02:")
    if code == "GITHUB_RATE_LIMITED":
        assert fake.clock.sleeps[sleeps:] == []
    fake.handle = real  # type: ignore[method-assign]
    fake.clock.advance(60)
    if code == "GITHUB_RATE_LIMITED":  # a rate limit waits two minutes from the failure; others retry next cycle
        assert service.ensure_fresh("cycle").pull_requests == "skipped"
        fake.clock.advance(61)
    assert service.ensure_fresh("cycle").pull_requests == "fetched"
    stored = _stored(store)
    assert stored["pull_requests_error"] is None and list(stored["pull_requests"]) == ["30", "31"]  # type: ignore[arg-type]


def test_no_pull_request_read_without_a_snapshot_or_after_a_failed_structure_step(tmp_path: Path) -> None:
    fake, service, _ = _world(tmp_path)
    fake.inject(timeout=True, times=100)
    fresh = service.ensure_fresh("cycle")
    assert (fresh.snapshot, fresh.pull_requests) == (None, None) and _pull_queries(fake) == []
    fake.clear_faults()
    service.ensure_fresh("cycle")
    assert len(_pull_queries(fake)) == 1
    fake.clock.advance(121)
    fake.inject(status=503, times=100, method="GET")
    fresh = service.ensure_fresh("cycle")
    assert fresh.probe == "failed" and fresh.pull_requests is None and len(_pull_queries(fake)) == 1


def test_an_older_pull_request_result_never_replaces_a_newer_one(tmp_path: Path) -> None:
    from spec_dock.runtime.domain.canonical_structure import PullRequest, PullRequestsError

    fake, service, store = _world(tmp_path)
    fake.add_pull_request(30, "iss-00003")
    service.ensure_fresh("cycle")
    newer = store.load()[0]
    assert newer is not None and newer.pull_requests_fetched_at == "2026-10-26T00:00:00Z"
    stale = PullRequest(99, "open", False, "iss-00003", "mergeable", "none", "2026-10-01T00:00:00Z", None, None, "u")
    assert store.commit_pull_requests([stale], fetched_at="2026-10-25T23:59:00Z") == newer
    store.record_pull_requests_error(PullRequestsError("GITHUB_UNAVAILABLE", "old", "2026-10-25T23:59:30Z"))
    assert store.load()[0] == newer
    failure = PullRequestsError("GITHUB_UNAVAILABLE", "newest", "2026-10-26T00:05:00Z")
    store.record_pull_requests_error(failure)
    assert store.commit_pull_requests([stale], fetched_at="2026-10-26T00:04:00Z") is not None
    kept = store.load()[0]
    assert kept is not None and kept.pull_requests_error == failure and set(kept.pull_requests) == {30}
    empty = SnapshotStore(tmp_path / "other", REPOSITORY)
    assert empty.commit_pull_requests([stale], fetched_at="2026-10-26T00:00:00Z") is None
    empty.record_pull_requests_error(PullRequestsError("GITHUB_UNAVAILABLE", "x", "2026-10-26T00:00:00Z"))
    assert empty.load() == (None, None)


def test_writes_and_refetches_keep_the_stored_pull_requests(tmp_path: Path) -> None:
    from spec_dock.runtime.domain.canonical_structure import SetParent

    fake, service, store = _world(tmp_path)
    fake.add_pull_request(30, "iss-00003")
    service.ensure_fresh("cycle")
    service.reflect([SetParent(3, 1)], command="scope move")
    service.refresh()
    stored = _stored(store)
    assert list(stored["pull_requests"]) == ["30"] and stored["pull_requests_fetched_at"] == "2026-10-26T00:00:00Z"  # type: ignore[arg-type]


def _old_reader(payload: object) -> bool:
    """What the version-1-only SpecDock accepts: exactly version 1 with its keys (`_SNAPSHOT_KEYS`)."""
    keys = {
        "version",
        "repository",
        "fetched_at",
        "fetch_started_at",
        "issues",
        "external",
        "anomalies",
        "local_writes",
    }
    return (
        isinstance(payload, dict)
        and set(payload) == keys
        and type(payload["version"]) is int
        and payload["version"] == 1
    )


def test_version_one_files_are_read_and_rewritten_as_version_two_without_a_structure_refetch(tmp_path: Path) -> None:
    fake, service, store = _world(tmp_path)
    fake.add_pull_request(30, "iss-00003")
    service.ensure_fresh("display")
    path = store.directory / "snapshot.json"
    current = _stored(store)
    assert not _old_reader(current)  # the old SpecDock sees no snapshot and refetches
    old = {key: value for key, value in current.items() if not key.startswith("pull_requests")}
    old["version"] = 1  # what the old SpecDock writes back after that refetch
    assert _old_reader(old)
    path.write_text(json.dumps(old), encoding="utf-8")
    clear_memory()
    loaded, _ = store.load()
    assert loaded is not None and [scope.id for scope in loaded.scopes] == ["init-00001", "epic-00002", "iss-00003"]
    assert (loaded.pull_requests, loaded.pull_requests_fetched_at, loaded.pull_requests_error) == ({}, None, None)
    structure_reads = len(fake.graphql_requests())
    fake.clock.advance(61)
    fresh = service.ensure_fresh("cycle")
    assert fresh.probe == "unchanged" and not fresh.refreshed and fresh.pull_requests == "fetched"
    assert len(fake.graphql_requests()) == structure_reads + 1
    rewritten = _stored(store)
    assert rewritten["version"] == 2 and list(rewritten["pull_requests"]) == ["30"]  # type: ignore[arg-type]
    assert {
        key: value for key, value in rewritten.items() if not key.startswith("pull_requests") and key != "version"
    } == {key: value for key, value in old.items() if key != "version"}


def test_refresh_distinguishes_prior_reread_from_concurrent_write_in_same_second(tmp_path: Path) -> None:
    from spec_dock.runtime.domain.canonical_structure import AddBlockedBy, dependency_violations

    fake, service, _ = _world(tmp_path)
    for number in range(4, 7):
        fake.scope("issue", title=str(number), parent=2)
    fake.block(5, by=6)
    service.refresh()
    service.reread([6], command="dependency add")
    fake.block(6, by=4)
    fetch = service.client.fetch_structure

    def concurrent_fetch() -> tuple[FetchedIssue, ...]:
        fetched = fetch()
        service.reflect([AddBlockedBy(3, 4)], command="dependency add")
        return fetched

    service.client.fetch_structure = concurrent_fetch  # type: ignore[method-assign]
    observed = service.refresh().require()
    assert observed.issues[3].blocked_by == (4,)
    assert observed.issues[6].blocked_by == (4,)
    assert [item.code for item in dependency_violations(observed, 4, 5)] == ["DEPENDENCY_CYCLE"]


@pytest.mark.parametrize("operation", ["target", "source", "remove", "move"])
def test_refresh_merges_concurrent_relations_without_losing_fetched_edges(tmp_path: Path, operation: str) -> None:
    from spec_dock.runtime.domain.canonical_structure import (
        AddBlockedBy,
        RemoveBlockedBy,
        SetParent,
        dependency_violations,
    )

    fake, service, _ = _world(tmp_path)
    for number in range(4, 8):
        fake.scope("issue", title=str(number), parent=2)
    fake.scope("epic", title="destination", parent=1)
    fake.block(5, by=6)
    if operation == "remove":
        fake.block(6, by=7)
    service.refresh()
    service.reread([6], command="dependency add")
    fake.block(6, by=4)
    fake.issue(6).title = "fetched"
    fake.set_parent(7, 8)
    fetch = service.client.fetch_structure

    def concurrent_fetch() -> tuple[FetchedIssue, ...]:
        fetched = fetch()
        if operation == "target":
            service.reflect([AddBlockedBy(3, 6)], command="dependency add")
        elif operation == "source":
            service.reflect([AddBlockedBy(6, 7)], command="dependency add")
        elif operation == "remove":
            service.reflect([RemoveBlockedBy(6, 7)], command="dependency remove")
        else:
            service.reflect([SetParent(6, 8)], command="scope move")
        return fetched

    service.client.fetch_structure = concurrent_fetch  # type: ignore[method-assign]
    observed = service.refresh().require()
    assert observed.issues[6].blocked_by == ((4, 7) if operation == "source" else (4,))
    assert observed.issues[6].title == "fetched"
    assert observed.issues[3].blocked_by == ((6,) if operation == "target" else ())
    assert observed.issues[6].parent == (8 if operation == "move" else 2)
    assert set(observed.issues[8].sub_issues) == ({6, 7} if operation == "move" else {7})
    assert [item.code for item in dependency_violations(observed, 4, 5)] == ["DEPENDENCY_CYCLE"]


@pytest.mark.parametrize("append", [False, True])
def test_older_inflight_fetch_keeps_same_second_write_after_newer_refresh(tmp_path: Path, append: bool) -> None:
    from spec_dock.runtime.domain.canonical_structure import AddBlockedBy

    fake, service, store = _world(tmp_path)
    fake.scope("issue", title="four", parent=2)
    fake.scope("issue", title="five", parent=2)
    service.refresh()
    fetch = service.client.fetch_structure

    def delayed_fetch() -> tuple[FetchedIssue, ...]:
        old = fetch()
        fake.block(3, by=4)
        service.reflect([AddBlockedBy(3, 4)], command="dependency add")
        service.client.fetch_structure = fetch  # type: ignore[method-assign]
        assert service.refresh().require().issues[3].blocked_by == (4,)
        if append:
            service.reflect([AddBlockedBy(5, 4)], command="dependency add")
        return old

    service.client.fetch_structure = delayed_fetch  # type: ignore[method-assign]
    observed = service.refresh().require()
    assert observed.issues[3].blocked_by == (4,)
    assert observed.issues[5].blocked_by == ((4,) if append else ())
    assert store.load()[0] == observed


@pytest.mark.parametrize("seeded", [False, True])
def test_delayed_fetch_keeps_newer_observation_and_subsequent_append(tmp_path: Path, seeded: bool) -> None:
    from spec_dock.runtime.domain.canonical_structure import AddBlockedBy

    fake, service, _ = _world(tmp_path)
    fake.scope("issue", title="four", parent=2)
    fake.scope("issue", title="five", parent=2)
    if seeded:
        service.refresh()
    fetch = service.client.fetch_structure

    def delayed_fetch() -> tuple[FetchedIssue, ...]:
        old = fetch()
        fake.block(3, by=4)
        service.client.fetch_structure = fetch  # type: ignore[method-assign]
        assert service.refresh().require().issues[3].blocked_by == (4,)
        service.reflect([AddBlockedBy(5, 4)], command="dependency add")
        return old

    service.client.fetch_structure = delayed_fetch  # type: ignore[method-assign]
    result = service.refresh()
    assert result.require().issues[3].blocked_by == (4,)
    assert result.require().issues[5].blocked_by == (4,)


def test_refresh_keeps_both_sides_of_a_new_child_and_expires_the_overlay(tmp_path: Path) -> None:
    from spec_dock.runtime.domain.canonical_structure import AddBlockedBy, SetParent, UpsertIssue

    fake, service, store = _world(tmp_path)
    service.refresh()
    fetch = service.client.fetch_structure

    def overlapping_create() -> tuple[FetchedIssue, ...]:
        rows = fetch()
        fake.scope("issue", title="new", parent=2)
        other = SnapshotStore(tmp_path / "state", REPOSITORY)
        other.reflect(
            [UpsertIssue(service.client.get_issue(4)), SetParent(4, 2), AddBlockedBy(4, 3)],
            command="scope create",
            at="2026-10-26T00:00:00Z",
        )
        return rows

    service.client.fetch_structure = overlapping_create  # type: ignore[method-assign]
    observed = service.refresh().require()
    assert store.load()[0] == observed
    assert observed.issues[4].parent == 2
    assert observed.issues[2].sub_issues == (3, 4)
    assert observed.issues[3].blocking == (4,)
    service.client.fetch_structure = fetch  # type: ignore[method-assign]
    fake.set_parent(4, None)
    updated = service.refresh().require()
    assert updated.issues[4].parent is None
    assert updated.issues[2].sub_issues == (3,)
    assert updated.issues[4].blocked_by == updated.issues[3].blocking == ()
    assert not updated.local_writes


def test_refresh_cannot_restore_an_intermediate_dependency_or_parent(tmp_path: Path) -> None:
    from spec_dock.runtime.domain.canonical_structure import AddBlockedBy, RemoveBlockedBy, SetParent

    fake, service, store = _world(tmp_path)
    fake.scope("issue", title="four", parent=2)
    fake.scope("epic", title="other", parent=1)
    service.refresh()
    fetch = service.client.fetch_structure

    def capture_intermediate_state() -> tuple[FetchedIssue, ...]:
        fake.block(3, by=4)
        fake.set_parent(3, 5)
        service.reflect([AddBlockedBy(3, 4)], command="dependency add")
        service.reflect([SetParent(3, 5)], command="scope move")
        rows = fetch()
        fake.issue(3).blocked_by.clear()
        fake.set_parent(3, 2)
        service.reflect([RemoveBlockedBy(3, 4)], command="dependency remove")
        service.reflect([SetParent(3, 2)], command="scope move")
        return rows

    service.client.fetch_structure = capture_intermediate_state  # type: ignore[method-assign]
    observed = service.refresh().require()
    assert store.load()[0] == observed
    assert observed.issues[3].blocked_by == observed.issues[4].blocking == ()
    assert observed.issues[3].parent == 2
    assert 3 in observed.issues[2].sub_issues
    assert not observed.issues[5].sub_issues
    service.client.fetch_structure = fetch  # type: ignore[method-assign]
    fake.issue(3).title = "after the race"
    following = service.ensure_fresh("display")
    assert following.refreshed
    assert following.require().issues[3].title == "after the race"
