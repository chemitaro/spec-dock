"""The cross-repository structure's path and shell route (iss-00614 T-03, R-01).

The routes (`core/route.js`) run under node; the shell's links are read from `app.js`; the server's shell route goes through `DashboardHttp`; the contract is the shipped
`reference_cli.md`.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import textwrap

import pytest

from tests.unit.application.test_dashboard_todos import Env
from tests.unit.infra.test_dashboard_todos_js import _node

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src" / "spec_dock" / "assets" / "dashboard"
REFERENCE = ROOT / "src" / "spec_dock" / "assets" / "spec_dock" / "docs" / "reference_cli.md"


def _run(script: str, tmp_path: Path) -> dict:
    runner = tmp_path / "check.mjs"
    runner.write_text(
        "globalThis.location = new URL('http://127.0.0.1:47800/');\n"
        "globalThis.document = {addEventListener() {}, getElementById() { return null; }};\n"
        f"const route = await import({json.dumps((ASSETS / 'core' / 'route.js').as_uri())});\n"
        "const out = {};\n" + textwrap.dedent(script) + "\nconsole.log(JSON.stringify(out));\n"
    )
    done = subprocess.run([_node(), str(runner)], capture_output=True, text=True, timeout=60, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_the_path_reads_as_the_cross_repository_structure(tmp_path: Path) -> None:
    out = _run(
        """
        const r = (path) => { const x = route.parseRoute("http://127.0.0.1:47800" + path); return [x.view, x.repository, x.scope, x.todo, x.embed]; };
        out.graph = r("/graph");
        out.slash = r("/graph/");
        out.embed = r("/graph?embed=1");
        out.deeper = r("/graph/x");
        out.todos = r("/todos");
        out.repo = r("/r/github.com/o/r/graph");
        out.path = route.allGraphPath;
        """,
        tmp_path,
    )
    assert out["graph"] == ["allgraph", None, None, None, False]
    assert out["slash"] == ["allgraph", None, None, None, False]
    assert out["embed"] == ["allgraph", None, None, None, True]
    assert out["deeper"] == ["overview", None, None, None, False]
    assert out["todos"] == ["todos", None, None, None, False]
    assert out["repo"] == ["graph", "github.com/o/r", None, None, False]
    assert out["path"] == "/graph"


def test_the_shell_knows_the_screen() -> None:
    index = (ASSETS / "views" / "index.js").read_text()
    assert 'import allgraph from "./allgraph.js";' in index
    assert re.search(r"export const VIEWS = \{[^}]*\ballgraph\b[^}]*\};", index)
    screen = re.search(r"const screen = (.*);\n", (ASSETS / "app.js").read_text())
    assert screen and '"/graph"' in screen.group(1)
    allgraph = (ASSETS / "views" / "allgraph.js").read_text()
    assert "export default {" in allgraph and 'id: "allgraph"' in allgraph


@pytest.mark.parametrize("path", ["/graph", "/graph/", "/graph?embed=1"])
def test_the_server_returns_the_shell_for_the_path(path: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    env = Env(tmp_path, monkeypatch)
    response = env.get(path)
    assert response.status == 200 and response.header("content-type").startswith("text/html")
    assert b'id="view"' in response.body


@pytest.mark.parametrize("path", ["/graph/x", "/graph/x/"])
def test_a_deeper_path_is_not_found(path: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    env = Env(tmp_path, monkeypatch)
    assert env.get(path).status == 404


def test_the_contract_names_the_screen_paths() -> None:
    line = next(x for x in REFERENCE.read_text().splitlines() if x.startswith("- **画面の道**"))
    assert "`/graph`（構造）" in line
    assert "`/todos`（人のタスク）" in line
