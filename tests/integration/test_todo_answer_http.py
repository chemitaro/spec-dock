"""Exercise the wire protocol against a disposable loopback listener."""

from __future__ import annotations

from http.client import HTTPResponse
import json
import os
import socket
from typing import TYPE_CHECKING, Any
from unittest.mock import Mock
from urllib.request import urlopen

import pytest

from spec_dock.runtime.application import todo_common
from spec_dock.runtime.domain.canonical_sync_state import RegistryEntry, SyncRegistry
from spec_dock.runtime.domain.orca_web import OrcaWebSettings
from spec_dock.runtime.infra.canonical_registry import write_registry_locked
from spec_dock.runtime.infra.dashboard_server import DashboardServer
from spec_dock.runtime.infra.orca_handoff import send as real_send
from tests.cli_runtime.test_issue529_dashboard_server import Probe
from tests.cli_runtime.test_issue549_todo import Clock, added, legacy_checklist, todo
from tests.integration.test_dashboard_todo_body import browser_dashboard
from tests.support.canonical_writes import WriteWorld
from tests.support.dashboard_site import sample, write_snapshot

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

ROUTE = "/api/v1/r/github.com/example/repo/todos/t-0001/answer"
BODY = json.dumps({"text": "甲", "revision": "a" * 64}).encode()


@pytest.fixture
def listener(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[int]:
    from tests.support.canonical_repo import isolate_user_state

    isolate_user_state(monkeypatch, tmp_path)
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
    home = os.environ["HOME"]
    world = WriteWorld.create(tmp_path, monkeypatch, capsys)
    monkeypatch.setattr(todo_common, "utc_now", Clock())
    state = tmp_path / "dashboard"
    entry = RegistryEntry(str(world.catalog), str(world.main), "github.com/example/repo", "git", "2026-11-01T00:00:00Z")
    write_registry_locked(state, SyncRegistry(None, (entry,)))
    write_snapshot(state, sample("github.com/example/repo"))
    server = browser_dashboard(state, home, monkeypatch)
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

    first = legacy_checklist(world, "--title", "問い", "--kind", "checklist", "--item", "子")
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
    other_route = route.replace("/repo/", "/second/")
    assert post(server.port, other_route, body)[0] != 200
    assert (other / first["path"]).read_bytes() == before_other
    (other / first["path"]).write_bytes(path.read_bytes())
    assert detail(server, other_route)["notification"] == {"status": "unknown", "recorded": False}
    (other / first["path"]).write_bytes(before_other)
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
    from spec_dock.runtime.infra.answer_state import configure_sender

    configure_sender(server.state_root, "term_sender")
    first = added(world, "--title", "問い", "--reply-to", "bot:agent")
    log = capture_events(world)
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
    assert not log.exists()
    assert not (server.state_root / "answer-notifications").exists()
    assert (path.read_bytes() != before[0]) == (point != "before")
    assert len(world.changesets()) == before[1] + int(point == "after")


@pytest.mark.parametrize("scenario", ["framed", "subtask", "bad-revision", "draft"])
def test_browser_boundaries(linked: tuple[WriteWorld, DashboardServer], scenario: str) -> None:
    from tests.integration.test_dashboard_todo_body import browser

    world, server = linked
    first = legacy_checklist(world, "--title", "問い", "--kind", "checklist", "--item", "子")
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


def detail(server: DashboardServer, route: str) -> dict[str, Any]:
    with urlopen(f"http://127.0.0.1:{server.port}" + route.removesuffix("/answer"), timeout=10) as response:
        return dict(json.load(response))


def answer(port: int, route: str, revision: str) -> dict[str, Any]:
    body = json.dumps({"text": "secret-answer", "revision": revision}).encode()
    status, raw = post(port, route, body)
    assert status == 200, raw
    return dict(json.loads(raw))


def install_command(world: WriteWorld, program: str) -> Path:
    import sys

    command = world.tmp_path / "notify (test)"
    command.write_text(f"#!{sys.executable}\n" + program)
    command.chmod(0o700)
    config = world.tmp_path / "home/.config/spec-dock/config.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(
        json.dumps({
            "schema": "specdock.config/v1",
            "todo": {"default_due": "1h"},
            "todo_notification": {"command": str(command)},
        })
    )
    return command


def capture_events(world: WriteWorld) -> Path:
    log = world.tmp_path / "events"
    install_command(
        world,
        f"""import fcntl, json, os, sys
from pathlib import Path
catalog = Path({str(world.catalog)!r})
event = json.load(sys.stdin)
assert len(sys.argv) == 1 and os.getcwd() == "/"
assert not ({{"EXAMPLE_SECRET", "PYTHONPATH", "PATH", "ORCA_TERM_HANDLE"}} & os.environ.keys())
assert os.environ["HOME"] == {str(world.tmp_path / "home")!r}
assert os.environ["XDG_CONFIG_HOME"] == {str(world.tmp_path / "home/.config")!r}
assert os.environ["XDG_STATE_HOME"] == {str(world.tmp_path / "state")!r}
fd = os.open(catalog, os.O_RDONLY)
fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
record = json.loads(next(catalog.glob("todos/*/" + event["id"] + ".json")).read_bytes())
assert len(record["history"]) == event["history_index"] + 1
with open({str(log)!r}, "a") as out:
    print(json.dumps(event), file=out)
print("private-output")
print("private-error", file=sys.stderr)
""",
    )
    return log


def test_created_event_after_unlock(
    linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch
) -> None:
    world, _ = linked
    log = capture_events(world)
    monkeypatch.setenv("EXAMPLE_SECRET", "hidden")
    monkeypatch.setenv("ORCA_TERM_HANDLE", "term_example")
    marker = world.tmp_path / "unexpected"
    title = f"$(touch {marker})"
    args = ("--title", title, "--tag", title, "--body", "private-body", "--reply-to", "bot:Example Team")
    code, payload = todo(world, "add", *args)
    assert code == 0 and payload["status"] == "succeeded"
    saved = payload["data"]["result"]
    assert saved["notification"] == {"status": "command_accepted"}
    assert "private-output" not in str(payload) and "private-error" not in str(payload)
    key = saved["todo"]["id"]
    assert saved["todo"]["due"] == "2026-11-04T02:00:00Z"
    assert not marker.exists()
    assert todo(world, "add", *args, "--dry-run")[0] == 0
    assert todo(world, "update", key, "--title", title)[1]["status"] == "unchanged"
    assert todo(world, "update", key, "--title", "別の題")[0] == 0
    assert todo(world, "add", "--parent", key, "--title", "子")[0] == 0
    summary = ("summary", "create", "--title", "例", "--purpose", "確認", "--by", "human", "--entry", f"1={key}")
    assert todo(world, *summary)[0] == 0
    assert todo(world, "show", key)[0] == 0
    assert [json.loads(line) for line in log.read_text().splitlines()] == [
        {
            "schema": "specdock.todo-event/v1",
            "event": "created",
            "repository": "github.com/example/repo",
            "id": key,
            "created_at": "2026-11-04T01:00:00Z",
            "occurred_at": "2026-11-04T01:00:00Z",
            "history_index": 0,
            "revision": saved["revision"],
        }
    ]


def test_only_user_config_can_select_the_command(
    linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.support.canonical_repo import git

    world, server = linked
    log = world.tmp_path / "events"
    command = install_command(
        world,
        f"""import sys
with open({str(log)!r}, "a") as out:
    print(sys.stdin.read(), file=out)
""",
    )
    config = server.site.user_config
    user = config.read_bytes()
    config.unlink()
    settings = world.catalog / "todos/settings.json"
    settings.parent.mkdir(exist_ok=True)
    settings.write_text(
        json.dumps({
            "schema": "specdock.todo-settings/v1",
            "todo_notification": {"command": str(command)},
        })
    )
    first = added(world, "--title", "確認")
    assert "notification" not in first
    route = ROUTE.replace("t-0001", first["todo"]["id"])
    assert answer(server.port, route, first["revision"])["notification"]["status"] == "sender_not_configured"
    assert not log.exists()
    config.write_bytes(user)
    monkeypatch.delenv("XDG_CONFIG_HOME")
    git(world.main, "remote", "rename", "origin", "upstream")
    second = added(world, "--title", "確認")
    assert second["notification"]["status"] == "command_accepted"
    assert json.loads(log.read_text())["repository"] is None


@pytest.mark.parametrize("point", ["before", "after", "changeset"])
def test_no_created_event_on_write_failure(
    linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch, point: str
) -> None:
    from spec_dock.runtime.application import canonical_catalog
    from spec_dock.runtime.infra.file_publication import FilePublicationIncomplete
    from spec_dock.runtime.infra.todo_store import TodoStore

    world, _ = linked
    log = capture_events(world)
    original = TodoStore.write_new

    def fail(*args: Any, **kwargs: Any) -> None:
        if point == "after":
            original(*args, **kwargs)
            raise FilePublicationIncomplete("test", confirmed=True)
        raise OSError("write failed")

    if point == "changeset":
        monkeypatch.setattr(canonical_catalog, "write_changeset", fail)
    else:
        monkeypatch.setattr(TodoStore, "write_new", fail)
    code, payload = todo(world, "add", "--title", "保存失敗")
    assert (code, payload["status"]) == ((3, "failed") if point == "before" else (6, "partial"))
    assert bool(list((world.catalog / "todos").glob("*/t-*.json"))) == (point != "before")
    assert not log.exists()


@pytest.mark.parametrize("fault", ["missing", "permission", "exit", "exception", "timeout", "relative"])
def test_command_failure_keeps_both_saves_without_handoff(
    linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    from spec_dock.runtime.infra import answer_state, orca_handoff, todo_notification

    world, server = linked
    answer_state.configure_sender(server.state_root, "term_example")
    handoff = Mock(return_value="accepted")
    monkeypatch.setattr(orca_handoff, "send", handoff)
    log = world.tmp_path / "attempts"
    command = install_command(
        world,
        f"""import sys, time
with open({str(log)!r}, "a") as out:
    print("try", file=out)
print("private-output", flush=True)
print("private-error", file=sys.stderr)
if {fault!r} == "timeout":
    time.sleep(15)
sys.exit(2)
""",
    )
    if fault == "missing":
        command.unlink()
    elif fault == "permission":
        command.chmod(0o600)
    elif fault == "relative":
        config = server.site.user_config
        config.write_text(config.read_text().replace(str(command), command.name))
        monkeypatch.chdir(command.parent)
    elif fault == "exception":

        def unexpected(*args: object) -> str:
            raise RuntimeError("private-error")

        monkeypatch.setattr(todo_notification, "send", unexpected)
    expected = "command_timeout" if fault == "timeout" else "command_failed"
    code, payload = todo(world, "add", "--title", "確認", "--reply-to", "bot:Example")
    assert code == 0 and payload["status"] == "succeeded"
    assert payload["warnings"][0]["code"] == "TODO_NOTIFICATION_FAILED"
    created = payload["data"]["result"]
    assert created["notification"] == {"status": expected}
    key = created["todo"]["id"]
    route = ROUTE.replace("t-0001", key)
    saved = answer(server.port, route, created["revision"])
    assert saved["notification"] == {"status": expected, "recorded": True}
    assert detail(server, route)["notification"] == saved["notification"]
    assert todo(world, "collect", key, "--expect-revision", saved["revision"])[0] == 0
    handoff.assert_not_called()
    assert (log.read_text().splitlines() if log.exists() else []) == (
        ["try", "try"] if fault in ("exit", "timeout") else []
    )
    for value in ("private-error", "private-output", str(command)):
        assert value not in str(payload) and value not in str(saved)


def test_saved_answer_events_and_competing_posts(
    linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch
) -> None:
    from concurrent.futures import ThreadPoolExecutor

    from spec_dock.runtime.infra import answer_state, orca_handoff

    world, server = linked
    clock = Clock()
    monkeypatch.setattr(todo_common, "utc_now", clock)
    answer_state.configure_sender(server.state_root, "term_example")
    handoff = Mock(return_value="accepted")
    monkeypatch.setattr(orca_handoff, "send", handoff)
    first = added(world, "--title", "private-title", "--reply-to", "bot:Example Team")
    key = first["todo"]["id"]
    route = ROUTE.replace("t-0001", key)
    log = capture_events(world)
    clock.advance(minutes=1)
    body = json.dumps({"text": "private-answer", "revision": first["revision"]}).encode()
    with ThreadPoolExecutor(2) as pool:
        responses = sorted(pool.map(lambda _: post(server.port, route, body), range(2)))
    assert [code for code, _ in responses] == [200, 409]
    saved = json.loads(responses[0][1])
    assert saved["notification"] == {"status": "command_accepted", "recorded": True}
    assert post(server.port, route, body)[0] == 409
    expected = []
    for event, index in [
        ("answered", 1),
        ("answer_edited", 2),
        ("answer_edited", 3),
        ("answer_appended", 5),
        ("answer_edited", 6),
    ]:
        if event == "answer_appended":
            code, result = todo(world, "collect", key, "--expect-revision", saved["revision"])
            assert code == 0
            saved = result["data"]["result"]
            assert detail(server, route)["notification"] == {"status": "unknown", "recorded": False}
        if index > 1:
            saved = answer(server.port, route, saved["revision"])
        assert saved["notification"] == {"status": "command_accepted", "recorded": True}
        assert detail(server, route)["notification"] == saved["notification"]
        assert todo(world, "show", key)[1]["data"]["result"]["revision"] == saved["revision"]
        expected.append({
            "schema": "specdock.todo-event/v1",
            "event": event,
            "repository": "github.com/example/repo",
            "id": key,
            "created_at": "2026-11-04T01:00:00Z",
            "occurred_at": "2026-11-04T01:01:00Z",
            "history_index": index,
            "revision": saved["revision"],
        })
    assert [json.loads(line) for line in log.read_text().splitlines()] == expected
    handoff.assert_not_called()


def test_reply_target_problem_is_independent_of_notification(linked: tuple[WriteWorld, DashboardServer]) -> None:
    world, server = linked
    for target, problem in [(None, "no_target"), ("dispatch:example", "unsupported"), ("bot:Example Team", None)]:
        first = added(world, "--title", "確認", *(["--reply-to", target] if target else []))
        route = ROUTE.replace("t-0001", first["todo"]["id"])
        assert detail(server, route).get("reply_target_problem") == problem
        saved = answer(server.port, route, first["revision"])
        assert saved.get("reply_target_problem") == problem
        assert saved["notification"]["status"] == "sender_not_configured"
        assert detail(server, route).get("reply_target_problem") == problem
        assert "reply_target_problem" not in saved["todo"]


def test_notification_versions(
    linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from concurrent.futures import ThreadPoolExecutor
    import shutil
    import sys

    from spec_dock.runtime.infra import orca_handoff
    from spec_dock.runtime.infra.answer_state import configure_sender

    world, server = linked
    first = added(world, "--title", "secret-title", "--reply-to", "bot:Example Team")
    key = first["todo"]["id"]
    route = ROUTE.replace("t-0001", key)
    log = tmp_path / "calls"
    stub = tmp_path / "orca"
    stub.write_text(f"""#!{sys.executable}
import fcntl, json, os, sys
fd = os.open({str(world.catalog)!r}, os.O_RDONLY)
fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
record = json.load(open({str(world.catalog / first["path"])!r}))
assert record["status"] == "answered" and record["history"][-1]["note"] == "secret-answer"
with open({str(log)!r}, "a") as stream:
    print(json.dumps([len(record["history"]), sys.argv[1:]]), file=stream)
""")
    stub.chmod(0o700)
    monkeypatch.setenv("ORCA_TERM_HANDLE", "term_inherited")
    (tmp_path / "git").symlink_to(shutil.which("git") or "/usr/bin/git")
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setattr(orca_handoff, "send", real_send)
    current = answer(server.port, route, first["revision"])
    assert current["notification"] == {"status": "sender_not_configured", "recorded": True}
    assert detail(server, route)["notification"] == current["notification"]
    assert not log.exists()
    configure_sender(server.state_root, "term_explicit")
    body = json.dumps({"text": "secret-answer", "revision": current["revision"]}).encode()
    assert post(server.port, route, body, replace={"Origin": "http://other"})[0] == 403
    assert post(server.port, route, b'{"reply_to":"bot:other",' + body[1:])[0] == 400
    with ThreadPoolExecutor(2) as pool:
        results = sorted(pool.map(lambda _: post(server.port, route, body), range(2)))
    assert [status for status, _ in results] == [200, 409]
    saved = json.loads(results[0][1])
    assert saved["notification"] == {"status": "accepted", "recorded": True}
    assert detail(server, route)["notification"] == saved["notification"]
    assert post(server.port, route, body)[0] == 409
    assert todo(world, "collect", key, "--expect-revision", saved["revision"])[0] == 0
    after = detail(server, route)
    assert after["notification"] == {"status": "unknown", "recorded": False}
    latest = answer(server.port, route, after["revision"])
    assert latest["notification"] == saved["notification"]
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert [size for size, _ in calls] == [len(saved["todo"]["history"]), len(latest["todo"]["history"])]
    for _, argv in calls:
        assert argv[4:8] == ["--from", "term_explicit", "--to", "bot:Example Team"]
        assert "secret" not in str(argv)
        assert (
            argv[-1]
            == f"SpecDock Dashboard が本人の回答を中継しました。github.com/example/repo {key} の最新の回答を確認してください。 http://127.0.0.1:{server.port}/r/github.com/example/repo/todos/{key}"
        )


@pytest.mark.parametrize(
    "status",
    ["missing", "launch_error", "rejected", "timeout", "unknown", "sender_invalid", "no_target", "unsupported"],
)
def test_notification_failure(
    linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch, status: str
) -> None:
    from spec_dock.runtime.infra import answer_state, orca_handoff

    world, server = linked
    options = [] if status == "no_target" else ["--reply-to", "run:other" if status == "unsupported" else "bot:example"]
    first = added(world, "--title", "secret", *options)
    key = first["todo"]["id"]
    route = ROUTE.replace("t-0001", key)
    answer_state.configure_sender(server.state_root, "term_sender")
    if status == "sender_invalid":
        (server.state_root / answer_state.SENDER).write_text("{")
    calls = []

    def fail(*args: str) -> str:
        calls.append(args)
        if status == "unknown":
            raise RuntimeError("private")
        return status

    monkeypatch.setattr(orca_handoff, "send", fail)
    saved = answer(server.port, route, first["revision"])
    assert saved["notification"] == {"status": status, "recorded": True}
    assert detail(server, route)["notification"] == saved["notification"]
    code, data = todo(world, "show", key)
    assert code == 0
    view = data["data"]["result"]
    assert "notification" not in view and view["todo"]["status"] == "answered"
    assert view["derived"]["answer_state"] == "pending" and view["revision"] == saved["revision"]
    assert todo(world, "collect", key, "--expect-revision", saved["revision"])[0] == 0
    assert [call[:2] for call in calls] == (
        [] if status in {"sender_invalid", "no_target", "unsupported"} else [("term_sender", "bot:example")]
    )


def test_notification_storage(linked: tuple[WriteWorld, DashboardServer], tmp_path: Path) -> None:
    import stat

    world, server = linked
    first = added(world, "--title", "secret")
    route = ROUTE.replace("t-0001", first["todo"]["id"])
    saved = answer(server.port, route, first["revision"])
    directory = server.state_root / "answer-notifications"
    record = directory / (saved["revision"] + ".json")
    assert stat.S_IMODE(directory.stat().st_mode) == 0o700
    assert stat.S_IMODE(record.stat().st_mode) == 0o600
    value = json.loads(record.read_bytes())
    assert value.keys() == {"revision", "at", "status"}
    assert value["revision"] == saved["revision"] and value["status"] == "sender_not_configured"
    unknown = {"status": "unknown", "recorded": False}
    for change in ({"at": "2026-02-30T10:00:00Z"}, {"status": "bad"}, {"revision": first["revision"]}, {"extra": 1}):
        record.write_text(json.dumps({**value, **change}))
        assert detail(server, route)["notification"] == unknown
    record.write_text(json.dumps(value))
    target = record.rename(tmp_path / "target")
    record.symlink_to(target)
    assert detail(server, route)["notification"] == unknown
    record.unlink()
    directory.rmdir()
    directory.symlink_to(tmp_path, target_is_directory=True)
    latest = answer(server.port, route, saved["revision"])
    assert latest["notification"] == {"status": "sender_not_configured", "recorded": False}
    assert not (tmp_path / (latest["revision"] + ".json")).exists()
    assert detail(server, route)["notification"] == unknown
    assert todo(world, "collect", first["todo"]["id"], "--expect-revision", latest["revision"])[0] == 0


def test_notification_out_of_order(linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from spec_dock.runtime.infra import answer_state, orca_handoff

    world, server = linked
    first = added(world, "--title", "secret", "--reply-to", "bot:test")
    route = ROUTE.replace("t-0001", first["todo"]["id"])
    answer_state.configure_sender(server.state_root, "term_sender")
    started, release = Event(), Event()
    calls = []

    def delayed(*args: str) -> str:
        calls.append(args)
        if len(calls) == 1:
            started.set()
            release.wait(15)
            return "rejected"
        return "accepted"

    monkeypatch.setattr(orca_handoff, "send", delayed)
    with ThreadPoolExecutor(1) as pool:
        old = pool.submit(answer, server.port, route, first["revision"])
        try:
            assert started.wait(5)
            pending = detail(server, route)
            assert pending["notification"] == {"status": "unknown", "recorded": False}
            latest = answer(server.port, route, pending["revision"])
        finally:
            release.set()
        assert old.result()["notification"]["status"] == "rejected"
    assert latest["notification"]["status"] == "accepted"
    assert detail(server, route)["notification"] == latest["notification"]
    server.stop()
    restarted = DashboardServer(server.state_root, port=0, probe=Probe(None))
    restarted.start()
    try:
        assert detail(restarted, route)["notification"] == latest["notification"]
    finally:
        restarted.stop()
    assert len(calls) == 2


def test_notification_lost_response(
    linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch
) -> None:
    from threading import Event

    from spec_dock.runtime.infra import answer_state, orca_handoff

    world, server = linked
    first = added(world, "--title", "secret", "--reply-to", "bot:test")
    route = ROUTE.replace("t-0001", first["todo"]["id"])
    answer_state.configure_sender(server.state_root, "term_sender")
    started, release = Event(), Event()
    calls = []

    def delayed(*args: str) -> str:
        calls.append(args)
        started.set()
        release.wait(10)
        return "accepted"

    monkeypatch.setattr(orca_handoff, "send", delayed)
    host = f"127.0.0.1:{server.port}"
    body = json.dumps({"text": "secret-answer", "revision": first["revision"]}).encode()
    headers = (
        f"POST {route} HTTP/1.1\r\nHost: {host}\r\nOrigin: http://{host}\r\n"
        f"X-SpecDock-Dashboard: 1\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n"
    )
    try:
        with socket.create_connection(("127.0.0.1", server.port), timeout=10) as stream:
            stream.sendall(headers.encode() + body)
            assert started.wait(5)
    finally:
        release.set()
    assert post(server.port, route, body)[0] == 409
    view = detail(server, route)
    assert view["todo"]["status"] == "answered"
    assert todo(world, "collect", first["todo"]["id"], "--expect-revision", view["revision"])[0] == 0
    assert len(calls) == 1


def test_browser_notification(linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application import dashboard_answer
    from spec_dock.runtime.infra import answer_state
    from tests.integration.test_dashboard_todo_body import browser

    world, server = linked
    first = added(world, "--title", "secret", "--reply-to", "bot:test", "--option", "a=案甲")
    key = first["todo"]["id"]
    hint = "担当は回収待ち一覧から確認できます"
    words = {
        "sender_not_configured": "未送信（送信元未設定）",
        "sender_invalid": "未送信（送信元設定を確認）",
        "accepted": "Orca が通知を受け付けました",
        "no_target": "宛先なし",
        "unsupported": "宛先が対象外",
        "missing": "Orca なし",
        "launch_error": "起動失敗",
        "rejected": "送信失敗",
        "timeout": "時間切れ・送達不明",
        "unknown": "通知結果不明",
    }

    def shown(status: str, *extra: str) -> list[str]:
        return [words[status], *extra, *([] if status == "accepted" else [hint])]

    plan: list[tuple[str, bool]] = [(status, False) for status in words]
    steps: list[dict[str, Any]] = [{"saved": shown(s), "reload": shown(s)} for s in words]
    plan.append(("accepted", True))
    steps.append({"saved": shown("accepted", "記録できませんでした"), "reload": shown("unknown")})
    plan.append(("accepted", False))
    steps.append({"old": True, "saved": shown("unknown"), "reload": shown("accepted")})
    plan.append(("rejected", False))
    steps.append({"lost": True, "reload": shown("rejected")})
    real_handoff, real_record = dashboard_answer._handoff, answer_state.record_notification
    unrecorded: list[bool] = []

    def handoff(root: Path, saved: dict[str, object], origin: str) -> str:
        status, fail = plan.pop(0)
        unrecorded.append(fail)
        if status == "sender_not_configured":
            return real_handoff(root, saved, origin)  # nothing configured: the real check decides
        if status == "unknown":
            raise RuntimeError("private")
        return status

    def record(root: Path, revision: str, status: str) -> None:
        if unrecorded.pop():
            raise OSError("private")
        real_record(root, revision, status)

    monkeypatch.setattr(dashboard_answer, "_handoff", handoff)
    monkeypatch.setattr(answer_state, "record_notification", record)
    browser(server, "notify", [key, "pending", steps])
    assert plan == [] and unrecorded == []
    view = todo(world, "show", key)[1]["data"]["result"]
    assert todo(world, "collect", key, "--expect-revision", view["revision"])[0] == 0
    browser(server, "notify", [key, "collected", []])


def test_reask_and_respond_again(linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.infra import orca_handoff

    world, server = linked
    handoff = Mock(return_value="accepted")
    monkeypatch.setattr(orca_handoff, "send", handoff)
    clock = Clock()
    monkeypatch.setattr(todo_common, "utc_now", clock)
    log = capture_events(world)
    first = added(
        world, "--title", "方法", "--reply-to", "bot:Example Team", "--option", "a=初案", "--option", "b=別案"
    )
    key = first["todo"]["id"]
    route = ROUTE.replace("t-0001", key)
    path = world.catalog / first["path"]
    expected = []

    def event(saved: dict[str, Any], name: str, index: int) -> None:
        expected.append({
            "schema": "specdock.todo-event/v1",
            "event": name,
            "repository": "github.com/example/repo",
            "id": key,
            "created_at": first["todo"]["created_at"],
            "occurred_at": saved["todo"]["history"][index]["at"],
            "history_index": index,
            "revision": saved["revision"],
        })
        assert [json.loads(line) for line in log.read_text().splitlines()] == expected

    event(first, "created", 0)
    saved = answer(server.port, route, first["revision"])
    event(saved, "answered", 1)
    for index, question in ((3, "同じ方法を使いますか？"), (7, "次回はどうしますか？")):
        clock.advance(minutes=1)
        collected = todo(world, "collect", key, "--expect-revision", saved["revision"])[1]["data"]["result"]
        receipt = collected["derived"]["collection_id"]
        args = ("reask", key, "--expect-collection", receipt, "--question", question)
        before = path.read_bytes()
        assert todo(world, *args, "--dry-run")[1]["status"] == "planned"
        assert todo(world, *args, "--expect-revision", saved["revision"])[0] == 3
        assert path.read_bytes() == before
        code, result = todo(world, *args)
        assert code == 0
        asked = result["data"]["result"]
        assert asked["notification"] == {"status": "command_accepted"}
        assert detail(server, route)["derived"]["answer_state"] == "reasked"
        shown = asked["todo"]["history"][index]
        assert shown["action"] == "reasked" and shown["note"] == question and "reasked" not in shown
        stored = json.loads(path.read_bytes())["history"]
        assert stored[:-1] == json.loads(before)["history"]
        assert stored[index] == {**shown, "action": "updated", "reasked": True}
        assert todo(world, "done", key, "--by", "agent", "--expect-collection", receipt)[0] == 3
        assert todo(world, *args)[1]["error"]["code"] == "TODO_ANSWER_STATE"
        assert todo(world, "update", key, "--note", "補足")[0] == 0
        current = detail(server, route)
        for old in (first, saved, collected, asked):
            body = json.dumps({"text": "古い画面", "revision": old["revision"]}).encode()
            assert post(server.port, route, body)[0] == 409
        event(asked, "created", index)
        saved = answer(server.port, route, current["revision"])
        assert saved["todo"]["history"][:-1] == current["todo"]["history"]
        assert saved["todo"]["history"][-1]["note"] == "secret-answer"
        assert saved["derived"]["answer_index"] == index + 2
        event(saved, "answered", index + 2)
    final = todo(world, "collect", key, "--expect-revision", saved["revision"])[1]["data"]["result"]
    latest = final["derived"]["collection_id"]
    assert latest != receipt
    close = ("done", key, "--by", "agent", "--record", "answer.md", "--expect-collection")
    assert todo(world, *close, receipt)[1]["error"]["code"] == "TODO_ANSWER_STALE"
    assert todo(world, *close, latest)[1]["data"]["result"]["todo"]["status"] == "done"
    assert todo(world, "check")[0] == 0
    assert [json.loads(line) for line in log.read_text().splitlines()] == expected
    handoff.assert_not_called()


@pytest.mark.parametrize("fault", ["conflict", "race", "partial", "notification"])
def test_reask_failure_never_retries_or_loses_the_old_history(
    linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    from spec_dock.runtime.infra.file_publication import FilePublicationIncomplete
    from spec_dock.runtime.infra.todo_store import TodoStore

    world, server = linked
    first = added(world, "--title", "確認")
    key = first["todo"]["id"]
    route = ROUTE.replace("t-0001", key)
    saved = answer(server.port, route, first["revision"])
    collected = todo(world, "collect", key, "--expect-revision", saved["revision"])[1]["data"]["result"]
    path = world.catalog / first["path"]
    before = path.read_bytes()
    log = world.tmp_path / "attempts"
    install_command(
        world, f'import sys\nwith open({str(log)!r}, "a") as out: print(sys.stdin.read(), file=out)\nsys.exit(1)\n'
    )
    original = TodoStore.write_replace

    def interrupt(store: TodoStore, target: Path, record: dict[str, object], expected: Any) -> None:
        if fault == "race":
            target.write_bytes(before + b" ")
        original(store, target, record, expected)
        raise FilePublicationIncomplete("test", confirmed=True)

    if fault in ("partial", "race"):
        monkeypatch.setattr(TodoStore, "write_replace", interrupt)
    if fault == "conflict":
        path.with_name(key + ".conflict-other.json").write_bytes(before)
    args = ("reask", key, "--question", "続けますか？", "--expect-collection", collected["derived"]["collection_id"])
    code, result = todo(world, *args)
    if fault in ("conflict", "race"):
        assert code == 3 and result["status"] == "failed"
        if fault == "conflict":
            assert result["error"]["code"] == "TODO_CONFLICT_COPY"
        assert path.read_bytes() == before + (b" " if fault == "race" else b"")
    else:
        if fault == "partial":
            assert code == 6 and result["status"] == "partial"
        else:
            assert code == 0 and result["status"] == "succeeded"
            assert result["data"]["result"]["notification"] == {"status": "command_failed"}
            assert "TODO_NOTIFICATION_FAILED" in {warning["code"] for warning in result["warnings"]}
        assert todo(world, *args)[1]["error"]["code"] == "TODO_ANSWER_STATE"
        current = json.loads(path.read_bytes())["history"]
        assert current[:-1] == collected["todo"]["history"]
        assert current[-1]["action"] == "updated" and current[-1]["reasked"] is True
    if fault == "notification":
        [event] = log.read_text().splitlines()
        assert json.loads(event)["history_index"] == 3
    else:
        assert not log.exists()


def test_legacy_done_while_waiting_is_visible_but_read_only(
    linked: tuple[WriteWorld, DashboardServer], monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.cli_runtime.test_issue549_todo import text

    world, server = linked
    monkeypatch.setattr(todo_common, "utc_now", Clock())
    log = capture_events(world)
    task = added(world, "--title", "開始時刻")
    other = added(world, "--title", "会場")
    key = task["todo"]["id"]
    route = ROUTE.replace("t-0001", key)
    path = world.catalog / task["path"]
    answer(server.port, route, task["revision"])
    collected = todo(world, "collect", key)[1]["data"]["result"]
    asked = todo(
        world,
        "reask",
        key,
        "--expect-collection",
        collected["derived"]["collection_id"],
        "--question",
        "何時にしますか？",
    )[1]["data"]["result"]

    # An older writer read the update as a note and used the preceding receipt to close the task.
    raw = json.loads(path.read_bytes())
    at = raw["updated_at"]
    raw["status"] = "done"
    raw["resolution"] = {"at": at, "by": "agent", "role": None, "choice": None, "note": None, "record": "answer.md"}
    raw["history"].append({
        "at": at,
        "by": "agent",
        "role": None,
        "target": None,
        "action": "done",
        "fields": [],
        "note": None,
    })
    path.write_text(json.dumps(raw))
    before = path.read_bytes(), log.read_bytes()

    def verify(view: dict[str, Any]) -> None:
        assert view["todo"]["status"] == "done"
        assert view["todo"]["resolution"] == raw["resolution"]
        assert view["todo"]["history"] == [*asked["todo"]["history"], raw["history"][-1]]
        state = view["derived"]
        assert state["effective_status"] == "open" and state["answer_state"] == "reasked"
        assert state["record_error"] == "TODO_REASK_CLOSED" and not state["parent_closable"]
        assert state["answer_index"] is state["collection_id"] is None
        assert "next_step" not in view or view["next_step"] == "spec-dock todo check"

    def verify_list(doc: dict[str, Any]) -> None:
        items = {row["todo"]["id"]: row for row in doc["items"]}
        assert set(items) == {key, other["todo"]["id"]}
        assert doc["repositories"][0]["counts"]["open"] == 2
        verify(items[key])
        assert "record_error" not in items[other["todo"]["id"]]["derived"]

    for flags in ((), ("--all-repositories",)):
        code, listing = todo(world, "list", *flags)
        assert code == 0
        verify_list(listing["data"]["result"])
    assert "記録に異常" in text(world, "list")
    verify(todo(world, "show", key)[1]["data"]["result"])
    with urlopen(f"http://127.0.0.1:{server.port}/api/v1/todos?status=all", timeout=10) as response:
        verify_list(json.load(response))
    read_only = detail(server, route)
    verify(read_only)
    code, checked = todo(world, "check")
    assert code == 7 and checked["error"]["code"] == "TODO_CHECK_FAILED"
    errors = checked["data"]["result"]["errors"]
    assert any(key in e["message"] and "reask" in e["message"] for e in errors)
    assert todo(world, "reopen", key)[1]["error"]["code"] == "TODO_RECORD_INVALID"
    body = json.dumps({"text": "上書きしない", "revision": read_only["revision"]}).encode()
    assert post(server.port, route, body)[0] != 200
    assert before == (path.read_bytes(), log.read_bytes())

    second = ROUTE.replace("t-0001", other["todo"]["id"])
    assert detail(server, second)["todo"] == other["todo"]
    assert answer(server.port, second, other["revision"])["derived"]["answer_state"] == "pending"
    assert json.loads(log.read_text().splitlines()[-1])["id"] == other["todo"]["id"]
    assert path.read_bytes() == before[0]
