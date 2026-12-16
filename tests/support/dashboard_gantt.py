"""Worked JSON examples for both presentation and the live Dashboard listener."""

from dataclasses import asdict, replace
import json
from pathlib import Path

import pytest

from spec_dock.runtime.application.scope_query import ScopeView
from spec_dock.runtime.domain.canonical_readiness import evaluate_readiness
from spec_dock.runtime.domain.canonical_structure import ExternalIssue, StructureAnomaly
from spec_dock.runtime.domain.dashboard_model import build_model
from spec_dock.runtime.domain.dependency_vnext import dependency_listing
from spec_dock.runtime.domain.lifecycle import GithubBackend, StatusObservation
from tests.support.dashboard import NOW, closed, node, snapshot


def indexed(chart, key="nodes"):
    rows = chart[key]
    result = {n["number"]: n for n in rows}
    assert [n["number"] for n in rows] == sorted(result)
    return result


class GanttExamples:
    def test_progress_flags_and_direct_counts(self, render):
        data = snapshot(
            node(1, "initiative"),
            node(2, "epic", parent=1),
            node(3, "issue", parent=2, in_progress=True),
            closed(4, "issue", parent=2),
            closed(5, "issue", parent=2, reason="not_planned"),
            node(6, "issue", parent=2, state="closed"),
            node(7, "issue", parent=2, state="closed"),
        )
        rows = indexed(render(data))
        assert rows[3]["readiness"]["in_progress"] is True
        assert rows[4]["readiness"]["in_progress"] is False
        for number, expected in (
            (2, {"open": 1, "completed": 1, "not-planned": 1, "unknown": 2}),
            (1, {"open": 1, "completed": 0, "not-planned": 0, "unknown": 0}),
        ):
            counts = rows[number]["summary"]["counts"]
            assert counts == expected
            assert all(type(count) is int for count in counts.values())

    @pytest.mark.parametrize("separate", [False, True])
    def test_crossing_and_join(self, render, separate):
        rows = [
            node(1, "initiative"),
            node(2, "initiative"),
            node(3, "initiative"),
            node(10, "epic", parent=1),
            node(20, "epic", parent=2 if separate else 1),
            node(30, "epic", parent=3),
            node(11, "issue", parent=10, title='甲の "先行"'),
            node(12, "issue", parent=10, blocked_by=(21,)),
            node(21, "issue", parent=20),
            node(22, "issue", parent=20, blocked_by=(11,)),
            node(31, "issue", parent=30, blocked_by=(12, 22)),
        ]
        for reason in (None, "completed", "not_planned"):
            if reason:
                rows[6] = replace(rows[6], state="closed", state_reason=reason)
            chart = render(snapshot(*rows))
            assert [(n["number"], n["stage"]) for n in chart["nodes"]] == [
                (1, 4),
                (2, 4 if separate else 1),
                (3, 5),
                (10, 3),
                (11, 1),
                (12, 2),
                (20, 3),
                (21, 1),
                (22, 2),
                (30, 4),
                (31, 3),
            ]
            assert chart["nodes"][4]["title"] == '甲の "先行"'
            across = "other_initiative" if separate else "other_epic"
            assert chart["edges"] == [
                {"from": u, "to": v, "declaredBy": v, "inherited": False, "boundary": boundary}
                for u, v, boundary in [
                    (11, 22, across),
                    (12, 31, "other_initiative"),
                    (21, 12, across),
                    (22, 31, "other_initiative"),
                ]
            ]
            assert chart["focus"][-1] == {
                "number": 31,
                "direct": [12, 22],
                "indirect": [11, 21],
                "childrenOfPrerequisites": [],
            }

    def test_inheritance_and_completion(self, render):
        root, epic, x = node(1, "initiative"), node(10, "epic", parent=1), node(11, "issue", parent=10)
        other = (
            node(2, "initiative"),
            node(20, "epic", parent=2),
            node(21, "issue", parent=20),
            node(22, "issue", parent=20, blocked_by=(10,)),
        )
        for waits in ((), (21,)):
            nodes = indexed(render(snapshot(root, replace(epic, blocked_by=waits), x, *other)))
            assert [nodes[i]["stage"] for i in (21, 11, 10, 22)] == [1, 1 + len(waits), 2 + len(waits), 3 + len(waits)]
        for owner in (11, 10, 1):
            rows = [
                replace(root, blocked_by=(21,)),
                replace(epic, blocked_by=() if owner == 1 else (21,)),
                replace(x, blocked_by=(21,) if owner == 11 else ()),
                node(12, "issue", parent=10, blocked_by=(11,)),
                node(30, "epic", parent=2, blocked_by=(21,)),
                *other,
            ]
            chart = render(snapshot(*rows))
            assert indexed(chart)[30]["stage"] == 2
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
            for number, sid in ids.items():
                expected = dependency_listing(views, raw, sid).effective
                assert {
                    (ids[e["from"]], ids[e["declaredBy"]], e["inherited"]) for e in chart["edges"] if e["to"] == number
                } == {(e.target_id, e.declared_by, e.declared_by != sid) for e in expected}
            assert [(e["to"], e["declaredBy"]) for e in chart["edges"] if e["from"] == 21 and e["to"] in (11, 12)] == [
                (11, owner),
                (12, 1 if owner == 1 else 10),
            ]

    def test_readiness(self, render):
        rows = [
            node(1, "initiative"),
            node(10, "epic", parent=1),
            node(11, "issue", parent=10, blocked_by=(70,)),
            node(12, "issue", parent=10, blocked_by=(11,)),
            node(13, "issue", parent=10, in_progress=True, blocked_by=(70,)),
            node(14, "issue", parent=10, blocked_by=(71,)),
        ]
        for changed in (1, 10, 11, 12):
            for reason in ("open", "completed", "not_planned", None):
                for state in ("open", "closed"):
                    data = snapshot(
                        *(
                            replace(r, state="closed", state_reason=reason)
                            if r.number == changed and reason != "open"
                            else r
                            for r in rows
                        ),
                        external=(ExternalIssue(70, "Z", state),),
                    )
                    model = build_model(data, now=NOW)
                    for n in render(data)["nodes"]:
                        if n["id"] is None:
                            continue
                        row = model.scopes[n["id"]]
                        assert n["state"] == row.state and n["keep_visible"] is row.keep_visible
                        assert n["reason"] == json.loads(json.dumps(asdict(row.reason)))
                        assert n["readiness"] == json.loads(json.dumps(asdict(evaluate_readiness(data, row.id))))
                        assert n["cleanupCodes"] == sorted({c.code for c in model.cleanup if c.scope_id == row.id})
                        if n["number"] == 12 and changed == 11 and reason == "completed":
                            assert n["readiness"]["state"] == "READY"

    def test_closing(self, render):
        root = node(1, "initiative")
        epic = node(10, "epic", parent=1)
        child = closed(11, "issue", parent=10)
        cancelled = closed(12, "issue", parent=10, reason="not_planned")
        for parent in (epic, closed(10, "epic", parent=1), closed(10, "epic", parent=1, reason="not_planned")):
            nodes = indexed(
                render(snapshot(root, parent, child, cancelled, node(20, "epic", parent=1, blocked_by=(10,))))
            )
            assert nodes[20]["summary"]["empty"] and nodes[20]["readiness"]["ready"] is (
                parent.state_reason == "completed"
            )
            assert nodes[10]["summary"] == {
                "counts": {"open": 0, "completed": 1, "not-planned": 1, "unknown": 0},
                "closing": parent.state == "open",
                "empty": False,
                "minStage": 1,
                "maxStage": 1,
                "unplaced": 0,
            }
        for grandchild in (child, node(11, "issue", parent=10), replace(child, state_reason=None)):
            nodes = indexed(render(snapshot(root, closed(10, "epic", parent=1), grandchild, cancelled)))
            assert nodes[1]["summary"]["closing"] is (grandchild == child)
            assert (nodes[1]["summary"]["minStage"], nodes[1]["summary"]["maxStage"]) == (1, 2)

    def test_explanations(self, render):
        base = (node(1, "initiative"), node(10, "epic", parent=1))
        for extra in ((), (11,)):
            chart = render(
                snapshot(
                    *base,
                    node(11, "issue", parent=10),
                    node(12, "issue", parent=10, blocked_by=(11,)),
                    node(13, "issue", parent=10, blocked_by=(11,)),
                    node(14, "issue", parent=10, blocked_by=(*extra, 12, 13)),
                    node(15, "issue", parent=10, blocked_by=(14,)),
                )
            )
            focus = indexed(chart, "focus")
            assert focus[14]["direct"] == [*extra, 12, 13] and focus[14]["indirect"] == ([] if extra else [11])
            assert [e["to"] for e in chart["edges"] if e["from"] == 14] == [15]
            assert focus[1]["childrenOfPrerequisites"] == [10, 11, 12, 13, 14, 15]
            chart = render(
                snapshot(
                    *base,
                    node(11, "issue", parent=10, blocked_by=(21,)),
                    node(20, "epic", parent=1),
                    node(21, "issue", parent=20),
                    node(22, "issue", parent=20, blocked_by=(10, *extra)),
                )
            )
            focus = indexed(chart, "focus")
            assert focus[22] == {
                "number": 22,
                "direct": [10, *extra],
                "indirect": [21] if extra else [11, 21],
                "childrenOfPrerequisites": [11],
            }
            assert focus[10]["childrenOfPrerequisites"] == [11]

    def test_cycles_and_invalid_links(self, render):
        roots = (node(1, "initiative"), node(10, "epic", parent=1), node(2, "initiative"), node(20, "epic", parent=2))
        chart = render(
            snapshot(
                *roots,
                node(11, "issue", parent=10, blocked_by=(12,)),
                node(12, "issue", parent=10, blocked_by=(11,)),
                node(13, "issue", parent=10, blocked_by=(12,)),
                node(14, "issue", parent=10),
                node(21, "issue", parent=20, blocked_by=(10,)),
            )
        )
        for n in chart["nodes"]:
            assert n["stage"] == (1 if n["number"] == 14 else None)
            assert n["diagnostics"] == (
                [] if n["number"] == 14 else [{"code": "DEPENDENCY_CYCLE", "cause": i} for i in (11, 12)]
            )
        for f in chart["focus"]:
            assert f["number"] not in f["direct"] + f["indirect"] + f["childrenOfPrerequisites"]
        chart = render(
            snapshot(
                *roots, node(11, "issue", parent=10, blocked_by=(20,)), node(21, "issue", parent=20, blocked_by=(11,))
            )
        )
        assert indexed(chart)[1]["diagnostics"] == [{"code": "DEPENDENCY_CYCLE", "cause": i} for i in (11, 20, 21)]
        for parent, code in ((None, "PARENT_MISSING"), (20, "PARENT_INVALID"), (99, "PARENT_INVALID")):
            chart = render(
                snapshot(
                    node(10, "epic", parent=parent),
                    *roots[2:],
                    node(11, "issue", parent=10, blocked_by=(21,)),
                    node(21, "issue", parent=20),
                )
            )
            assert indexed(chart)[11]["diagnostics"] == [{"code": code, "cause": 10}]
            assert chart["edges"][0]["boundary"] == "unknown"
        for code in ("DEPENDENCY_FOREIGN_REPOSITORY", "SUB_ISSUE_FOREIGN_REPOSITORY", "PARENT_FOREIGN_REPOSITORY"):
            chart = render(
                snapshot(
                    node(1, "initiative"),
                    node(10, "epic", parent=None if code.startswith("PARENT") else 1),
                    anomalies=(StructureAnomaly(10, code, "foreign"),),
                )
            )
            assert indexed(chart)[10]["diagnostics"] == [{"code": code, "cause": 10}]
            assert chart["edges"] == []
        chart = render(
            snapshot(
                node(1, "initiative"), node(10, "epic", parent=1, blocked_by=(1, 10, 11)), node(11, "issue", parent=10)
            )
        )
        assert chart["edges"] == [] and indexed(chart)[10]["stage"] is None

    def test_boundaries_and_keys(self, render):
        common = {"number", "id", "kind", "title", "parent", "stage", "diagnostics", "lifecycle"}
        scope = common | {"state", "reason", "readiness", "keep_visible", "cleanupCodes"}
        for state in ("open", "closed"):
            chart = render(
                snapshot(
                    node(1, "initiative"),
                    node(10, "epic", parent=1),
                    node(11, "issue", parent=10, blocked_by=(70,)),
                    node(12, "issue", parent=10, blocked_by=(70, 71, 72)),
                    node(13, "issue", parent=10, blocked_by=(12,)),
                    node(14, "issue", parent=10, blocked_by=(71, 72)),
                    replace(node(71, "issue"), id=None, kind=None),
                    external=(ExternalIssue(70, "regular", state), ExternalIssue(71, "collision", "closed")),
                    anomalies=(StructureAnomaly(71, "KIND_LABEL_MULTIPLE", "conflict"),),
                )
            )
            nodes = indexed(chart)
            for i, n in nodes.items():
                assert type(n["number"]) is int
                assert set(n) == (common if i >= 70 else scope if i >= 11 else scope | {"summary"})
                if i >= 70:
                    assert n["id"] is n["parent"] is n["stage"] is None
                else:
                    assert isinstance(n["id"], str) and type(n["keep_visible"]) is bool
            assert [(nodes[i]["kind"], nodes[i]["title"], nodes[i]["lifecycle"]) for i in (70, 71, 72)] == [
                ("external", "regular", state),
                ("missing", "", "unknown"),
                ("missing", "", "unknown"),
            ]
            assert nodes[11]["stage"] == 1 and nodes[11]["readiness"]["ready"] is (state == "closed")
            assert nodes[10]["summary"]["unplaced"] == 3
            assert nodes[13]["diagnostics"] == [
                {"code": "DEPENDENCY_NOT_IN_SNAPSHOT", "cause": 72},
                {"code": "KIND_LABEL_MULTIPLE", "cause": 71},
            ]
            assert [(e["from"], e["boundary"]) for e in chart["edges"] if e["from"] >= 70] == [(70, "external")] * 2 + [
                (71, "missing")
            ] * 2 + [(72, "missing")] * 2


def graph_next():
    """Observation behind test_dashboard_graph_range._next."""
    return snapshot(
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


def graph_parents():
    """Observation behind test_dashboard_graph_range._parents."""
    return snapshot(
        node(70, "initiative"),  # init-00002 of orca-web: open, holding only candidates a
        node(71, "epic", parent=70),
        closed(72, "issue", parent=71),
        node(73, "epic", parent=70),
        closed(74, "issue", parent=73),
        node(80, "initiative"),  # three levels: 82 is a, so 81 and 80 go too (from below)
        node(81, "epic", parent=80),
        node(82, "epic", parent=81),
        closed(83, "issue", parent=82),
        node(90, "initiative"),  # not sliced yet: still shown
        node(91, "epic"),
        node(95, "initiative"),  # an open child that is not a candidate: a frame
        node(96, "epic", parent=95),
        closed(97, "issue", parent=96),
        node(98, "issue", parent=95),
        node(110, "issue"),  # Issues are never candidates: 111 is open, its only child done
        node(111, "issue", parent=110),
        closed(112, "issue", parent=111),
    )


def large_observation():
    """537 synthetic Scopes, with dependencies pointing forward in each tree and between trees."""
    from collections import defaultdict
    from itertools import islice, pairwise

    roots = range(1, 4)
    groups = [list(range(i, i + 18)) for i in (4, 22, 40)]
    rows = [node(r, "initiative") for r in roots]
    children: dict[int, list[int]] = {}
    next_issue = 58
    for root, epics in zip(roots, groups, strict=True):
        for i, epic in enumerate(epics):
            rows.append((closed if i == 17 else node)(epic, "epic", parent=root))
            children[epic] = list(range(next_issue, next_issue + (9 if i < 16 else 8)))
            next_issue += len(children[epic])
            for n in children[epic]:
                if i == 17 or n % 5 == 0:
                    rows.append(closed(n, "issue", parent=epic, reason="not_planned" if n % 7 == 0 else "completed"))
                else:
                    rows.append(node(n, "issue", parent=epic, in_progress=n % 13 == 0))
    waits: dict[int, list[int]] = defaultdict(list)
    chains = ((u, v) for ids in children.values() for u, v in pairwise(ids))
    for u, v in islice(chains, 417):
        waits[v].append(u)
    # The first nine Epics supply prerequisites to the last nine. Vary both endpoints.
    for index, epics in enumerate(groups):
        for j in range(14 if index == 0 else 13):
            waits[epics[9 + j % 9]].append(epics[(j % 9 + j // 9) % 9])
        for j in range(52):
            source = children[epics[j % 9]][j // 9]
            target = children[epics[9 + j % 9]][j // 9]
            waits[target].append(source)
        waits[children[epics[9]][0]].append(epics[0])
    waits[groups[0][9]].append(children[groups[0][0]][0])
    for j in range(9):
        waits[children[groups[2][j]][0]].append(children[groups[0][9 + j]][-1])
    return snapshot(*(replace(row, blocked_by=tuple(sorted(waits[row.number]))) for row in rows))


def band_observation():
    return snapshot(node(1, "initiative"), node(2, "epic", parent=1), node(3, "issue", parent=2))


def sibling_observation():
    return snapshot(
        node(1, "initiative"),
        node(2, "epic", parent=1),
        node(3, "issue", parent=2, blocked_by=(5,)),
        node(4, "epic", parent=1),
        node(5, "issue", parent=4),
        node(6, "epic", parent=1),
    )


def progress_observation():
    """Both levels in each state, with cancellation, unknown and empty denominators."""
    return snapshot(
        node(10, "initiative"),
        node(11, "epic", parent=10, title="閉じ待ちの長い題名" * 6),
        closed(12, "issue", parent=11),
        closed(13, "issue", parent=11, reason="not_planned"),
        node(14, "epic", parent=10),
        closed(20, "initiative"),
        closed(21, "epic", parent=20),
        closed(22, "issue", parent=21),
        closed(23, "issue", parent=21, reason="not_planned"),
        node(30, "initiative"),
        closed(31, "epic", parent=30),
        closed(32, "issue", parent=31),
        closed(33, "issue", parent=31),
        closed(34, "epic", parent=30),
        node(40, "initiative"),
        node(41, "epic", parent=40),
        node(42, "issue", parent=41, in_progress=True),
        closed(43, "issue", parent=41),
        closed(44, "issue", parent=41, reason="not_planned"),
        node(45, "issue", parent=41, state="closed"),
        node(50, "initiative", blocked_by=(10,)),
        node(51, "epic", parent=50, blocked_by=(11,)),
        node(52, "issue", parent=51),
        node(60, "initiative", blocked_by=(999,)),
        node(61, "epic", parent=60, blocked_by=(999,)),
        node(62, "issue", parent=61),
    )
