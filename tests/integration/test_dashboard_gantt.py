"""Gantt and structure over a loopback DashboardServer with isolated, artificial observations."""

import http.client
import json

import pytest

from spec_dock.runtime.infra.dashboard_server import DashboardServer
from tests.cli_runtime.test_issue529_dashboard_server import Probe
from tests.support.canonical_repo import isolate_user_state
from tests.support.dashboard import NOW, closed, node, snapshot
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
