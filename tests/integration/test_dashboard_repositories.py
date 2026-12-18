"""Repository choices in a disposable Dashboard (iss-00818)."""

from pathlib import Path
import shutil
import subprocess

import pytest

from spec_dock.runtime.infra.dashboard_server import DashboardServer
from tests.cli_runtime.test_issue529_dashboard_server import Probe
from tests.support.canonical_repo import isolate_user_state
from tests.support.dashboard import NOW
from tests.support.dashboard_site import register, sample, write_snapshot
from tests.unit.application.test_dashboard_todos import put


@pytest.mark.parametrize("count", [14, 9])
def test_issue818_switcher(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, count: int) -> None:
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
        register(state, key, checkout / "catalog")
        put(checkout / "catalog", "t-0001", tags=["nav"])
        write_snapshot(state, sample(key))
    server = DashboardServer(state, port=0, probe=Probe(None))
    server.site.now = lambda: NOW
    server.start()
    try:
        script = Path(__file__).parents[1] / "browser" / "repositories.mjs"
        subprocess.run(
            [node, str(script), chrome, f"http://127.0.0.1:{server.port}", str(count)], check=True, timeout=90
        )
    finally:
        server.stop()
