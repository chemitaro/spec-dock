"""Repository choices in a disposable Dashboard (iss-00818)."""

from dataclasses import replace
from pathlib import Path
import shutil
import subprocess

import pytest

from spec_dock.runtime.infra.dashboard_server import DashboardServer
from tests.cli_runtime.test_issue529_dashboard_server import Probe
from tests.support.canonical_repo import isolate_user_state
from tests.support.dashboard import NOW, node as scope_node, snapshot
from tests.support.dashboard_site import register, sample, write_snapshot
from tests.unit.application.test_dashboard_todos import LATER, PAST, put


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
    server = DashboardServer(state, port=0, probe=Probe(None))
    server.site.now = lambda: NOW
    copy = tmp_path / "other"
    shutil.copytree(state, copy)
    server.start()
    other = DashboardServer(copy, port=0, probe=Probe(None))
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
            timeout=90,
        )
    finally:
        other.stop()
        server.stop()
