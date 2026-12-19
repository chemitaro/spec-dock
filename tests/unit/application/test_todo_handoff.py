"""Binding a todo to its catalog, and serialized handoff across the CLI and answer writer."""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock.runtime.application import todo_commands, todo_common
from spec_dock.runtime.application.todo_list import todo_revision
from spec_dock.runtime.domain.todo_record import TodoError
from spec_dock.runtime.infra.github_structure import GithubRepository
from spec_dock.runtime.infra.todo_store import TodoStore
from tests.support.canonical_writes import WriteWorld

if TYPE_CHECKING:
    from pathlib import Path


def test_revision_includes_all_four_inputs(tmp_path: Path) -> None:
    values = set()
    for root in ("a", "b"):
        store = TodoStore(tmp_path / root)
        for repo in (None, GithubRepository("a", "b"), GithubRepository("a", "c")):
            for relative in ("todos/2026-01/t-1234.json", "todos/2026-02/t-1234.json"):
                for payload in (b"{}", b"{}\n"):
                    revision = todo_revision(store, repo, store.catalog / relative, payload)
                    key = repo.key if repo else ""
                    assert (
                        revision
                        == sha256(f"{key}\0{store.catalog.resolve()}\0{relative}\0".encode() + payload).hexdigest()
                    )
                    values.add(revision)
    assert len(values) == 24


def test_todo_interleavings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = WriteWorld.create(tmp_path, monkeypatch, capsys)
    monkeypatch.setattr(todo_common, "utc_now", lambda: datetime(2026, 12, 1, tzinfo=timezone.utc))
    repo = GithubRepository("example", "repo")
    requests = world.requests()

    def run(*args: str, code: int = 0) -> dict[str, Any]:
        actual, result = world.run("todo", *args)
        assert actual == code, result
        return result["data"]["result"] if not code else result["error"]

    item = run(
        "add",
        "--by",
        "human",
        "--title",
        "選択",
        "--body",
        "問い\n事実\n影響\n推奨\n停止\n期限",
        "--option",
        "a=甲",
        "--option",
        "b=乙",
        "--recommend",
        "a",
        "--reason",
        "早い",
        "--kind",
        "decide",
    )
    task = item["todo"]["id"]
    path = world.catalog / item["path"]

    def answer(version: str, note: str) -> None:
        result = todo_commands.save_answer(world.catalog, repo, task, note, version, recheck=lambda: True)
        assert result.exit_code == 0

    answer(item["revision"], "甲")
    pending = run("show", task)
    answer(pending["revision"], "乙")
    assert run("collect", task, "--expect-revision", pending["revision"], code=3)["code"] == "TODO_ANSWER_STALE"
    edited = run("show", task)
    before = path.read_bytes(), world.changesets()
    with monkeypatch.context() as changed:
        origins = iter([repo, GithubRepository("other", "repo")])
        changed.setattr(todo_common, "repository_for_checkout", lambda *args, **kwargs: next(origins))
        assert run("collect", task, "--expect-revision", edited["revision"], code=3)["code"] == "TODO_ANSWER_STALE"
    assert before == (path.read_bytes(), world.changesets())
    receipt = run("collect", task)
    assert receipt["todo"]["history"][-2]["note"] == "乙"
    with pytest.raises(TodoError, match="TODO_ANSWER_STALE"):
        answer(edited["revision"], "旧訂正")
    before = path.read_bytes(), world.changesets()
    body = tmp_path / "new.txt"
    body.write_text("差し替え")
    assert run("update", task, "--by", "agent", "--body-file", str(body), code=3)["code"] == "TODO_ANSWER_STATE"
    assert before == (path.read_bytes(), world.changesets())
    closed = run(
        "done",
        task,
        "--choice",
        "b",
        "--by",
        "agent",
        "--expect-collection",
        receipt["derived"]["collection_id"],
        "--record",
        "source.md",
    )
    assert closed["todo"]["resolution"]["choice"] == "b"
    with pytest.raises(TodoError, match="TODO_ANSWER_STALE"):
        answer(receipt["revision"], "追記")
    assert run("show", task) == closed
    assert len(world.changesets()) == 5
    assert all(change["paths"] == [item["path"]] for change in world.changesets())
    assert world.requests() == requests
