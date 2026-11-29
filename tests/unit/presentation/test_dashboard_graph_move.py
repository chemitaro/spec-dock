"""The end of the moving of a new arrangement (iss-00690 T-01, R-01, F-01).

The end clears every moved item's transform and opacity, then reads ``world.offsetWidth`` once while ``world`` still has
``is-arranging`` (its ``transition: none`` settles the cleared style without a transition), and only then removes it.
"""

from __future__ import annotations

import json
import subprocess
from typing import TYPE_CHECKING, Any

import pytest

from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node

if TYPE_CHECKING:
    from pathlib import Path

CHECK = ROOT / "tests" / "js" / "dashboard_graph_move.mjs"


def _run(tmp_path: Path, op: str) -> dict[str, Any]:
    path = tmp_path / "request.json"
    path.write_text(json.dumps({"op": op}), encoding="utf-8")
    result = subprocess.run(
        [_node(), str(CHECK), str(ASSETS), str(path)], capture_output=True, text=True, timeout=60, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def _end(log: list[str]) -> list[str]:
    """The part of the log from the first cleared style to the end."""
    first = next(i for i, e in enumerate(log) if e in ("style:a:transform=", "style:a:opacity="))
    return log[first:]


@pytest.mark.parametrize("op", ["time", "finish"])
def test_the_end_settles_the_cleared_style_before_it_removes_is_arranging(tmp_path: Path, op: str) -> None:
    out = _run(tmp_path, op)
    assert out["start"][0] == "add:is-arranging"
    assert out["arranging"] is False
    end = _end(out["log"])
    assert end == [
        "style:a:transform=",
        "style:a:opacity=",
        "style:b:transform=",
        "style:b:opacity=",
        "style:c:transform=",
        "style:c:opacity=",
        "read:offsetWidth:is-arranging",
        "remove:is-arranging",
        "apply:2",
        "onEnd",
    ]
    assert sum(1 for e in out["log"] if e.startswith("read:")) == 1


def test_no_read_happens_while_it_moves(tmp_path: Path) -> None:
    out = _run(tmp_path, "time")
    moving = out["start"] + out["log"][: out["log"].index("style:a:transform=")]
    assert not any(e.startswith("read:") for e in moving)


def test_cancel_reads_nothing_and_does_not_end(tmp_path: Path) -> None:
    out = _run(tmp_path, "cancel")
    assert not any(e.startswith("read:") or e == "onEnd" or e == "remove:is-arranging" for e in out["log"])
