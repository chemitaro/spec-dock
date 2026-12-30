"""The Python check and the CUE type `#Todo` agree on the same fixtures, file by file (iss-00549 D-08, R-02).

`cue` is required: like the Scope type tests, this fails instead of skipping without it.
"""

from __future__ import annotations

import json
from pathlib import Path

from spec_dock.runtime.application.todo_check import cue_failures
from spec_dock.runtime.domain.todo_record import validate
from spec_dock.runtime.infra.cue_schemas import shipped_schemas, todo_schema_path
from spec_dock.runtime.infra.cue_tool import locate_cue
from tests.support.cue import cue_executable

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures/todo"


def _fixtures() -> dict[str, dict[str, object]]:
    found = {
        f"{group}/{path.name}": json.loads(path.read_text(encoding="utf-8"))
        for group in ("valid", "invalid")
        for path in sorted((FIXTURES / group).glob("*.json"))
    }
    assert len(found) >= 30
    return found


def test_python_and_cue_reject_exactly_the_invalid_fixtures(tmp_path: Path) -> None:
    cue_executable()
    documents = _fixtures()
    python_failures = {name for name, record in documents.items() if validate(record)}
    failures, unmatched = cue_failures(locate_cue(timeout=30), documents, cwd=tmp_path, timeout=60)
    assert unmatched == ()
    assert set(failures) == python_failures
    assert python_failures == {name for name in documents if name.startswith("invalid/")}
    for name in failures:
        assert failures[name], name  # each failure carries at least one message


def test_the_todo_type_is_not_a_scope_schema() -> None:
    assert todo_schema_path().is_file()
    assert shipped_schemas() == ("specdock/v1",)


def test_todo_answer_sequences(tmp_path: Path) -> None:
    from copy import deepcopy
    from typing import Any

    from spec_dock.runtime.domain.todo_model import derived, parse_time

    base: dict[str, Any] = _fixtures()["valid/human-minimal.json"]
    first = "abcdef01-0000-4000-8000-000000000001"
    second = "abcdef01-0000-4000-b000-000000000002"
    a = dict(base["history"][0], action="answered", note=" 甲\n🙂 ")
    e = dict(a, action="answer_edited", note="乙")
    c = dict(a, action="answer_collected", by="agent", note=None, collection_id=first)

    def row(*events: dict[str, Any], status: str = "answered") -> dict[str, Any]:
        return dict(base, history=[*base["history"], *events], status=status)

    question = dict(a, action="updated", reasked=True, by="agent", note="🙂" * 200)
    valid = [
        base,
        row(a),
        row(a, e),
        row(a, e, c, status="open"),
        row(a, e, c, a),
        row(a, e, c, a, dict(c, collection_id=second), status="open"),
    ]
    for record, state, index, receipt in zip(
        valid,
        ["none", "pending", "pending", "collected", "pending", "collected"],
        [None, 1, 2, 2, 4, 4],
        [None, None, None, first, first, second],
        strict=True,
    ):
        view = derived(record, parse_time(a["at"]))
        assert (view["answer_state"], view["answer_index"], view["collection_id"]) == (state, index, receipt)
    valid.extend([row(a, c, status="open"), row(a, c, a, e), row(a, dict(base["history"][0], note="old"), e)])
    valid.extend([
        row(a, c, question, status="open"),
        row(a, c, dict(a, action="updated", by="agent"), status="open"),
        row(a, c, question, a),
        row(a, c, question, a, e, dict(c, collection_id=second), question, status="open"),
    ])
    for name in ("cancelled", "done-with-choice"):
        closed: dict[str, Any] = deepcopy(_fixtures()[f"valid/{name}.json"])
        closed["history"][1:1] = [a, c]
        valid.extend([closed, row(a, c, dict(a, action="reopened", note=None), status="open")])
    replaced: dict[str, Any] = deepcopy(_fixtures()["valid/cancelled.json"])
    replaced["history"][1:1] = [a, c, question]
    missing_destination = deepcopy(replaced)
    replaced["history"][-1]["superseded_by"] = "t-zzzz"
    valid.append(replaced)
    same_destination = deepcopy(replaced)
    same_destination["history"][-1]["superseded_by"] = replaced["id"]
    invalid = [
        missing_destination,
        same_destination,
        row(question, status="open"),
        row(a, c, dict(question, reasked=1), status="open"),
        row(a, c, dict(question, reasked=False), status="open"),
        row(a, c, dict(question, action="added"), status="open"),
        row(a, c, dict(a, action="reasked", by="agent"), status="open"),
        row(a, question, status="open"),
        row(a, c, question, question, status="open"),
        row(a, c, question, e),
        row(a, c, question, dict(c, collection_id=second), status="open"),
        row(a, c, question, a, c, status="open"),
        row(a, c, question, status="done") | {"resolution": closed["resolution"]},
        row(a, c, question, status="open") | {"snooze_until": a["at"]},
        row(a, c, dict(question, collection_id=first), status="open"),
        row(a, c, dict(question, by="human"), status="open"),
        row(a, c, dict(question, role="role"), status="open"),
        row(a, c, dict(question, fields=["title"]), status="open"),
        row(a, c, dict(question, target="t-7k3m.1"), status="open"),
        row(e),
        row(c, status="open"),
        row(a, a),
        row(a, c, c, status="open"),
        row(a, c, e),
        row(a, status="open"),
        row(a, c),
        row(a, c, a, c, status="open"),
        row(a, c, status="snoozed") | {"snooze_until": a["at"]},
        row(a) | {"snooze_until": a["at"]},
        row(a) | {"resolution": closed["resolution"]},
    ]
    for event in (a, e, c):
        for missing in ("by", "role", "target", "fields", "at", "note"):
            broken = {k: v for k, v in event.items() if k != missing}
            invalid.append(
                row(a, broken, status="open") if event == c else row(a, broken) if event == e else row(broken)
            )
        for key, bad in [
            ("by", "human" if event == c else "agent"),
            ("role", "role"),
            ("target", "t-7k3m"),
            ("fields", ["title"]),
            ("at", "2026-02-30T00:00:00Z"),
            ("at", "0000-01-01T00:00:00Z"),
        ]:
            broken = dict(event, **{key: bad})
            invalid.append(
                row(a, broken, status="open") if event == c else row(a, broken) if event == e else row(broken)
            )
    for bad_question in (None, " ", "　", "\0", "x\n", "x\r", "x\x1d", "a\x85b", "x\u2029", "🙂" * 201):
        invalid.append(row(a, c, dict(question, note=bad_question), status="open"))
    note: object
    value: object
    for note in (None, 1, [], "", "\u3000\u00a0\x1c\x1f\u0085", "x\0"):
        invalid.append(row(dict(a, note=note)))
    invalid.extend([
        row(dict(a, collection_id=None)),
        row(a, dict(e, collection_id=first)),
        row(a, dict(c, note="bad"), status="open"),
        row(a, {k: v for k, v in c.items() if k != "collection_id"}, status="open"),
    ])
    for value in (None, [], first.upper(), first.replace("-4", "-1"), first.replace("-8", "-7")):
        invalid.append(row(a, dict(c, collection_id=value), status="open"))
    child: dict[str, Any] = deepcopy(_fixtures()["valid/subtasks-mixed.json"])
    child["subtasks"][0]["status"] = "answered"
    invalid.append(child)
    documents = {
        f"{label}/{i}.json": r for label, rows in (("valid", valid), ("invalid", invalid)) for i, r in enumerate(rows)
    }
    parents = [*valid, *(value for name, value in _fixtures().items() if name.startswith("valid/"))]
    assert {parent["status"] for parent in parents} == {"open", "answered", "snoozed", "done", "cancelled"}
    for index, parent in enumerate(parents):
        for field in ("resolution", "snooze_until"):
            incomplete = dict(parent)
            del incomplete[field]
            documents[f"invalid/{index}-{parent['status']}-missing-{field}.json"] = incomplete
    expected = {key for key in documents if key.startswith("invalid/")}
    assert {key for key, r in documents.items() if validate(r)} == expected
    failures, unmatched = cue_failures(locate_cue(timeout=30), documents, cwd=tmp_path, timeout=60)
    assert unmatched == ()
    assert set(failures) == expected
