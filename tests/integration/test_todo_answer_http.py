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
    from tests.cli_runtime.test_issue550_todo_aggregate import other_catalog
    from tests.support.dashboard_site import register

    first = added(world, "--title", "問い", "--kind", "checklist", "--item", "子")
    key = first["todo"]["id"]
    route = ROUTE.replace("t-0001", key)
    path = world.catalog / first["path"]
    other = other_catalog(world, "second", [path])
    register(server.state_root, "github.com/example/second", other)
    before_other = (other / first["path"]).read_bytes()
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
    assert saved["todo"]["subtasks"] == first["todo"]["subtasks"]
    assert (other / first["path"]).read_bytes() == before_other
    assert post(server.port, route.replace("/repo/", "/second/"), body)[0] != 200
    assert (other / first["path"]).read_bytes() == before_other
    assert todo(world, "list", "--status", "answered")[1]["data"]["result"]["items"][0]["todo"] == saved["todo"]
    with urlopen(f"http://127.0.0.1:{server.port}" + route.removesuffix("/answer"), timeout=10) as response:
        assert json.load(response)["revision"] == saved["revision"]
    assert todo(world, "show", key)[1]["data"]["result"]["revision"] == saved["revision"]
    assert post(server.port, route, body)[0] == 409
    assert len(world.changesets()) == before + 1
    correction = json.dumps({"text": "乙", "revision": saved["revision"]}).encode()
    status, raw = post(server.port, route, correction)
    assert status == 200
    assert todo(world, "collect", key, "--expect-revision", saved["revision"])[0] == 3
    code, result = todo(world, "collect", key, "--expect-revision", json.loads(raw)["revision"])
    assert code == 0
    history = result["data"]["result"]["todo"]["history"]
    assert [(e["action"], e["by"]) for e in history[-3:]] == [
        ("answered", "human"),
        ("answer_edited", "human"),
        ("answer_collected", "agent"),
    ]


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


@pytest.mark.parametrize("scenario", ["framed", "subtask", "bad-revision", "draft"])
def test_browser_boundaries(linked: tuple[WriteWorld, DashboardServer], scenario: str) -> None:
    from tests.integration.test_dashboard_todo_body import browser

    world, server = linked
    first = added(world, "--title", "問い", "--kind", "checklist", "--item", "子")
    key = first["todo"]["id"]
    if scenario == "draft":
        body = json.dumps({"text": "初回", "revision": first["revision"]}).encode()
        assert post(server.port, ROUTE.replace("t-0001", key), body)[0] == 200
    browser(server, scenario, key)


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
    added(world, "--title", "別の親")
    browser(server, "answer", [key, width])
    saved = todo(world, "show", key)[1]["data"]["result"]
    assert saved["todo"]["history"][-1]["note"] == "<img onerror=alert(1)> 訂正"
    assert saved["todo"]["history"][-2]["note"] == "other（別案）\n メモ\n\n"


def test_handoff(linked: tuple[WriteWorld, DashboardServer]) -> None:
    from concurrent.futures import ThreadPoolExecutor

    from tests.integration.test_dashboard_todo_body import browser

    world, server = linked
    first = added(world, "--title", "どちらを選ぶか", "--option", "a=案甲", "--option", "b=案乙")
    key = first["todo"]["id"]
    route = ROUTE.replace("t-0001", key)

    def write(text: str, version: str) -> tuple[int, bytes]:
        return post(server.port, route, json.dumps({"text": text, "revision": version}).encode())

    def show() -> dict[str, Any]:
        return todo(world, "show", key)[1]["data"]["result"]

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: write("甲", first["revision"])[0], range(2)))
    assert sorted(results) == [200, 409]
    old = show()["revision"]
    assert write("乙", old)[0] == 200
    assert todo(world, "collect", key, "--expect-revision", old)[0] != 0
    browser(server, "handoff", [key, "訂正", "乙", "丙", 1, 0])
    pending = show()
    assert [event["note"] for event in pending["todo"]["history"][-3:]] == ["甲", "乙", "丙"]
    assert len({event["at"] for event in pending["todo"]["history"][-3:]}) == 1
    assert todo(world, "collect", key, "--expect-revision", pending["revision"])[0] == 0
    assert write("競合", pending["revision"])[0] == 409
    collected = show()
    assert [(e["action"], e["by"]) for e in collected["todo"]["history"][-4:]] == [
        ("answered", "human"),
        ("answer_edited", "human"),
        ("answer_edited", "human"),
        ("answer_collected", "agent"),
    ]
    receipt = collected["derived"]["collection_id"]
    browser(server, "handoff", [key, "追記", "", "丁", 2, 1])
    assert show()["todo"]["history"][-1]["note"] == "丁"
    assert todo(world, "done", key, "--by", "agent", "--expect-collection", receipt)[0] != 0
    assert todo(world, "collect", key)[0] == 0
    current = show()
    for action in [("done", "--by", "agent"), ("cancel", "--reason", "取消")]:
        assert todo(world, action[0], key, *action[1:], "--expect-collection", receipt)[0] != 0
    latest = current["derived"]["collection_id"]
    assert todo(world, "done", key, "--by", "human", "--expect-collection", latest)[0] == 2
    assert todo(world, "done", key, "--by", "agent", "--expect-collection", latest, "--record", "log.md")[0] == 0
    assert write("古い追記", current["revision"])[0] == 409
    browser(server, "handoff", [key, None, "", None, 2, 2])
    assert todo(world, "reopen", key)[0] == 0
    browser(server, "handoff", [key, "追記", "", None, 2, 2])


def test_snoozed_and_misplaced(linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application import todo_commands
    from spec_dock.runtime.infra.catalog_lock import CatalogLock

    world, server = linked
    clock = Clock()
    monkeypatch.setattr(todo_common, "utc_now", clock)
    first = added(world, "--title", "延期")
    key = first["todo"]["id"]
    route = ROUTE.replace("t-0001", key)
    path = world.catalog / first["path"]
    code, result = todo(world, "snooze", key, "--until", "1d")
    assert code == 0
    body = json.dumps({"text": "甲", "revision": result["data"]["result"]["revision"]}).encode()
    before = path.read_bytes(), world.changesets()
    assert post(server.port, route, body)[0] == 409
    clock.advance(days=2)
    monkeypatch.setattr(todo_commands, "CATALOG_LOCK_TIMEOUT", 0.05)
    with CatalogLock(world.catalog, timeout=1):
        assert post(server.port, route, body)[0] == 503
    other = path.parent.parent / "2026-10" / path.name
    other.parent.mkdir()
    path.rename(other)
    assert post(server.port, route, body)[0] == 503
    path.symlink_to(other)
    assert post(server.port, route, body)[0] != 200
    path.unlink()
    other.rename(path)
    assert before == (path.read_bytes(), world.changesets())
    assert post(server.port, route, body)[0] == 200
    assert json.loads(path.read_bytes())["snooze_until"] is None
