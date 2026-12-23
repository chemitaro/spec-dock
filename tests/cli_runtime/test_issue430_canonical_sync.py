"""`spec-dock canonical sync` between two clones of a bare origin (iss-00430): save, merge, push, holds, pauses."""

from __future__ import annotations

import os
import re
from typing import TYPE_CHECKING

import pytest

from tests.support.canonical_repo import git
from tests.support.canonical_sync import SyncPair, catalog_result

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.fake_github import FakeGithub


@pytest.fixture
def pair(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> SyncPair:
    return SyncPair.create(tmp_path, monkeypatch, capsys)


def test_a_file_is_saved_after_30_quiet_seconds_and_reaches_the_other_clone(pair: SyncPair) -> None:
    pair.write(pair.a, "init-00001-plan/requirement.md", "draft\n")
    code, result = pair.sync(pair.a)
    assert code == 0 and result["status"] == "unchanged", result
    assert pair.remote_file("init-00001-plan/requirement.md") is None
    pair.advance(31)
    code, result = pair.sync(pair.a, pc="mac-a")
    item = catalog_result(result)
    assert code == 0 and result["status"] == "succeeded", result
    assert item["result"] == "ok" and item["pushed"] is True and item["saved_commit"] == pair.remote_head()
    assert pair.remote_file("init-00001-plan/requirement.md") == "draft"
    subject = git(pair.catalog(pair.a), "log", "-1", "--format=%s|%an <%ae>")
    assert subject == "spec-dock: save 1 files (mac-a)|Fixture <fixture@example.invalid>"
    code, result = pair.sync(pair.b)
    assert catalog_result(result)["merged"] is True
    assert (pair.specs(pair.b) / "init-00001-plan/requirement.md").read_text() == "draft\n"
    assert git(pair.catalog(pair.b), "status", "--porcelain") == ""


def test_a_cycle_without_changes_commits_nothing(pair: SyncPair) -> None:
    before = git(pair.catalog(pair.a), "rev-parse", "HEAD")
    pair.advance(31)
    code, result = pair.sync(pair.a)
    assert code == 0 and result["status"] == "unchanged" and result["effects"] == []
    assert git(pair.catalog(pair.a), "rev-parse", "HEAD") == before
    state = pair.state(pair.a)
    assert state is not None and state.last_cycle is not None and state.last_cycle.result == "ok"
    assert state.remote_contains_head is True and state.push_auth is not None and state.push_auth.result == "ok"


def test_the_same_file_edited_in_two_clones_keeps_both_versions(pair: SyncPair) -> None:
    pair.write(pair.a, "doc.md", "base\n")
    pair.advance(31)
    pair.sync(pair.a)
    pair.sync(pair.b)
    pair.write(pair.a, "doc.md", "from a\n")
    pair.write(pair.b, "doc.md", "from b\n")
    pair.advance(31)
    pair.sync(pair.a, pc="mac-a")
    code, result = pair.sync(pair.b, pc="mac-b")
    item = catalog_result(result)
    assert code == 0 and item["merged"] and item["pushed"], result
    (copy,) = item["conflicts"]
    assert copy["path"] == "doc.md" and copy["copy"].startswith("doc.conflict-mac-b-") and copy["copy"].endswith(".md")
    pair.sync(pair.a)
    for checkout in (pair.a, pair.b):
        assert (pair.specs(checkout) / "doc.md").read_text() == "from a\n"
        assert (pair.specs(checkout) / copy["copy"]).read_text() == "from b\n"
        texts = "".join(path.read_text() for path in pair.specs(checkout).rglob("*.md"))
        assert "<<<<<<<" not in texts and ">>>>>>>" not in texts
        assert git(pair.catalog(checkout), "status", "--porcelain") == ""


def test_a_modify_delete_conflict_keeps_the_modification(pair: SyncPair) -> None:
    pair.write(pair.a, "keep.md", "v1\n")
    pair.write(pair.a, "Makefile", "all:\n")
    pair.advance(31)
    pair.sync(pair.a)
    pair.sync(pair.b)
    (pair.specs(pair.a) / "keep.md").unlink()
    pair.write(pair.b, "keep.md", "v2\n")
    pair.write(pair.a, "Makefile", "a:\n")
    pair.write(pair.b, "Makefile", "b:\n")
    pair.sync(pair.a)  # a deletion is saved 30 seconds after it was first seen
    pair.advance(31)
    _code, first = pair.sync(pair.a, pc="mac-a")
    assert catalog_result(first)["pushed"] is True and pair.remote_file("keep.md") is None
    _code, result = pair.sync(pair.b, pc="mac-b")
    copies = [item["copy"] for item in catalog_result(result)["conflicts"]]
    assert (pair.specs(pair.b) / "keep.md").read_text() == "v2\n"
    (makefile_copy,) = copies
    assert re.fullmatch(r"Makefile\.conflict-mac-b-\d{8}T\d{6}Z", makefile_copy), makefile_copy
    pair.sync(pair.a)
    assert (pair.specs(pair.a) / "keep.md").read_text() == "v2\n"


def test_an_incoming_change_to_a_file_being_edited_waits_without_breaking_anything(pair: SyncPair) -> None:
    pair.write(pair.a, "busy.md", "v1\n")
    pair.advance(31)
    pair.sync(pair.a)
    pair.sync(pair.b)
    pair.write(pair.a, "busy.md", "remote edit\n")
    pair.advance(31)
    pair.sync(pair.a)
    pair.write(pair.b, "busy.md", "still typing\n")
    head = git(pair.catalog(pair.b), "rev-parse", "HEAD")
    code, result = pair.sync(pair.b)
    item = catalog_result(result)
    assert code == 0 and item["result"] == "ok" and item["merged"] is False
    assert item["blocking"] == [{"path": "busy.md", "reason": "local_edit"}]
    assert (pair.specs(pair.b) / "busy.md").read_text() == "still typing\n"
    assert git(pair.catalog(pair.b), "rev-parse", "HEAD") == head
    state = pair.state(pair.b)
    assert state is not None and [item.path for item in state.blocking] == ["busy.md"]
    pair.advance(31)
    code, result = pair.sync(pair.b, pc="mac-b")
    item = catalog_result(result)
    assert item["merged"] and item["blocking"] == [] and item["conflicts"][0]["path"] == "busy.md"
    assert (pair.specs(pair.b) / "busy.md").read_text() == "remote edit\n"
    assert (pair.specs(pair.b) / item["conflicts"][0]["copy"]).read_text() == "still typing\n"


def test_failing_hooks_and_commit_signing_do_not_stop_the_sync(pair: SyncPair) -> None:
    common = pair.a / ".git"
    hooks = common / "hooks"
    hooks.mkdir(exist_ok=True)
    for name in ("pre-commit", "post-checkout", "post-merge", "pre-push", "commit-msg", "reference-transaction"):
        (hooks / name).write_text("#!/bin/sh\nexit 1\n")
        (hooks / name).chmod(0o755)
    git(pair.a, "config", "commit.gpgSign", "true")
    git(pair.a, "config", "push.gpgSign", "true")
    pair.write(pair.b, "from-b.md", "b\n")
    pair.write(pair.a, "from-a.md", "a\n")
    pair.advance(31)
    pair.sync(pair.b)
    code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert code == 0 and item["result"] == "ok" and item["merged"] and item["pushed"], result
    assert pair.remote_file("from-a.md") == "a" and pair.remote_file("from-b.md") == "b"


def test_a_held_catalog_lock_skips_the_catalog_and_a_staged_index_does_not_stop_the_merge(pair: SyncPair) -> None:
    from spec_dock.runtime.infra.catalog_lock import CatalogLock

    pair.write(pair.a, "half.md", "half written\n")
    pair.advance(31)
    with CatalogLock(pair.catalog(pair.a)):
        code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert code == 0 and item["result"] == "skipped" and item["skipped_reason"] == "lock_busy"
    assert pair.remote_file("half.md") is None
    pair.write(pair.b, "other.md", "o\n")
    pair.advance(31)
    pair.sync(pair.b)
    git(pair.catalog(pair.a), "add", "half.md")
    code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert item["result"] == "ok" and item["merged"] and item["pushed"]
    assert pair.remote_file("half.md") == "half written"


def test_an_unreachable_origin_keeps_saving_locally_and_pushes_later(pair: SyncPair) -> None:
    url = git(pair.a, "remote", "get-url", "origin")
    git(pair.a, "remote", "set-url", "origin", str(pair.tmp_path / "missing.git"))
    pair.write(pair.a, "offline.md", "o\n")
    pair.advance(31)
    code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert code == 6 and result["status"] == "partial" and item["result"] == "error"
    assert item["error"]["code"] == "GITHUB_UNAVAILABLE" and item["saved_commit"] is not None
    state = pair.state(pair.a)
    assert state is not None and state.remote_contains_head is False and state.unpushed_since is not None
    git(pair.a, "remote", "set-url", "origin", url)
    code, result = pair.sync(pair.a)
    assert code == 0 and catalog_result(result)["pushed"] is True
    assert pair.remote_file("offline.md") == "o"
    state = pair.state(pair.a)
    assert state is not None and state.remote_contains_head is True and state.unpushed_since is None


def _commit_on_remote(pair: SyncPair, files: dict[str, str], *, parent: str | None) -> str:
    """A commit made straight in the bare origin (a push from somewhere else), without any clone."""
    import os
    import subprocess

    index = pair.tmp_path / "remote-index"
    environment = {**os.environ, "GIT_INDEX_FILE": str(index), "GIT_DIR": str(pair.remote)}
    environment.update({"GIT_AUTHOR_NAME": "x", "GIT_AUTHOR_EMAIL": "x@x", "GIT_COMMITTER_NAME": "x"})
    environment["GIT_COMMITTER_EMAIL"] = "x@x"

    def run(*args: str, data: bytes | None = None) -> str:
        return (
            subprocess
            .run(["git", *args], check=True, capture_output=True, env=environment, input=data)
            .stdout.decode()
            .strip()
        )

    if parent is None:
        run("read-tree", "--empty")
    else:
        run("read-tree", parent)
    for path, text in files.items():
        oid = run("hash-object", "-w", "--stdin", data=text.encode())
        run("update-index", "--add", "--cacheinfo", f"100644,{oid},{path}")
    tree = run("write-tree")
    index.unlink()
    return run("commit-tree", tree, *(("-p", parent) if parent else ()), "-m", "elsewhere")


def test_a_command_changeset_is_saved_at_once_as_one_commit_and_its_deletions_are_not_held(pair: SyncPair) -> None:
    from spec_dock.runtime.application.canonical_catalog import catalog_changes

    for index in range(25):
        pair.write(pair.a, f"old/{index}.md", f"{index}\n")
    pair.advance(31)
    pair.sync(pair.a)
    catalog = pair.catalog(pair.a).resolve()
    with catalog_changes(catalog, command="scope delete") as changes:
        for index in range(25):
            (catalog / f"old/{index}.md").unlink()
        (catalog / "new.md").write_text("fresh\n")
        changes.delete("old")
        changes.add("new.md")
    before = git(catalog, "rev-parse", "HEAD")
    code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert code == 0 and item["holds"] == [] and item["pushed"], result
    assert git(catalog, "rev-list", "--count", f"{before}..HEAD") == "1"
    assert pair.remote_file("new.md") == "fresh" and pair.remote_file("old/0.md") is None
    assert list((catalog / ".runtime/changesets").iterdir()) == []


def test_twenty_five_deletions_are_held_and_not_pushed_even_from_a_finish_changeset(pair: SyncPair) -> None:
    from spec_dock.runtime.application.canonical_catalog import catalog_changes

    for index in range(25):
        pair.write(pair.a, f"specs/{index}.md", f"{index}\n")
    pair.advance(31)
    pair.sync(pair.a)
    remote_before = pair.remote_head()
    catalog = pair.catalog(pair.a).resolve()
    with catalog_changes(catalog, command="work finish", origin="finish") as changes:
        for index in range(25):
            (catalog / f"specs/{index}.md").unlink()
        changes.delete("specs")
    code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert code == 0 and item["pushed"] is False and len(item["holds"]) == 25
    assert {hold["kind"] for hold in item["holds"]} == {"mass_delete"}
    pair.advance(600)
    pair.sync(pair.a)
    assert pair.remote_head() == remote_before and pair.remote_file("specs/0.md") == "0"
    state = pair.state(pair.a)
    assert state is not None and len(state.holds) == 25


def test_a_secret_or_a_large_file_is_held_but_a_prefix_is_saved(pair: SyncPair) -> None:
    pair.write(pair.a, "token.md", "ghp_" + "Q" * 36 + "\n")
    pair.write(pair.a, "notes.md", "tokens look like ghp_ and github_pat_\n")
    big = pair.specs(pair.a) / "big.bin"
    with big.open("wb") as stream:
        stream.truncate(10 * 1024 * 1024 + 1)
    pair.advance(31)
    _code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert sorted((hold["path"], hold["kind"]) for hold in item["holds"]) == [
        ("big.bin", "too_large"),
        ("token.md", "secret"),
    ]
    assert pair.remote_file("notes.md") is not None and pair.remote_file("token.md") is None
    log = (pair.state_root / "canonical-sync.log").read_text()
    assert "ghp_" not in log


def test_a_force_pushed_remote_pauses_the_catalog_without_taking_anything(pair: SyncPair) -> None:
    pair.write(pair.a, "a.md", "a\n")
    pair.advance(31)
    pair.sync(pair.a)
    pair.sync(pair.b)
    rewritten = _commit_on_remote(pair, {"other.md": "rewritten\n"}, parent=None)
    git(pair.remote, "update-ref", "refs/heads/spec-dock/canonical", rewritten)
    pair.write(pair.b, "local.md", "mine\n")
    pair.advance(31)
    head = git(pair.catalog(pair.b), "rev-parse", "HEAD")
    code, result = pair.sync(pair.b)
    item = catalog_result(result)
    assert code == 3 and result["status"] == "failed" and result["error"]["code"] == "remote_rewritten", result
    assert item["result"] == "paused" and item["paused"] == "remote_rewritten"
    assert git(pair.catalog(pair.b), "rev-parse", "HEAD") == head
    assert (pair.specs(pair.b) / "local.md").read_text() == "mine\n" and not (pair.specs(pair.b) / "other.md").exists()
    assert pair.remote_head() == rewritten
    code, result = pair.sync(pair.b)
    assert code == 3 and result["status"] == "failed" and catalog_result(result)["paused"] == "remote_rewritten"


def test_a_deleted_remote_branch_pauses_the_catalog(pair: SyncPair) -> None:
    pair.write(pair.a, "a.md", "a\n")
    pair.advance(31)
    pair.sync(pair.a)
    git(pair.remote, "update-ref", "-d", "refs/heads/spec-dock/canonical")
    code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert code == 3 and item["result"] == "paused" and item["paused"] == "remote_deleted"
    assert git(pair.remote, "rev-parse", "--verify", "--quiet", "refs/heads/spec-dock/canonical", check=False) == ""


def test_a_directory_file_conflict_pauses_as_merge_failed_and_commits_nothing(pair: SyncPair) -> None:
    pair.write(pair.a, "seed.md", "s\n")
    pair.advance(31)
    pair.sync(pair.a)
    pair.sync(pair.b)
    pair.write(pair.a, "topic", "a file\n")
    pair.write(pair.b, "topic/inner.md", "a directory\n")
    pair.advance(31)
    pair.sync(pair.a)
    head = git(pair.catalog(pair.b), "rev-parse", "HEAD")
    _code, result = pair.sync(pair.b)
    item = catalog_result(result)
    assert item["result"] == "paused" and item["paused"] == "merge_failed", result
    assert git(pair.catalog(pair.b), "rev-parse", "HEAD") != pair.remote_head()
    assert git(pair.catalog(pair.b), "rev-list", "--count", f"{head}..HEAD") == "1"  # only its own save
    assert (pair.specs(pair.b) / "topic/inner.md").read_text() == "a directory\n"
    assert not any("~" in path.name for path in pair.specs(pair.b).rglob("*"))


def test_a_broken_state_file_is_left_alone_and_reported(pair: SyncPair) -> None:
    import os

    from spec_dock.runtime.infra.canonical_state import catalog_state_dir

    directory = catalog_state_dir(pair.state_root, os.path.realpath(pair.catalog(pair.a)))
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "state.json").write_text("{broken")
    pair.write(pair.a, "x.md", "x\n")
    pair.advance(31)
    code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert code == 3 and item["result"] == "error" and item["error"]["code"] == "CANONICAL_STATE_UNREADABLE"
    assert (directory / "state.json").read_text() == "{broken" and pair.remote_file("x.md") is None


def test_a_rejected_push_is_retried_from_the_fetch_twice(pair: SyncPair, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.infra import canonical_git

    real = canonical_git.push_canonical
    calls: list[bool] = []

    def flaky(catalog: Path, *, dry_run: bool = False, **kwargs: object) -> object:
        calls.append(dry_run)
        if not dry_run and len([item for item in calls if not item]) <= 2:
            return canonical_git.PushResult("rejected", "fetch first")
        return real(catalog, dry_run=dry_run, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(canonical_git, "push_canonical", flaky)
    pair.write(pair.a, "retry.md", "r\n")
    pair.advance(31)
    code, result = pair.sync(pair.a)
    assert code == 0 and catalog_result(result)["pushed"] is True
    assert calls.count(False) == 3 and pair.remote_file("retry.md") == "r"


def _structure(pair: SyncPair, monkeypatch: pytest.MonkeyPatch) -> FakeGithub:
    from spec_dock.runtime.application import canonical_sync
    from spec_dock.runtime.infra.github_snapshot import clear_memory
    from spec_dock.runtime.infra.github_structure import GithubApi
    from tests.support.fake_github import FakeGithub

    fake = FakeGithub("example/repo")
    initiative = fake.scope("initiative", title="計画")
    fake.scope("epic", title="core", parent=initiative.number)
    clear_memory()
    monkeypatch.setattr(canonical_sync, "repository_of", lambda *_a, **_k: "github.com/example/repo")
    monkeypatch.setattr(canonical_sync, "github_api_for", lambda cwd: GithubApi(runner=fake, clock=fake.clock))
    return fake


def test_an_unchanged_structure_costs_only_the_304_probes_and_github_failures_change_nothing(
    pair: SyncPair, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = _structure(pair, monkeypatch)
    code, result = pair.sync(pair.a)
    (repository,) = result["data"]["repositories"]
    assert repository == {
        "repository": "github.com/example/repo",
        "probe": "changed",
        "refreshed": True,
        "dashboards_written": 0,  # iss-00533: always 0 since the Markdown dashboard was removed
    }
    start = len(fake.requests)
    pair.write(pair.a, "x.md", "x\n")
    pair.advance(31)
    code, result = pair.sync(pair.a)
    assert code == 0 and catalog_result(result)["pushed"] is True
    assert result["data"]["repositories"][0]["probe"] == "unchanged"
    requests = fake.requests[start:]
    assert requests and all(request.status == 304 and request.method == "GET" for request in requests)
    fake.inject(status=502, times=10)
    pair.write(pair.a, "y.md", "y\n")
    pair.advance(31)
    code, result = pair.sync(pair.a)
    assert code == 0 and catalog_result(result)["pushed"] is True and pair.remote_file("y.md") == "y"
    assert result["data"]["repositories"][0]["probe"] == "failed"


def test_registered_sync_processes_every_catalog_and_reports_one_failure_as_partial(
    pair: SyncPair, monkeypatch: pytest.MonkeyPatch
) -> None:
    _structure(pair, monkeypatch)
    for checkout in (pair.a, pair.b):
        assert pair.run(checkout, "canonical", "link")[0] == 0
    git(pair.remote, "update-ref", "-d", "refs/heads/spec-dock/canonical")
    pair.write(pair.b, "b.md", "b\n")
    pair.advance(31)
    # Clone a sees the deletion first and pauses; clone b also pauses: nothing is pushed back.
    code, result = pair.run(pair.a, "canonical", "sync", "--registered")
    catalogs = result["data"]["catalogs"]
    assert [item["paused"] for item in catalogs] == ["remote_deleted", "remote_deleted"]
    assert code == 3 and result["status"] == "failed"
    assert set(catalogs[0]) == {
        "catalog",
        "result",
        "saved_commit",
        "merged",
        "pushed",
        "conflicts",
        "holds",
        "blocking",
        "skipped_reason",
        "paused",
        "error",
    }
    assert len(result["data"]["repositories"]) == 1  # step 7 runs once even though both paused
    pair.run(pair.b, "canonical", "resume", "--push-local")
    pair.write(pair.b, "c.md", "c\n")
    pair.advance(31)
    code, result = pair.run(pair.a, "canonical", "sync", "--registered")
    results = {item["catalog"]: item for item in result["data"]["catalogs"]}
    assert code == 6 and result["status"] == "partial", result
    assert results[os.path.realpath(pair.catalog(pair.a))]["result"] == "paused"
    assert results[os.path.realpath(pair.catalog(pair.b))]["pushed"] is True


def test_a_broken_registry_stops_registered_sync_without_processing(pair: SyncPair) -> None:
    pair.state_root.mkdir(parents=True, exist_ok=True)
    (pair.state_root / "canonical-registry.json").write_text('{"version": 7}')
    code, result = pair.run(pair.a, "canonical", "sync", "--registered")
    assert code == 3 and result["error"]["code"] == "CANONICAL_REGISTRY_UNREADABLE"


def test_a_termination_request_ends_registered_sync_after_the_current_catalog(
    pair: SyncPair, monkeypatch: pytest.MonkeyPatch
) -> None:
    import signal

    from spec_dock.runtime.application import canonical_sync

    for checkout in (pair.a, pair.b):
        pair.run(checkout, "canonical", "link")
    real = canonical_sync.sync_catalog
    seen: list[str] = []

    def first_then_term(entry: object, ctx: object, **kwargs: bool) -> object:
        seen.append(entry.catalog)  # type: ignore[attr-defined]
        outcome = real(entry, ctx, **kwargs)  # type: ignore[arg-type]
        os.kill(os.getpid(), signal.SIGTERM)
        return outcome

    monkeypatch.setattr(canonical_sync, "sync_catalog", first_then_term)
    code, result = pair.run(pair.a, "canonical", "sync", "--registered")
    assert code == 0 and len(seen) == 1 and len(result["data"]["catalogs"]) == 1
    assert signal.getsignal(signal.SIGTERM) is signal.SIG_DFL


def test_the_loop_exits_at_once_when_another_runner_holds_the_lock(pair: SyncPair) -> None:
    import fcntl

    pair.state_root.mkdir(parents=True, exist_ok=True)
    with (pair.state_root / "runner.lock").open("w") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        code, result = pair.run(pair.a, "canonical", "sync", "--registered", "--loop")
    assert code == 0 and result["status"] == "unchanged"


@pytest.mark.parametrize(
    "argv",
    [
        ("canonical", "sync", "--dry-run"),
        ("canonical", "accept", "x.md", "--dry-run"),
        ("canonical", "restore", "--dry-run"),
        ("canonical", "resume", "--push-local", "--dry-run"),
        ("canonical", "sync", "--offline"),
        ("canonical", "resume", "--adopt-remote", "--offline"),
    ],
)
def test_leaves_without_a_plan_refuse_dry_run_and_offline_before_anything(
    pair: SyncPair, argv: tuple[str, ...]
) -> None:
    pair.write(pair.a, "dry.md", "d\n")
    pair.advance(31)
    head = git(pair.catalog(pair.a), "rev-parse", "HEAD")
    code, result = pair.run(pair.a, *argv)
    assert code == 2 and result["error"]["code"] == "USAGE_ERROR", result
    assert git(pair.catalog(pair.a), "rev-parse", "HEAD") == head and pair.remote_file("dry.md") is None


def test_an_offline_cycle_never_merges_a_rewrite_the_main_checkout_fetched(pair: SyncPair) -> None:
    pair.write(pair.a, "base.md", "base\n")
    pair.advance(31)
    pair.sync(pair.a)
    first = pair.remote_head()
    rewritten = _commit_on_remote(pair, {"base.md": "rewritten\n", "other.md": "o\n"}, parent=None)
    git(pair.remote, "update-ref", "refs/heads/spec-dock/canonical", rewritten)
    git(pair.a, "fetch", "-q", "origin", "+refs/heads/spec-dock/canonical:refs/remotes/origin/spec-dock/canonical")
    git(pair.a, "remote", "set-url", "origin", str(pair.tmp_path / "unreachable.git"))
    pair.write(pair.a, "mine.md", "m\n")
    pair.advance(31)
    _code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert item["error"]["code"] == "GITHUB_UNAVAILABLE" and item["merged"] is False and item["saved_commit"]
    assert (pair.specs(pair.a) / "base.md").read_text() == "base\n" and not (pair.specs(pair.a) / "other.md").exists()
    assert git(pair.catalog(pair.a), "merge-base", "--is-ancestor", first, "HEAD", check=False) == ""


def test_a_paused_catalog_keeps_its_reason_across_cycles(pair: SyncPair) -> None:
    pair.write(pair.a, "a.md", "a\n")
    pair.advance(31)
    pair.sync(pair.a)
    git(pair.remote, "update-ref", "refs/heads/spec-dock/canonical", _commit_on_remote(pair, {"x": "x"}, parent=None))
    pair.sync(pair.a)
    first = pair.state(pair.a)
    assert first is not None and first.last_error is not None and "does not descend" in first.last_error.message
    code, result = pair.sync(pair.a)
    assert code == 3 and result["error"]["code"] == "remote_rewritten"
    again = pair.state(pair.a)
    assert again is not None and again.last_error == first.last_error


def test_the_record_keeps_a_schedule_mark_written_during_the_cycle(
    pair: SyncPair, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.infra import canonical_git
    from spec_dock.runtime.infra.canonical_state import update_catalog_state

    real = canonical_git.push_canonical

    def link_meanwhile(catalog: Path, **kwargs: object) -> object:
        update_catalog_state(pair.state_root, os.path.realpath(catalog), lambda c: c.evolve(schedule="none"))  # type: ignore[union-attr]
        return real(catalog, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(canonical_git, "push_canonical", link_meanwhile)
    pair.write(pair.a, "x.md", "x\n")
    pair.advance(31)
    pair.sync(pair.a)
    state = pair.state(pair.a)
    assert state is not None and state.schedule == "none"


def test_a_nested_repository_or_a_stale_index_lock_never_stops_the_other_saves(pair: SyncPair) -> None:
    nested = pair.specs(pair.a) / "vendor"
    git(pair.tmp_path, "init", "-q", str(nested))
    (nested / "x").write_text("x\n")
    (pair.catalog(pair.a) / ".runtime").mkdir(exist_ok=True)
    (pair.catalog(pair.a) / ".runtime/index.tmp.lock").write_text("")
    pair.write(pair.a, "ok.md", "ok\n")
    pair.advance(31)
    code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert code == 0 and item["result"] == "ok" and item["pushed"], result
    assert pair.remote_file("ok.md") == "ok" and pair.remote_file("vendor/x") is None


def test_a_rename_against_an_edit_keeps_both_contents(pair: SyncPair) -> None:
    pair.write(pair.a, "old.md", "line one\nline two\n")
    pair.advance(31)
    pair.sync(pair.a)
    pair.sync(pair.b)
    (pair.specs(pair.a) / "old.md").rename(pair.specs(pair.a) / "new.md")
    pair.write(pair.b, "old.md", "line one\nedited in b\n")
    pair.sync(pair.a)
    pair.advance(31)
    pair.sync(pair.a)
    _code, result = pair.sync(pair.b, pc="mac-b")
    assert catalog_result(result)["result"] == "ok", result
    files = {path.name: path.read_text() for path in pair.specs(pair.b).rglob("*.md") if path.name != "README.md"}
    # Git follows the rename: the edit made in b lands in the renamed file; nothing is lost or marked.
    assert "new.md" in files and any("edited in b" in text for text in files.values()), files
    assert not any("<<<<<<<" in text for text in files.values())


def test_an_incoming_change_to_a_held_file_waits_with_reason_held(pair: SyncPair) -> None:
    pair.write(pair.a, "k.md", "v1\n")
    pair.advance(31)
    pair.sync(pair.a)
    pair.sync(pair.b)
    pair.write(pair.a, "k.md", "v2\n")
    pair.advance(31)
    pair.sync(pair.a)
    pair.write(pair.b, "k.md", "ghp_" + "H" * 36 + "\n")
    pair.advance(31)
    _code, result = pair.sync(pair.b)
    item = catalog_result(result)
    assert item["blocking"] == [{"path": "k.md", "reason": "held"}] and item["merged"] is False


def test_a_new_repository_whose_first_push_failed_is_created_by_the_cycle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    pair = SyncPair.create(tmp_path, monkeypatch, capsys)
    # As if the first push never happened: GitHub and the local tracking ref have no canonical yet.
    git(pair.remote, "update-ref", "-d", "refs/heads/spec-dock/canonical")
    git(pair.a, "update-ref", "-d", "refs/remotes/origin/spec-dock/canonical")
    import shutil

    from spec_dock.runtime.infra.canonical_state import catalog_state_dir

    shutil.rmtree(catalog_state_dir(pair.state_root, os.path.realpath(pair.catalog(pair.a))))
    code, result = pair.sync(pair.a)  # only the initial commit locally and no baseline: create it
    assert code == 0 and catalog_result(result)["pushed"] is True, result
    assert pair.remote_file(".spec-dock-canonical.json") is not None


def test_an_eol_attribute_never_makes_empty_commits_every_cycle(pair: SyncPair) -> None:
    pair.write(pair.a, ".gitattributes", "* text eol=lf\n")
    pair.advance(31)
    pair.sync(pair.a)
    (pair.specs(pair.a) / "doc.md").write_bytes(b"line\r\n")
    pair.advance(31)
    pair.sync(pair.a)
    head = git(pair.catalog(pair.a), "rev-parse", "HEAD")
    assert git(pair.catalog(pair.a), "status", "--porcelain") == ""
    pair.advance(31)
    code, result = pair.sync(pair.a)
    assert code == 0 and result["status"] == "unchanged" and git(pair.catalog(pair.a), "rev-parse", "HEAD") == head


def test_a_user_requiring_signed_merges_still_receives_changes(pair: SyncPair) -> None:
    git(pair.b, "config", "merge.verifySignatures", "true")
    git(pair.b, "config", "merge.autoStash", "true")
    pair.write(pair.a, "from-a.md", "a\n")
    pair.advance(31)
    pair.sync(pair.a)
    _code, result = pair.sync(pair.b)
    assert catalog_result(result)["merged"] is True and (pair.specs(pair.b) / "from-a.md").exists()
    assert git(pair.b, "stash", "list") == ""


def test_a_failed_push_auth_is_probed_again_until_it_works(pair: SyncPair) -> None:
    from spec_dock.runtime.domain.canonical_sync_state import PushAuth
    from spec_dock.runtime.infra.canonical_state import update_catalog_state

    catalog = os.path.realpath(pair.catalog(pair.a))
    update_catalog_state(
        pair.state_root,
        catalog,
        lambda c: c.evolve(push_auth=PushAuth("failed", "2026-10-26T00:00:00Z", "x")),  # type: ignore[union-attr]
    )
    pair.sync(pair.a)
    state = pair.state(pair.a)
    assert state is not None and state.push_auth is not None and state.push_auth.result == "ok"


def test_a_registered_cycle_skips_a_catalog_removed_meanwhile(pair: SyncPair) -> None:
    from spec_dock.runtime.application.canonical_sync import SyncContext, sync_catalog
    from spec_dock.runtime.domain.canonical_sync_state import RegistryEntry
    from spec_dock.runtime.infra.canonical_state import catalog_state_dir

    catalog = os.path.realpath(pair.catalog(pair.a))
    state_file = catalog_state_dir(pair.state_root, catalog) / "state.json"
    before = state_file.read_bytes()
    stale = RegistryEntry(catalog, str(pair.a), None, "git", "2026-10-26T00:00:00Z")  # no longer in the registry
    result = sync_catalog(stale, SyncContext(pair.state_root), registered=True)
    assert result.result == "skipped" and result.skipped_reason == "unregistered"
    assert state_file.read_bytes() == before


def test_detach_starts_one_runner_and_reports_it(pair: SyncPair, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.infra import canonical_scheduler_loop

    started: list[Path] = []

    def detach(root: Path, **_kwargs: object) -> int:
        started.append(root)
        return 4321

    monkeypatch.setattr(canonical_scheduler_loop, "detach", detach)
    code, result = pair.run(pair.a, "canonical", "sync", "--registered", "--loop", "--detach")
    assert code == 0 and result["status"] == "succeeded" and result["data"]["result"]["pid"] == 4321
    assert started == [pair.state_root]


def test_an_ssh_origin_refusing_the_key_is_recorded_as_push_auth_failed(pair: SyncPair, tmp_path: Path) -> None:
    fake_ssh = tmp_path / "fake-ssh"
    fake_ssh.write_text("#!/bin/sh\necho 'git@github.com: Permission denied (publickey).' >&2\nexit 255\n")
    fake_ssh.chmod(0o755)
    git(pair.a, "config", "core.sshCommand", str(fake_ssh))
    git(pair.a, "remote", "set-url", "origin", "git@github.com:example/repo.git")
    pair.write(pair.a, "x.md", "x\n")
    pair.advance(31)
    _code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert item["error"]["code"] == "CANONICAL_PUSH_AUTH_FAILED" and item["saved_commit"], result
    assert "https" in item["error"]["next_step"] and "gh auth setup-git" in item["error"]["next_step"]
    state = pair.state(pair.a)
    assert state is not None and state.push_auth is not None and state.push_auth.result == "failed"


def test_a_cycle_that_lost_its_state_never_takes_a_rewrite(pair: SyncPair) -> None:
    import shutil

    from spec_dock.runtime.infra.canonical_state import catalog_state_dir

    pair.write(pair.a, "first.md", "1\n")
    pair.advance(31)
    pair.sync(pair.a)
    first = pair.remote_head()
    pair.write(pair.a, "dropped.md", "d\n")
    pair.advance(31)
    pair.sync(pair.a)
    dropped = pair.remote_head()
    git(
        pair.remote,
        "update-ref",
        "refs/heads/spec-dock/canonical",
        _commit_on_remote(pair, {"n.md": "n"}, parent=first),
    )
    shutil.rmtree(catalog_state_dir(pair.state_root, os.path.realpath(pair.catalog(pair.a))))
    _code, result = pair.sync(pair.a)
    assert catalog_result(result)["paused"] == "remote_rewritten"
    assert dropped not in git(pair.remote, "rev-list", "refs/heads/spec-dock/canonical").split()


def _rewind_after_two_saves(pair: SyncPair) -> str:
    """GitHub drops the second of two pushed saves (a force push back to the first); returns the dropped one."""
    pair.write(pair.a, "first.md", "1\n")
    pair.advance(31)
    pair.sync(pair.a)
    first = pair.remote_head()
    pair.write(pair.a, "dropped.md", "d\n")
    pair.advance(31)
    pair.sync(pair.a)
    dropped = pair.remote_head()
    git(pair.remote, "update-ref", "refs/heads/spec-dock/canonical", first)
    return dropped


def test_a_lost_state_after_mains_fetch_of_a_rewind_never_pushes_the_dropped_commit(pair: SyncPair) -> None:
    import shutil

    from spec_dock.runtime.infra.canonical_state import catalog_state_dir

    dropped = _rewind_after_two_saves(pair)
    # main's own `git fetch` moved the tracking ref onto the rewind before the cycle saw it.
    git(pair.a, "fetch", "-q", "origin", "+refs/heads/spec-dock/canonical:refs/remotes/origin/spec-dock/canonical")
    shutil.rmtree(catalog_state_dir(pair.state_root, os.path.realpath(pair.catalog(pair.a))))
    _code, result = pair.sync(pair.a)
    assert catalog_result(result)["paused"] == "remote_rewritten"
    assert dropped not in git(pair.remote, "rev-list", "refs/heads/spec-dock/canonical").split()


def test_a_relink_after_remove_keeps_the_local_branch_as_baseline_and_never_pushes_a_rewind(pair: SyncPair) -> None:
    dropped = _rewind_after_two_saves(pair)
    code, result = pair.run(pair.a, "canonical", "remove", "--yes")
    assert code == 0, result
    code, result = pair.run(pair.a, "canonical", "link", "--no-schedule")
    assert code == 0, result
    _code, result = pair.sync(pair.a)
    assert catalog_result(result)["paused"] == "remote_rewritten"
    assert dropped not in git(pair.remote, "rev-list", "refs/heads/spec-dock/canonical").split()


def test_the_runtime_area_is_never_saved_or_taken_from_elsewhere(pair: SyncPair) -> None:
    from spec_dock.runtime.application.canonical_catalog import catalog_changes

    catalog = pair.catalog(pair.a).resolve()
    (catalog / ".gitignore").write_text("**/.workbench/*\n")  # someone dropped the .runtime/ line
    with catalog_changes(catalog, command="scope edit") as changes:
        (catalog / "e.md").write_text("e\n")
        changes.add("e.md")
    pair.advance(31)
    pair.sync(pair.a)
    tree = git(pair.remote, "ls-tree", "-r", "--name-only", "refs/heads/spec-dock/canonical").split()
    assert "e.md" in tree and not any(path.startswith(".runtime") for path in tree)
    pair.sync(pair.b)
    with_runtime = _commit_on_remote(pair, {".runtime/accepted.json": "{}"}, parent=pair.remote_head())
    git(pair.remote, "update-ref", "refs/heads/spec-dock/canonical", with_runtime)
    _code, result = pair.sync(pair.b)
    assert catalog_result(result)["paused"] == "merge_failed"


def test_an_unexpected_failure_is_recorded_in_the_state(pair: SyncPair, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application import canonical_sync

    def broken(*_args: object, **_kwargs: object) -> object:
        raise ValueError("unexpected")

    monkeypatch.setattr(canonical_sync, "classify_holds", broken)
    pair.write(pair.a, "x.md", "x\n")
    pair.advance(31)
    pair.sync(pair.a)
    state = pair.state(pair.a)
    assert state is not None and state.last_error is not None and state.last_error.code == "SYNC_FAILED"
    assert state.last_cycle is not None and state.last_cycle.result == "error"


def test_an_incoming_file_never_replaces_an_ignored_local_file(pair: SyncPair) -> None:
    pair.write(pair.a, "s.md", "s\n")
    pair.advance(31)
    pair.sync(pair.a)
    pair.sync(pair.b)
    scratch = pair.specs(pair.b) / "init-00001-x/.workbench/notes.md"
    scratch.parent.mkdir(parents=True)
    scratch.write_text("MY LOCAL SCRATCH\n")
    forced = _commit_on_remote(pair, {"init-00001-x/.workbench/notes.md": "from other pc\n"}, parent=pair.remote_head())
    git(pair.remote, "update-ref", "refs/heads/spec-dock/canonical", forced)
    _code, result = pair.sync(pair.b)
    item = catalog_result(result)
    assert item["merged"] is False and item["blocking"][0]["path"] == "init-00001-x/.workbench/notes.md", result
    assert scratch.read_text() == "MY LOCAL SCRATCH\n"


def test_a_new_file_in_a_directory_renamed_elsewhere_is_kept_without_pausing(pair: SyncPair) -> None:
    pair.write(pair.a, "init-00001-x/requirement.md", "r\n")
    pair.advance(31)
    pair.sync(pair.a)
    pair.sync(pair.b)
    (pair.specs(pair.a) / "init-00001-x").rename(pair.specs(pair.a) / "init-00001-y")
    pair.write(pair.b, "init-00001-x/new.md", "new in b\n")
    pair.sync(pair.a)
    pair.advance(31)
    pair.sync(pair.a)
    _code, result = pair.sync(pair.b)
    item = catalog_result(result)
    assert item["result"] == "ok" and item["merged"] and item["pushed"], result
    found = list(pair.specs(pair.b).rglob("new.md"))
    assert found and found[0].read_text() == "new in b\n"
    assert (pair.specs(pair.b) / "init-00001-y/requirement.md").exists()


def test_refresh_structures_runs_once_per_repository(pair: SyncPair, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application.canonical_sync import SyncContext, refresh_structures
    from spec_dock.runtime.domain.canonical_sync_state import RegistryEntry
    from spec_dock.runtime.infra.github_snapshot import clear_memory
    from spec_dock.runtime.infra.github_structure import GithubApi
    from tests.support.fake_github import FakeGithub

    fake = FakeGithub("example/repo")
    clear_memory()
    entries = [
        RegistryEntry("/x/one", str(pair.a), "github.com/example/repo", "git", "2026-10-26T00:00:00Z"),
        RegistryEntry("/x/two", str(pair.b), "github.com/example/repo", "git", "2026-10-26T00:00:00Z"),
        RegistryEntry("/x/three", str(pair.b), None, "git", "2026-10-26T00:00:00Z"),
    ]
    ctx = SyncContext(pair.state_root, github_api=lambda cwd: GithubApi(runner=fake, clock=fake.clock))
    results = refresh_structures(entries, ctx)
    assert [(item.repository, item.refreshed, item.dashboards_written) for item in results] == [
        ("github.com/example/repo", True, 0)
    ]


def test_a_directory_replaced_by_a_file_never_stops_the_other_saves(pair: SyncPair) -> None:
    pair.write(pair.a, "topic/a.md", "a\n")
    pair.advance(31)
    pair.sync(pair.a)
    import shutil

    shutil.rmtree(pair.specs(pair.a) / "topic")
    pair.write(pair.a, "topic", "now a file\n")
    pair.write(pair.a, "other.md", "o\n")
    pair.sync(pair.a)
    pair.advance(31)
    code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert code == 0 and item["result"] == "ok" and item["pushed"], result
    assert pair.remote_file("other.md") == "o" and pair.remote_file("topic") == "now a file"


def test_a_directory_replaced_by_a_link_outside_is_a_deletion_and_never_stops_the_cycle(
    pair: SyncPair, tmp_path: Path
) -> None:
    import shutil

    pair.write(pair.a, "topic/a.md", "a\n")
    pair.advance(31)
    pair.sync(pair.a)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "a.md").write_text("outside the catalog\n")
    shutil.rmtree(pair.specs(pair.a) / "topic")
    (pair.specs(pair.a) / "topic").symlink_to(outside)
    pair.write(pair.a, "other.md", "o\n")
    pair.sync(pair.a)
    pair.advance(31)
    code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert code == 0 and item["result"] == "ok" and item["pushed"], result
    assert pair.remote_file("other.md") == "o" and pair.remote_file("topic/a.md") is None


def test_a_file_replaced_by_a_directory_never_pushes_a_held_secret_inside_it(pair: SyncPair) -> None:
    pair.write(pair.a, "topic", "a file\n")
    pair.advance(31)
    pair.sync(pair.a)
    (pair.specs(pair.a) / "topic").unlink()
    pair.write(pair.a, "topic/secret.md", "ghp_" + "S" * 36 + "\n")
    pair.write(pair.a, "topic/ok.md", "fine\n")
    pair.sync(pair.a)
    pair.advance(31)
    _code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert [hold["path"] for hold in item["holds"]] == ["topic/secret.md"]
    assert pair.remote_file("topic/secret.md") is None and pair.remote_file("topic/ok.md") == "fine"


def test_a_directory_replaced_by_a_file_never_pushes_held_deletions(pair: SyncPair) -> None:
    import shutil

    for index in range(25):
        pair.write(pair.a, f"topic/{index}.md", f"{index}\n")
    pair.advance(31)
    pair.sync(pair.a)
    shutil.rmtree(pair.specs(pair.a) / "topic")
    pair.write(pair.a, "topic", "now a file\n")
    pair.sync(pair.a)
    pair.advance(31)
    _code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert len(item["holds"]) == 25 and item["pushed"] is False
    assert pair.remote_file("topic/0.md") == "0"


JUNK = ("init-00001-x/.DS_Store", "init-00001-x/Thumbs.db", "init-00001-x/._requirement.md", ".DS_Store")


def test_os_junk_files_are_never_saved_nor_counted_as_unsaved(pair: SyncPair) -> None:
    # iss-00493: Finder's .DS_Store and other OS files stay in the catalog but never reach spec-dock/canonical.
    pair.write(pair.a, "init-00001-x/requirement.md", "r\n")
    for path in JUNK:
        pair.write(pair.a, path, "os\n")
    pair.sync(pair.a)
    pair.advance(31)
    code, result = pair.sync(pair.a)
    assert code == 0 and catalog_result(result)["pushed"] is True, result
    pair.advance(301)
    code, result = pair.sync(pair.a)
    assert code == 0 and result["status"] == "unchanged", result
    tree = git(pair.remote, "ls-tree", "-r", "--name-only", "refs/heads/spec-dock/canonical").split("\n")
    assert "init-00001-x/requirement.md" in tree and not set(JUNK) & set(tree)
    assert all((pair.specs(pair.a) / path).read_text() == "os\n" for path in JUNK)
    state = pair.state(pair.a)
    assert state is not None and not set(JUNK) & set(state.pending_since)
    _code, status = pair.run(pair.a, "canonical", "status")
    assert status["data"]["changes"]["unsaved"] == 0, status["data"]["changes"]


def _commit_junk_from_an_old_version(pair: SyncPair, paths: list[str]) -> None:
    """An older SpecDock saved and pushed OS junk files; this clone takes them in."""
    forced = _commit_on_remote(pair, dict.fromkeys(paths, "os\n"), parent=pair.remote_head())
    git(pair.remote, "update-ref", "refs/heads/spec-dock/canonical", forced)
    code, result = pair.sync(pair.a)
    assert code == 0 and catalog_result(result)["merged"] is True, result


def test_status_points_out_saved_os_junk_and_its_deletion_is_saved(pair: SyncPair) -> None:
    pair.write(pair.a, "init-00001-x/requirement.md", "r\n")
    pair.advance(31)
    pair.sync(pair.a)
    _commit_junk_from_an_old_version(pair, ["init-00001-x/.DS_Store"])
    _code, status = pair.run(pair.a, "canonical", "status")
    changes = status["data"]["changes"]
    assert changes["junk_files"] == ["init-00001-x/.DS_Store"] and changes["status"] == "problem", changes
    assert "Delete" in changes["next_step"] and changes["unsaved"] == 0
    (pair.specs(pair.a) / "init-00001-x/.DS_Store").unlink()
    pair.sync(pair.a)
    pair.advance(31)
    code, result = pair.sync(pair.a)
    assert code == 0 and catalog_result(result)["pushed"] is True, result
    assert pair.remote_file("init-00001-x/.DS_Store") is None
    _code, status = pair.run(pair.a, "canonical", "status")
    changes = status["data"]["changes"]
    assert changes["junk_files"] == [] and changes["status"] == "ok" and changes["next_step"] is None, changes


def test_deleting_25_saved_os_junk_files_is_saved_without_a_hold(pair: SyncPair) -> None:
    pair.write(pair.a, "plan.md", "p\n")
    pair.advance(31)
    pair.sync(pair.a)
    junk = [f"00000-00999/iss-{index:05d}/.DS_Store" for index in range(25)]
    _commit_junk_from_an_old_version(pair, junk)
    for path in junk:
        (pair.specs(pair.a) / path).unlink()
    pair.sync(pair.a)
    pair.advance(31)
    code, result = pair.sync(pair.a)
    item = catalog_result(result)
    assert code == 0 and item["holds"] == [] and item["pushed"] is True, result
    tree = git(pair.remote, "ls-tree", "-r", "--name-only", "refs/heads/spec-dock/canonical").split("\n")
    assert not set(junk) & set(tree) and "plan.md" in tree


def _cyclic_structure(pair: SyncPair, monkeypatch: pytest.MonkeyPatch) -> FakeGithub:
    fake = _structure(pair, monkeypatch)
    for number in range(3, 8):
        fake.scope("issue", parent=2, number=number, title=f"private title {number}")
    for source, target in ((3, 4), (4, 3), (5, 6), (6, 5)):
        fake.block(source, by=target)
    return fake


@pytest.mark.parametrize("registered", [False, True])
def test_canonical_sync_reports_cycles_after_saving_and_again_on_304(
    pair: SyncPair, monkeypatch: pytest.MonkeyPatch, registered: bool
) -> None:
    from spec_dock.cli import main
    from spec_dock.runtime.infra.github_snapshot import SnapshotStore
    from spec_dock.runtime.infra.github_structure import GithubRepository

    fake = _cyclic_structure(pair, monkeypatch)
    extra = ("--registered",) if registered else ()
    if registered:
        for checkout in (pair.a, pair.b):
            assert pair.run(checkout, "canonical", "link")[0] == 0
    pair.write(pair.a, "draft.md", "saved\n")
    pair.advance(31)
    code, result = pair.sync(pair.a, *extra)
    assert (code, result["status"]) == (7, "partial"), result
    assert result["error"]["code"] == "DEPENDENCY_CYCLE"
    assert result["effects"] and pair.remote_file("draft.md") == "saved"
    assert any(item["pushed"] for item in result["data"]["catalogs"])
    assert all(item["result"] == "ok" for item in result["data"]["catalogs"])
    assert "spec-dock workspace validate" in result["recovery"]["instructions"]
    assert "spec-dock workspace sync --source github" in result["recovery"]["instructions"]
    (row,) = result["data"]["repositories"]
    assert row["probe"] == "changed" and row["refreshed"]
    assert [item["details"]["members"] for item in row["findings"]] == [[3, 4], [5, 6]]
    assert row["findings"][0]["details"]["edges"] == [
        {"from": 3, "to": 4, "kind": "dependency", "declared_by": 3},
        {"from": 4, "to": 3, "kind": "dependency", "declared_by": 4},
    ]
    snapshot, _ = SnapshotStore(pair.state_root, GithubRepository.parse(row["repository"])).load()
    assert snapshot and snapshot.issues[7].title == "private title 7"
    if registered:
        assert (pair.specs(pair.b) / "draft.md").read_text() == "saved\n"
    code, reused = pair.sync(pair.a, *extra)
    assert code == 7 and not reused["effects"]
    (unchanged,) = reused["data"]["repositories"]
    assert unchanged["probe"] == "unchanged" and unchanged["findings"] == row["findings"]
    assert main(["--project", str(pair.a), "canonical", "sync", *extra]) == 7
    output = pair.capsys.readouterr()
    assert output.out.count("finding [DEPENDENCY_CYCLE]") == 2 and '"declared_by": 3' in output.out
    assert "DEPENDENCY_CYCLE" in output.err
    fake.issue(3).blocked_by.clear()
    fake.issue(5).blocked_by.clear()
    fake.touch(7)
    code, fixed = pair.sync(pair.a, *extra)
    assert code == 0 and "findings" not in fixed["data"]["repositories"][0]


def test_canonical_sync_preview_of_saved_cycles_survives_probe_errors(
    pair: SyncPair, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.infra import github_snapshot

    fake = _cyclic_structure(pair, monkeypatch)
    assert pair.sync(pair.a)[0] == 7
    fake.inject(status=502, times=10)
    code, result = pair.sync(pair.a)
    assert code == 7 and result["data"]["repositories"][0]["probe"] == "failed"
    assert all(f["details"]["stale"] for f in result["data"]["repositories"][0]["findings"])

    def after_refresh(*args, **kwargs):
        raise OSError("cannot finish reading the response")

    monkeypatch.setattr(github_snapshot, "ensure_fresh", after_refresh)
    pair.write(pair.a, "during.md", "saved despite probe failure")
    pair.advance(31)
    code, result = pair.sync(pair.a)
    assert code == 7 and pair.remote_file("during.md") == "saved despite probe failure"
    (row,) = result["data"]["repositories"]
    assert row["probe"] == "failed" and not row["refreshed"]
    assert len(row["findings"]) == 2 and all(f["details"]["stale"] for f in row["findings"])


def test_canonical_sync_catalog_failure_has_priority_over_dependency_cycles(
    pair: SyncPair, monkeypatch: pytest.MonkeyPatch
) -> None:
    _cyclic_structure(pair, monkeypatch)
    for checkout in (pair.a, pair.b):
        assert pair.run(checkout, "canonical", "link")[0] == 0
    git(pair.remote, "update-ref", "-d", "refs/heads/spec-dock/canonical")
    for expected in (3, 6):
        code, result = pair.sync(pair.a, "--registered")
        assert code == expected and result["error"]["code"] == "remote_deleted"
        assert bool(result["effects"]) == (expected == 6)
        assert "spec-dock canonical status" in result["recovery"]["instructions"]
        (row,) = result["data"]["repositories"]
        assert row["findings"][0]["details"]["edges"][0]["declared_by"] == 3
        if expected == 3:
            pair.run(pair.b, "canonical", "resume", "--push-local")
            pair.write(pair.b, "other.md", "survives\n")
            pair.advance(31)
    assert pair.remote_file("other.md") == "survives"


def test_resident_sync_logs_only_cycles_and_runs_again(pair: SyncPair, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application import canonical_sync
    from spec_dock.runtime.domain.canonical_scheduler import LOG_FILE

    fake = _cyclic_structure(pair, monkeypatch)
    assert pair.run(pair.a, "canonical", "link")[0] == 0
    root = pair.state_root
    first = canonical_sync.run_cycle_once(root)
    assert first and first.repositories[0].findings
    log = root / LOG_FILE
    (line,) = [line for line in log.read_text().splitlines() if "DEPENDENCY_CYCLE" in line]
    assert all(
        part in line
        for part in ("error", "github.com/example/repo", "stale=false", "components=2", "3 -> 4", "declared_by=3")
    )
    assert "private title" not in line
    with monkeypatch.context() as patch:

        def fail(*args, **kwargs):
            raise TimeoutError("log locked")

        patch.setattr(canonical_sync, "append_log", fail)
        assert canonical_sync.run_cycle_once(root)
    fake.issue(3).blocked_by.clear()
    fake.issue(5).blocked_by.clear()
    fake.touch(7)
    last = canonical_sync.run_cycle_once(root)
    assert last and not last.repositories[0].findings
    assert log.read_text().count("DEPENDENCY_CYCLE") == 1
    assert last.catalogs[0].result == "ok"


def test_canonical_sync_no_snapshot_is_not_a_cycle_and_pr_failure_preserves_cycles(
    pair: SyncPair, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.infra.github_structure import GithubStructureClient, GithubStructureError

    fake = _cyclic_structure(pair, monkeypatch)
    fake.inject(status=502, times=10)
    code, result = pair.sync(pair.a)
    (row,) = result["data"]["repositories"]
    assert code == 0 and row["probe"] == "failed" and "findings" not in row
    fake.clear_faults()

    def fail_pr(_client):
        raise GithubStructureError("GITHUB_UNAVAILABLE", "failed PR read")

    monkeypatch.setattr(GithubStructureClient, "fetch_pull_requests", fail_pr)
    code, result = pair.sync(pair.a)
    (row,) = result["data"]["repositories"]
    assert code == 7 and row["refreshed"] and row["probe"] == "changed"
    assert len(row["findings"]) == 2 and not row["findings"][0]["details"]["stale"]


def test_canonical_sync_keeps_catalog_error_and_displays_cycle_details(
    pair: SyncPair, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.cli import main
    from spec_dock.runtime.infra.canonical_state import catalog_state_dir

    _cyclic_structure(pair, monkeypatch)
    directory = catalog_state_dir(pair.state_root, os.path.realpath(pair.catalog(pair.a)))
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "state.json").write_text("{broken")
    code, result = pair.sync(pair.a)
    assert code == 3 and result["error"]["code"] == "CANONICAL_STATE_UNREADABLE"
    assert catalog_result(result)["result"] == "error"
    assert len(result["data"]["repositories"][0]["findings"]) == 2
    assert main(["--project", str(pair.a), "canonical", "sync"]) == 3
    output = pair.capsys.readouterr()
    assert "CANONICAL_STATE_UNREADABLE" in output.err and output.out.count("finding [DEPENDENCY_CYCLE]") == 2


def test_summary_save_restore_and_conflict(pair: SyncPair) -> None:
    path = "summaries/s-1234.json"
    pair.write(pair.a, path, '{"title":"base","purpose":"read","entries":[]}\n')
    pair.advance(31)
    assert catalog_result(pair.sync(pair.a)[1])["pushed"]
    pair.sync(pair.b)
    assert (pair.specs(pair.b) / path).read_text().strip() == pair.remote_file(path)
    from spec_dock.runtime.application.todo_aggregate import read_catalog

    code, result = pair.run(pair.b, "todo", "list")
    assert code == 0 and not result["warnings"] and not result["data"]["result"]["items"]
    reading = read_catalog(pair.catalog(pair.b), str(pair.b), user_layer=None)
    assert reading.classified and not reading.classified.warnings and not reading.classified.valid
    for checkout, title in ((pair.a, "a"), (pair.b, "b")):
        pair.write(checkout, path, '{"title":"' + title + '","purpose":"read","entries":[]}\n')
    pair.advance(31)
    pair.sync(pair.a)
    item = catalog_result(pair.sync(pair.b)[1])
    assert item["pushed"] and item["conflicts"][0]["path"] == path
    assert pair.remote_file(item["conflicts"][0]["copy"]) == '{"title":"b","purpose":"read","entries":[]}'
