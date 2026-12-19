"""The settings screen's repository table and its one write (iss-00821 T-01, T-02)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock.runtime.application import dashboard_settings
from spec_dock.runtime.application.dashboard_http import DashboardHttp, Request
from spec_dock.runtime.application.dashboard_site import DashboardSite
from spec_dock.runtime.infra import dashboard_store
from spec_dock.runtime.infra.dashboard_store import hide_repository, read_marks, show_repository
from spec_dock.runtime.infra.github_structure import GithubRepository
from tests.support.dashboard import NOW
from tests.support.dashboard_site import register, sample, write_snapshot

if TYPE_CHECKING:
    from pathlib import Path

HOST = "127.0.0.1:47800"
ORIGIN = "http://127.0.0.1:47800"
PATH = "/api/v1/settings/repositories"


class Env:
    def __init__(self, tmp_path: Path) -> None:
        self.tmp = tmp_path
        self.state = tmp_path / "state"
        self.config = tmp_path / "config.json"
        for name in ("a", "b", "c"):
            register(self.state, f"github.com/o/{name}", tmp_path / name / "catalog")
            write_snapshot(self.state, sample(f"github.com/o/{name}"))
        self.http = DashboardHttp(
            DashboardSite(self.state, now=lambda: NOW, user_config=self.config),
            hosts=("127.0.0.1", "localhost"),
            port=47800,
            embed_hosts=("127.0.0.1", "localhost"),
            local_url=ORIGIN + "/",
            version="0.9.20",
            started_at="2026-11-04T11:00:00Z",
            now=lambda: NOW,
        )

    def get(self, path: str = PATH, **headers: str) -> Any:
        merged = {"host": HOST, "x-specdock-dashboard": "1", **headers}
        return self.http.handle(Request("GET", path, {}, {k: v for k, v in merged.items() if v != ""}))

    def rows(self) -> list[dict[str, Any]]:
        response = self.get()
        assert response.status == 200, response.body
        return json.loads(response.body)["repositories"]

    def row(self, key: str) -> dict[str, Any]:
        return next(row for row in self.rows() if row["repository"] == key)

    def post(self, payload: object, *, raw: bytes | None = None, headers: dict[str, str] | None = None) -> Any:
        body = raw if raw is not None else json.dumps(payload).encode()
        merged: dict[str, str] = {
            "host": HOST,
            "origin": ORIGIN,
            "x-specdock-dashboard": "1",
            "content-type": "application/json",
            "content-length": str(len(body)),
            **(headers or {}),
        }
        return self.http.handle(Request("POST", PATH, {}, {k: v for k, v in merged.items() if v != ""}, body))

    def set(self, key: str, hidden: bool) -> Any:
        return self.post({"repository": key, "hidden": hidden, "revision": self.row(key)["revision"]})

    def listing(self) -> dict[str, Any]:
        response = self.http.handle(Request("GET", "/api/v1/repositories", {}, {"host": HOST}))
        return json.loads(response.body)


@pytest.fixture
def env(tmp_path: Path) -> Env:
    return Env(tmp_path)


def test_issue821_hide_and_show_share_the_cli_marks(env: Env) -> None:
    response = env.set("github.com/o/b", True)
    assert response.status == 200
    row = json.loads(response.body)["repository"]
    assert row == {**row, "repository": "github.com/o/b", "hidden": True, "mark": True, "locked": False}
    assert set(row) == {"repository", "hidden", "mark", "locked", "reason", "revision"}
    assert "github.com/o/b" in read_marks(env.state)
    listing = env.listing()
    assert [item["repository"] for item in listing["repositories"]] == ["github.com/o/a", "github.com/o/c"]
    assert listing["hidden_count"] == 1
    assert env.http.handle(Request("GET", "/api/v1/r/github.com/o/b/structure", {}, {"host": HOST})).status == 404
    show_repository(env.state, GithubRepository.parse("github.com/o/b"))  # the CLI brings it back
    assert env.row("github.com/o/b")["mark"] is False
    assert env.listing()["hidden_count"] == 0
    hide_repository(env.state, GithubRepository.parse("github.com/o/c"), now=NOW)  # and the other way round
    assert env.row("github.com/o/c")["hidden"] is True
    assert env.set("github.com/o/c", False).status == 200
    assert read_marks(env.state) == {}


def test_issue821_same_value_writes_nothing_and_keeps_other_marks(env: Env) -> None:
    hide_repository(env.state, GithubRepository.parse("github.com/o/a"), now=NOW)
    before = read_marks(env.state)
    assert env.set("github.com/o/b", False).status == 200
    assert read_marks(env.state) == before
    assert env.set("github.com/o/b", True).status == 200
    assert read_marks(env.state)["github.com/o/a"] == before["github.com/o/a"]


def test_issue821_rows_order_locks_and_reasons(env: Env) -> None:
    env.config.write_text(
        json.dumps({"schema": "specdock.config/v1", "dashboard": {"repositories": {"o/a": {"visible": False}}}})
    )
    register(env.state, "github.com/o/d", env.tmp / "d1" / "catalog")
    register(env.state, "github.com/o/d", env.tmp / "d2" / "catalog")
    register(env.state, None, env.tmp / "unknown" / "catalog")
    rows = env.rows()
    assert [row["repository"] for row in rows] == [
        "github.com/o/b",
        "github.com/o/c",
        "github.com/o/d",
        "github.com/o/a",
        None,
    ]
    by = {row["repository"]: row for row in rows}
    assert by["github.com/o/a"] == {
        **by["github.com/o/a"],
        "hidden": True,
        "mark": False,
        "locked": True,
        "reason": "config_hidden",
    }
    assert by["github.com/o/d"]["reason"] == "ambiguous" and by["github.com/o/d"]["locked"]
    assert by[None] == {
        "repository": None,
        "hidden": False,
        "mark": False,
        "locked": True,
        "reason": "repository_unknown",
        "revision": None,
    }
    assert env.set("github.com/o/a", True).status == 409
    assert env.set("github.com/o/d", True).status == 409
    assert env.listing()["hidden_count"] == 1
    assert str(env.tmp) not in env.get().body.decode()


def test_issue821_stale_revision_and_unknown(env: Env) -> None:
    revision = env.row("github.com/o/a")["revision"]
    hide_repository(env.state, GithubRepository.parse("github.com/o/a"), now=NOW)  # the CLI wrote meanwhile
    response = env.post({"repository": "github.com/o/a", "hidden": False, "revision": revision})
    assert response.status == 409 and json.loads(response.body)["error"]["code"] == "SETTINGS_STALE"
    assert "github.com/o/a" in read_marks(env.state)
    response = env.post({"repository": "github.com/o/zz", "hidden": True, "revision": "0" * 64})
    assert response.status == 404


@pytest.mark.parametrize(
    ("headers", "status"),
    [
        ({"origin": "http://evil.example"}, 403),
        ({"origin": ""}, 403),
        ({"x-specdock-dashboard": ""}, 403),
        ({"content-type": "text/plain"}, 403),
        ({"content-type": "application/json; charset=latin-1"}, 403),
        ({"host": "evil.example:47800"}, 421),
        ({"transfer-encoding": "chunked"}, 400),
        ({"content-length": "1x"}, 400),
        ({"content-length": "70000"}, 413),
    ],
)
def test_issue821_admission(env: Env, headers: dict[str, str], status: int) -> None:
    revision = env.row("github.com/o/a")["revision"]
    response = env.post({"repository": "github.com/o/a", "hidden": True, "revision": revision}, headers=headers)
    assert response.status == status
    assert read_marks(env.state) == {}


@pytest.mark.parametrize(
    "raw",
    [
        b'{"repository":"github.com/o/a","hidden":true}',
        b'{"repository":"github.com/o/a","hidden":1,"revision":"REV"}',
        b'{"repository":"o/a","hidden":true,"revision":"REV"}',
        b'{"repository":"github.com/O/a","hidden":true,"revision":"REV"}',
        b'{"repository":"github.com/o/a","hidden":true,"revision":"REV","x":1}',
        b'{"repository":"github.com/o/a","repository":"github.com/o/a","hidden":true,"revision":"REV"}',
        b'{"repository":"github.com/o/a\\ud800","hidden":true,"revision":"REV"}',
        b'{"repository":"github.com/o/a","hidden":true,"revision":"' + b"A" * 64 + b'"}',
        b'["github.com/o/a"]',
        b"\xff",
    ],
)
def test_issue821_body_is_strict(env: Env, raw: bytes) -> None:
    revision = env.row("github.com/o/a")["revision"]
    body = raw.replace(b"REV", revision.encode())
    assert env.post(None, raw=body).status == 400
    assert read_marks(env.state) == {}


def test_issue821_get_needs_the_header_and_same_origin(env: Env) -> None:
    assert env.get(**{"x-specdock-dashboard": ""}).status == 403
    assert env.get(origin="http://localhost:47800").status == 403
    assert env.get(origin=ORIGIN).status == 200
    response = env.get()
    assert response.header("cache-control") == "no-store"
    assert response.header("access-control-allow-origin") is None


def test_issue821_settings_shell_is_never_embedded(env: Env) -> None:
    response = env.http.handle(Request("GET", "/settings", {}, {"host": HOST}))
    assert response.status == 200
    assert "frame-ancestors 'none'" in str(response.header("content-security-policy"))
    embedded = env.http.handle(Request("GET", "/settings", {"embed": ["1"]}, {"host": HOST}))
    assert embedded.status == 404


def test_issue821_failures_answer_503_without_paths(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    revision = env.row("github.com/o/a")["revision"]
    marks = env.state / "dashboard" / "repositories.json"
    marks.parent.mkdir(parents=True, exist_ok=True)
    marks.write_text("{broken")
    assert env.get().status == 503
    response = env.post({"repository": "github.com/o/a", "hidden": True, "revision": revision})
    assert response.status == 503 and str(env.tmp) not in response.body.decode()
    assert marks.read_text() == "{broken"
    marks.unlink()

    def busy(*_args: object, **_kwargs: object) -> object:
        raise TimeoutError("locked")

    monkeypatch.setattr(dashboard_store, "directory_lock", busy)
    assert env.post({"repository": "github.com/o/a", "hidden": True, "revision": revision}).status == 503
    monkeypatch.undo()

    def fail_write(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk full at /secret/path")

    monkeypatch.setattr(dashboard_store, "write_json_atomic", fail_write)
    response = env.post({"repository": "github.com/o/a", "hidden": True, "revision": revision})
    assert response.status == 503 and "/secret" not in response.body.decode()
    assert not marks.exists()
    monkeypatch.undo()

    def unconfirmed(*_args: object, **_kwargs: object) -> object:
        raise dashboard_store.DashboardStateUnreadable(env.tmp, "gone")

    monkeypatch.setattr(dashboard_settings, "read_marks", unconfirmed)
    response = env.post({"repository": "github.com/o/a", "hidden": True, "revision": revision})
    assert response.status == 503 and json.loads(response.body)["error"]["code"] == "SETTINGS_UNCONFIRMED"
