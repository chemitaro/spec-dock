"""Worked Gantt examples shared with the dashboard response contract."""

from dataclasses import replace

import pytest

from spec_dock.runtime.domain.dashboard_model import build_model
from tests.support.dashboard import NOW, node, snapshot


def chart(*rows, span="all", **kwargs):
    from spec_dock.runtime.domain.gantt import build_gantt

    return build_gantt(build_model(snapshot(*rows, **kwargs), now=NOW), span)


def stages(result):
    return {n.number: n.stage for n in result.nodes}


@pytest.mark.parametrize("separate", [False, True])
def test_crossing_and_join(separate):
    rows = [
        node(1, "initiative"),
        node(2, "initiative"),
        node(3, "initiative"),
        node(10, "epic", parent=1),
        node(20, "epic", parent=2 if separate else 1),
        node(30, "epic", parent=3),
        node(11, "issue", parent=10),
        node(12, "issue", parent=10, blocked_by=(21,)),
        node(21, "issue", parent=20),
        node(22, "issue", parent=20, blocked_by=(11,)),
        node(31, "issue", parent=30, blocked_by=(12, 22)),
    ]
    for reason in (None, "completed", "not_planned"):
        if reason:
            rows[6] = replace(rows[6], state="closed", state_reason=reason)
        result = chart(*rows)
        assert stages(result) == {
            1: 4,
            2: 4 if separate else 1,
            3: 5,
            10: 3,
            20: 3,
            30: 4,
            11: 1,
            12: 2,
            21: 1,
            22: 2,
            31: 3,
        }
        across = "other_initiative" if separate else "other_epic"
        assert [(e.source, e.target, e.boundary) for e in result.edges] == [
            (11, 22, across),
            (12, 31, "other_initiative"),
            (21, 12, across),
            (22, 31, "other_initiative"),
        ]


def test_nearest_declaration_and_completion():
    from pathlib import Path

    from spec_dock.runtime.application.scope_query import ScopeView
    from spec_dock.runtime.domain.dependency_vnext import dependency_listing
    from spec_dock.runtime.domain.lifecycle import GithubBackend, StatusObservation

    root = node(1, "initiative")
    epic = node(10, "epic", parent=1)
    x = node(11, "issue", parent=10)
    other = (
        node(2, "initiative"),
        node(20, "epic", parent=2),
        node(21, "issue", parent=20),
        node(22, "issue", parent=20, blocked_by=(10,)),
    )
    for waits in ((), (21,)):
        result = chart(root, replace(epic, blocked_by=waits), x, *other)
        assert [stages(result)[i] for i in (21, 11, 10, 22)] == [1, 1 + len(waits), 2 + len(waits), 3 + len(waits)]
    for owner in (11, 10, 1):
        rows = [
            replace(root, blocked_by=(21,)),
            replace(epic, blocked_by=() if owner == 1 else (21,)),
            replace(x, blocked_by=(21,) if owner == 11 else ()),
            node(12, "issue", parent=10, blocked_by=(11,)),
            node(30, "epic", parent=2, blocked_by=(21,)),
            *other,
        ]
        result = chart(*rows)
        assert stages(result)[30] == 2
        assert [
            (e.target, e.declared_by, e.inherited) for e in result.edges if e.source == 21 and e.target in (11, 12)
        ] == [(11, owner, owner != 11), (12, 1 if owner == 1 else 10, True)]
        assert [(e.target, e.boundary) for e in result.edges if e.source == 11] == [(12, "same_epic")]
        ids = {r.number: r.id for r in rows if r.id}
        views = tuple(
            ScopeView(
                r.id,
                r.kind,
                r.title,
                ids[r.parent] if r.parent else None,
                GithubBackend(r.number, "o", "r"),
                Path(),
                1,
                StatusObservation("open", "github", "cache", None, None, False),
                None,
            )
            for r in rows
            if r.id and r.kind
        )
        raw = {ids[r.number]: tuple(ids[u] for u in r.blocked_by) for r in rows}
        for row in rows:
            expected = dependency_listing(views, raw, ids[row.number]).effective
            assert {(ids[e.source], ids[e.declared_by]) for e in result.edges if e.target == row.number} == {
                (e.target_id, e.declared_by) for e in expected
            }
