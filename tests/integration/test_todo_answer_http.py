"""Exercise the wire protocol against a disposable loopback listener."""

from __future__ import annotations

from http.client import HTTPResponse
import json
import socket
from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.infra.dashboard_server import DashboardServer
from tests.cli_runtime.test_issue529_dashboard_server import Probe

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

ROUTE = "/api/v1/r/github.com/example/repo/todos/t-0001/answer"
BODY = json.dumps({"text": "甲", "revision": "a" * 64}).encode()


@pytest.fixture
def listener(tmp_path: Path) -> Iterator[int]:
    server = DashboardServer(tmp_path, port=0, probe=Probe(None))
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
