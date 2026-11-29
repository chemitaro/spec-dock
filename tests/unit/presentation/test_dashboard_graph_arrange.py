"""Width selection for the structure graph (iss-00682 T-01 and T-02)."""

from __future__ import annotations

import json
import subprocess
from typing import TYPE_CHECKING, Any

import pytest

from tests.support.dashboard import node, snapshot
from tests.support.dashboard_graph import document
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node

if TYPE_CHECKING:
    from pathlib import Path

CHECK = ROOT / "tests" / "js" / "dashboard_graph_arrange.mjs"


def _run(tmp_path: Path, request: dict[str, Any]) -> Any:
    path = tmp_path / "request.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    result = subprocess.run(
        [_node(), str(CHECK), str(ASSETS), str(path)], capture_output=True, text=True, timeout=300, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


@pytest.mark.parametrize(
    ("size", "view", "max_scale", "expected"),
    [
        ({"width": 500, "height": 500}, {"width": 1200, "height": 600}, None, 1.2),
        ({"width": 100, "height": 100}, {"width": 1200, "height": 600}, None, 2),
        ({"width": 100, "height": 100}, {"width": 1200, "height": 600}, 1, 1),
        ({"width": 0, "height": 100}, {"width": 1200, "height": 600}, None, 0),
        ({"width": 500, "height": -1}, {"width": 1200, "height": 600}, None, 0),
        ({"width": 500, "height": 500}, {"width": None, "height": 600}, None, 0),
        ({"width": 500, "height": 500}, {"width": 1200}, None, 0),
    ],
)
def test_scale_fits_both_dimensions_with_a_cap(
    tmp_path: Path, size: dict[str, Any], view: dict[str, Any], max_scale: int | None, expected: float
) -> None:
    request: dict[str, Any] = {"op": "scale", "size": size, "view": view}
    if max_scale is not None:
        request["maxScale"] = max_scale
    assert _run(tmp_path, request) == pytest.approx(expected)


def test_wraps_key_sorts_containers_and_preserves_places(tmp_path: Path) -> None:
    maps = [
        [["root", [1, 2]], ["epic", [3]]],
        [["epic", [3]], ["root", [1, 2]]],
        [["root", [2, 1]], ["epic", [3]]],
    ]
    assert _run(tmp_path, {"op": "key", "maps": maps}) == [
        '[["epic",[3]],["root",[1,2]]]',
        '[["epic",[3]],["root",[1,2]]]',
        '[["epic",[3]],["root",[2,1]]]',
    ]


def test_keeps_current_when_scale_or_routing_regresses(tmp_path: Path) -> None:
    before = {"scale": 1, "problems": 2}
    comparisons = [
        [before, {"scale": 0.9, "problems": 1}],
        [before, {"scale": 1.1, "problems": 3}],
        [before, {"scale": 1 - 2e-9, "problems": 2}],
        [before, {"scale": 1 - 1e-9, "problems": 2}],
        [before, {"scale": 1.1, "problems": 1}],
        [before, before],
    ]
    assert _run(tmp_path, {"op": "keep", "comparisons": comparisons}) == [True, True, True, False, False, False]


def test_search_is_bounded_and_deterministic_on_non_monotonic_heights(tmp_path: Path) -> None:
    request = {
        "op": "choose",
        "options": {"view": {"width": 600, "height": 600}, "current": 400, "area": 360000, "budget": 4},
        "measurements": {
            "1": {"width": 200, "height": 800, "key": "narrow"},
            "400": {"width": 400, "height": 300, "key": "current"},
            "600": {"width": 600, "height": 500, "key": "estimate"},
            "1000000": {"width": 800, "height": 200, "key": "wide"},
        },
    }
    out = _run(tmp_path, request)
    assert out == _run(tmp_path, request)
    assert out["calls"] == [1, 1000000, 400, 600]
    choice = out["choice"]
    assert choice["count"] == len(out["calls"]) == len(choice["evals"]) == 4
    assert choice["width"] == 400 and choice["size"] == {"width": 400, "height": 300}
    assert choice["key"] == "current" and choice["scale"] == pytest.approx(1.5)
    assert choice["scale"] == max(entry["scale"] for entry in choice["evals"])


@pytest.mark.parametrize(
    ("current", "small_size", "large_size", "expected"),
    [
        (200, (200, 250, "new"), (350, 350, "current"), 100),  # scale beats current key
        (200, (250, 250, "new"), (200, 250, "current"), 100),  # aspect ratio beats current key
        (200, (250, 250, "new"), (250, 250, "current"), 400),  # current key breaks the tie
        (300, (250, 250, "new"), (250, 250, "new"), 400),  # closest to current width
        (200, (250, 250, "new"), (250, 250, "new"), 100),  # equally far, smaller width
        (200, (300.00000002, 300.00000002, "new"), (300.00000001, 200, "new"), 100),  # scale within tolerance
    ],
)
def test_ties_use_aspect_then_current_key_then_distance_then_width(
    tmp_path: Path,
    current: int,
    small_size: tuple[float, float, str],
    large_size: tuple[float, float, str],
    expected: int,
) -> None:
    small_width, small_height, small_key = small_size
    large_width, large_height, large_key = large_size
    request = {
        "op": "choose",
        "options": {"view": {"width": 600, "height": 600}, "current": current, "area": 160000, "budget": 5},
        "measurements": {
            "1": {"width": 100, "height": 900, "key": "narrow"},
            "1000000": {"width": 800, "height": 900, "key": "wide"},
            str(current): {"width": 900, "height": 900, "key": "current"},
            "100": {"width": small_width, "height": small_height, "key": small_key},
            "400": {"width": large_width, "height": large_height, "key": large_key},
        },
    }
    out = _run(tmp_path, request)
    assert out["calls"] == [1, 1000000, current, 400, 100]
    assert out["choice"]["width"] == expected


def test_refines_both_ends_of_the_best_wrap_run_within_budget(tmp_path: Path) -> None:
    request = {
        "op": "choose",
        "options": {"view": {"width": 600, "height": 600}, "current": 100, "area": 10000, "budget": 9},
        "measurements": {
            "1": {"width": 100, "height": 300, "key": "narrow"},
            "1000000": {"width": 100, "height": 400, "key": "wide"},
            "3": {"width": 100, "height": 300, "key": "narrow"},
            "100000": {"width": 100, "height": 400, "key": "wide"},
        },
        "fallback": {"width": 100, "height": 100, "key": "best"},
    }
    out = _run(tmp_path, request)
    assert out["calls"] == [1, 1000000, 100, 10, 10000, 3, 100000, 5, 31623]
    assert out["choice"]["width"] == 100
    assert out["choice"]["count"] == 9
    assert [entry["W"] for entry in out["choice"]["evals"]] == out["calls"]


@pytest.mark.parametrize("dependent", [False, True], ids=["independent", "with-dependencies"])
def test_real_layout_is_evaluated_within_budget_and_repeatable(tmp_path: Path, dependent: bool) -> None:
    scopes = [node(i, "issue") for i in range(1, 121)]
    if dependent:
        scopes.extend([node(121, "issue", blocked_by=(1,)), node(122, "issue", blocked_by=(121,))])
    out = _run(
        tmp_path,
        {
            "op": "layout",
            "document": document(snapshot(*scopes)),
            "options": {"view": {"width": 1200, "height": 600}, "current": 1200},
        },
    )
    choice = out["choice"]
    assert choice["count"] == len(choice["evals"]) == len(out["calls"]) <= 24
    assert [entry["W"] for entry in choice["evals"]] == out["calls"]
    assert len(set(out["calls"])) == choice["count"]
    assert choice["scale"] >= max(entry["scale"] for entry in choice["evals"]) - 1e-9
    measured = out["measured"]
    assert measured == out["repeated"]
    assert choice["size"] == {"width": measured["width"], "height": measured["height"]}
    assert len(measured["nodes"]) == len(scopes)
    if not dependent:
        baseline = out["baseline"]
        assert choice["scale"] > min(2, 1200 / baseline["width"], 600 / baseline["height"])


def test_near_probes_use_adjacent_evaluations_with_a_different_key(tmp_path: Path) -> None:
    request = {
        "op": "choose",
        "options": {"view": {"width": 600, "height": 600}, "current": 400, "budget": 6},
        "measurements": {
            "1": {"width": 100, "height": 300, "key": "narrow"},
            "1000000": {"width": 100, "height": 400, "key": "wide"},
        },
        "fallback": {"width": 100, "height": 100, "key": "best"},
    }
    out = _run(tmp_path, request)
    assert out["calls"] == [1, 1000000, 400, 100, 20000, 10]


def test_the_height_slack_is_a_quarter(tmp_path: Path) -> None:
    """iss-00690 D-02: the threshold of a height alone change that keeps the chosen width."""
    assert _run(tmp_path, {"op": "slack"}) == pytest.approx(0.25)


@pytest.mark.parametrize(
    ("view", "now", "expected"),
    [
        ({"w": 390, "h": 800}, {"w": 390, "h": 800}, True),  # 0%
        ({"w": 390, "h": 800}, {"w": 390, "h": 1000}, True),  # 25% exactly, taller
        ({"w": 390, "h": 800}, {"w": 390, "h": 600}, True),  # 25% exactly, lower
        ({"w": 390, "h": 800}, {"w": 390, "h": 740}, True),  # 7.5% lower
        ({"w": 390, "h": 800}, {"w": 390, "h": 1001}, False),  # just over 25%, taller
        ({"w": 390, "h": 800}, {"w": 390, "h": 599}, False),  # just over 25%, lower
        ({"w": 390, "h": 800}, {"w": 391, "h": 800}, False),  # the width 1px different
        ({"w": 390, "h": 800}, {"w": 389, "h": 800}, False),
        ({"w": 390, "h": 0}, {"w": 390, "h": 0}, False),  # F-02: no division by 0
        ({"w": 390, "h": -10}, {"w": 390, "h": -10}, False),
        ({"w": 390, "h": "NaN"}, {"w": 390, "h": 800}, False),
        ({"w": 390, "h": None}, {"w": 390, "h": 800}, False),
        ({"w": 390}, {"w": 390, "h": 800}, False),  # undefined
    ],
)
def test_keeps_plan_only_for_the_same_width_and_a_height_within_a_quarter(
    tmp_path: Path, view: dict[str, Any], now: dict[str, Any], expected: bool
) -> None:
    """iss-00690 T-02 (R-02, F-02)."""
    assert _run(tmp_path, {"op": "keepsPlan", "cases": [[view, now]]}) == [expected]
