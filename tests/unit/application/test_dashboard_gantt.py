"""Admission, observation and failure isolation for the Gantt GET."""

from dataclasses import replace
from unittest.mock import Mock

import pytest

from spec_dock.runtime.application import dashboard_http
from spec_dock.runtime.application.dashboard_http import Request
from spec_dock.runtime.infra.dashboard_store import hide_repository
from spec_dock.runtime.infra.github_structure import GithubRepository
from tests.support.dashboard import NOW
from tests.support.dashboard_site import sample, snapshot_file, write_snapshot
from tests.unit.application.test_dashboard_http import HOST, Env, _write_probe

BASE = "/api/v1/r/github.com/o/r/"


@pytest.fixture
def env(tmp_path):
    return Env(tmp_path)


def test_unusable_snapshot_matches_summary(env, monkeypatch):
    compute = Mock(wraps=dashboard_http.build_gantt)
    monkeypatch.setattr(dashboard_http, "build_gantt", compute)

    def unavailable(code):
        result = env.json(BASE + "gantt")
        assert result == env.json(BASE + "summary")
        assert result[0] == 503 and result[1]["error"]["code"] == "DASHBOARD_SNAPSHOT_" + code
        compute.assert_not_called()

    path = snapshot_file(env.state, "github.com/o/r")
    path.unlink()
    unavailable("MISSING")
    path.write_bytes(b"{")
    unavailable("UNREADABLE")
    path.write_bytes(b'{"version":99}')
    unavailable("UNSUPPORTED")
    write_snapshot(env.state, sample())
    assert env.json(BASE + "structure")[1]["scopes"]
    path.write_bytes(b"{broken")
    assert env.json(BASE + "structure")[1]["scopes"]
    unavailable("UNREADABLE")
    write_snapshot(env.state, sample())
    with monkeypatch.context() as patch:
        view = env.site.view
        patch.setattr(env.site, "view", lambda site: replace(view(site), model=None))
        unavailable("MISSING")
    assert env.get(BASE + "gantt").status == 200
    compute.assert_called_once()


def test_rejections_need_no_observation(env, monkeypatch):
    view = Mock(wraps=env.site.view)
    compute = Mock(wraps=dashboard_http.build_gantt)
    monkeypatch.setattr(env.site, "view", view)
    monkeypatch.setattr(dashboard_http, "build_gantt", compute)
    path = BASE + "gantt"
    for host in ("evil.example:47800", "127.0.0.1:1"):
        assert env.get(path, host=host).status == 421
    post = env.http.handle(Request("POST", path, headers={"host": HOST}))
    assert post.status == 405 and post.header("Allow") == "GET, HEAD"
    assert env.get(path + "/extra").status == 404
    assert env.get(path + "/%2F").status == 400
    hide_repository(env.state, GithubRepository("o", "r"), now=NOW)
    for key, code, steps in (("r", "HIDDEN", ["spec-dock dashboard show o/r"]), ("unknown", "UNKNOWN", [])):
        status, body = env.json(f"/api/v1/r/github.com/o/{key}/gantt")
        assert status == 404 and body["error"]["code"] == "DASHBOARD_REPOSITORY_" + code
        assert body["error"]["next_steps"] == steps
    view.assert_not_called()
    compute.assert_not_called()


def test_repository_failure_is_local(env, monkeypatch):
    view = env.site.view

    def broken(site):
        if site.key == "github.com/o/r":
            raise ValueError("unavailable")
        return view(site)

    monkeypatch.setattr(env.site, "view", broken)
    status, body = env.json(BASE + "gantt")
    assert status == 500 and body["error"]["code"] == "DASHBOARD_REPOSITORY_FAILED"
    assert env.get("/api/v1/r/github.com/o/s/gantt").status == 200


def test_age_and_probe_notices(env):
    for fetched, probe, age in [
        ("11:30:00", None, 1800),
        ("11:29:59", None, 1801),
        ("10:00:00", True, 60),
        ("10:00:00", False, 7200),
    ]:
        write_snapshot(env.state, sample(fetched_at=f"2026-11-04T{fetched}Z"))
        if probe is not None:
            checked = "2026-11-04T11:59:00Z"
            _write_probe(env, checked, None if probe else {"code": "X", "message": "m", "at": checked})
        status, document = env.json(BASE + "gantt")
        structure = env.json(BASE + "structure")[1]
        assert (
            status == 200
            and document["snapshot"] == structure["snapshot"]
            and document["notices"] == structure["notices"]
        )
        assert document["snapshot"]["age_seconds"] == age
        assert any(n["code"] == "SNAPSHOT_STALE" for n in document["notices"]) is (age > 1800)


def test_read_once_and_preserve_existing_responses(env, monkeypatch):
    def existing():
        return [env.json(BASE + op) for op in ("structure", "summary", "revision", "scopes/iss-00002")]

    assert env.post_seen().status == 200
    before = existing()
    view = Mock(wraps=env.site.view)
    compute = Mock(wraps=dashboard_http.build_gantt)
    with monkeypatch.context() as patch:
        patch.setattr(env.site, "view", view)
        patch.setattr(dashboard_http, "build_gantt", compute)
        for count, span in enumerate(("all", "next", "now"), 1):
            assert env.get(BASE + "gantt?range=" + span).status == 200
            assert view.call_count == compute.call_count == count
    assert existing() == before
