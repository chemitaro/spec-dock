"""Gantt and structure over a loopback DashboardServer with isolated, artificial observations."""

from dataclasses import replace
import http.client
import json

import pytest

from spec_dock.runtime.infra.dashboard_server import DashboardServer
from tests.cli_runtime.test_issue529_dashboard_server import Probe
from tests.support.canonical_repo import isolate_user_state
from tests.support.dashboard import NOW, closed, node, snapshot
from tests.support.dashboard_gantt import GanttExamples, indexed
from tests.support.dashboard_site import register, write_snapshot

REPO = "github.com/o/r"


@pytest.fixture
def server(tmp_path, monkeypatch):
    isolate_user_state(monkeypatch, tmp_path)
    monkeypatch.chdir(tmp_path)
    root = tmp_path / "state"
    for key in (REPO, "github.com/o/s"):
        register(root, key, tmp_path / key / "catalog")
    running = DashboardServer(root, port=0, probe=Probe(None))
    running.site.now = lambda: NOW
    running.start()
    try:
        assert running.app is not None
        running.app.now = lambda: NOW
        yield running
    finally:
        running.stop()


def request(server, op, *, repo=REPO, method="GET", headers=None):
    connection = http.client.HTTPConnection("127.0.0.1", server.port, timeout=15)
    try:
        connection.request(method, f"/api/v1/r/{repo}/{op}", headers=headers or {})
        response = connection.getresponse()
        return response.status, response.headers, response.read()
    finally:
        connection.close()


def get(server, op, repo=REPO):
    status, _, body = request(server, op, repo=repo)
    assert status == 200, body
    return json.loads(body)


def test_range_query_and_headers(server):
    write_snapshot(
        server.site.state_root,
        snapshot(
            node(1, "initiative"),
            node(2, "epic", parent=1),
            closed(3, "issue", parent=2),
            node(4, "issue", parent=2),
            closed(5, "initiative"),
        ),
    )
    for query, span in [
        ("?range=all", "all"),
        ("?range=now", "now"),
        ("/?range=next&x=a", "next"),
        ("", "now"),
        ("?range=", "now"),
        ("?range=Next", "now"),
        ("?range=other", "now"),
        ("?range=+all", "now"),
        ("?range=all%20", "now"),
        ("?range=all&range=all", "now"),
        ("?range=&range=next", "now"),
        ("?range=all&range=", "now"),
        ("?range=next&range=all", "now"),
    ]:
        status, headers, body = request(server, "gantt" + query)
        assert status == 200, body
        assert headers["Content-Type"] == "application/json; charset=utf-8"
        assert headers["Cache-Control"] == "no-store" and headers["X-Content-Type-Options"] == "nosniff"
        assert headers["Content-Security-Policy"] == "default-src 'none'; frame-ancestors 'none'"
        assert "Access-Control-Allow-Origin" not in headers
        chart = json.loads(body)["gantt"]
        assert chart["range"] == span
        assert [n["number"] for n in chart["nodes"]] == {
            "next": [1, 2, 4],
            "now": [1, 2, 3, 4],
            "all": [1, 2, 3, 4, 5],
        }[span]
    status, _, body = request(server, "gantt", method="HEAD")
    assert (status, body) == (200, b"")
    assert request(server, "gantt/extra")[0] == 404


def test_read_only_success_empty_and_unavailable(server, tmp_path, monkeypatch):
    import socket
    import subprocess

    from spec_dock.runtime.application import dashboard_http

    def forbidden(*args, **kwargs):
        pytest.fail("Gantt read attempted a side effect or Orca lookup")

    connect = socket.socket.connect

    def local(sock, address):
        if address != ("127.0.0.1", server.port):
            forbidden()
        return connect(sock, address)

    def files():
        return {p: p.read_bytes() if p.is_file() else None for p in tmp_path.rglob("*")}

    monkeypatch.setattr(socket.socket, "connect", local)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(dashboard_http, "append_seen", forbidden)
    monkeypatch.setattr(server.site, "orca_web", forbidden)
    for data, raw in [
        (snapshot(node(1, "initiative")), None),
        (snapshot(), None),
        (snapshot(closed(1, "initiative")), None),
        (snapshot(), b"{"),
    ]:
        write_snapshot(server.site.state_root, data, raw=raw)
        before = files()
        status, _, body = request(server, "gantt?range=next")
        assert files() == before
        if raw:
            assert status == 503 and "gantt" not in json.loads(body)
        else:
            assert status == 200
            chart = json.loads(body)["gantt"]
            if not data.issues or data.issues[1].state == "closed":
                assert chart == {"range": "next", "nodes": [], "edges": [], "focus": []}
            else:
                assert len(chart["nodes"]) == 1


def test_shared_notices_for_hidden_cycle_and_recovery(server):
    from spec_dock.runtime.domain.canonical_structure import StructureAnomaly

    cycle = snapshot(
        closed(1, "initiative", blocked_by=(2,)),
        closed(2, "initiative", blocked_by=(1,)),
        anomalies=(StructureAnomaly(1, "DEPENDENCY_CYCLE", "cycle"), StructureAnomaly(2, "DEPENDENCY_CYCLE", "cycle")),
    )
    for data in (cycle, snapshot()):
        write_snapshot(server.site.state_root, data)
        doc = get(server, "gantt?range=next")
        structure = get(server, "structure")
        assert doc["notices"] == structure["notices"] and doc["snapshot"] == structure["snapshot"]
        assert doc["gantt"]["nodes"] == []
        codes = [n["code"] for n in doc["notices"]]
        if data.issues:
            assert "STRUCTURE_ANOMALIES" in codes or "DEPENDENCY_CYCLE" in codes
            assert codes.count("DEPENDENCY_CYCLE") <= 1
        else:
            assert "DEPENDENCY_CYCLE" not in codes


SPANS = ("all", "now", "next")


def paired(server, span, repo=REPO):
    structure = get(server, "structure", repo)
    doc = get(server, "gantt?range=" + span, repo)
    assert doc["repository"] == structure["repository"] == repo
    assert doc["revision"] == structure["revision"]
    assert doc["snapshot"] == structure["snapshot"] and doc["notices"] == structure["notices"]
    scopes = {s["id"]: s for s in structure["scopes"]}
    chart = doc["gantt"]
    assert chart["range"] == span
    for n in chart["nodes"]:
        if n["id"] is not None:
            row = scopes[n["id"]]
            for key in ("number", "kind", "title", "state", "reason", "keep_visible"):
                assert n[key] == row[key]
    return structure, doc


class TestGanttOverHttp(GanttExamples):
    @pytest.fixture
    def render(self, server):
        def read(data):
            write_snapshot(server.site.state_root, data)
            return paired(server, "all")[1]["gantt"]

        return read


def test_structure_layout_membership(server, tmp_path):
    from tests.support.dashboard_gantt import graph_next, graph_parents
    from tests.unit.presentation.test_dashboard_graph_js import _run

    for data, expected in [(graph_next(), {1, 2, 4, 5, 20, 21, 40, 41, 60, 61}), (graph_parents(), {90, 91, 95, 98})]:
        write_snapshot(server.site.state_root, data)
        structure = get(server, "structure")
        layouts = {s: {"mode": "nest", "range": s, "focus": None} for s in SPANS}
        actual = _run(tmp_path, {"documents": {"doc": structure}, "layouts": {"doc": layouts}, "checks": ["layout"]})[
            "layout"
        ]["doc"]
        assert set(actual) == set(SPANS)
        for span, layout in actual.items():
            doc = get(server, "gantt?range=" + span)
            assert doc["revision"] == structure["revision"] and doc["repository"] == structure["repository"]
            chart = doc["gantt"]
            ids = {n["id"] for n in layout["nodes"]} | {sid for group in layout["groups"] for sid in group["ids"]}
            assert {n["id"] for n in chart["nodes"] if n["id"]} == ids
            if span == "next":
                nodes = indexed(chart)
                assert set(nodes) == expected
                if 21 in nodes:
                    assert nodes[21]["parent"] == 20
                    assert [(e["from"], e["to"], e["declaredBy"]) for e in chart["edges"]] == [(2, 5, 5), (61, 21, 20)]


def test_restage_and_keep_observation_blockers(server):
    data = snapshot(
        node(1, "initiative"),
        node(10, "epic", parent=1),
        closed(11, "issue", parent=10),
        node(12, "issue", parent=10, blocked_by=(11,)),
        node(13, "issue", parent=10, blocked_by=(12,)),
        node(14, "issue", parent=10),
        node(20, "epic", parent=1),
        closed(21, "issue", parent=20),
        node(30, "epic", parent=1),
        node(31, "issue", parent=30, blocked_by=(20,)),
        node(40, "epic", parent=1),
    )
    write_snapshot(server.site.state_root, data)
    full = get(server, "gantt?range=all")
    for span in (*SPANS, "all"):
        _, doc = paired(server, span)
        chart = doc["gantt"]
        nodes = indexed(chart)
        if span == "all":
            assert doc == full
        if span == "next":
            assert 11 not in nodes and 20 not in nodes
            assert [nodes[i]["stage"] for i in (12, 13, 14)] == [1, 2, 1]
            assert [(e["from"], e["to"]) for e in chart["edges"]] == [(12, 13)]
            focus = indexed(chart, "focus")
            assert focus[13]["direct"] == [12] and not focus[13]["indirect"]
            assert not focus[31]["direct"] and not focus[31]["indirect"]
            y = nodes[31]
            assert (y["stage"], y["state"], y["reason"]["numbers"]) == (1, "blocked", [20])
            assert [b["number"] for b in y["readiness"]["blockers"]] == [20]
        else:
            assert [nodes[i]["stage"] for i in (11, 12, 13, 14)] == [1, 2, 3, 1]
            assert nodes[40]["summary"]["empty"] and not nodes[20]["summary"]["empty"]
            if span == "now":
                assert 21 not in nodes and nodes[20]["summary"]["minStage"] is None


def test_next_removes_edges_but_keeps_hidden_causes(server):
    from spec_dock.runtime.domain.canonical_structure import ExternalIssue

    base = (node(1, "initiative"), node(20, "epic", parent=1), node(21, "issue", parent=20, blocked_by=(22,)))
    write_snapshot(server.site.state_root, snapshot(*base, closed(22, "issue", parent=20, blocked_by=(21, 99))))
    _, old = paired(server, "next")
    chart = old["gantt"]
    assert not chart["edges"] and indexed(chart)[21]["stage"] is None
    assert indexed(chart)[21]["diagnostics"] == [
        {"code": "DEPENDENCY_CYCLE", "cause": 21},
        {"code": "DEPENDENCY_CYCLE", "cause": 22},
        {"code": "DEPENDENCY_NOT_IN_SNAPSHOT", "cause": 99},
    ]
    write_snapshot(server.site.state_root, snapshot(*base, closed(22, "issue", parent=20)))
    _, new = paired(server, "next")
    assert new["revision"] != old["revision"] and indexed(new["gantt"])[21]["stage"] == 1
    write_snapshot(
        server.site.state_root,
        snapshot(
            *base[:2],
            node(21, "issue", parent=20, blocked_by=(70, 71, 72)),
            closed(30, "epic", parent=1, blocked_by=(73, 74)),
            node(31, "issue", parent=30, in_progress=True),
            external=(
                ExternalIssue(70, "open", "open"),
                ExternalIssue(71, "closed", "closed"),
                ExternalIssue(73, "frame", "open"),
            ),
        ),
    )
    chart = paired(server, "next")[1]["gantt"]
    nodes = indexed(chart)
    assert [(e["from"], e["to"]) for e in chart["edges"]] == [(70, 21), (72, 21), (73, 31), (74, 31)]
    assert 71 not in nodes and nodes[21]["state"] == "unknown"
    assert nodes[31]["parent"] == 30 and 31 in indexed(chart, "focus")[30]["childrenOfPrerequisites"]


def test_repository_revision_and_orca_isolation(server, tmp_path):
    from tests.unit.application.test_dashboard_orca_web import write_config

    server.site.user_config = tmp_path / "config.json"
    other = "github.com/o/s"
    first = snapshot(node(1, "initiative", title="甲"), node(2, "initiative", blocked_by=(1,)))
    second = replace(
        snapshot(closed(1, "initiative", title="乙"), node(2, "initiative", blocked_by=(99,))), repository=other
    )
    for data in (first, second):
        write_snapshot(server.site.state_root, data)
    left = paired(server, "all")[1]
    right = paired(server, "all", other)[1]
    assert indexed(left["gantt"])[1]["title"] == "甲" and indexed(right["gantt"])[1]["title"] == "乙"
    assert left["gantt"]["edges"][0]["from"] == 1 and right["gantt"]["edges"][0]["from"] == 99
    assert indexed(right["gantt"])[2]["stage"] is None
    for enabled in (False, True):
        write_config(server.site.user_config, {"enabled": enabled, "port": 9001})
        assert server.site.orca_web().enabled is enabled
        assert paired(server, "all")[1] == left and paired(server, "all", other)[1] == right
    write_snapshot(server.site.state_root, snapshot(node(1, "initiative", title="新版")))
    new = paired(server, "all")[1]
    assert new["revision"] != left["revision"] and indexed(new["gantt"])[1]["title"] == "新版"
    assert paired(server, "all", other)[1] == right


@pytest.mark.parametrize("broken", [False, True])
def test_normalized_observations_are_order_independent(server, broken):
    from copy import deepcopy
    from dataclasses import fields

    from spec_dock.runtime.domain.canonical_structure import FetchedIssue, IssueFacts, RelatedIssue, build_snapshot
    from tests.support.dashboard import FETCHED

    rows = [
        node(1, "initiative"),
        node(10, "epic", parent=1),
        node(11, "issue", parent=10, blocked_by=(70, 71)),
        node(12, "issue", parent=10, blocked_by=(11, 70, 71)),
    ]
    fetched = [
        FetchedIssue(
            IssueFacts(**{f.name: getattr(r, f.name) for f in fields(IssueFacts)}),
            RelatedIssue(r.parent, "o/r") if r.parent else None,
            (),
            tuple(RelatedIssue(n, "o/r", str(n), "open") for n in r.blocked_by),
        )
        for r in rows
    ]
    if broken:
        fetched[-1] = replace(
            fetched[-1],
            parent=RelatedIssue(99, "foreign/repo"),
            blocked_by=(*fetched[-1].blocked_by, RelatedIssue(42, "foreign/repo")),
        )

    def observe(items):
        return build_snapshot(REPO, items, fetched_at=FETCHED, fetch_started_at=FETCHED)

    data = observe(fetched)
    reverse = observe([replace(r, blocked_by=tuple(reversed(r.blocked_by))) for r in reversed(fetched)])
    shuffled = replace(
        data, issues=dict(reversed(list(data.issues.items()))), external=dict(reversed(list(data.external.items())))
    )

    def charts(observation):
        before = deepcopy(observation)
        path = write_snapshot(server.site.state_root, observation)
        raw = path.read_bytes()
        results = [paired(server, s)[1]["gantt"] for s in SPANS]
        assert path.read_bytes() == raw and observation == before
        return results

    assert charts(data) == charts(reverse) == charts(shuffled)


def test_large_observation(server):
    from tests.support import dashboard_gantt

    data = dashboard_gantt.large_observation()
    assert len(data.issues) == 537
    assert sum(len(r.blocked_by) for r in data.issues.values()) == 626
    write_snapshot(server.site.state_root, data)
    chart = paired(server, "all")[1]["gantt"]
    assert len(chart["nodes"]) == len(chart["focus"]) == 537
    declared = {(u, r.number) for r in data.issues.values() for u in r.blocked_by}
    assert len(declared) == 626
    assert declaration_counts(data, declared) == {
        "same_issue_parent": 417,
        "same_epic_parent": 40,
        "other_epic": 156,
        "issue_waits_epic": 3,
        "epic_waits_issue": 1,
        "other_root": 9,
    }
    expanded = {(u, r.number) for r in data.issues.values() if r.parent for u in data.issues[r.parent].blocked_by}
    assert len(expanded - declared) == 359 and len(expanded & declared) == 4
    for inherited, expected in ((False, declared), (True, expanded - declared)):
        assert {(e["from"], e["to"]) for e in chart["edges"] if e["inherited"] is inherited} == expected
    check_against_domain(data, chart)
    for span in ("now", "next"):
        check_against_domain(data, paired(server, span)[1]["gantt"])


def declaration_counts(data, pairs):
    from collections import Counter

    def category(a, b):
        if a.kind != b.kind:
            return f"{b.kind}_waits_{a.kind}"
        if a.parent == b.parent:
            return f"same_{a.kind}_parent"
        return "other_epic" if data.issues[a.parent].parent == data.issues[b.parent].parent else "other_root"

    return Counter(category(data.issues[u], data.issues[v]) for u, v in pairs)


def check_against_domain(data, chart):
    from dataclasses import asdict

    from spec_dock.runtime.domain.dashboard_model import build_model
    from spec_dock.runtime.domain.gantt import build_gantt

    expected = build_gantt(build_model(data, now=NOW), chart["range"])
    nodes = indexed(chart)
    focus = indexed(chart, "focus")
    assert list(nodes) == list(focus) == [n.number for n in expected.nodes]
    for n in expected.nodes:
        actual = nodes[n.number]
        assert actual["parent"] is None or actual["parent"] in nodes
        for key in ("id", "kind", "title", "parent", "stage", "lifecycle", "state", "keep_visible"):
            assert actual[key] == getattr(n, key)
        assert actual["cleanupCodes"] == list(n.cleanup_codes)
        assert actual["diagnostics"] == [asdict(d) for d in n.diagnostics]
        assert n.reason and n.readiness
        assert actual["reason"] == json.loads(json.dumps(asdict(n.reason)))
        assert actual["readiness"] == json.loads(json.dumps(asdict(n.readiness)))
        if n.summary:
            summary = actual["summary"]
            assert summary["counts"] == dict(
                zip(("open", "completed", "not-planned", "unknown"), n.summary.counts, strict=True)
            )
            assert (
                summary["minStage"],
                summary["maxStage"],
                summary["unplaced"],
                summary["closing"],
                summary["empty"],
            ) == (n.summary.min_stage, n.summary.max_stage, n.summary.unplaced, n.summary.closing, n.summary.empty)
    pairs = [(e["from"], e["to"]) for e in chart["edges"]]
    assert pairs == sorted(set(pairs))
    assert len(pairs) == len(expected.edges)
    for edge, e in zip(chart["edges"], expected.edges, strict=True):
        assert edge == {
            "from": e.source,
            "to": e.target,
            "declaredBy": e.declared_by,
            "inherited": e.inherited,
            "boundary": e.boundary,
        }
        assert e.source in nodes and e.target in nodes and e.declared_by in nodes
        if chart["range"] == "next":
            assert nodes[e.source]["state"] != "done" and nodes[e.target]["state"] != "done"
    for f in expected.focus:
        for key, values in (
            ("direct", f.direct),
            ("indirect", f.indirect),
            ("childrenOfPrerequisites", f.children_of_prerequisites),
        ):
            assert focus[f.number][key] == list(values) == sorted(set(values))
            assert set(values) <= nodes.keys()


def test_work_band_and_completion(server):
    from tests.support import dashboard_gantt

    data = dashboard_gantt.band_observation()
    write_snapshot(server.site.state_root, data)
    chart = paired(server, "all")[1]["gantt"]
    nodes = indexed(chart)
    assert list(nodes) == [1, 2, 3]
    assert (nodes[1]["summary"]["minStage"], nodes[1]["summary"]["maxStage"]) == (1, 2)
    assert [n["stage"] for n in nodes.values() if n["kind"] == "issue"] == [1]
    assert nodes[1]["stage"] == 3 and nodes[3]["parent"] == 2 and nodes[2]["parent"] == 1
    write_snapshot(server.site.state_root, dashboard_gantt.sibling_observation())
    siblings = indexed(paired(server, "all")[1]["gantt"])
    assert [(i, n["stage"]) for i, n in siblings.items() if n["parent"] == 1] == [(2, 3), (4, 2), (6, 1)]
    empty = siblings[6]["summary"]
    assert empty["empty"] and empty["minStage"] is empty["maxStage"] is None
    assert not any(n["parent"] == 6 for n in siblings.values())


def test_gantt_screen_entry(server):
    for suffix in ("", "?embed=1"):
        connection = http.client.HTTPConnection("127.0.0.1", server.port, timeout=15)
        try:
            connection.request("GET", f"/r/{REPO}/gantt{suffix}")
            response = connection.getresponse()
            assert response.status == 200 and b'id="view"' in response.read()
        finally:
            connection.close()


def crossing(branch=True):
    return snapshot(
        node(10, "initiative"),
        node(11, "epic", parent=10),
        node(12, "issue", parent=11, title="A"),
        node(20, "initiative"),
        node(21, "epic", parent=20),
        node(23, "issue", parent=21, title="B", blocked_by=(12,)),
        node(24, "issue", parent=21, title="X", blocked_by=(12,) if branch else ()),
        node(30, "initiative"),
        node(31, "epic", parent=30),
        node(32, "issue", parent=31, title="C", blocked_by=(23,)),
        node(33, "issue", parent=31, title="D", blocked_by=(32,)),
    )


@pytest.mark.parametrize("span", ["all", "now", "next"])
def test_crossing_repositories(server, span):
    for repo, branch in [(REPO, True), ("github.com/o/s", False)]:
        write_snapshot(server.site.state_root, replace(crossing(branch), repository=repo))
    for repo, branch in [(REPO, True), ("github.com/o/s", False)]:
        edges = get(server, f"gantt?range={span}", repo)["gantt"]["edges"]
        expected = [(12, 23), (23, 32), (32, 33)]
        if branch:
            expected.append((12, 24))
        assert sorted((e["from"], e["to"]) for e in edges) == sorted(expected)
