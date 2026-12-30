"""A collected human task asked again, on the real dashboard screens under node: made-up records only."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[3]
QUESTION = "<img src=x onerror=alert(1)>費用が変わりました。**どちら**にしますか"


@pytest.fixture(scope="module")
def screens() -> dict:
    node = shutil.which("node")
    if node is None:
        if os.environ.get("CI"):
            pytest.fail("node is required on CI for the human-task screen checks")
        pytest.skip("node is not installed")
    done = subprocess.run(
        [node, str(ROOT / "tests/js/dashboard_todo_reask.mjs")],
        input=json.dumps({"question": QUESTION}),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_the_list_counts_it_as_the_persons_turn_and_shows_the_question(screens: dict) -> None:
    before, asked, answered = screens["listBefore"], screens["listAsked"], screens["listAnswered"]
    assert before["counts"][0] == "0" and before["counts"][3] == "1" and before["groups"] == ["collected"]
    assert before["question"] is None
    assert asked["counts"][0] == "1" and asked["counts"][3] == "0" and asked["groups"] == ["later"]
    assert asked["question"] == QUESTION and asked["injected"] == 0
    assert "未回答" in asked["card"] and "聞き直し" in asked["card"]
    assert answered["counts"][0] == "0" and answered["counts"][3] == "1" and answered["groups"] == ["pending"]
    assert answered["question"] is None


def test_the_question_is_above_the_body_as_plain_text(screens: dict) -> None:
    assert screens["collected"]["again"] is None
    asked = screens["asked"]
    assert asked["again"] == QUESTION and asked["injected"] == 0
    assert asked["order"].index("td-again") < asked["order"].index("td-decision")
    assert "選択肢" in asked["guidance"]
    assert "文で答えてください" in screens["plain"]["guidance"]
    assert "選択肢" not in screens["plain"]["guidance"]


def test_an_early_close_is_flagged_on_the_persons_turn_without_offering_an_answer(screens: dict) -> None:
    listing = screens["listAnomaly"]
    assert listing["groups"] == ["later"] and listing["counts"][0] == "1" and listing["counts"][3] == "0"
    assert "記録に異常" in listing["card"]
    detail = screens["anomaly"]
    assert detail["badge"] == detail["notice"] == "記録に異常"
    assert detail["label"] is detail["send"] is detail["value"] is detail["guidance"] is None
    assert detail["pressed"] == [] and "前の回答" in detail["answers"][0] and QUESTION in detail["answers"][2]


def test_the_previous_answer_is_not_taken_as_submitted(screens: dict) -> None:
    asked = screens["asked"]
    assert asked["badge"] == "未回答" and asked["notice"] is None
    assert asked["label"] == asked["send"] == "回答" and asked["enabled"] is False
    assert asked["value"] == "" and asked["pressed"] == ["false", "false"]
    assert asked["target"] == 0 and asked["struck"] == 0
    assert len(asked["answers"]) == 3
    assert "前の回答" in asked["answers"][0] and "回収" in asked["answers"][1] and QUESTION in asked["answers"][2]


def test_an_option_and_an_answer_can_be_sent_once_more(screens: dict) -> None:
    assert screens["picked"]["pressed"] == ["false", "true"] and screens["picked"]["enabled"] is True
    assert [post["text"] for post in screens["posts"]] == ["b（案B）"]
    for step in ("sent", "reopened"):
        drawn = screens[step]
        assert drawn["badge"] == drawn["notice"] == "回答済み・回収待ち", step
        assert drawn["again"] == QUESTION and drawn["label"] == "訂正" and drawn["value"] == "b（案B）", step
        assert drawn["target"] == 1 and drawn["struck"] == 0 and len(drawn["answers"]) == 4, step


def test_the_next_collection_ends_the_round(screens: dict) -> None:
    drawn = screens["collectedAgain"]
    assert drawn["badge"] == drawn["notice"] == "回収済み・対応中"
    assert drawn["again"] is None and drawn["label"] == "追記"
    assert QUESTION in drawn["answers"][2] and len(drawn["answers"]) == 5


def test_a_draft_for_the_earlier_question_is_only_kept_as_a_copy(screens: dict) -> None:
    interrupted = screens["interrupted"]
    assert interrupted["enabled"] is False and interrupted["value"] == "書きかけの追記" and interrupted["status"]
    for step, draft in (("resumed", "書きかけの追記"), ("crossed", "書きかけの訂正")):
        drawn = screens[step]
        assert drawn["value"] == "" and drawn["pressed"] == ["false", "false"], step
        assert drawn["again"] == QUESTION and drawn["label"] == "回答", step
        assert len(drawn["copies"]) == 1 and draft in drawn["copies"][0], step
    assert screens["total"] == 1


def test_revised_body_is_marked_and_previous_answer_remains(screens: dict) -> None:
    revised = screens["revised"]
    assert "本文を更新" in revised["guidance"]
    assert "前の回答" in revised["answers"][0]
    assert "旧文" in revised["answers"][2]
