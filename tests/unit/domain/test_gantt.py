"""Worked Gantt examples shared with the dashboard response contract."""

from dataclasses import replace

import pytest

from spec_dock.runtime.domain.dashboard_model import build_model
from tests.support.dashboard import NOW, closed, node, snapshot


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


def diagnostics(result, number):
    return {(d.code, d.cause) for d in next(n for n in result.nodes if n.number == number).diagnostics}


def test_cycle_causes_follow_completion_without_spreading_to_siblings():
    roots = (node(1, "initiative"), node(10, "epic", parent=1), node(2, "initiative"), node(20, "epic", parent=2))
    a = node(11, "issue", parent=10, blocked_by=(12,))
    rest = (
        node(12, "issue", parent=10, blocked_by=(11,)),
        node(13, "issue", parent=10, blocked_by=(12,)),
        node(14, "issue", parent=10),
        node(21, "issue", parent=20, blocked_by=(10,)),
    )
    result = chart(*roots, a, *rest)
    assert stages(result) == dict.fromkeys([1, 2, 10, 11, 12, 13, 20, 21]) | {14: 1}
    for n in stages(result):
        assert diagnostics(result, n) == (set() if n == 14 else {("DEPENDENCY_CYCLE", 11), ("DEPENDENCY_CYCLE", 12)})
    assert stages(chart(*roots, replace(a, blocked_by=()), *rest))[21] == 5
    result = chart(
        *roots,
        replace(a, blocked_by=(20,)),
        node(21, "issue", parent=20, blocked_by=(11,)),
        node(22, "issue", parent=20),
    )
    assert diagnostics(result, 1) == {("DEPENDENCY_CYCLE", n) for n in (11, 20, 21)}
    assert stages(result)[22] == 1


def test_bad_parent_links_and_invalid_declarations():
    from spec_dock.runtime.domain.canonical_structure import StructureAnomaly

    for parent, code in [
        (None, "PARENT_MISSING"),
        (99, "PARENT_INVALID"),
        (2, "PARENT_INVALID"),
        (11, "PARENT_INVALID"),
    ]:
        result = chart(
            node(10, "epic", parent=parent),
            node(11, "issue", parent=10, blocked_by=(21,)),
            node(2, "epic", parent=1),
            node(1, "initiative"),
            node(21, "issue", parent=2),
        )
        assert diagnostics(result, 11) == {(code, 10)}
        assert {n.number: n.parent for n in result.nodes} == {10: None, 11: 10, 2: 1, 1: None, 21: 2}
        assert result.edges[0].boundary == "unknown"
        assert stages(result)[21] == 1
    for code in ("PARENT_FOREIGN_REPOSITORY", "SUB_ISSUE_FOREIGN_REPOSITORY", "DEPENDENCY_FOREIGN_REPOSITORY"):
        result = chart(
            node(10, "epic", parent=None if code.startswith("PARENT") else 1),
            node(1, "initiative"),
            node(11, "issue", parent=10),
            anomalies=(StructureAnomaly(10, code, "foreign"),),
        )
        assert diagnostics(result, 10) == {(code, 10)}
        assert diagnostics(result, 11) == (set() if code.startswith("SUB") else {(code, 10)})
        assert not result.edges and set(stages(result)) == {1, 10, 11}
    result = chart(
        node(1, "initiative", parent=10),
        node(10, "epic", parent=1, blocked_by=(1, 10, 11)),
        node(11, "issue", parent=10),
        node(12, "issue", parent=10, blocked_by=(1,)),
    )
    assert not result.edges
    assert diagnostics(result, 11) == {("PARENT_INVALID", 1), ("DEPENDENCY_INVALID", 10)}
    assert diagnostics(result, 1) == diagnostics(result, 11) | {("DEPENDENCY_INVALID", 12)}


@pytest.mark.parametrize("state", ["open", "closed"])
def test_boundary_classification(state):
    from spec_dock.runtime.domain.canonical_structure import ExternalIssue, StructureAnomaly

    result = chart(
        node(1, "initiative"),
        node(10, "epic", parent=1),
        node(11, "issue", parent=10, blocked_by=(70,)),
        node(12, "issue", parent=10, blocked_by=(70, 71, 72)),
        node(13, "issue", parent=10, blocked_by=(12,)),
        replace(node(71, "issue"), id=None, kind=None),
        external=(ExternalIssue(70, "regular", state), ExternalIssue(71, "collision", "closed")),
        anomalies=(StructureAnomaly(71, "KIND_LABEL_MULTIPLE", "conflict"),),
    )
    assert stages(result) == {1: None, 10: None, 11: 1, 12: None, 13: None, 70: None, 71: None, 72: None}
    assert [(n.number, n.kind, n.title, n.lifecycle) for n in result.nodes if n.id is None] == [
        (70, "external", "regular", state),
        (71, "missing", "", "unknown"),
        (72, "missing", "", "unknown"),
    ]
    assert diagnostics(result, 13) == {("KIND_LABEL_MULTIPLE", 71), ("DEPENDENCY_NOT_IN_SNAPSHOT", 72)}
    assert [(e.source, e.boundary) for e in result.edges if e.source >= 70] == [
        (70, "external"),
        (70, "external"),
        (71, "missing"),
        (72, "missing"),
    ]


@pytest.mark.parametrize("changed", [1, 10, 11, 12])
@pytest.mark.parametrize("reason", ["open", "completed", "not_planned", None])
def test_readiness_and_dashboard_state(changed, reason):
    from spec_dock.runtime.domain.canonical_readiness import evaluate_readiness
    from spec_dock.runtime.domain.canonical_structure import ExternalIssue
    from spec_dock.runtime.domain.gantt import build_gantt

    rows = [
        node(1, "initiative"),
        node(10, "epic", parent=1),
        node(11, "issue", parent=10, blocked_by=(70,)),
        node(12, "issue", parent=10, blocked_by=(11,)),
        node(13, "issue", parent=10, in_progress=True, blocked_by=(70,)),
        node(14, "issue", parent=10, blocked_by=(71,)),
    ]
    for state in ("open", "closed"):
        data = snapshot(
            *(
                replace(r, state="closed", state_reason=reason) if r.number == changed and reason != "open" else r
                for r in rows
            ),
            external=(ExternalIssue(70, "Z", state),),
        )
        model = build_model(data, now=NOW)
        for n in build_gantt(model, "all").nodes:
            if n.id is None:
                continue
            row = model.scopes[n.id]
            assert (n.state, n.reason, n.keep_visible) == (row.state, row.reason, row.keep_visible)
            assert n.readiness == row.readiness == evaluate_readiness(data, n.id)
            assert n.cleanup_codes == tuple(sorted({c.code for c in model.cleanup if c.scope_id == n.id}))
            if n.number == 12 and changed == 11 and reason == "completed":
                assert n.readiness.state == "READY"


def indexed(result):
    return {n.number: n for n in result.nodes}


def test_closing_and_descendant_stages():
    from spec_dock.runtime.application.scope_completion_plan import require_descendants_settled

    for grandchild in (
        closed(11, "issue", parent=10),
        node(11, "issue", parent=10),
        replace(closed(11, "issue", parent=10), state_reason=None),
    ):
        rows = indexed(
            chart(
                node(1, "initiative"),
                closed(10, "epic", parent=1),
                grandchild,
                closed(12, "issue", parent=10, reason="not_planned"),
            )
        )
        summary = rows[1].summary
        assert summary.counts == (0, 1, 0, 0)
        assert (summary.min_stage, summary.max_stage, summary.unplaced) == (1, 2, 0)
        assert summary.closing == (rows[11].lifecycle == "completed")
        assert not rows[10].summary.closing
        states = [rows[i].lifecycle for i in (10, 11, 12)]
        if summary.closing:
            require_descendants_settled(states)
        else:
            with pytest.raises(ValueError, match="DESCENDANT_NOT_COMPLETED"):
                require_descendants_settled(states)
    for parent, ready in [
        (node(10, "epic", parent=1), False),
        (closed(10, "epic", parent=1), True),
        (closed(10, "epic", parent=1, reason="not_planned"), False),
    ]:
        rows = indexed(
            chart(
                node(1, "initiative"),
                parent,
                closed(11, "issue", parent=10),
                closed(12, "issue", parent=10, reason="not_planned"),
                node(20, "epic", parent=1, blocked_by=(10,)),
            )
        )
        assert rows[20].readiness.ready == ready
        assert rows[20].summary.empty and not rows[20].summary.closing
        assert rows[10].summary.closing == (parent.state == "open")
        assert rows[10].summary.counts == (0, 1, 1, 0)
    rows = indexed(
        chart(
            node(1, "initiative"),
            node(10, "epic", parent=1),
            node(11, "issue", parent=10, blocked_by=(99,)),
            node(20, "epic", parent=1),
        )
    )
    assert (rows[10].summary.min_stage, rows[10].summary.max_stage, rows[10].summary.unplaced) == (None, None, 1)
    assert (rows[1].summary.min_stage, rows[1].summary.max_stage, rows[1].summary.unplaced) == (1, 1, 2)


def test_ranges_recompute_stages():
    rows = (
        node(1, "initiative"),
        node(10, "epic", parent=1),
        closed(11, "issue", parent=10),
        node(12, "issue", parent=10, blocked_by=(11,)),
        node(13, "issue", parent=10, blocked_by=(12,)),
        node(14, "issue", parent=10),
        node(20, "epic", parent=1),
        closed(21, "issue", parent=20),
        node(30, "epic", parent=1),
        closed(2, "initiative"),
        closed(40, "epic", parent=2),
    )
    full = chart(*rows)
    assert stages(full) == {1: 5, 10: 4, 11: 1, 12: 2, 13: 3, 14: 1, 20: 2, 21: 1, 30: 1, 2: 2, 40: 1}
    now = chart(*rows, span="now")
    assert stages(now) == {1: 5, 10: 4, 11: 1, 12: 2, 13: 3, 14: 1, 20: 1, 30: 1}
    summary = indexed(now)[20].summary
    assert not summary.empty and summary.closing and (summary.min_stage, summary.max_stage) == (None, None)
    future = chart(*rows, span="next")
    assert stages(future) == {1: 4, 10: 3, 12: 1, 13: 2, 14: 1, 30: 1}
    assert [(e.source, e.target) for e in future.edges] == [(12, 13)]
    assert full == chart(*rows)
    assert not chart(*rows[-2:], span="next").nodes
    assert not chart().nodes


def test_next_frames_and_inheritance():
    rows = (
        node(1, "epic"),  # open, with an open and a done child
        node(2, "issue", parent=1),
        closed(3, "issue", parent=1),  # done inside an open parent: grey in now, gone in next
        node(4, "issue", parent=1, blocked_by=(3,)),  # waits for a done one: no line in next
        node(5, "issue", parent=1, blocked_by=(2,)),  # waits for an open one: a line
        node(10, "epic"),  # a: open, every child done
        closed(11, "issue", parent=10),
        closed(12, "issue", parent=10),
        closed(20, "epic", blocked_by=(61,)),  # b with a doing descendant: a frame only
        node(21, "issue", parent=20, in_progress=True),
        node(22, "issue", parent=20),  # c (blocked by its closed parent): not shown
        node(23, "issue", parent=20, blocked_by=(61,)),  # c and yellow (blocked by an open one): not shown either
        closed(30, "epic"),  # b holding only a candidate: not shown
        node(31, "issue", parent=30),  # c
        node(40, "epic", blocked_by=(20,)),  # waits for the done frame 20: no line in next
        node(41, "issue", parent=40),
        closed(50, "epic"),  # done with nothing open
        closed(51, "issue", parent=50),
        node(60, "epic"),
        node(61, "issue", parent=60),
    )
    result = chart(*rows, span="next")
    assert set(stages(result)) == {1, 2, 4, 5, 20, 21, 40, 41, 60, 61}
    assert [(e.source, e.target, e.declared_by, e.inherited) for e in result.edges] == [
        (2, 5, 5, False),
        (61, 21, 20, True),
    ]
    assert indexed(result)[21].parent == 20
    assert focus(result, 20) == ((), (21, 61), (21,))
    all_rows = indexed(chart(*rows))
    assert not all_rows[23].keep_visible
    assert all_rows[20].keep_visible and all_rows[30].keep_visible
    assert {code for r in all_rows.values() for code in r.cleanup_codes} == {
        "all_descendants_closed",
        "closed_with_open_descendants",
        "open_under_closed_parent",
    }
    unknown = chart(
        node(1, "initiative"), node(10, "epic", parent=1), node(11, "issue", parent=10, blocked_by=(99,)), span="next"
    )
    assert indexed(unknown)[11].state == "unknown"


def test_exclusions_preserve_blockers_cycles_and_missing():
    from spec_dock.runtime.domain.canonical_structure import ExternalIssue

    base = (
        node(1, "initiative"),
        node(10, "epic", parent=1),
        closed(11, "issue", parent=10),
        node(20, "epic", parent=1),
    )
    result = chart(*base, node(21, "issue", parent=20, blocked_by=(10,)), span="next")
    y = indexed(result)[21]
    assert (y.stage, y.state, y.reason.numbers) == (1, "blocked", (10,))
    assert [b.number for b in y.readiness.blockers] == [10]
    assert not result.edges
    rows = (
        *base,
        node(21, "issue", parent=20, blocked_by=(22,)),
        closed(22, "issue", parent=20, blocked_by=(21, 23, 99)),
        node(23, "issue", parent=20),
    )
    result = chart(*rows, span="next")
    assert not result.edges and stages(result)[21] is None
    assert diagnostics(result, 21) == {
        ("DEPENDENCY_CYCLE", 21),
        ("DEPENDENCY_CYCLE", 22),
        ("DEPENDENCY_NOT_IN_SNAPSHOT", 99),
    }
    result = chart(
        *base,
        node(21, "issue", parent=20, blocked_by=(70, 71, 72)),
        closed(30, "epic", parent=1, blocked_by=(73, 74)),
        node(31, "issue", parent=30, in_progress=True),
        external=(
            ExternalIssue(70, "open", "open"),
            ExternalIssue(71, "closed", "closed"),
            ExternalIssue(73, "frame", "open"),
        ),
        span="next",
    )
    assert [(e.source, e.target) for e in result.edges] == [(70, 21), (72, 21), (73, 31), (74, 31)]
    assert 71 not in stages(result)


def focus(result, n):
    row = next(f for f in result.focus if f.number == n)
    return row.direct, row.indirect, row.children_of_prerequisites


def test_diamond_and_completion_explanations():
    base = (node(1, "initiative"), node(10, "epic", parent=1))
    for extra in ((), (11,)):
        result = chart(
            *base,
            node(11, "issue", parent=10),
            node(12, "issue", parent=10, blocked_by=(11,)),
            node(13, "issue", parent=10, blocked_by=(11,)),
            node(14, "issue", parent=10, blocked_by=(*extra, 12, 13)),
            node(15, "issue", parent=10, blocked_by=(14,)),
        )
        assert focus(result, 14) == ((*extra, 12, 13), () if extra else (11,), ())
        assert [(e.target, e.declared_by) for e in result.edges if e.source == 14] == [(15, 15)]
        assert focus(result, 10) == ((), (11, 12, 13, 14, 15), (11, 12, 13, 14, 15))
        assert not any(10 in (e.source, e.target) for e in result.edges)
    for extra in ((), (11,)):
        result = chart(
            *base,
            node(11, "issue", parent=10, blocked_by=(21,)),
            node(2, "initiative"),
            node(20, "epic", parent=2),
            node(21, "issue", parent=20),
            node(22, "issue", parent=20, blocked_by=(10, *extra)),
            node(3, "initiative", blocked_by=(1,)),
            node(30, "epic", parent=3),
            node(4, "initiative", blocked_by=(3,)),
        )
        assert focus(result, 22) == ((10, *extra), (21,) if extra else (11, 21), (11,))
        assert focus(result, 3) == ((1,), (10, 11, 21, 30), (10, 11, 30))
        assert focus(result, 4) == ((3,), (1, 10, 11, 21, 30), (10, 11, 30))
        assert [(e.source, e.target, e.declared_by) for e in result.edges if e.source in (1, 3)] == [
            (1, 3, 3),
            (1, 30, 3),
            (3, 4, 4),
        ]


def test_focus_excludes_self_and_out_of_range():
    from spec_dock.runtime.domain.canonical_structure import ExternalIssue

    base = (node(1, "initiative"), node(10, "epic", parent=1))
    rows = (
        *base,
        node(11, "issue", parent=10, blocked_by=(12,)),
        node(12, "issue", parent=10, blocked_by=(11, 70, 71)),
        node(13, "issue", parent=10, blocked_by=(12,)),
    )
    result = chart(*rows, external=(ExternalIssue(70, "Z", "open"),))
    assert focus(result, 11) == ((12,), (70, 71), ())
    assert focus(result, 12) == ((11, 70, 71), (), ())
    assert focus(result, 13) == ((12,), (11, 70, 71), ())
    result = chart(
        *base,
        node(11, "issue", parent=10, blocked_by=(20,)),
        node(20, "epic", parent=1),
        node(21, "issue", parent=20, blocked_by=(11,)),
    )
    assert focus(result, 21) == ((11,), (20,), ())
    assert focus(result, 11) == ((20,), (21,), (21,))
    result = chart(
        *base,
        closed(11, "issue", parent=10),
        node(20, "epic", parent=1),
        node(21, "issue", parent=20, blocked_by=(10, 11)),
        span="next",
    )
    assert focus(result, 21) == ((), (), ())


@pytest.mark.parametrize("broken", [False, True])
def test_normalization_stability_and_input_immutability(broken):
    from copy import deepcopy

    from spec_dock.runtime.domain.canonical_structure import FetchedIssue, IssueFacts, RelatedIssue, build_snapshot
    from spec_dock.runtime.domain.gantt import build_gantt
    from tests.support.dashboard import FETCHED

    def fetch(row):
        facts = IssueFacts(
            row.number,
            row.database_id,
            row.title,
            row.state,
            row.state_reason,
            row.labels,
            row.assignees,
            row.updated_at,
            row.url,
            row.created_at,
            row.closed_at,
        )
        return FetchedIssue(
            facts,
            RelatedIssue(row.parent, "o/r") if row.parent else None,
            (),
            tuple(RelatedIssue(n, "o/r", str(n), "open") for n in row.blocked_by),
        )

    rows = [
        fetch(r)
        for r in (
            node(1, "initiative"),
            node(10, "epic", parent=1),
            node(11, "issue", parent=10, blocked_by=(70, 71)),
            node(12, "issue", parent=10, blocked_by=(11, 70, 71)),
        )
    ]
    if broken:
        rows[-1] = replace(
            rows[-1],
            blocked_by=(*rows[-1].blocked_by, RelatedIssue(42, "foreign/repo")),
            parent=RelatedIssue(99, "foreign/repo"),
        )

    def observe(items):
        return build_snapshot("github.com/o/r", items, fetched_at=FETCHED, fetch_started_at=FETCHED)

    original = observe(rows)
    reverse = observe([replace(r, blocked_by=tuple(reversed(r.blocked_by))) for r in reversed(rows)])
    shuffled = replace(
        original,
        issues=dict(reversed(list(original.issues.items()))),
        external=dict(reversed(list(original.external.items()))),
    )
    for span in ("all", "now", "next"):
        model = build_model(original, now=NOW)
        before = deepcopy(model)
        result = build_gantt(model, span)
        assert model == before
        assert (
            result
            == build_gantt(build_model(reverse, now=NOW), span)
            == build_gantt(build_model(shuffled, now=NOW), span)
        )
        assert result.range == span
        numbers = [n.number for n in result.nodes]
        assert numbers == sorted(set(numbers))
        assert [f.number for f in result.focus] == [n.number for n in result.nodes if n.id]
        pairs = [(e.source, e.target) for e in result.edges]
        assert pairs == sorted(set(pairs))
        assert all(u in numbers and v in numbers for u, v in pairs)
        for f in result.focus:
            for group in (f.direct, f.indirect, f.children_of_prerequisites):
                assert list(group) == sorted(set(group)) and set(group) <= set(numbers)
        for n in result.nodes:
            assert n.parent is None or n.parent in numbers
            assert [(d.code, d.cause) for d in n.diagnostics] == sorted(diagnostics(result, n.number))
        if broken:
            assert not {42, 99}.intersection(numbers)
            assert diagnostics(result, 12) == {("PARENT_FOREIGN_REPOSITORY", 12), ("DEPENDENCY_FOREIGN_REPOSITORY", 12)}


def test_many_paths_count_once():
    rows = [node(1, "initiative"), node(10, "epic", parent=1), node(11, "issue", parent=10)]
    for n in range(12, 102, 3):
        rows.extend([
            node(n, "issue", parent=10, blocked_by=(n - 1,)),
            node(n + 1, "issue", parent=10, blocked_by=(n - 1,)),
            node(n + 2, "issue", parent=10, blocked_by=(n, n + 1)),
        ])
    result = chart(*rows)
    assert focus(result, 101) == ((99, 100), tuple(range(11, 99)), ())
    assert stages(result)[101] == 61


def test_deep_chain_is_iterative():
    rows = [node(1, "initiative"), node(10, "epic", parent=1), node(11, "issue", parent=10)]
    rows.extend(closed(n, "issue", parent=10, blocked_by=(n - 1,)) for n in range(12, 1051))
    result = chart(*rows)
    assert stages(result)[1] == 1042
    assert focus(result, 1050) == ((1049,), tuple(range(11, 1049)), ())
