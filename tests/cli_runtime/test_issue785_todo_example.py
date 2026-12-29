"""The shipped decide example registers as written (iss-00785 D-01; T-01).

The command is taken from the shipped todo.md, only BODY_FILE, DUE and SCOPE are replaced, and the
argv runs without a shell through the real CLI in the linked clone of iss-00549.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.canonical_writes import WriteWorld
from tests.unit.infra.test_issue785_todo_answer_docs import TODO, body_of, command_of, example

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> WriteWorld:
    built = WriteWorld.create(tmp_path, monkeypatch, capsys)
    built.scope("issue", 42, "通知の実装")
    code, payload = built.run("scope", "list")
    assert code == 0, payload
    return built


def test_the_shipped_todo_example_registers_the_same_decision(world: WriteWorld) -> None:
    block = example(TODO.read_text(encoding="utf-8"))
    body = body_of(block)
    variables, argv = command_of(block)
    body_file = world.tmp_path / "notify-decision.md"
    body_file.write_text(body, encoding="utf-8")
    values = {"BODY_FILE": str(body_file), "DUE": "2d", "SCOPE": variables["SCOPE"]}
    assert set(values) == set(variables)
    replaced = [values.get(word[1:], word) if word.startswith("$") else word for word in argv]
    assert replaced[:3] == ["spec-dock", "todo", "add"] and replaced[-1] == "--json"

    code, payload = world.run(*replaced[1:-1])

    assert code == 0, payload
    result = payload["data"]["result"]
    todo = result["todo"]
    assert todo["body"] == body
    assert (todo["kind"], todo["origin"]) == ("decide", {"by": "agent", "role": "coordinator"})
    assert [option["key"] for option in todo["options"]] == ["a", "b"]
    assert todo["recommendation"]["key"] == "a"
    assert todo["scopes"]["blocks"] == ["iss-00042"]
    assert todo["reply_to"] == "bot:Example Team"
    assert "Dashboard" in body
    assert "TODO_REPLY_TARGET_INVALID" not in {item["code"] for item in payload["warnings"]}
    assert result["derived"]["answer_state"] == "none" and todo["status"] == "open"
    # iss-00842 T-04: the stored body keeps every line of the example, components included.
    code, shown = world.run("todo", "show", todo["id"])
    assert code == 0, shown
    stored = shown["data"]["result"]["todo"]
    assert stored["body"].splitlines() == body.splitlines() and stored["body"] == body
    assert ":::summary" in stored["body"] and ":::compare" in stored["body"]
    assert (stored["options"], stored["recommendation"]) == (todo["options"], todo["recommendation"])
    code, checked = world.run("todo", "check")
    assert code == 0, checked
    codes = [warning.get("code") for warning in checked.get("warnings", [])]
    assert "TODO_CONTENT_MISSING" not in codes


def test_a_past_due_in_the_example_is_refused(world: WriteWorld) -> None:
    block = example(TODO.read_text(encoding="utf-8"))
    variables, argv = command_of(block)
    body_file = world.tmp_path / "notify-decision.md"
    body_file.write_text(body_of(block), encoding="utf-8")
    values = {"BODY_FILE": str(body_file), "DUE": "2020-01-01", "SCOPE": variables["SCOPE"]}
    replaced = [values.get(word[1:], word) if word.startswith("$") else word for word in argv]

    code, payload = world.run(*replaced[1:-1])

    assert code == 2 and payload["error"]["code"] == "TODO_INVALID"
    todos = world.catalog / "todos"
    assert not todos.exists() or list(todos.rglob("t-*.json")) == []


def test_dashboard_help_describes_answer_writes(capsys: pytest.CaptureFixture[str]) -> None:
    from spec_dock.cli import main

    assert main(["dashboard", "serve", "--help"]) == 0
    help_text = " ".join(capsys.readouterr().out.split())
    assert "read-only dashboard" not in help_text
    assert "parent answers" in help_text and "todos/" in help_text and "seen.json" in help_text
    assert "write the catalog" not in help_text


def test_automation_examples_preserve_the_creator(world: WriteWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    import re
    import shlex

    monkeypatch.chdir(world.main)
    (world.main / "request.md").write_text("本人への確認事項", encoding="utf-8")
    examples = re.findall(r"`spec-dock (todo [^`]+) --json`", TODO.read_text(encoding="utf-8"))
    add = next(line for line in examples if line.startswith("todo add --title"))
    update = next(line for line in examples if line.startswith("todo update ID --by agent"))
    code, payload = world.run(*shlex.split(add))
    assert code == 0, payload
    key = payload["data"]["result"]["todo"]["id"]
    code, payload = world.run(*shlex.split(update.replace(" ID ", f" {key} ")))
    assert code == 0, payload
    record = payload["data"]["result"]["todo"]
    assert record["origin"]["by"] == "human"
    assert record["history"][-1]["by"] == "agent"
    assert record["body"] == "本人への確認事項"
