"""`spec-dock todo` in a checkout (iss-00549): records in the catalog's todos/, never GitHub.

The world is a linked canonical clone with the fake gh on PATH; HOME, XDG_CONFIG_HOME and XDG_STATE_HOME point
into the temporary directory, so the user's settings file is never read or written.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock.runtime.application import todo_common
from tests.support.canonical_writes import WriteWorld

if TYPE_CHECKING:
    from collections.abc import Callable

START = datetime(2026, 11, 4, 1, 0, tzinfo=timezone.utc)
AGENT = (
    "--by",
    "agent",
    "--role",
    "iss-00549 の担当",
    "--body",
    "背景と問い",
    "--reply-to",
    "Orca の担当",
    "--effort",
    "10m",
)


class Clock:
    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta: float) -> None:
        self.now += timedelta(**delta)


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> WriteWorld:
    built = WriteWorld.create(tmp_path, monkeypatch, capsys)
    built.scope("initiative", 1, "plan")
    built.scope("epic", 2, "core", parent=1)
    built.scope("issue", 531, "葉の作業", parent=2)
    code, payload = built.run("scope", "list")  # saves the structure snapshot
    assert code == 0, payload
    return built


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    fixed = Clock()
    monkeypatch.setattr(todo_common, "utc_now", fixed)
    return fixed


def todo(world: WriteWorld, *argv: str, checkout: Path | None = None) -> tuple[int, dict[str, Any]]:
    # Existing scenarios model human input unless they name an agent. Omission tests call main directly.
    if argv[0] in {"add", "update", "done", "snooze", "cancel", "reopen"} and "--by" not in argv:
        argv = (*argv, "--by", "human")
    return world.run("todo", *argv, checkout=checkout)


def added(world: WriteWorld, *argv: str) -> dict[str, Any]:
    code, payload = todo(world, "add", *argv)
    assert code == 0, payload
    return payload["data"]["result"]


def legacy_checklist(world: WriteWorld, *args: str) -> dict[str, Any]:
    title = args[args.index("--title") + 1]
    result = added(world, "--title", title)
    key = result["todo"]["id"]
    for i, arg in enumerate(args):
        if arg == "--item":
            added(world, "--parent", key, "--title", args[i + 1])
    path = world.catalog / result["path"]
    record = json.loads(path.read_text())
    record["kind"] = "checklist"
    path.write_text(json.dumps(record))
    code, payload = todo(world, "show", key)
    assert code == 0 and payload["data"]["result"]["derived"]["legacy_checklist"]
    return payload["data"]["result"]


def text(world: WriteWorld, *argv: str) -> str:
    from spec_dock.cli import main

    world.capsys.readouterr()
    main(["--project", str(world.main), "todo", *argv])
    return world.capsys.readouterr().out


def codes(payload: dict[str, Any]) -> list[str]:
    return [item["code"] for item in payload["warnings"]]


def test_reply_target_warnings_are_for_parents_and_do_not_block_saves(world: WriteWorld, clock: Clock) -> None:
    from spec_dock.cli import main

    warning = "TODO_REPLY_TARGET_INVALID"
    code, created = todo(world, "add", "--title", "確認")
    assert code == 0 and warning in codes(created)
    assert created["warnings"][0]["details"]["reason"] == "no_target"
    key = created["data"]["result"]["todo"]["id"]
    for target in ("画面で回答してください", "dispatch:example", "bot:One\nTwo", ""):
        code, updated = todo(world, "update", key, "--reply-to", target)
        assert code == 0 and warning in codes(updated)
        view = updated["data"]["result"]
        assert view["warnings_detail"] == updated["warnings"]
        assert view["todo"]["reply_to"] == target
        assert updated["warnings"][0]["details"]["reason"] == ("unsupported" if target else "no_target")
    child = added(world, "--parent", key, "--title", "子")
    assert child["warnings_detail"] == []
    assert warning not in codes(todo(world, "update", key + ".1", "--title", "改")[1])
    for argv in (["add", "--title", "確認"], ["update", key, "--note", "追記"]):
        world.capsys.readouterr()
        assert main(["--project", str(world.main), "todo", *argv, "--by", "human"]) == 0
        err = world.capsys.readouterr().err
        assert warning in err and "--reply-to" in err and "本文" in err
    code, fixed = todo(world, "update", key, "--reply-to", "bot:Example Team")
    assert code == 0 and warning not in codes(fixed)
    assert todo(world, "show", key)[1]["data"]["result"]["todo"]["reply_to"] == "bot:Example Team"
    # Existing agent records require a nonblank value, even if it is not a usable handle.
    agent = (
        "add",
        "--title",
        "確認",
        "--kind",
        "check",
        "--by",
        "agent",
        "--role",
        "worker",
        "--body",
        "確認事項",
        "--effort",
        "5m",
    )
    code, invalid = todo(world, *agent, "--reply-to", "")
    assert code == 2 and invalid["error"]["code"] == "TODO_INVALID"
    code, described = todo(world, *agent, "--reply-to", "画面で回答")
    assert code == 0 and warning in codes(described)
    key = described["data"]["result"]["todo"]["id"]
    assert todo(world, "update", key, "--reply-to", "")[0] == 2


def test_a_task_lives_in_the_catalog_and_is_seen_from_another_worktree(world: WriteWorld, clock: Clock) -> None:
    before = len(world.requests())
    result = added(world, "--title", "窓口に電話する")
    todo_id = result["todo"]["id"]
    assert result["path"] == f"todos/2026-11/{todo_id}.json"
    assert result["todo"]["kind"] == "todo" and result["todo"]["due"] == "2026-11-04T05:00:00Z"
    assert result["ref"] == f"example/repo/{todo_id}" and result["repository"] == "github.com/example/repo"
    record_path = world.catalog / result["path"]
    assert json.loads(record_path.read_text(encoding="utf-8"))["id"] == todo_id
    worktree = world.worktree("wt")
    code, listed = todo(world, "list", checkout=worktree)
    assert code == 0, listed
    document = listed["data"]["result"]
    assert document["schema"] == "specdock.todo-list/v1" and document["mode"] == "repository"
    assert [item["todo"]["id"] for item in document["items"]] == [todo_id]
    (row,) = document["repositories"]
    assert row["status"] == "ok" and row["counts"]["open"] == 1 and row["hidden"] is False
    code, done = todo(world, "done", todo_id, "--note", "済んだ", "--record", "log.md")
    assert code == 0, done
    assert record_path.is_file() and json.loads(record_path.read_text(encoding="utf-8"))["status"] == "done"
    assert [changeset["paths"] for changeset in world.changesets()] == [[result["path"]], [result["path"]]]
    for argv in (
        ("show", todo_id),
        ("check",),
        ("settings",),
        ("list", "--status", "all"),
        ("reopen", todo_id),
        ("update", todo_id, "--title", "窓口に電話する（再）"),
        ("snooze", todo_id, "--until", "1d"),
        ("cancel", todo_id, "--reason", "不要になった"),
    ):
        code, payload = todo(world, *argv)
        assert code == 0, (argv, payload)
    assert len(world.requests()) == before  # nothing reached GitHub


def test_an_agent_must_give_its_fields_and_nothing_is_written(world: WriteWorld, clock: Clock) -> None:
    code, payload = todo(world, "add", "--title", "選ぶ", "--by", "agent", "--kind", "decide")
    assert (code, payload["error"]["code"]) == (2, "TODO_INVALID")
    assert set(payload["error"]["details"]["missing"]) == {
        "role",
        "body",
        "reply_to",
        "effort",
        "options",
        "recommendation",
    }
    assert not (world.catalog / "todos").exists() and world.changesets() == []
    result = added(
        world,
        "--title",
        "選ぶ",
        "--kind",
        "decide",
        *AGENT,
        "--option",
        "a=A にする",
        "--option",
        "b=B にする",
        "--recommend",
        "a",
        "--reason",
        "速い",
        "--due",
        "2d",
    )
    assert result["todo"]["options"] == [{"key": "a", "text": "A にする"}, {"key": "b", "text": "B にする"}]
    assert result["todo"]["due"] == "2026-11-06T01:00:00Z"
    code, payload = todo(world, "done", result["todo"]["id"], "--choice", "z")
    assert (code, payload["error"]["code"]) == (2, "TODO_INVALID")
    code, payload = todo(world, "done", result["todo"]["id"], "--choice", "a", "--by", "human")
    assert code == 0 and payload["data"]["result"]["todo"]["resolution"]["choice"] == "a"
    code, payload = todo(world, "done", result["todo"]["id"])
    assert (code, payload["error"]["code"]) == (3, "TODO_STATE_INVALID")
    code, payload = todo(world, "reopen", result["todo"]["id"])
    assert code == 0 and payload["data"]["result"]["todo"]["resolution"] is None


def test_subtasks_and_a_checklist(world: WriteWorld, clock: Clock) -> None:
    parent = added(world, "--title", "親")["todo"]["id"]
    for title in ("一", "二"):
        result = added(world, "--parent", parent, "--title", title)
    assert [item["id"] for item in result["todo"]["subtasks"]] == [f"{parent}.1", f"{parent}.2"]
    code, payload = todo(world, "add", "--parent", f"{parent}.1", "--title", "孫")
    assert (code, payload["error"]["code"]) == (2, "TODO_NESTING_TOO_DEEP")
    code, payload = todo(world, "done", parent)
    assert (code, payload["error"]["code"]) == (3, "TODO_SUBTASKS_OPEN")
    code, payload = todo(world, "done", f"{parent}.1")
    assert code == 0 and payload["data"]["result"]["derived"]["parent_closable"] is False
    code, payload = todo(world, "done", f"{parent}.2")
    assert code == 0 and payload["data"]["result"]["derived"]["parent_closable"] is True
    code, payload = todo(world, "show", parent)
    assert payload["data"]["result"]["derived"]["parent_closable"] is True
    assert payload["data"]["result"]["next_step"] == f"spec-dock todo done {parent}"
    code, payload = todo(world, "show", f"{parent}.9")
    assert (code, payload["error"]["code"]) == (3, "TODO_NOT_FOUND")
    bundle = legacy_checklist(world, "--title", "まとめて", "--kind", "checklist", *AGENT, "--item", "A", "--item", "B")
    assert [item["title"] for item in bundle["todo"]["subtasks"]] == ["A", "B"]
    assert bundle["todo"]["due"] == "2026-11-04T05:00:00Z"
    bundle_id = bundle["todo"]["id"]
    todo(world, "done", f"{bundle_id}.1")
    code, payload = todo(world, "show", bundle_id)
    assert payload["data"]["result"]["derived"]["open_subtasks"] == [{"id": f"{bundle_id}.2", "title": "B"}]
    assert "残り 1 件" in text(world, "show", bundle_id)
    code, payload = todo(world, "cancel", bundle_id, "--reason", "不要", "--include-subtasks")
    assert code == 0 and payload["data"]["result"]["todo"]["status"] == "cancelled"
    code, payload = todo(world, "add", "--parent", bundle_id, "--title", "X")
    assert (code, payload["error"]["code"]) == (3, "TODO_PARENT_CLOSED")


def test_due_overdue_snooze_and_order(world: WriteWorld, clock: Clock) -> None:
    late = added(world, "--title", "遅れ", "--due", "1h")["todo"]["id"]
    later = added(world, "--title", "あとで", "--due", "3d")["todo"]["id"]
    sleepy = added(world, "--title", "寝かせる", "--due", "5d")["todo"]["id"]
    code, payload = todo(world, "add", "--title", "過去", "--due", "2026-11-01")
    assert (code, payload["error"]["code"]) == (2, "TODO_INVALID")
    code, payload = todo(world, "snooze", sleepy, "--until", "1d")
    assert code == 0 and payload["data"]["result"]["todo"]["status"] == "snoozed"
    clock.advance(hours=2)
    code, payload = todo(world, "list")
    items = payload["data"]["result"]["items"]
    assert [item["todo"]["id"] for item in items] == [late, later]
    assert items[0]["derived"]["overdue"] is True
    assert payload["data"]["result"]["repositories"][0]["counts"]["overdue"] == 1
    code, payload = todo(world, "list", "--overdue")
    assert [item["todo"]["id"] for item in payload["data"]["result"]["items"]] == [late]
    clock.advance(days=1)
    code, payload = todo(world, "list")
    ids = [item["todo"]["id"] for item in payload["data"]["result"]["items"]]
    assert sleepy in ids


def test_limits_warn_and_settings_layers(world: WriteWorld, clock: Clock, tmp_path: Path) -> None:
    config = tmp_path / "home/.config/spec-dock/config.json"
    config.parent.mkdir(parents=True)
    config.write_text(json.dumps({"schema": "specdock.config/v1", "todo": {"parent_limit": 1, "subtask_limit": 1}}))
    added(world, "--title", "人のもの")  # a person's task is not counted
    first = added(world, "--title", "一", "--kind", "check", *AGENT)
    code, payload = todo(world, "add", "--title", "二", "--kind", "check", *AGENT)
    assert code == 0 and "TODO_LIMIT_EXCEEDED" in codes(payload)
    warning = next(item for item in payload["warnings"] if item["code"] == "TODO_LIMIT_EXCEEDED")
    assert warning["details"]["kind"] == "repository" and warning["details"]["source"] == "user"
    assert (warning["details"]["count"], warning["details"]["limit"]) == (2, 1)
    parent = first["todo"]["id"]
    added(world, "--parent", parent, "--title", "s1")
    code, payload = todo(world, "add", "--parent", parent, "--title", "s2")
    assert code == 0 and any(
        item["details"].get("kind") == "subtasks"
        for item in payload["warnings"]
        if item["code"] == "TODO_LIMIT_EXCEEDED"
    )
    (world.catalog / "todos/settings.json").write_text(
        json.dumps({"schema": "specdock.todo-settings/v1", "parent_limit": 50})
    )
    code, payload = todo(world, "settings")
    values = payload["data"]["result"]["values"]
    assert values["parent_limit"] == {"value": 50, "source": "repository"}
    assert values["subtask_limit"] == {"value": 1, "source": "user"}
    assert values["default_due"] == {"value": "4h", "source": "default"}
    config.write_text("{")
    code, payload = todo(world, "list")
    assert code == 0 and "TODO_SETTINGS_INVALID" in codes(payload)
    code, payload = todo(world, "settings")
    layers = {layer["layer"]: layer["state"] for layer in payload["data"]["result"]["layers"]}
    assert layers == {"user": "invalid", "repository": "ok"}


def test_settings_outside_a_checkout(world: WriteWorld, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from spec_dock.cli import main

    outside = tmp_path / "nowhere"
    outside.mkdir()
    capsys.readouterr()
    assert main(["--project", str(outside), "todo", "settings", "--json"]) == 0
    result = json.loads(capsys.readouterr().out)["data"]["result"]
    layers = {layer["layer"]: layer["state"] for layer in result["layers"]}
    assert layers == {"user": "missing", "repository": "not_applicable"}


def test_scopes_are_marks_only(world: WriteWorld, clock: Clock) -> None:
    code, before = world.run("dependency", "check", "iss-531")
    result = added(world, "--title", "止める", "--blocks", "iss-531", "--scope", "epic-2")
    assert result["todo"]["scopes"] == {"related": ["epic-00002"], "blocks": ["iss-00531"]}
    code, payload = todo(world, "add", "--title", "知らない", "--scope", "iss-999")
    assert code == 0 and "TODO_SCOPE_UNKNOWN" in codes(payload)
    code, payload = todo(world, "add", "--title", "形が違う", "--scope", "issue-1")
    assert (code, payload["error"]["code"]) == (2, "TODO_INVALID")
    added(world, "--title", "関係なし")
    code, payload = todo(world, "list", "--scope", "iss-00531")
    assert [item["todo"]["id"] for item in payload["data"]["result"]["items"]] == [result["todo"]["id"]]
    code, payload = todo(world, "list", "--blocking")
    assert [item["todo"]["id"] for item in payload["data"]["result"]["items"]] == [result["todo"]["id"]]
    code, payload = todo(world, "update", result["todo"]["id"], "--remove-blocks", "iss-531", "--add-scope", "iss-531")
    assert code == 0 and payload["data"]["result"]["todo"]["scopes"]["blocks"] == []
    assert payload["data"]["result"]["todo"]["history"][-1]["fields"] == ["scopes"]
    code, after = world.run("dependency", "check", "iss-531")
    assert after["data"] == before["data"]


def test_readiness_code_never_reads_todos() -> None:
    root = Path(__file__).resolve().parents[2] / "src/spec_dock/runtime"
    for relative in (
        "domain/canonical_readiness.py",
        "application/canonical_scope_read.py",
        "application/work_start.py",
        "application/canonical_work.py",
    ):
        assert "todo" not in (root / relative).read_text(encoding="utf-8"), relative


def test_conflict_copies_duplicates_and_broken_records(world: WriteWorld, clock: Clock) -> None:
    result = added(world, "--title", "元")
    todo_id = result["todo"]["id"]
    path = world.catalog / result["path"]
    copy = path.with_name(f"{todo_id}.conflict-pc-20261104t010000z.json")
    copy.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    for argv in (("list",), ("show", todo_id), ("check",)):
        code, payload = todo(world, *argv)
        assert code == 0 and "TODO_CONFLICT_COPY" in codes(payload), argv
    copy.unlink()
    other = world.catalog / "todos/2026-10" / path.name
    other.parent.mkdir()
    other.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    code, payload = todo(world, "check")
    assert code == 7 and "TODO_ID_DUPLICATE" in [item["code"] for item in payload["data"]["result"]["errors"]]
    code, payload = todo(world, "done", todo_id)
    assert (code, payload["error"]["code"]) == (3, "TODO_ID_AMBIGUOUS")
    other.unlink()
    record = json.loads(path.read_text(encoding="utf-8"))
    record["status"] = "nope"
    path.write_text(json.dumps(record), encoding="utf-8")
    code, payload = todo(world, "check")
    errors = payload["data"]["result"]["errors"]
    assert code == 7 and {item["source"] for item in errors} == {"python", "cue"}
    assert all(item["file"] == result["path"] for item in errors)
    changesets = len(world.changesets())
    code, payload = todo(world, "done", todo_id)
    assert (code, payload["error"]["code"]) == (3, "TODO_RECORD_INVALID")
    record["schema"] = "specdock.todo/v9"
    path.write_text(json.dumps(record), encoding="utf-8")
    code, payload = todo(world, "update", todo_id, "--title", "x")
    assert (code, payload["error"]["code"]) == (3, "TODO_SCHEMA_UNSUPPORTED")
    code, payload = todo(world, "list")
    assert code == 0 and "TODO_RECORD_INVALID" in codes(payload)
    assert payload["data"]["result"]["repositories"][0]["invalid_files"] == [result["path"]]
    assert len(world.changesets()) == changesets


def test_check_without_cue_uses_python_only(world: WriteWorld, clock: Clock, monkeypatch: pytest.MonkeyPatch) -> None:
    added(world, "--title", "ふつう")
    import shutil

    real_which: Callable[..., Any] = shutil.which
    monkeypatch.setattr(shutil, "which", lambda name, *a, **k: None if name == "cue" else real_which(name, *a, **k))
    code, payload = todo(world, "check")
    assert code == 0 and "TODO_CUE_SKIPPED" in codes(payload)
    assert payload["data"]["result"]["cue"]["status"] == "skipped"


def test_an_unlinked_checkout_stops_before_writing(world: WriteWorld, clock: Clock) -> None:
    (world.main / "spec-dock/initiatives").unlink()
    for argv in (("add", "--title", "x"), ("list",), ("check",), ("settings",)):
        code, payload = todo(world, *argv)
        assert (code, payload["error"]["code"]) == (3, "CANONICAL_NOT_LINKED"), argv
        assert payload["error"]["details"]["next_step"] == "spec-dock canonical link"
    assert world.changesets() == []


def test_dry_run_plans_without_writing(world: WriteWorld, clock: Clock) -> None:
    code, payload = todo(world, "add", "--title", "試し", "--dry-run")
    assert code == 0 and payload["status"] == "planned"
    assert payload["data"]["result"]["todo"]["title"] == "試し"
    assert not (world.catalog / "todos").exists() and world.changesets() == []


def test_todos_do_not_disturb_the_scope_checks(world: WriteWorld, clock: Clock) -> None:
    code, scopes_before = world.run("scope", "list")
    code, validate_before = world.run("workspace", "validate")
    code, check_before = world.run("scope", "check", "iss-531")
    added(world, "--title", "置く")
    (world.catalog / "todos/settings.json").write_text(json.dumps({"schema": "specdock.todo-settings/v1"}))
    code, scopes_after = world.run("scope", "list")
    assert len(scopes_after["data"]["result"]["items"]) == len(scopes_before["data"]["result"]["items"])
    code, validate_after = world.run("workspace", "validate")
    assert (code, validate_after["data"]) == (validate_before["exit_code"], validate_before["data"])
    assert not any("MISPLACED" in json.dumps(item) for item in validate_after["warnings"])
    code, check_after = world.run("scope", "check", "iss-531")
    assert (check_after["exit_code"], check_after["data"]["result"]["errors"]) == (
        check_before["exit_code"],
        check_before["data"]["result"]["errors"],
    )


def test_a_busy_catalog_lock_stops_before_writing(
    world: WriteWorld, clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.application import todo_commands
    from spec_dock.runtime.infra.catalog_lock import CatalogLock

    monkeypatch.setattr(todo_commands, "CATALOG_LOCK_TIMEOUT", 0.2)
    with CatalogLock(world.catalog.resolve(), timeout=1):
        code, payload = todo(world, "add", "--title", "待つ")
    assert (code, payload["error"]["code"]) == (3, "CANONICAL_LOCK_BUSY")
    assert not (world.catalog / "todos").exists() and world.changesets() == []


def test_a_checkout_without_origin_still_works_with_a_null_ref(world: WriteWorld, clock: Clock) -> None:
    from tests.support.canonical_repo import git

    git(world.main, "remote", "rename", "origin", "upstream")
    result = added(world, "--title", "どこでも")
    assert result["ref"] is None and result["repository"] is None
    code, payload = todo(world, "list")
    assert code == 0 and payload["data"]["result"]["repositories"][0]["repository"] is None


def test_check_answer_privacy(world: WriteWorld, clock: Clock) -> None:
    result = added(world, "--title", "問")
    path = world.catalog / result["path"]
    record = result["todo"]
    record["status"] = "answered"
    event = dict(record["history"][0], action="answered", note="private-answer")
    record["history"].append(event)
    path.write_text(json.dumps(record))
    code, payload = todo(world, "check")
    assert code == 0 and payload["data"]["result"]["cue"]["status"] == "checked"
    for note in ("private-answer\0", ["private-answer"], "\ud800"):
        event["note"] = note
        path.write_text(json.dumps(record))
        code, payload = todo(world, "check")
        assert code == 7 and "private-answer" not in json.dumps(payload)
        assert payload["data"]["result"]["errors"][0]["file"] == result["path"]
    path.write_bytes(b"\xff")
    assert todo(world, "check")[0] == 7


def test_todo_revision_and_answer(world: WriteWorld, clock: Clock, monkeypatch: pytest.MonkeyPatch) -> None:
    from hashlib import sha256

    from spec_dock.runtime.application import todo_commands as commands
    from spec_dock.runtime.domain.todo_record import TodoError
    from spec_dock.runtime.infra.github_structure import GithubRepository

    item = added(world, "--title", "問")
    path = world.catalog / item["path"]
    todo_id = item["todo"]["id"]
    repo = GithubRepository(*item["repository"].split("/")[1:])

    def revision() -> str:
        return sha256(
            b"\0".join([
                repo.key.encode(),
                str(world.catalog.resolve()).encode(),
                item["path"].encode(),
                path.read_bytes(),
            ])
        ).hexdigest()

    old = revision()
    assert todo(world, "show", todo_id)[1]["data"]["result"]["revision"] == old

    def save(version: str, allowed: bool = True) -> Any:
        return commands.save_answer(world.catalog, repo, todo_id, " 甲\n🙂 ", version, recheck=lambda: allowed)

    before = world.changesets()
    for version, allowed in [(old, False), ("", True), ("0" * 64, True)]:
        with pytest.raises(TodoError):
            save(version, allowed)
        assert revision() == old and before == world.changesets()
    saved = save(old)
    assert saved.exit_code == 0 and saved.data.result["revision"] == revision()
    assert len(world.changesets()) == len(before) + 1
    with pytest.raises(TodoError, match="TODO_ANSWER_STALE"):
        save(old)
    copy = path.with_name(todo_id + ".conflict-other.json")
    copy.write_bytes(path.read_bytes())
    with pytest.raises(TodoError, match="TODO_CONFLICT_COPY"):
        save(revision())
    assert todo(world, "done", todo_id)[1]["error"]["code"] == "TODO_CONFLICT_COPY"
    copy.rename(path.with_name("t-0000.conflict-other.json"))
    assert save(revision()).warnings
    from spec_dock.runtime.application import canonical_catalog

    def fail(*args: object) -> None:
        raise OSError("unavailable")

    monkeypatch.setattr(canonical_catalog, "write_changeset", fail)
    partial = save(revision())
    assert partial.exit_code == 6 and partial.effects[0].status == "succeeded"
    assert len(json.loads(path.read_bytes())["history"]) == 4


def test_todo_serialized_writers_and_publication(
    world: WriteWorld, clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from spec_dock.runtime.application.todo_commands import save_answer
    from spec_dock.runtime.domain.todo_record import TodoError
    from spec_dock.runtime.infra.file_publication import FilePublicationIncomplete
    from spec_dock.runtime.infra.todo_store import TodoStore

    item = added(world, "--title", "問")
    path = world.catalog / item["path"]
    task = item["todo"]["id"]
    store = TodoStore(world.catalog)
    from spec_dock.runtime.application.todo_list import todo_revision

    def version() -> str:
        return todo_revision(store, None, path, path.read_bytes())

    def save(revision: str) -> Any:
        return save_answer(world.catalog, None, task, "甲", revision, recheck=lambda: True)

    save(version())
    old = version()
    entered = Event()
    release = Event()

    def hold() -> bool:
        entered.set()
        return release.wait(10)

    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(save_answer, world.catalog, None, task, "乙", old, recheck=hold)
        assert entered.wait(10)
        second = pool.submit(save, old)
        release.set()
        assert first.result().exit_code == 0
        with pytest.raises(TodoError, match="TODO_ANSWER_STALE"):
            second.result()
    assert json.loads(path.read_bytes())["history"][-1]["note"] == "乙"
    original = TodoStore.write_replace
    before = len(world.changesets())

    def replace(self: TodoStore, path: Path, record: dict[str, object], expected: Any) -> None:
        path.write_bytes(path.read_bytes() + b" ")
        original(self, path, record, expected)

    monkeypatch.setattr(TodoStore, "write_replace", replace)
    with pytest.raises(TodoError):
        save(version())
    assert path.read_bytes().endswith(b" ") and len(world.changesets()) == before
    for confirmed in (False, True):

        def fail(self: TodoStore, path: Path, record: dict[str, object], expected: Any, ok: bool = confirmed) -> None:
            if ok:
                original(self, path, record, expected)
            raise FilePublicationIncomplete("not for display", confirmed=ok)

        monkeypatch.setattr(TodoStore, "write_replace", fail)
        result = save(version())
        assert result.exit_code == 6 and result.effects[0].status == ("succeeded" if confirmed else "unknown")
        assert len(world.changesets()) == before + int(confirmed)


def test_todo_rejects_misplaced_and_links(world: WriteWorld, clock: Clock, tmp_path: Path) -> None:
    item = added(world, "--title", "問")
    path = world.catalog / item["path"]
    task = item["todo"]["id"]
    raw = path.read_bytes()
    for change in ({"id": "t-0001"}, {"created_at": "2025-02-01T00:00:00Z"}):
        path.write_text(json.dumps(item["todo"] | change))
        assert todo(world, "done", task)[1]["error"]["code"] == "TODO_RECORD_MISPLACED"
    path.write_bytes(raw)
    before = world.changesets()
    for target in (path, path.parent, path.parent.parent):
        outside = tmp_path / "moved"
        target.rename(outside)
        target.symlink_to(outside)
        assert todo(world, "done", task)[0] == 3
        if target == world.catalog / "todos":
            code, result = todo(world, "check")
            assert code == 3 and result["error"]["code"] == "TODO_RECORD_INVALID"
            step = result["error"]["details"]["next_step"]
            assert "physical directory" in step and "spec-dock todo check" not in step
        target.unlink()
        outside.rename(target)
        assert path.read_bytes() == raw and world.changesets() == before


def test_todo_handoff_text(world: WriteWorld, clock: Clock) -> None:
    from spec_dock.runtime.domain.todo_record import transition
    from spec_dock.runtime.infra.todo_store import encode

    item = legacy_checklist(world, "--title", "問", "--kind", "checklist", "--item", "済")
    task = item["todo"]["id"]
    path = world.catalog / item["path"]
    child = task + ".1"
    record = transition(item["todo"], "done", target=child, by="human", role=None, now=item["todo"]["created_at"])
    for action, note in [("answer", "甲\n\x1b Bearer synthetictoken"), ("answer", "乙"), ("collect", None)]:
        record = transition(record, action, by="agent", role=None, now=item["todo"]["created_at"], note=note)
        path.write_bytes(encode(record))
        shown = text(world, "show", child)
        data = todo(world, "show", task)[1]["data"]["result"]
        assert data["revision"] in shown and "synthetictoken" not in shown and "[redacted]" in shown
        assert "甲" in shown and "\x1b" not in shown and "human" in shown
        if action == "answer":
            assert not data["derived"]["parent_closable"] and "todo done" not in shown
            assert "回収待ち" in text(world, "list", "--status", "answered")
            assert "answered=1" in text(world, "list")
        else:
            assert "乙" in shown and "answer_collected" in shown
            assert f"--expect-collection {data['derived']['collection_id']}" in shown
            assert "回収済み" in text(world, "list")


def test_todo_collect_cli(world: WriteWorld, clock: Clock, tmp_path: Path) -> None:
    from spec_dock.runtime.application.todo_commands import save_answer
    from spec_dock.runtime.infra.github_structure import GithubRepository

    item = legacy_checklist(world, "--title", "問", "--kind", "checklist", "--item", "子")
    task = item["todo"]["id"]
    path = world.catalog / item["path"]
    repo = GithubRepository("example", "repo")

    def show() -> dict[str, Any]:
        return todo(world, "show", task)[1]["data"]["result"]

    def answer(note: str) -> None:
        assert save_answer(world.catalog, repo, task, note, show()["revision"], recheck=lambda: True).exit_code == 0

    answer("甲")
    previous = show()["revision"]
    answer("乙")
    revision = show()["revision"]
    before = path.read_bytes(), world.changesets()
    for args in [
        (task + ".1",),
        (item["ref"],),
        (task, "--expect-revision", "A" * 64),
        (task, "--by", "agent"),
        (task, "--role", "x"),
        (task, "--all-repositories"),
    ]:
        assert todo(world, "collect", *args)[0] == 2
    assert todo(world, "done", task, "--expect-collection", "bad")[0] == 2
    assert todo(world, "collect", task, "--expect-revision", previous)[1]["error"]["code"] == "TODO_ANSWER_STALE"
    args = ("collect", task, "--expect-revision", revision)
    code, plan = todo(world, *args, "--dry-run")
    assert code == 0 and plan["status"] == "planned"
    planned = plan["data"]["result"]["derived"]["collection_id"]
    assert before == (path.read_bytes(), world.changesets())
    code, success = todo(world, *args)
    assert code == 0 and success["status"] == "succeeded"
    result = success["data"]["result"]
    assert result == show()
    old = result["derived"]["collection_id"]
    assert old != planned and result["todo"]["history"][result["derived"]["answer_index"]]["note"] == "乙"
    assert not todo(world, "list", "--status", "answered")[1]["data"]["result"]["items"]
    assert todo(world, "collect", task)[1]["error"]["code"] == "TODO_ANSWER_STATE"
    assert todo(world, "done", task, "--expect-collection", planned)[1]["error"]["code"] == "TODO_ANSWER_STALE"
    answer("丙")
    assert todo(world, "done", task, "--expect-collection", old)[1]["error"]["code"] == "TODO_ANSWER_STATE"
    assert "丙" in text(world, "collect", task)
    current = show()
    latest = current["derived"]["collection_id"]
    before = path.read_bytes(), world.changesets()
    for action, extras in [("done", ["--by", "agent"]), ("cancel", ["--reason", "理由"])]:
        for bulk in [[], ["--include-subtasks"]]:
            code, failed = todo(world, action, task, "--expect-collection", old, *extras, *bulk)
            assert code == 3 and failed["error"]["code"] == "TODO_ANSWER_STALE"
            assert before == (path.read_bytes(), world.changesets())
    applied = tmp_path / "applied"
    applied.write_text(current["todo"]["history"][current["derived"]["answer_index"]]["note"])
    assert applied.read_text() == "丙"
    assert todo(world, "done", task, "--expect-collection", latest, "--include-subtasks")[0] == 2
    assert (
        todo(
            world,
            "done",
            task,
            "--by",
            "agent",
            "--expect-collection",
            latest,
            "--record",
            "log.md",
            "--include-subtasks",
        )[0]
        == 0
    )
    assert show()["todo"]["subtasks"][0]["status"] == "done"
    assert todo(world, "reopen", task)[0] == 0 and show()["derived"]["collection_id"] == latest


OPTIONS = ("--option", "a=初案", "--option", "b=別案")
RECOMMEND = ("--recommend", "a", "--reason", "早い")
DECISION = ("--body", "比較", *OPTIONS, *RECOMMEND)


def saved_state(world: WriteWorld) -> tuple[dict[Path, bytes], object]:
    return ({p: p.read_bytes() for p in (world.catalog / "todos").rglob("*") if p.is_file()}, world.changesets())


def rejected(world: WriteWorld, argv: tuple[str, ...], missing: list[str], field: str) -> None:
    before = saved_state(world)
    for flags in ((), ("--dry-run",)):
        code, payload = todo(world, *argv, *flags)
        assert code == 2 and payload["error"]["code"] == "TODO_INVALID", (argv, payload)
        details = payload["error"]["details"]
        assert sorted(details["missing"]) == sorted(missing), argv
        problems = details["problems"]
        assert any(p["field"] == field and p["message"] for p in problems), problems
        assert saved_state(world) == before


@pytest.mark.parametrize("actor", [("--by", "human"), (*AGENT[:4], *AGENT[6:])])
def test_decision_add(world: WriteWorld, clock: Clock, actor: tuple[str, ...], tmp_path: Path) -> None:
    add = ("add", "--title", "決定", "--kind", "decide", *actor)
    body = ("--body", "比較")
    file = tmp_path / "body.txt"
    file.write_text("", encoding="utf-8")
    for args, missing, field in (
        ((), ["body", "options", "recommendation"], "body"),
        (("--body-file", str(file), *OPTIONS, *RECOMMEND), ["body"], "body"),
        (("--body", " \r\t\n\f", *OPTIONS, *RECOMMEND), ["body"], "body"),
        ((*body, *RECOMMEND), ["options"], "options"),
        ((*body, "--option", "a=A", *RECOMMEND), ["options"], "options"),
        ((*body, *OPTIONS), ["recommendation"], "recommendation"),
        ((*body, *OPTIONS, "--recommend", "a", "--reason", " "), ["recommendation"], "recommendation.reason"),
        ((*body, *OPTIONS, "--recommend", "z", "--reason", "早い"), [], "recommendation.key"),
        ((*body, "--option", "a=A", "--option", "a=B", *RECOMMEND), [], "options.1.key"),
        ((*body, "--option", "a=A", "--option", "b= ", *RECOMMEND), [], "options.1.text"),
    ):
        rejected(world, (*add, *args), missing, field)
    file.write_text("比較", encoding="utf-8")
    for body_args, extra in ((body, ()), (("--body-file", str(file)), ("--option", "c=延期"))):
        result = added(world, *add[1:], *body_args, *OPTIONS, *extra, *RECOMMEND)
        record = result["todo"]
        assert json.loads((world.catalog / result["path"]).read_bytes()) == record
        assert record["body"] == "比較" and record["recommendation"] == {"key": "a", "reason": "早い"}
        expected = [{"key": "a", "text": "初案"}, {"key": "b", "text": "別案"}]
        assert record["options"] == expected + ([{"key": "c", "text": "延期"}] if extra else [])


def test_partial_recommendation_is_rejected_before_build(world: WriteWorld, clock: Clock) -> None:
    task = added(world, "--title", "選ぶ", "--kind", "decide", *DECISION)["todo"]
    for command in (("add", "--title", "一般"), ("add", "--title", "判断", "--kind", "decide"), ("update", task["id"])):
        for part in (("--recommend", "b"), ("--reason", "変更")):
            rejected(world, (*command, *part), ["recommendation"], "recommendation")


def legacy(world: WriteWorld, **fields: object) -> dict[str, Any]:
    result = added(world, "--title", "旧記録")
    result["todo"].update(fields)
    (world.catalog / result["path"]).write_text(json.dumps(result["todo"]), encoding="utf-8")
    return result


@pytest.mark.parametrize("child", [False, True])
def test_update_note_history(world: WriteWorld, clock: Clock, child: bool) -> None:
    task = legacy_checklist(world, "--title", "親", "--kind", "checklist", "--item", "子", "--item", "兄弟")
    path = world.catalog / task["path"]
    expected = task["todo"]
    expected["extra"] = {"keep": True}
    path.write_text(json.dumps(expected), encoding="utf-8")
    item = expected["subtasks"][0] if child else expected
    update = ("update", item["id"], "--by", "agent", "--role", "担当")
    clock.advance(seconds=1)
    now = "2026-11-04T01:00:01Z"
    for note, title, fields in (
        ("確認待ち", None, []),
        ("確認待ち", None, []),
        ("同値", item["title"], []),
        ("", None, []),
        ("  ", None, []),
        ("変更", "改題", ["title"]),
    ):
        before = saved_state(world)
        titles = ("--title", title) if title is not None else ()
        if fields:
            item["title"] = title
        expected["updated_at"] = item["updated_at"] = now
        expected["history"].append({
            "action": "subtask_updated" if child else "updated",
            "target": item["id"] if child else None,
            "at": now,
            "by": "agent",
            "role": "担当",
            "note": note,
            "fields": fields,
        })
        for flags, status in ((("--dry-run",), "planned"), ((), "succeeded")):
            code, payload = todo(world, *update, *titles, "--note", note, *flags)
            assert code == 0 and payload["status"] == status, payload
            assert payload["effects"] == [{"kind": "todo", "status": status, "target": task["path"]}]
            assert payload["data"]["result"]["todo"] == expected
            if flags:
                assert saved_state(world) == before
            else:
                assert json.loads(path.read_bytes()) == expected

    before = saved_state(world)
    for args in ((), ("--title", "改題")):
        code, payload = todo(world, *update, *args)
        assert code == 0 and payload["status"] == "unchanged"
        assert payload["data"]["result"]["todo"] == expected
        assert saved_state(world) == before


def test_note_does_not_bypass_update_checks(world: WriteWorld, clock: Clock) -> None:
    parent = legacy(world, kind="decide")["todo"]["id"]
    added(world, "--parent", parent, "--title", "子")
    rejected(
        world, ("update", parent, "--kind", "decide", "--note", "確認"), ["body", "options", "recommendation"], "body"
    )
    before = saved_state(world)
    for flags in ((), ("--dry-run",)):
        code, payload = todo(world, "update", f"{parent}.1", "--body", "禁止", "--note", "確認", *flags)
        assert code == 2 and payload["error"]["code"] == "TODO_INVALID"
        assert saved_state(world) == before


def test_decision_update(world: WriteWorld, clock: Clock, tmp_path: Path) -> None:
    task = added(world, "--title", "普通")
    update = ("update", task["todo"]["id"])
    all_missing = ["body", "options", "recommendation"]
    rejected(world, (*update, "--kind", "decide"), all_missing, "body")
    assert todo(world, *update, "--kind", "decide", *DECISION)[0] == 0
    rejected(world, (*update, "--body", ""), ["body"], "body")
    empty = tmp_path / "empty"
    empty.touch()
    rejected(world, (*update, "--body-file", str(empty)), ["body"], "body")
    rejected(world, (*update, "--option", "a=唯一"), ["options"], "options")
    rejected(world, (*update, "--option", "b=B", "--option", "c=C"), [], "recommendation.key")
    code, payload = todo(world, *update, "--option", "a=A", "--option", "c=C")
    assert code == 0
    record = payload["data"]["result"]["todo"]
    assert record["recommendation"] == {"key": "a", "reason": "早い"}
    assert [opt["key"] for opt in record["options"]] == ["a", "c"]

    old = legacy(world, kind="decide")
    parent = old["todo"]["id"]
    update = ("update", parent)
    rejected(world, (*update, "--kind", "decide"), all_missing, "body")
    rejected(world, (*update, "--body", "比較"), ["options", "recommendation"], "options")
    for argv in (
        (*update, "--title", "改題"),
        (*update, "--due", "2d"),
        ("add", "--parent", parent, "--title", "子"),
        ("update", f"{parent}.1", "--title", "子の改題"),
        ("done", f"{parent}.1"),
        ("done", parent),
    ):
        assert todo(world, *argv)[0] == 0, argv
    rejected(world, (*update, "--kind", "decide", "--by", "agent", "--role", "担当"), all_missing, "options")
    code, payload = todo(world, *update, *DECISION)
    assert code == 0, payload
    record = json.loads((world.catalog / old["path"]).read_bytes())
    assert record == payload["data"]["result"]["todo"]
    assert record["status"] == "done" and record["history"][-1]["fields"] == all_missing
    assert record["body"] == "比較" and record["recommendation"]["key"] == "a"
    other = legacy(world, kind="decide")["todo"]["id"]
    assert todo(world, "update", other, "--kind", "check")[0] == 0


@pytest.mark.parametrize("with_cue", [True, False])
def test_check_missing_content(
    world: WriteWorld, clock: Clock, monkeypatch: pytest.MonkeyPatch, with_cue: bool
) -> None:
    import shutil

    from spec_dock.cli import main

    if not with_cue:
        real_which: Callable[..., Any] = shutil.which
        monkeypatch.setattr(shutil, "which", lambda name, *a, **k: None if name == "cue" else real_which(name, *a, **k))
    plain = added(world, "--title", "親")
    added(world, "--parent", plain["todo"]["id"], "--title", "子")
    decision = legacy(world, kind="decide")
    assert todo(world, "snooze", decision["todo"]["id"], "--until", "1d")[0] == 0
    blank = legacy(world, kind="check", body=" \t\n")
    empty = legacy(world, kind="act", body="")
    one = legacy(
        world,
        kind="decide",
        body="比較",
        options=[{"key": "a", "text": "A"}],
        recommendation={"key": "a", "reason": "速い"},
    )
    no_rec = added(world, "--title", "未推薦", "--body", "比較", *OPTIONS)
    no_rec["todo"]["kind"] = "decide"
    (world.catalog / no_rec["path"]).write_text(json.dumps(no_rec["todo"]), encoding="utf-8")
    added(world, "--title", "充足", "--kind", "decide", *DECISION)
    assert todo(world, "done", legacy(world, kind="decide")["todo"]["id"])[0] == 0
    assert todo(world, "cancel", legacy(world)["todo"]["id"], "--reason", "不要")[0] == 0
    expected = {
        plain["path"]: ["body"],
        decision["path"]: ["body", "options", "recommendation"],
        blank["path"]: ["body"],
        empty["path"]: ["body"],
        one["path"]: ["options"],
        no_rec["path"]: ["recommendation"],
    }
    for valid in (True, False):
        if not valid:
            legacy(world, kind="decide", origin={"by": "agent", "role": "担当"})
            legacy(world, status="broken")
            legacy(world, status="broken", body="\ud800")
            legacy(world, status="broken", body="末尾\udfff")
            bad_key: object
            for task, bad_key in zip([legacy(world), legacy(world)], ([], {}), strict=True):
                task["todo"]["recommendation"] = {"key": bad_key, "reason": "不正"}
                (world.catalog / task["path"]).write_text(json.dumps(task["todo"]), encoding="utf-8")
        before = saved_state(world)
        code, payload = todo(world, "check")
        result = payload["data"]["result"]
        count = 9 if valid else 15
        assert result["valid"] is valid and result["checked_files"] == count
        assert code == (0 if valid else 7)
        if valid:
            assert result["errors"] == []
        else:
            assert payload["error"]["code"] == "TODO_CHECK_FAILED" and result["errors"]
            assert sum(e["field"] == "recommendation.key" and e["source"] == "python" for e in result["errors"]) == 2
        assert payload["warnings"] == result["warnings"]
        assert ("TODO_CUE_SKIPPED" in codes(payload)) is (not with_cue)
        warnings = [w for w in payload["warnings"] if w["code"] == "TODO_CONTENT_MISSING"]
        assert len(warnings) == len(expected)
        assert {w["details"]["path"]: w["details"]["missing"] for w in warnings} == expected
        for warning in warnings:
            details = warning["details"]
            assert details["id"] == Path(details["path"]).stem
            assert details["path"] in warning["message"]
            assert f"todo update {details['id']}" in details["next_step"]
            for name in details["missing"]:
                assert name in warning["message"]
                for flag in {
                    "body": ["--body"],
                    "options": ["--option"],
                    "recommendation": ["--recommend", "--reason"],
                }[name]:
                    assert flag in details["next_step"]
        world.capsys.readouterr()
        assert main(["--project", str(world.main), "todo", "check"]) == code
        output = world.capsys.readouterr()
        assert (
            f"valid={str(valid).lower()} files={count} errors={len(result['errors'])} cue={result['cue']['status']}"
            in output.out.splitlines()
        )
        assert output.err.count("warning [TODO_CONTENT_MISSING]") == len(expected)
        assert "TODO_CONTENT_MISSING" not in output.out
        assert saved_state(world) == before


def test_clear_decision_fields(world: WriteWorld, clock: Clock) -> None:
    for first, flags, keys in (
        (True, ("--clear-options",), []),
        (False, ("--clear-options",), []),
        (False, ("--clear-options", "--clear-recommendation") * 2, []),
        (False, ("--clear-recommendation",) * 2, ["a", "b"]),
        (False, ("--option", "c=C", "--clear-recommendation"), ["c"]),
    ):
        item = added(world, "--title", "判断", "--kind", "decide", *DECISION)
        original = item["todo"]
        task = original["id"]
        update: tuple[str, ...] = ("update", task)
        if first:
            update += ("--kind", "check")
        else:
            code, converted = todo(world, *update, "--kind", "check")
            assert code == 0
            for field in ("options", "recommendation"):
                assert converted["data"]["result"]["todo"][field] == original[field]
        code, payload = todo(world, *update, *flags)
        assert code == 0 and payload["status"] == "succeeded", payload
        record = payload["data"]["result"]["todo"]
        assert record["kind"] == "check" and record["recommendation"] is None
        assert [option["key"] for option in record["options"]] == keys
        assert record == json.loads((world.catalog / item["path"]).read_bytes())
        assert record == todo(world, "show", task)[1]["data"]["result"]["todo"]


def test_clear_history(world: WriteWorld, clock: Clock) -> None:
    item = added(world, "--title", "確認", "--kind", "check", *DECISION)
    expected = item["todo"]
    for second, (flag, fields, note) in enumerate(
        (
            ("--clear-recommendation", ["recommendation"], None),
            ("--clear-options", ["options"], "整理"),
            ("--clear-options", [], None),
            ("--clear-options", [], "確認済み"),
        ),
        1,
    ):
        clock.advance(seconds=1)
        before = saved_state(world)
        expected["recommendation"] = None
        if flag == "--clear-options":
            expected["options"] = []
        if fields or note:
            expected["updated_at"] = stamp = f"2026-11-04T01:00:0{second}Z"
            expected["history"].append({
                "action": "updated",
                "target": None,
                "at": stamp,
                "by": "human",
                "role": None,
                "note": note,
                "fields": fields,
            })
        args = ("update", expected["id"], flag) + (("--note", note) if note else ())
        for flags, status in ((("--dry-run",), "planned"), ((), "succeeded" if fields or note else "unchanged")):
            code, payload = todo(world, *args, *flags)
            assert code == 0 and payload["status"] == status
            assert payload["effects"] == [{"kind": "todo", "status": status, "target": item["path"]}]
            assert payload["data"]["result"]["todo"] == expected
            if status == "succeeded":
                assert json.loads((world.catalog / item["path"]).read_bytes()) == expected
            else:
                assert saved_state(world) == before


def test_clear_conflicts(world: WriteWorld, clock: Clock) -> None:
    task = added(world, "--title", "確認", "--kind", "check", *DECISION)["todo"]["id"]
    update = ("update", task, "--note", "未保存", "--title", "別名")
    added(world, "--parent", task, "--title", "子")
    child = ("update", task + ".1")
    setting: tuple[str, ...]
    for flag in ("--clear-options", "--clear-recommendation"):
        rejected(world, (*child, flag), [], "subtask")
        rejected(world, (*child, flag, *RECOMMEND), [], "subtask")
        for setting in (("--recommend", ""), ("--reason", ""), RECOMMEND):
            for args in ((flag, *setting), (*setting, flag)):
                rejected(world, (*update, *args), [], "recommendation")
    for setting in (("--option", ""), (*OPTIONS, *RECOMMEND)):
        for args in (("--clear-options", *setting), (*setting, "--clear-options")):
            rejected(world, (*update, *args), [], "options")
    rejected(world, (*update, "--option", ""), [], "options")
    rejected(world, (*update, "--recommend", "", "--reason", ""), [], "recommendation.key")
    rejected(world, (*update, "--option", "c=C"), [], "recommendation.key")
    assert todo(world, *child, "--title", "子改題", "--note", "変更")[0] == 0


def test_clear_decision_and_resolution_guards(world: WriteWorld, clock: Clock) -> None:
    task = added(world, "--title", "判断", "--kind", "decide", *DECISION)["todo"]["id"]
    update = ("update", task, "--note", "確認")
    for actor in (("--by", "human"), ("--by", "agent", "--role", "担当")):
        rejected(world, (*update, *actor, "--clear-options"), ["options", "recommendation"], "options")
        rejected(world, (*update, *actor, "--clear-recommendation"), ["recommendation"], "recommendation")
    old = legacy(world, kind="decide")["todo"]["id"]
    rejected(world, ("update", old, "--clear-options"), ["body", "options", "recommendation"], "body")
    assert todo(world, "snooze", task, "--until", "1d")[0] == 0
    rejected(world, (*update, "--clear-recommendation"), ["recommendation"], "recommendation")
    assert todo(world, *update, "--kind", "check")[0] == 0
    rejected(world, (*update, "--kind", "decide", "--clear-options"), ["options", "recommendation"], "options")
    assert todo(world, "done", task, "--choice", "a")[0] == 0
    rejected(world, (*update, "--clear-options"), [], "resolution.choice")
    code, result = todo(world, *update, "--clear-recommendation")
    assert code == 0 and result["data"]["result"]["todo"]["resolution"]["choice"] == "a"
    code, reopened = todo(world, "reopen", task)
    assert code == 0
    history = reopened["data"]["result"]["todo"]["history"]
    assert history[-1]["resolution"]["choice"] == "a"
    code, cleared = todo(world, *update, "--clear-options")
    assert code == 0 and cleared["data"]["result"]["todo"]["history"][:-1] == history


@pytest.mark.parametrize("decision", [False, True])
def test_clear_answer_guards(world: WriteWorld, clock: Clock, decision: bool) -> None:
    from spec_dock.runtime.application.todo_commands import save_answer
    from spec_dock.runtime.infra.github_structure import GithubRepository

    args = ("--kind", "decide", *DECISION) if decision else ("--kind", "check")
    task = added(world, "--title", "問", *args)["todo"]["id"]
    repo = GithubRepository("example", "repo")

    def show() -> dict[str, Any]:
        return todo(world, "show", task)[1]["data"]["result"]

    def answer(note: str) -> None:
        assert save_answer(world.catalog, repo, task, note, show()["revision"], recheck=lambda: True).exit_code == 0

    def blocked(*argv: str, error: str = "TODO_ANSWER_STATE") -> None:
        before = saved_state(world)
        for flags in ((), ("--dry-run",)):
            code, payload = todo(world, *argv, *flags)
            assert code == 3 and payload["error"]["code"] == error, payload
            assert saved_state(world) == before

    update = ("update", task, "--clear-options")
    answer("甲")
    answer("乙")
    blocked(*update)
    blocked("update", task, "--clear-recommendation", "--note", "未保存")
    code, collected = todo(world, "collect", task, "--expect-revision", show()["revision"])
    assert code == 0
    first = collected["data"]["result"]
    old = first["derived"]["collection_id"]
    assert first["todo"]["history"][first["derived"]["answer_index"]]["note"] == "乙"
    if decision:
        blocked(*update, "--note", "未保存")
        blocked("update", task, "--clear-recommendation")
    else:
        before = saved_state(world)
        code, unchanged = todo(world, *update)
        assert code == 0 and unchanged["status"] == "unchanged" and saved_state(world) == before
        code, noted = todo(world, *update, "--note", "確認済み")
        assert code == 0 and noted["status"] == "succeeded"
        current = show()
        assert current["todo"]["history"][:-1] == first["todo"]["history"]
        assert current["todo"]["history"][-1]["fields"] == []
        for key in ("answer_state", "answer_index", "collection_id"):
            assert current["derived"][key] == first["derived"][key]
    answer("丙")
    blocked(*update)
    assert todo(world, "collect", task)[0] == 0
    latest = show()["derived"]["collection_id"]
    assert latest != old
    for action, extras in (("done", ("--by", "agent", "--record", "log.md")), ("cancel", ("--reason", "中止"))):
        close = (action, task, *extras, "--expect-collection")
        blocked(*close, old, error="TODO_ANSWER_STALE")
        assert todo(world, *close, latest)[0] == 0
        if decision:
            blocked(*update)
        assert todo(world, "reopen", task)[0] == 0
        assert show()["derived"]["collection_id"] == latest
        blocked(*update, "--title", "変更")
        if decision:
            blocked(*update)


@pytest.mark.parametrize("action", ["add", "update", "done", "snooze", "cancel", "reopen"])
def test_missing_actor_rejected_before_write(world: WriteWorld, monkeypatch: pytest.MonkeyPatch, action: str) -> None:
    from spec_dock.cli import main

    task = added(world, "--title", "確認", "--by", "human")["todo"]["id"]
    if action == "reopen":
        assert todo(world, "done", task, "--by", "human")[0] == 0
    args = {
        "add": ["--title", "追加"],
        "update": [task, "--title", "変更"],
        "done": [task],
        "snooze": [task, "--until", "1d"],
        "cancel": [task, "--reason", "不要"],
        "reopen": [task],
    }[action]

    def snapshot() -> dict[Path, bytes]:
        return {path: path.read_bytes() for path in (world.catalog / "todos").rglob("*") if path.is_file()}

    before = snapshot(), world.changesets()
    for flags in ([], ["--json"], ["--yes"], ["-y"], ["--non-interactive"], ["--json", "--yes", "--non-interactive"]):
        monkeypatch.setattr(sys.stdin, "isatty", lambda tty=bool(flags): tty)
        for dry in ([], ["--dry-run"]):
            world.capsys.readouterr()
            code = main(["--project", str(world.main), "todo", action, *args, *flags, *dry])
            captured = world.capsys.readouterr()
            assert code == 2, (flags, dry, captured)
            if "--json" in flags:
                error = json.loads(captured.out)["error"]
                assert error["code"] == "TODO_INVALID"
                assert error["details"]["missing"] == ["--by"]
                message = error["message"]
            else:
                assert "TODO_INVALID" in captured.err
                message = captured.err
            assert "--by agent" in message and "--by human" in message and "操作した者" in message
            assert (snapshot(), world.changesets()) == before


@pytest.mark.parametrize("failure", [None, "missing", "closed", OSError, ValueError])
def test_missing_actor_unavailable_stdin(
    monkeypatch: pytest.MonkeyPatch, failure: str | type[Exception] | None
) -> None:
    from argparse import Namespace

    from spec_dock.runtime.application import todo_commands

    class Broken:
        closed = failure == "closed"

        def isatty(self) -> bool:
            if isinstance(failure, type):
                raise failure()
            return True

    stream = None if failure is None else object() if failure == "missing" else Broken()
    monkeypatch.setattr(sys, "stdin", stream)
    with pytest.raises(todo_commands.TodoError, match="--by"):
        todo_commands._actor(Namespace(by=None, role=None, json=False, yes=False, non_interactive=False))


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX pseudo-terminal")
def test_actor_terminal_and_redirected_output(world: WriteWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    import os

    from spec_dock.cli import main

    master, slave = os.openpty()
    with os.fdopen(master, "rb", buffering=0), os.fdopen(slave) as terminal:
        monkeypatch.setattr(sys, "stdin", terminal)

        def run(*args: str) -> None:
            assert main(["--project", str(world.main), "todo", *args]) == 0, world.capsys.readouterr()

        run("add", "--title", "本人")
        (path,) = (world.catalog / "todos").glob("*/*.json")
        key = path.stem
        assert json.loads(path.read_bytes())["origin"]["by"] == "human"
        for argv in (
            ("update", key, "--title", "変更"),
            ("snooze", key, "--until", "1d"),
            ("cancel", key, "--reason", "取消"),
            ("reopen", key),
            ("done", key),
        ):
            run(*argv)
            assert json.loads(path.read_bytes())["history"][-1]["by"] == "human"
        run("reopen", key, "--by", "agent")
        assert json.loads(path.read_bytes())["history"][-1]["by"] == "agent"
        run("done", key, "--by", "human")
        assert json.loads(path.read_bytes())["history"][-1]["by"] == "human"


def test_explicit_actor_history(world: WriteWorld, tmp_path: Path) -> None:
    item = added(world, "--title", "確認", "--by", "human")
    key = item["todo"]["id"]
    path = world.catalog / item["path"]
    body = tmp_path / "body.md"
    body.write_text("本人への依頼")
    for args in (
        ("update", key, "--body-file", str(body)),
        ("add", "--parent", key, "--title", "子"),
        ("update", f"{key}.1", "--title", "子の変更"),
        ("done", key, "--include-subtasks"),
    ):
        before = path.read_bytes(), world.changesets()
        assert world.run("todo", *args, "--by", "agent", "--dry-run")[0] == 0
        assert before == (path.read_bytes(), world.changesets())
        assert world.run("todo", *args, "--by", "agent")[0] == 0
        saved = json.loads(path.read_bytes())
        assert saved["origin"]["by"] == "human" and saved["body"] == body.read_text()
        assert saved["history"][-1]["by"] == "agent"
    assert saved["subtasks"][0]["status"] == "done"
    assert world.run("todo", "add", "--title", "不足", "--by", "agent")[0] == 2
    assert world.run("todo", "add", "--title", "無効", "--by", "other")[0] == 2


def test_summary(world: WriteWorld, clock: Clock) -> None:
    task = added(world, "--title", "A", "--kind", "check")
    key = task["todo"]["id"]
    for args in [("add", "--title", "old"), ("update", key)]:
        code, payload = todo(world, *args, "--kind", "checklist")
        assert code == 2 and "summary" in payload["error"]["message"]
    assert task["derived"]["display_group"] == "確認"
    assert "今日まで・仕事が止まっている" in text(world, "list")

    def summary(*args: str) -> dict[str, Any]:
        code, payload = todo(world, "summary", *args)
        assert code == 0, payload
        return payload["data"]["result"]

    create = ("create", "--title", "A", "--purpose", "確認する。", "--by", "human")
    child = summary(*create, "--entry", "1=github.com/example/other#t-0001", "--entry", f"2={key}")
    assert child["remaining"] == 2 and child["unknown"][0]["number"] == 1 and child["next"][0]["id"] == key
    parent = summary(*create, "--entry", "1=" + child["id"])
    assert parent["next"][0]["id"] == child["id"]
    for ref in (key, parent["id"]):
        assert todo(world, "summary", *create, "--entry", "1=" + ref)[0] == 2
    assert todo(world, "done", key)[0] == 0
    assert not summary("show", parent["id"])["closed"]
    summary("edit", child["id"], "--by", "human", "--remove", "github.com/example/other#t-0001", "--move", f"1={key}")
    assert summary("show", parent["id"])["closed"]
    assert len(summary("list")["summaries"]) == 2
    assert todo(world, "check")[0] == 0


def test_todo_reask_cli(world: WriteWorld, clock: Clock) -> None:
    from spec_dock.runtime.application.todo_commands import save_answer
    from spec_dock.runtime.infra.github_structure import GithubRepository

    repo = GithubRepository("example", "repo")
    first = added(world, "--title", "方法", "--body", "選んでください", *OPTIONS)
    task = first["todo"]["id"]
    assert save_answer(world.catalog, repo, task, "初案", first["revision"], recheck=lambda: True).exit_code == 0
    collected = todo(world, "collect", task)[1]["data"]["result"]
    receipt = collected["derived"]["collection_id"]
    question = "もう一度選べますか？"
    flags = ("--expect-collection", receipt, "--question", question)
    args = ("reask", task, *flags)
    before = saved_state(world)
    code, plan = todo(world, *args, "--dry-run")
    assert code == 0 and plan["status"] == "planned", plan
    assert plan["data"]["result"]["derived"]["answer_state"] == "reasked"
    assert "未保存" in plan["data"]["result"]["next_step"]
    assert "notification" not in plan["data"]["result"]
    for bad in [
        (task + ".1", *flags),
        (first["ref"], *flags),
        (task, "--expect-collection", receipt),
        (task, "--question", question),
        (task, "--question", " ", "--expect-collection", receipt),
        (task, "--question", question, "--expect-collection", "x"),
        (task, *flags, "--expect-revision", "x"),
        (task, *flags, "--by", "agent"),
        (task, *flags, "--by", "human"),
        (task, *flags, "--role", "x"),
        (task, *flags, "--all-repositories"),
    ]:
        assert todo(world, "reask", *bad)[0] == 2
    stale = todo(world, *args, "--expect-revision", first["revision"])[1]
    assert stale["error"]["code"] == "TODO_ANSWER_STALE"
    assert before == saved_state(world)
    code, saved = todo(world, *args, "--expect-revision", collected["revision"])
    assert code == 0 and saved["status"] == "succeeded"
    result = saved["data"]["result"]
    assert result["todo"]["history"][:-1] == collected["todo"]["history"]
    assert result["todo"]["history"][-1]["note"] == question
    assert result["derived"]["collection_id"] is None and result["derived"]["answer_index"] is None
    assert result["revision"] != collected["revision"]
    assert todo(world, "show", task)[1]["data"]["result"]["revision"] == result["revision"]
    assert question in text(world, "show", task)
    assert "再回答待ち" in text(world, "list")
    listing = todo(world, "list", "--status", "open")[1]["data"]["result"]
    assert [row["derived"]["answer_state"] for row in listing["items"]] == ["reasked"]
    after = saved_state(world)
    for action in (args, ("collect", task), ("done", task, "--by", "agent", "--expect-collection", receipt)):
        assert todo(world, *action)[1]["error"]["code"] == "TODO_ANSWER_STATE"
    assert after == saved_state(world)


def test_reask_revision_and_replacement(world: WriteWorld, clock: Clock, tmp_path: Path) -> None:
    from spec_dock.runtime.application.todo_commands import save_answer
    from spec_dock.runtime.infra.github_structure import GithubRepository

    repo = GithubRepository("example", "repo")
    first = added(
        world, "--title", "旧題", "--body", "旧文", "--kind", "decide", *OPTIONS, "--recommend", "a", "--reason", "短い"
    )
    task = first["todo"]["id"]
    other = added(world, "--title", "別件")["todo"]["id"]

    def answer(revision: str) -> None:
        assert save_answer(world.catalog, repo, task, "保留", revision, recheck=lambda: True).exit_code == 0

    def ask() -> tuple[str, ...]:
        receipt = todo(world, "collect", task)[1]["data"]["result"]["derived"]["collection_id"]
        return ("reask", task, "--expect-collection", receipt, "--question", "選べますか？")

    answer(first["revision"])
    body = tmp_path / "body.md"
    args = (
        *ask(),
        "--title",
        "新題",
        "--body-file",
        str(body),
        "--option",
        "c=短期",
        "--option",
        "d=長期",
        "--recommend",
        "c",
        "--reason",
        "早い",
    )
    before = saved_state(world)
    body.write_text("   ")
    assert todo(world, *args)[0] != 0
    body.write_text("新文")
    assert todo(world, *args, "--dry-run")[0] == 0
    assert before == saved_state(world)
    result = todo(world, *args)[1]["data"]["result"]
    current = result["todo"]
    assert (current["title"], current["body"], current["recommendation"]["key"]) == ("新題", "新文", "c")
    assert current["history"][-1]["previous"] == {
        k: first["todo"][k] for k in ("title", "body", "options", "recommendation")
    }
    assert result["derived"]["answer_state"] == "reasked"
    cancel = ("cancel", task, "--by", "agent", "--reason", "統合", "--superseded-by")
    for invalid in (task, other + ".1", "t-zzzz"):
        assert todo(world, *cancel, invalid)[0] != 0
    answer(result["revision"])
    assert todo(world, *cancel, other)[1]["error"]["code"] == "TODO_ANSWER_STATE"
    assert todo(world, *ask())[0] == 0
    assert todo(world, *cancel, other)[0] == 0
    closed = todo(world, "show", task)[1]["data"]["result"]["todo"]
    assert closed["status"] == "cancelled"
    assert closed["history"][-1]["superseded_by"] == other
    assert closed["history"][-1]["note"] == "統合"
