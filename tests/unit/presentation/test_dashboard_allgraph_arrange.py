"""Width selection for cross-repository structure graphs and frames (iss-00683 T-02)."""

from __future__ import annotations

import json
import subprocess
from typing import TYPE_CHECKING, Any

from tests.support.dashboard import node, snapshot
from tests.support.dashboard_graph import document
from tests.unit.presentation.test_dashboard_allgraph_compose import key, ok, quiet, repos
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node

if TYPE_CHECKING:
    from pathlib import Path

HARNESS = ROOT / "tests" / "js" / "dashboard_allgraph_arrange.mjs"


def _run_harness(argument: str) -> dict[str, Any]:
    result = subprocess.run(
        [_node(), str(HARNESS), str(ASSETS), argument], capture_output=True, text=True, timeout=120, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def _run(tmp_path: Path, request: dict[str, Any]) -> dict[str, Any]:
    path = tmp_path / "request-arrange.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    return _run_harness(str(path))


def test_arrange_places_sibling_graphs_side_by_side_and_fits_at_a_larger_scale(tmp_path: Path) -> None:
    shape = {"p": None, "a": "p", "b": "p", "c": "p"}
    children = [key(n) for n in ("a", "b", "c")]
    doc = document(snapshot(*(node(i, "issue") for i in range(1, 7))))
    request = {
        "repos": repos(shape),
        "sizes": {key("p"): quiet(), **{k: ok(shown=6) for k in children}},
        "documents": dict.fromkeys(reversed(children), doc),
        "options": {"range": "all", "width": 900},
        "view": {"width": 900, "height": 650},
    }
    output = _run(tmp_path, request)
    plan, baseline, placed = (output[k] for k in ("plan", "baseline", "placed"))
    assert output == _run(tmp_path, request)
    assert list(plan["graph"]) == children
    assert set(plan["limits"]) == {key("p")}
    assert plan["outer"] == 884
    assert plan["wraps"] == output["wraps"]
    assert plan["breaks"] == placed["rows"]
    assert plan["predicted"] == {k: placed[k] for k in ("width", "height", "scale")}

    child_rows = {placed["frames"][k]["y1"] for k in children}
    assert len(child_rows) < len(children)
    assert placed["scale"] > baseline["scale"]
    assert placed["order"] == baseline["order"] == [key("p"), *children]
    assert {k: f["depth"] for k, f in placed["frames"].items()} == {key("p"): 0, **dict.fromkeys(children, 1)}
    assert {k: row["ids"] for k, row in placed["rows"].items()} == {
        k: row["ids"] for k, row in baseline["rows"].items()
    }

    calls = output["calls"]
    assert all(1 <= len(calls[k]) <= 24 and plan["graph"][k] in calls[k] for k in children)
    assert plan["counts"]["layouts"] == sum(map(len, calls.values()))
    assert 2 < plan["counts"]["composes"] <= 2 + 24  # base, final, and one searchable frame


def test_arrange_searches_the_outer_shelf_without_any_visible_graphs(tmp_path: Path) -> None:
    shape: dict[str, str | None] = dict.fromkeys(("a", "b", "c"))
    keys = [key(n) for n in shape]
    output = _run(
        tmp_path,
        {
            "repos": repos(shape),
            "sizes": {k: quiet() for k in keys},
            "documents": {},
            "options": {"range": "next", "width": 400, "keep": keys, "other": {"w": 500, "h": 56}},
            "view": {"width": 1600, "height": 200},
        },
    )
    plan = output["plan"]
    assert plan["graph"] == plan["wraps"] == plan["limits"] == {}
    assert plan["counts"]["layouts"] == 0
    assert 2 < plan["counts"]["composes"] <= 2 + 24  # only the outer shelf is searched
    assert output["baseline"]["rows"][""]["starts"] == keys
    assert plan["breaks"] == {"": {"ids": keys, "starts": keys[:1]}}
    assert plan["predicted"]["height"] == 2 * 8 + 56 + 40 + 16
    assert output["placed"]["scale"] > output["baseline"]["scale"]


def test_arrange_uses_the_previous_shelf_widths_to_break_ties(tmp_path: Path) -> None:
    shape = {"p": None, "a": "p", "b": "p", "c": "p", "x": None, "y": None}
    keys = [key(n) for n in shape]
    prev_outer, prev_limit = 6917, 4021
    prev = {"outer": prev_outer, "limits": {key("p"): prev_limit}}
    request = {
        "repos": repos(shape),
        "sizes": {k: quiet() for k in keys},
        "documents": {},
        "options": {"range": "next", "width": 400, "keep": keys},
        "view": {"width": 2200, "height": 200},
    }
    initial = _run(tmp_path, request)["plan"]
    plan = _run(tmp_path, request | {"prev": prev})["plan"]
    assert initial["outer"] != prev_outer
    assert initial["limits"][key("p")] != prev_limit
    assert plan["outer"] == prev_outer
    assert plan["limits"] == prev["limits"]
    assert plan["breaks"] == initial["breaks"]
    assert plan["predicted"] == initial["predicted"]


def test_arrange_measures_the_parent_with_its_children_already_arranged(tmp_path: Path) -> None:
    shape = {"p": None, "q": "p", "r": "p", "a": "q", "b": "q", "c": "q"}
    output = _run(
        tmp_path,
        {
            "repos": repos(shape),
            "sizes": {key(n): quiet() for n in shape},
            "documents": {},
            "options": {"range": "all", "width": 700},
            "view": {"width": 700, "height": 250},
        },
    )
    rows = output["plan"]["breaks"]
    assert rows[key("q")]["starts"] == [key("a"), key("c")]
    assert rows[key("p")]["starts"] == [key("q")]
    assert output["placed"]["frames"][key("q")]["y1"] == output["placed"]["frames"][key("r")]["y1"]
    assert output["placed"]["scale"] > output["baseline"]["scale"]


def test_arrange_can_choose_different_graph_dimensions_to_fit_siblings(tmp_path: Path) -> None:
    shape: dict[str, str | None] = dict.fromkeys(("a", "b"))
    keys = [key(n) for n in shape]
    output = _run(
        tmp_path,
        {
            "repos": repos(shape),
            "sizes": {k: ok(w=200, h=650) for k in keys},
            "dimensions": {
                k: {
                    "current": 200,
                    "threshold": 550,
                    "narrow": {"width": 200, "height": 650, "key": "narrow"},
                    "wide": {"width": 550, "height": 300, "key": "wide"},
                }
                for k in keys
            },
            "options": {"range": "all", "width": 650},
            "view": {"width": 650, "height": 900},
        },
    )
    plan, base = output["plan"], output["base"]
    assert plan["source"] == "beam"
    assert plan["predicted"]["scale"] > base["predicted"]["scale"]
    assert plan["wraps"] == dict.fromkeys(keys, "wide")


def test_arrange_matches_or_improves_base_and_replays_seeded_trees() -> None:
    assert _run_harness("--seeded") == {"trials": 240}
