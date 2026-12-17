"""Exercise the wire protocol against a disposable loopback listener."""

from __future__ import annotations

from http.client import HTTPResponse
import json
import socket
from typing import TYPE_CHECKING, Any
from urllib.request import urlopen

import pytest

from spec_dock.runtime.application import todo_common
from spec_dock.runtime.domain.canonical_sync_state import RegistryEntry, SyncRegistry
from spec_dock.runtime.domain.orca_web import OrcaWebSettings
from spec_dock.runtime.infra.canonical_registry import write_registry_locked
from spec_dock.runtime.infra.dashboard_server import DashboardServer
from tests.cli_runtime.test_issue529_dashboard_server import Probe
from tests.cli_runtime.test_issue549_todo import Clock, added, todo
from tests.support.canonical_writes import WriteWorld
from tests.support.dashboard_site import sample, write_snapshot

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

ROUTE = "/api/v1/r/github.com/example/repo/todos/t-0001/answer"
BODY = json.dumps({"text": "甲", "revision": "a" * 64}).encode()


@pytest.fixture
def listener(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[int]:
    server = DashboardServer(tmp_path, port=0, probe=Probe(None))
    monkeypatch.setattr(server.site, "orca_web", lambda: OrcaWebSettings(enabled=False))
    server.start()
    try:
        yield server.port
    finally:
        server.stop()


def post(
    port: int, path: str = ROUTE, body: bytes = BODY, *, replace: dict[str, str | None] | None = None, extra: str = ""
) -> tuple[int, bytes]:
    host = f"127.0.0.1:{port}"
    headers: dict[str, str | None] = {
        "Host": host,
        "Origin": "http://" + host,
        "X-SpecDock-Dashboard": "1",
        "Content-Type": "application/json",
        "Content-Length": str(len(body)),
    }
    headers.update(replace or {})
    lines = "".join(f"{k}: {v}\r\n" for k, v in headers.items() if v is not None)
    with socket.create_connection(("127.0.0.1", port), timeout=10) as stream:
        stream.sendall(f"POST {path} HTTP/1.1\r\n{lines}{extra}\r\n".encode() + body)
        stream.shutdown(socket.SHUT_WR)
        with HTTPResponse(stream) as response:
            response.begin()
            assert response.getheader("Access-Control-Allow-Origin") is None
            return response.status, response.read()


def test_wire(listener: int) -> None:
    host = f"127.0.0.1:{listener}"
    for key, value, code in [
        ("Host", host, 421),
        ("Origin", "http://" + host, 403),
        ("X-SpecDock-Dashboard", "1", 403),
        ("Content-Type", "application/json", 403),
        ("Content-Length", str(len(BODY)), 400),
    ]:
        assert post(listener, extra=f"{key.lower()}: {value}\r\n")[0] == code
        for invalid in (None, "null", value + ":1"):
            assert post(listener, replace={key: invalid})[0] == code
    for length in ("+5", "-1", "1,1", str(len(BODY) + 1)):
        assert post(listener, replace={"Content-Length": length})[0] == 400
    assert post(listener, extra="Transfer-Encoding: chunked\r\n")[0] == 400
    assert post(listener, body=b"x" * 65536)[0] == 400
    assert post(listener, body=b"x" * 65537)[0] == 413


def test_payload(listener: int) -> None:
    for path in (
        ROUTE + "?",
        ROUTE + "#x",
        ROUTE + "/",
        "/" + ROUTE,
        ROUTE.replace("0001", "0001.1"),
        "http://localhost" + ROUTE,
    ):
        assert post(listener, path)[0] == 400
    for body in (
        b"[]",
        b"\xff",
        b'{"text":"x",' + BODY[1:],
        b'{"by":"agent",' + BODY[1:],
        BODY.replace(b"a" * 64, b"A" * 64),
    ):
        assert post(listener, body=body)[0] == 400
    for text in (" ", "\0", "\ud800", None):
        assert post(listener, body=json.dumps({"text": text, "revision": "a" * 64}).encode())[0] == 400


@pytest.fixture
def linked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Iterator[tuple[WriteWorld, DashboardServer]]:
    world = WriteWorld.create(tmp_path, monkeypatch, capsys)
    monkeypatch.setattr(todo_common, "utc_now", Clock())
    state = tmp_path / "dashboard"
    entry = RegistryEntry(str(world.catalog), str(world.main), "github.com/example/repo", "git", "2026-11-01T00:00:00Z")
    write_registry_locked(state, SyncRegistry(None, (entry,)))
    write_snapshot(state, sample("github.com/example/repo"))
    server = DashboardServer(state, port=0, probe=Probe(None))
    monkeypatch.setattr(server.site, "orca_web", lambda: OrcaWebSettings(enabled=False))
    server.start()
    try:
        yield world, server
    finally:
        server.stop()


def test_save(linked: tuple[WriteWorld, DashboardServer]) -> None:
    world, server = linked
    first = added(world, "--title", "問い")
    key = first["todo"]["id"]
    route = ROUTE.replace("t-0001", key)
    path = world.catalog / first["path"]
    before = len(world.changesets())
    text = "  甲\n😃 \n"
    body = json.dumps({"text": text, "revision": first["revision"]}).encode()
    status, raw = post(server.port, route, body)
    assert status == 200, raw
    saved = json.loads(raw)
    assert saved["revision"] != first["revision"]
    assert saved["todo"] == json.loads(path.read_bytes())
    assert saved["todo"]["history"][-1]["note"] == text
    assert saved["todo"]["status"] == "answered"
    assert saved["todo"]["resolution"] is None
    with urlopen(f"http://127.0.0.1:{server.port}" + route.removesuffix("/answer"), timeout=10) as response:
        assert json.load(response)["revision"] == saved["revision"]
    assert todo(world, "show", key)[1]["data"]["result"]["revision"] == saved["revision"]
    assert post(server.port, route, body)[0] == 409
    assert len(world.changesets()) == before + 1


def test_target_and_failure(linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch) -> None:
    from dataclasses import replace

    from spec_dock.runtime.application import canonical_catalog
    from spec_dock.runtime.infra.canonical_registry import read_registry, registry_path
    from spec_dock.runtime.infra.dashboard_store import hide_repository
    from spec_dock.runtime.infra.github_structure import GithubRepository
    from tests.support.dashboard import NOW

    world, server = linked
    first = added(world, "--title", "問い")
    key = first["todo"]["id"]
    route = ROUTE.replace("t-0001", key)
    path = world.catalog / first["path"]
    state = server.state_root
    snapshot = path.read_bytes(), world.changesets()
    body = json.dumps({"text": "private-answer", "revision": first["revision"]}).encode()

    def rejected(code: int) -> None:
        status, raw = post(server.port, route, body)
        assert status == code and b"private-answer" not in raw
        assert snapshot == (path.read_bytes(), world.changesets())

    registry = read_registry(state)
    (entry,) = registry.catalogs
    assert server.site.lookup("github.com", "example", "repo")[0] == "visible"
    registry_path(state).write_text("{")
    rejected(503)
    write_registry_locked(state, SyncRegistry(None, ()))
    rejected(404)
    write_registry_locked(state, registry.with_entry(replace(entry, catalog=str(world.main / "duplicate"))))
    rejected(409)
    write_registry_locked(state, registry)
    marker = world.main / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(exist_ok=True)
    marker.write_text("{}")
    rejected(409)
    marker.unlink()
    conflict = path.with_name(key + ".conflict-copy.json")
    conflict.write_bytes(snapshot[0])
    rejected(409)
    conflict.unlink()
    original = canonical_catalog.require_writable_format

    def hide(catalog: Path) -> None:
        original(catalog)
        hide_repository(state, GithubRepository("example", "repo"), now=NOW)

    monkeypatch.setattr(canonical_catalog, "require_writable_format", hide)
    rejected(404)


@pytest.mark.parametrize("point", ["before", "after", "changeset"])
def test_incomplete(linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch, point: str) -> None:
    from spec_dock.runtime.application import canonical_catalog
    from spec_dock.runtime.infra.file_publication import FilePublicationIncomplete
    from spec_dock.runtime.infra.todo_store import TodoStore

    world, server = linked
    first = added(world, "--title", "問い")
    path = world.catalog / first["path"]
    before = path.read_bytes(), len(world.changesets())
    original = TodoStore.write_replace

    def fail(*args: Any, **kwargs: Any) -> None:
        if point == "changeset":
            raise OSError("private-answer")
        if point == "after":
            original(*args, **kwargs)
        raise FilePublicationIncomplete("private-answer", confirmed=point == "after")

    if point == "changeset":
        monkeypatch.setattr(canonical_catalog, "write_changeset", fail)
    else:
        monkeypatch.setattr(TodoStore, "write_replace", fail)
    body = json.dumps({"text": "private-answer", "revision": first["revision"]}).encode()
    status, raw = post(server.port, ROUTE.replace("t-0001", first["todo"]["id"]), body)
    assert status == 503 and b"private-answer" not in raw
    assert (path.read_bytes() != before[0]) == (point != "before")
    assert len(world.changesets()) == before[1] + int(point == "after")


@pytest.mark.parametrize("width", [1440, 390])
def test_browser_answer(linked: tuple[WriteWorld, DashboardServer], width: int) -> None:
    from tests.integration.test_dashboard_todo_body import browser

    world, server = linked
    first = added(
        world,
        "--title",
        "通知先を決める",
        "--body",
        "## 問い\n\n" + "背景と影響\n\n" * 60,
        "--option",
        "both=両方に送る（2週間）",
        "--option",
        "other=別案",
    )
    key = first["todo"]["id"]
    browser(server, "answer", [key, width])
    saved = todo(world, "show", key)[1]["data"]["result"]
    assert saved["todo"]["history"][-1]["note"] == "other（別案）\n メモ\n\n"
