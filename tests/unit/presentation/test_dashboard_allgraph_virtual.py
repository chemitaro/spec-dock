"""Exercise the cross-repository graph's pure rendering helpers in Node."""

import subprocess

import pytest

from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node

HARNESS = ROOT / "tests" / "js" / "dashboard_allgraph_virtual.mjs"


@pytest.mark.parametrize("case", ["level", "window", "rect", "pick", "html", "svg"])
def test_allgraph_virtual(case: str) -> None:
    result = subprocess.run(
        [_node(), str(HARNESS), str(ASSETS), case], capture_output=True, text=True, timeout=30, check=False
    )
    assert result.returncode == 0, result.stderr
