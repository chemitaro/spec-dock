"""The human-task detail tells an unreachable recipient, and a saved answer apart from its notification.

`tests/js/dashboard_todo_notify.mjs` draws the real screen over the fake DOM with a stub fetch; on CI node is required.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[3]
HARNESS = ROOT / "tests" / "js" / "dashboard_todo_notify.mjs"
HEADING = "担当に直接は届きません"
NO_TARGET = "担当の宛先が登録されていません。"
UNSUPPORTED = "登録された宛先を、担当の宛先として読み取れません。"
SAVE = "回答の保存はできます。"
WAITING = "担当は回収待ち一覧から確認できます"


def _draw(*cases: dict) -> list[dict]:
    node = shutil.which("node")
    if node is None:
        if os.environ.get("CI"):
            pytest.fail("node is required on CI for the human-task screen checks")
        pytest.skip("node is not installed")
    done = subprocess.run(
        [node, str(HARNESS)], input=json.dumps(cases), capture_output=True, text=True, timeout=60, check=False
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("answer", ["none", "pending", "collected"])
@pytest.mark.parametrize(("problem", "reason"), [("no_target", NO_TARGET), ("unsupported", UNSUPPORTED)])
def test_an_unreachable_recipient_is_told_beside_the_open_answer_form(answer: str, problem: str, reason: str) -> None:
    [drawn] = _draw({"answer": answer, "problem": problem})
    before = drawn["before"]
    assert before["target"] == HEADING + reason + SAVE
    assert before["role"] == "note"
    assert before["form"] is True
    order = before["order"]
    assert order.index("td-unreachable") + 1 == order.index("td-answer")


def test_nothing_is_told_without_a_known_problem_or_a_way_to_answer() -> None:
    quiet = [{}, *({"problem": value} for value in (None, "", "other", "constructor", 1, True, ["no_target"]))]
    closed = {"problem": "no_target", "todo": {"status": "done"}}
    subtask = {"problem": "no_target", "route": "t-0123.1"}
    drawn = _draw(*quiet, closed, subtask)
    assert [item["before"]["target"] for item in drawn] == [None] * len(drawn)
    assert [item["before"]["form"] for item in drawn] == [True] * len(quiet) + [False, False]


def test_an_embedded_detail_tells_the_problem_and_keeps_its_link_only() -> None:
    [drawn] = _draw({"problem": "unsupported", "embed": True})
    assert drawn["before"]["target"] == HEADING + UNSUPPORTED + SAVE
    assert drawn["before"]["form"] is False


@pytest.mark.parametrize(
    ("status", "word"),
    [
        ("command_accepted", "通知コマンドが受け付けました（担当への到達は未確認）"),
        ("command_failed", "通知コマンドが失敗しました"),
        ("command_timeout", "通知コマンドが時間切れ（結果不明）"),
        ("no_target", "宛先なし"),
        ("accepted", "Orca が通知を受け付けました"),
    ],
)
def test_the_saved_answer_and_its_notification_are_told_apart(status: str, word: str) -> None:
    result = {"notification": {"status": status, "recorded": True}}
    [drawn] = _draw({"post": result, "reread": result})
    assert drawn["enabled"] is True
    lines = [word] if status == "accepted" else [word, WAITING]
    assert drawn["after"]["saved"].startswith("サーバーに保存しました（")
    assert drawn["after"]["notify"] == lines
    assert drawn["after"]["state"] == drawn["reopened"]["state"] == "回答済み・回収待ち"
    assert drawn["reopened"]["saved"] == ""
    assert drawn["reopened"]["notify"] == lines
    # One press is one save; nothing asks for or makes another.
    assert drawn["posts"] == [{"text": "新しい回答", "revision": "a" * 64}] and drawn["total"] == 1
    assert not any("再送" in label for label in drawn["buttons"])


def test_a_problem_in_the_save_result_is_told_and_does_not_undo_the_save() -> None:
    result = {"reply_target_problem": "no_target", "notification": {"status": "command_accepted", "recorded": False}}
    [drawn] = _draw({"post": result, "reread": result})
    after = drawn["after"]
    assert after["saved"].startswith("サーバーに保存しました（")
    assert after["target"] == HEADING + NO_TARGET + SAVE
    assert after["notify"] == [
        "通知コマンドが受け付けました（担当への到達は未確認）",
        "記録できませんでした",
        WAITING,
    ]


def test_a_result_of_another_revision_is_not_shown() -> None:
    saved = {"notification": {"status": "command_accepted", "recorded": True}}
    other = {"revision": "c" * 64, "notification": {"status": "command_failed", "recorded": True}}
    [newer, collected] = _draw(
        {"post": saved, "reread": other},
        {"answer": "collected", "notification": {"status": "command_accepted", "recorded": True}},
    )
    assert newer["after"]["notify"] == ["通知コマンドが失敗しました", WAITING]
    assert newer["after"]["saved"] == ""
    assert collected["before"]["notify"] is None
    assert collected["before"]["state"] == "回収済み・対応中"


def test_an_unknown_save_result_is_not_told_as_a_notification() -> None:
    [drawn] = _draw({"post": "lost", "problem": "no_target"})
    assert drawn["after"]["saved"] == ""
    assert drawn["after"]["notify"] is None
    assert drawn["after"]["status"] == "保存前に最新の履歴と下書きを照合してください。"
    assert len(drawn["posts"]) == 1
