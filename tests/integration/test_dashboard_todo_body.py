"""Read disposable tasks through the real Dashboard (iss-00783)."""

from __future__ import annotations

from http.client import HTTPConnection
import json
from pathlib import Path
import shutil
import subprocess
from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.application import todo_common
from spec_dock.runtime.domain.orca_web import OrcaWebSettings
from spec_dock.runtime.infra.dashboard_server import DashboardServer
from tests.cli_runtime.test_issue529_dashboard_server import Probe
from tests.cli_runtime.test_issue549_todo import Clock, added, todo
from tests.support.canonical_writes import WriteWorld
from tests.support.dashboard import NOW
from tests.support.dashboard_site import register, sample, write_snapshot
from tests.unit.application.test_dashboard_todos import put

if TYPE_CHECKING:
    from collections.abc import Iterator

BROWSER = Path(__file__).resolve().parents[1] / "browser" / "todo-body.mjs"


def files(catalog: Path) -> dict[Path, bytes | None]:
    return {p: p.read_bytes() if p.is_file() else None for p in (catalog / "todos").rglob("*")}


@pytest.fixture
def server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Iterator[tuple[WriteWorld, DashboardServer]]:
    world = WriteWorld.create(tmp_path, monkeypatch, capsys)
    monkeypatch.setattr(todo_common, "utc_now", Clock())
    state = tmp_path / "dashboard"
    register(state, "github.com/example/repo", world.catalog)
    write_snapshot(state, sample("github.com/example/repo"))
    dashboard = DashboardServer(state, port=0, probe=Probe(None))
    dashboard.site.now = lambda: NOW
    monkeypatch.setattr(dashboard.site, "orca_web", lambda: OrcaWebSettings(enabled=False))
    dashboard.start()
    try:
        assert dashboard.app
        dashboard.app.now = lambda: NOW
        yield world, dashboard
    finally:
        dashboard.stop()


def browser(dashboard: DashboardServer, scenario: str, data: object) -> None:
    node = shutil.which("node")
    chrome = (
        shutil.which("google-chrome")
        or shutil.which("chromium")
        or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    )
    if not node or not Path(chrome).is_file() or int(subprocess.check_output([node, "-v"])[1:].split(b".")[0]) < 22:
        pytest.skip("iss-00783 requires Node >=22 and Chrome. Verify on the same SHA before release.")
    subprocess.run(
        [node, str(BROWSER), chrome, f"http://127.0.0.1:{dashboard.port}", scenario],
        input=json.dumps(data),
        text=True,
        check=True,
        timeout=150,
    )


def test_round_trip(server: tuple[WriteWorld, DashboardServer], tmp_path: Path) -> None:
    world, dashboard = server
    path = tmp_path / "body.txt"
    path.write_bytes("日本語\r\n二行目\r\n\r\n空行 <b> &\r\n".encode())
    inputs = [("--body", "直書き\n記号！\n\n末尾\n"), ("--body-file", str(path))]
    for order in (inputs, inputs[::-1]):
        result = added(world, "--title", "問い", *order[0])
        key = result["todo"]["id"]
        for index, (flag, value) in enumerate(order):
            if index:
                assert todo(world, "update", key, flag, value)[0] == 0
            expected = value if flag == "--body" else path.read_text()
            before = files(world.catalog)
            code, shown = todo(world, "show", key)
            assert code == 0 and shown["data"]["result"]["todo"]["body"] == expected
            assert json.loads((world.catalog / result["path"]).read_bytes())["body"] == expected
            conn = HTTPConnection("127.0.0.1", dashboard.port)
            conn.request("GET", f"/api/v1/r/github.com/example/repo/todos/{key}")
            assert json.loads(conn.getresponse().read())["todo"]["body"] == expected
            conn.close()
            browser(dashboard, "plain", [key, expected, bool(index)])
            assert files(world.catalog) == before


def test_old_todo(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    put(world.catalog, "t-0001", title="<b>題だけ")
    put(world.catalog, "t-0002", action="done")
    before = files(world.catalog)
    browser(dashboard, "old", None)
    assert files(world.catalog) == before
