"""Repository choices in a disposable Dashboard (iss-00818)."""

from dataclasses import replace
import http.client
import json
from pathlib import Path
import shutil
import socket
import subprocess
from typing import Any

import pytest

from spec_dock.cli import main
from spec_dock.runtime.infra.dashboard_server import DashboardServer
from spec_dock.runtime.infra.dashboard_store import hide_repository
from spec_dock.runtime.infra.github_structure import GithubRepository
from tests.cli_runtime.test_issue529_dashboard_server import Probe
from tests.support.canonical_repo import isolate_user_state
from tests.support.dashboard import NOW, node as scope_node, snapshot
from tests.support.dashboard_site import register, sample, write_snapshot
from tests.unit.application.test_dashboard_todos import LATER, PAST, put


def test_issue821_settings_screen(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run_dashboard(tmp_path, monkeypatch, 14, "issue821")


def test_issue820_tasks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run_dashboard(tmp_path, monkeypatch, 9, "orderTasks")


def test_issue820_order(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run_dashboard(tmp_path, monkeypatch, 14, "order")


def test_issue819_selection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run_dashboard(tmp_path, monkeypatch, 14, "issue819")


def test_issue819_tasks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run_dashboard(tmp_path, monkeypatch, 14, "tasks")


@pytest.mark.parametrize("count", [14, 9])
def test_issue818_switcher(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, count: int) -> None:
    run_dashboard(tmp_path, monkeypatch, count, "issue818")


def run_dashboard(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, count: int, case: str) -> None:
    isolate_user_state(monkeypatch, tmp_path)
    node = shutil.which("node")
    chrome = (
        shutil.which("google-chrome")
        or shutil.which("chromium")
        or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    )
    if not node or not Path(chrome).is_file() or int(subprocess.check_output([node, "-v"])[1:].split(b".")[0]) < 22:
        pytest.skip("Requires Node >=22 and Chrome. Verify on the same SHA before release.")
    state = tmp_path / "state"
    for index in range(count):
        name = f"repo-{index:02}" + ("x" * 90 if index in (2, 5, 8) else "")
        key = f"github.com/example/{name}"
        checkout = tmp_path / ("00/child" if index == 7 else str(index).zfill(2))
        if case == "issue819" and index in (3, 4):
            checkout = tmp_path / "00/child/third" / ("fourth" if index == 4 else "")
        if case == "order" and index < 6:
            name = ["a", "billing", "devices", "keyboard", "notify", "z"][index]
            key = f"github.com/example/{name}"
            checkout = tmp_path / ["a", "a/b", "a/d", "a/d/k", "a/n", "z"][index]
        register(state, key, checkout / "catalog")
        due = PAST if case == "orderTasks" and index in (0, 1) else LATER
        put(checkout / "catalog", "t-0001", due=due, tags=["nav"])
        structure = sample(key)
        if case == "issue819" and index == 4:
            siblings = snapshot(*(scope_node(i, "issue", in_progress=True) for i in range(1, 11)))
            structure = replace(siblings, repository=key)
        write_snapshot(state, structure)
    if case == "issue821":  # one hidden by the user's settings, two by marks (iss-00821 T-03)
        config = tmp_path / "home" / ".config" / "spec-dock" / "config.json"
        config.parent.mkdir(parents=True, exist_ok=True)
        hidden = {"github.com/example/repo-09": {"visible": False}}
        config.write_text(json.dumps({"schema": "specdock.config/v1", "dashboard": {"repositories": hidden}}))
        for index in (10, 11):
            hide_repository(state, GithubRepository.parse(f"github.com/example/repo-{index}"), now=NOW)
    server = DashboardServer(state, port=0, probe=Probe(None))
    server.site.now = lambda: NOW
    copy = tmp_path / "other"
    shutil.copytree(state, copy)
    server.start()
    other = DashboardServer(copy, port=0, probe=Probe(None))
    if case == "issue821":
        other.site.user_config = tmp_path / "other-config.json"  # the other server has no settings file
    other.start()
    try:
        script = Path(__file__).parents[1] / "browser" / "repositories.mjs"
        subprocess.run(
            [
                node,
                str(script),
                chrome,
                f"http://127.0.0.1:{server.port}",
                str(count),
                case,
                f"http://127.0.0.1:{other.port}",
            ],
            check=True,
            timeout=180 if case == "issue821" else 90,
        )
    finally:
        other.stop()
        server.stop()


# --- iss-00821: the settings API on a real listener (T-01, T-02) ------------------------------------------------

SETTINGS = "/api/v1/settings/repositories"


def _settings_server(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[DashboardServer, Path]:
    isolate_user_state(monkeypatch, tmp_path)
    monkeypatch.chdir(tmp_path)
    state = tmp_path / "state" / "spec-dock"
    for key, checkout in (("github.com/o/parent", "p"), ("github.com/o/child", "p/c"), ("github.com/o/other", "x")):
        register(state, key, tmp_path / checkout / "catalog")
        write_snapshot(state, sample(key))
    server = DashboardServer(state, port=0, probe=Probe(None))
    server.start()
    return server, state


def _http(port: int, method: str, target: str, headers: list[tuple[str, str]], body: bytes = b"") -> tuple[int, bytes]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    connection.putrequest(method, target, skip_host=True, skip_accept_encoding=True)
    for key, value in headers:
        connection.putheader(key, value)
    connection.endheaders(body)
    response = connection.getresponse()
    result = response.status, response.read()
    connection.close()
    return result


def _headers(port: int, body: bytes, **overrides: str | None) -> list[tuple[str, str]]:
    base = {
        "Host": f"127.0.0.1:{port}",
        "Origin": f"http://127.0.0.1:{port}",
        "X-SpecDock-Dashboard": "1",
        "Content-Type": "application/json",
        "Content-Length": str(len(body)),
    }
    base.update(overrides)  # type: ignore[arg-type]
    return [(key, value) for key, value in base.items() if value is not None]


def _rows(port: int) -> Any:
    status, body = _http(port, "GET", SETTINGS, [("Host", f"127.0.0.1:{port}"), ("X-SpecDock-Dashboard", "1")])
    assert status == 200
    return {row["repository"]: row for row in json.loads(body)["repositories"]}


def _listing(port: int) -> Any:
    status, body = _http(port, "GET", "/api/v1/repositories", [("Host", f"127.0.0.1:{port}")])
    assert status == 200
    return json.loads(body)


def _cli(capsys: pytest.CaptureFixture[str], *argv: str) -> Any:
    assert main([*argv, "--json"]) == 0
    return json.loads(capsys.readouterr().out)["data"]["result"]


def test_issue821_screen_and_cli_share_one_mark(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    server, state = _settings_server(tmp_path, monkeypatch)
    port = server.port
    try:
        children = {item["repository"]: item["parent"] for item in _listing(port)["repositories"]}
        assert children["github.com/o/child"] == "github.com/o/parent"
        registry = (state / "canonical-registry.json").read_bytes()
        payload = {
            "repository": "github.com/o/parent",
            "hidden": True,
            "revision": _rows(port)["github.com/o/parent"]["revision"],
        }
        body = json.dumps(payload).encode()
        status, answer = _http(port, "POST", SETTINGS, _headers(port, body), body)
        assert status == 200 and json.loads(answer)["repository"]["hidden"] is True
        rows = {row["repository"]: row for row in _cli(capsys, "dashboard", "list")["repositories"]}
        assert rows["github.com/o/parent"]["hidden_by"] == ["mark"] and rows["github.com/o/child"]["hidden"] is False
        listing = _listing(port)
        assert listing["hidden_count"] == 1
        items = {item["repository"]: item["parent"] for item in listing["repositories"]}
        assert items == {"github.com/o/child": None, "github.com/o/other": None}
        assert _http(port, "GET", "/r/github.com/o/parent/", [("Host", f"127.0.0.1:{port}")])[0] == 404
        assert (state / "canonical-registry.json").read_bytes() == registry  # the sync keeps its registration
        _cli(capsys, "dashboard", "show", "o/parent")
        assert _rows(port)["github.com/o/parent"]["mark"] is False and _listing(port)["hidden_count"] == 0
        _cli(capsys, "dashboard", "hide", "o/other")
        assert _rows(port)["github.com/o/other"]["hidden"] is True
        payload = {
            "repository": "github.com/o/other",
            "hidden": False,
            "revision": _rows(port)["github.com/o/other"]["revision"],
        }
        body = json.dumps(payload).encode()
        assert _http(port, "POST", SETTINGS, _headers(port, body), body)[0] == 200
        assert _cli(capsys, "dashboard", "list")["repositories"][2]["hidden"] is False
    finally:
        server.stop()


def test_issue821_raw_requests_are_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    server, state = _settings_server(tmp_path, monkeypatch)
    port = server.port
    marks = state / "dashboard" / "repositories.json"
    try:
        revision = _rows(port)["github.com/o/other"]["revision"]
        body = json.dumps({"repository": "github.com/o/other", "hidden": True, "revision": revision}).encode()
        for target in (
            SETTINGS + "?x=1",
            SETTINGS + "/",
            "/api/v1/%73ettings/repositories",
            "//api/v1/settings/repositories",
            f"http://127.0.0.1:{port}{SETTINGS}",
        ):
            assert _http(port, "POST", target, _headers(port, body), body)[0] in (400, 405), target
        refused: list[tuple[dict[str, Any], int]] = [
            ({"Host": "evil.example"}, 421),
            ({"Origin": "http://evil.example"}, 403),
            ({"Origin": None}, 403),
            ({"X-SpecDock-Dashboard": None}, 403),
            ({"Content-Type": "text/plain"}, 403),
            ({"Content-Length": "+1"}, 400),
            ({"Content-Length": "65537"}, 413),
        ]
        for override, status in refused:
            assert _http(port, "POST", SETTINGS, _headers(port, body, **override), body)[0] == status, override
        duplicate = [*_headers(port, body), ("x-specdock-dashboard", "1")]
        assert _http(port, "POST", SETTINGS, duplicate, body)[0] == 403
        chunked = [*_headers(port, body, **{"Content-Length": None}), ("Transfer-Encoding", "chunked")]
        assert _http(port, "POST", SETTINGS, chunked, b"0\r\n\r\n")[0] == 400
        big = b" " * 65536
        assert _http(port, "POST", SETTINGS, _headers(port, big), big)[0] == 400  # at the limit: read, then refused
        short = _headers(port, body, **{"Content-Length": str(len(body) + 10)})
        with socket.create_connection(("127.0.0.1", port), timeout=10) as raw:
            raw.sendall(
                f"POST {SETTINGS} HTTP/1.1\r\n".encode()
                + b"".join(f"{k}: {v}\r\n".encode() for k, v in short)
                + b"\r\n"
                + body
            )
            raw.shutdown(socket.SHUT_WR)
            assert raw.recv(64).startswith(b"HTTP/1.0 400")
        assert _http(port, "GET", SETTINGS, [("Host", f"127.0.0.1:{port}")])[0] == 403
        assert (
            _http(
                port,
                "GET",
                SETTINGS,
                [("Host", f"127.0.0.1:{port}"), ("X-SpecDock-Dashboard", "1"), ("Origin", "http://evil.example")],
            )[0]
            == 403
        )
        assert _http(port, "GET", "/settings?embed=1", [("Host", f"127.0.0.1:{port}")])[0] == 404
        assert not marks.exists()
        # seen and the other POSTs keep their own rules
        seen = [
            ("Host", f"127.0.0.1:{port}"),
            ("Origin", f"http://127.0.0.1:{port}"),
            ("X-SpecDock-Dashboard", "1"),
            ("Content-Type", "application/json"),
            ("Content-Length", "2"),
        ]
        assert _http(port, "POST", "/api/v1/r/github.com/o/other/seen", seen, b"{}")[0] == 200
        assert _http(port, "POST", "/api/v1/repositories", seen, b"{}")[0] == 405
    finally:
        server.stop()
