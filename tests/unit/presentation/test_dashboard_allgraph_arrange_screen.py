"""The cross-repository structure's "整えて収める" on the page (iss-00683 T-03, T-04), with the fake DOM.

`tests/js/dashboard_allgraph_arrange_screen.mjs` draws `views/allgraph.js`, presses its tools, zooms, pans, changes the
room's size, the range and the data, and returns `window.specdockArrangeAudit()` with the frames' and boxes' places after
each step.
"""

from __future__ import annotations

import json
import re
import subprocess
from typing import Any

import pytest

from tests.support.dashboard import closed, node
from tests.unit.presentation.test_dashboard_allgraph_screen import doc_of, key
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node
from tests.unit.presentation.test_dashboard_graph_toolbar import _icon

HARNESS = ROOT / "tests" / "js" / "dashboard_allgraph_arrange_screen.mjs"
CAMERA = ("zin", "zout", "z100", "wheel", "drag", "fit", "key0", "tap")
KIDS = ("a", "b", "c")
ARRANGE = {"act": "arrange"}


def _repo(name: str, parent: str | None = None) -> dict[str, Any]:
    k = key(name)
    return {
        "repository": k,
        "host": "github.com",
        "owner": "o",
        "name": name,
        "path": f"/r/{k}/",
        "api": f"/api/v1/r/{k}",
        "problem": None,
        "parent": key(parent) if parent else None,
    }


def _family(n: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """A parent showing no Scope in this range, with three children of n single Issues each."""
    repos = [_repo("p"), *(_repo(c, "p") for c in KIDS)]
    docs = {key("p"): doc_of("p", closed(1, "issue"))}
    for c in KIDS:
        docs[key(c)] = doc_of(c, *(node(i, "issue") for i in range(1, n + 1)))
    return repos, docs


def _camera(name: str) -> dict[str, Any]:
    steps: dict[str, dict[str, Any]] = {
        "zin": {"act": "zin"},
        "zout": {"act": "zout"},
        "z100": {"act": "z100"},
        "wheel": {"wheel": {"dy": 3}},
        "drag": {"drag": True},
        "fit": {"act": "fit"},
        "key0": {"key": "0"},
        "tap": {"tap": [key("a"), "iss-00003"]},
    }
    return steps[name]


def _runs() -> list[dict[str, Any]]:
    repos, docs = _family(20)
    wide_repos, wide_docs = _family(30)
    small_repos, small_docs = _family(6)
    _, renewed = _family(21)
    quiet_docs = {k: doc_of(k.rsplit("/", 1)[1], closed(1, "issue")) for k in docs}
    fam = {"repos": repos, "docs": docs}
    runs: list[dict[str, Any]] = [
        {"name": "press", **fam, "steps": [{"act": "fit"}, ARRANGE, *(_camera(n) for n in CAMERA)]},
        {"name": "same", **fam, "steps": [ARRANGE, ARRANGE]},
        {"name": "wide", "repos": wide_repos, "docs": wide_docs, "steps": [ARRANGE]},
        {"name": "small", "repos": small_repos, "docs": small_docs, "steps": [ARRANGE]},
        {
            "name": "revision",
            **fam,
            "steps": [ARRANGE, {"revision": {key("a"): renewed[key("a")] | {"revision": "r2"}}}],
        },
        {"name": "height", **fam, "steps": [ARRANGE, {"view": {"width": 1440, "height": 600}}]},
        {"name": "width", **fam, "steps": [ARRANGE, {"view": {"width": 1200, "height": 900}}]},
        {"name": "plain-width", **fam, "steps": [{"view": {"width": 1440, "height": 600}}]},
        {
            "name": "moved",
            **fam,
            "steps": [
                {"tap": [key("b"), "iss-00007"]},
                ARRANGE,
                {"act": "zin"},
                {"view": {"width": 1440, "height": 600}},
            ],
        },
        {"name": "range", **fam, "steps": [ARRANGE, {"range": "all"}]},
        {"name": "all", **fam, "steps": [{"range": "all"}]},
        {"name": "loading", **fam, "hold": True, "steps": [ARRANGE, {"release": True}, ARRANGE]},
        {"name": "hidden", **fam, "steps": [{"hiddenView": True}, ARRANGE]},
        {"name": "tiny-room", **fam, "view": {"width": 20, "height": 40}, "steps": [ARRANGE]},
        {"name": "nothing", "repos": repos, "docs": quiet_docs, "steps": [ARRANGE]},
    ]
    for run in runs:  # T-03 looks at each step's end: the moving is shown at once (reduced motion)
        run["reduced"] = True
    return runs


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, list[dict[str, Any]]]:
    path = tmp_path_factory.mktemp("allgraph-arrange") / "request.json"
    path.write_text(json.dumps({"runs": _runs()}), encoding="utf-8")
    result = subprocess.run(
        [_node(), str(HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=600, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)["runs"]


def _layout(shot: dict[str, Any]) -> tuple[Any, ...]:
    a = shot["audit"]
    return (a["frames"], a["rows"], a["wraps"], shot["sections"], shot["boxes"])


def _camera_of(shot: dict[str, Any]) -> tuple[float, float, float]:
    m = re.fullmatch(r"translate\((-?[\d.e+-]+)px, (-?[\d.e+-]+)px\) scale\(([\d.e+-]+)\)", shot["transform"])
    assert m, shot["transform"]
    return float(m.group(1)), float(m.group(2)), float(m.group(3))


def _screen(shot: dict[str, Any], box: str) -> tuple[float, float]:
    tx, ty, s = _camera_of(shot)
    x, y, w, h = shot["at"][box]
    return tx + s * (x + w / 2), ty + s * (y + h / 2)


# --- T-04: the tools -----------------------------------------------------------------------------------------------


def test_the_tools_have_arrange_and_fit_in_one_group_as_the_structure_graph(runs: dict[str, Any]) -> None:
    """R-01: 整えて収める, then the icon that fits as it is composed, in one tool-group; the view's label names 0."""
    first = runs["press"][0]
    pair = re.search(
        r'</span><span class="tool-group">(<button [^>]*data-act="arrange"[^>]*>)(.*?)</button>'
        r'(<button [^>]*data-act="fit"[^>]*>)(.*?)</button></span><span class="tool-group" role="group" aria-label="見せる範囲">',
        first["tools"],
    )
    assert pair, first["tools"]
    assert 'class="tool"' in pair.group(1) and "disabled" not in pair.group(1)
    assert 'title="配置を整えて画面に収める"' in pair.group(
        1
    ) and 'aria-label="配置を整えて画面に収める"' in pair.group(1)
    assert '<span class="lab">整えて収める</span>' in pair.group(2) and _icon("sparkle") in pair.group(2)
    assert 'class="tool is-icon"' in pair.group(3)
    assert 'title="配置を変えずに収める"' in pair.group(3) and 'aria-label="配置を変えずに収める"' in pair.group(3)
    assert 'class="lab"' not in pair.group(4) and _icon("fit") in pair.group(4)
    assert first["label"].endswith("0 で配置を変えずに全体")


# --- T-03: the press -----------------------------------------------------------------------------------------------


def test_a_press_chooses_the_widths_routes_each_graph_once_and_fits_larger(runs: dict[str, Any]) -> None:
    """R-02, R-03, R-07: at most 24 layouts per graph, one routing per graph, one drawing; larger than the fit."""
    first, fitted, pressed = runs["press"][:3]
    assert first["audit"]["plan"] is None and first["audit"]["measures"] == 0
    a = pressed["audit"]
    assert a["plan"] is not None and a["plan"]["moved"] is False
    assert set(a["plan"]["graph"]) == {key(c) for c in KIDS}
    assert 0 < a["measures"] <= 24 * len(KIDS) and a["last"]["measures"] == a["measures"]
    assert a["routes"] - fitted["audit"]["routes"] == len(KIDS)
    assert a["composes"] - fitted["audit"]["composes"] == 1  # the world is written once
    assert a["last"]["kept"] is False and a["last"]["same"] is False
    assert a["side"] >= 1 and fitted["audit"]["side"] == 0
    assert a["s"] > fitted["audit"]["s"]
    assert a["s"] == pytest.approx(a["fitScale"], rel=1e-9) and a["s"] <= 2
    assert a["last"]["scale"] == a["s"]
    # the world fits the room
    tx, ty, s = _camera_of(pressed)
    assert tx >= 0 and tx + a["world"]["width"] * s <= a["view"]["width"] + 16 + 1e-6
    assert ty >= 48 - 1e-6 and ty + a["world"]["height"] * s <= 48 + a["view"]["height"] + 1e-6
    # the order and nesting stay
    assert list(a["frames"]) == list(fitted["audit"]["frames"])
    assert {k: r["ids"] for k, r in a["rows"].items()} == {k: r["ids"] for k, r in fitted["audit"]["rows"].items()}


def test_a_graph_whose_wraps_do_not_change_is_not_routed_again(runs: dict[str, Any]) -> None:
    """R-03: the graphs laid out as before keep their routing; the frames still wrap at their chosen widths."""
    first, pressed = runs["wide"]
    assert pressed["audit"]["last"]["same"] is False and pressed["audit"]["last"]["kept"] is False
    assert pressed["audit"]["wraps"] == first["audit"]["wraps"]
    assert pressed["audit"]["routes"] == first["audit"]["routes"]
    assert pressed["audit"]["s"] > first["audit"]["fitScale"]


def test_the_same_prediction_again_does_not_route(runs: dict[str, Any]) -> None:
    """R-09: a second press predicting the same arrangement only fits."""
    _, pressed, again = runs["same"]
    assert again["audit"]["last"]["same"] is True
    assert again["audit"]["routes"] == pressed["audit"]["routes"]
    assert again["audit"]["composes"] == pressed["audit"]["composes"]
    assert _layout(again) == _layout(pressed)


def test_a_worse_arrangement_keeps_the_routed_one(runs: dict[str, Any]) -> None:
    """R-09: smaller once routed, the old layouts (their routing kept) and the old plan come back; fitted at 200% at most."""
    first, pressed = runs["small"]
    a = pressed["audit"]
    assert a["last"]["kept"] is True and a["plan"] is None
    assert _layout(pressed) == _layout(first)
    assert a["s"] == pytest.approx(a["fitScale"], rel=1e-9)


@pytest.mark.parametrize("i", range(len(CAMERA)))
def test_zooming_panning_fitting_and_selecting_keep_the_arrangement(runs: dict[str, Any], i: int) -> None:
    """R-05: no search, no routing, the same frames, rows, wraps and boxes after every camera move."""
    pressed = runs["press"][2]
    after = runs["press"][3 + i]
    for k in ("routes", "measures", "composes"):
        if not (k == "composes" and CAMERA[i] == "tap"):
            assert after["audit"][k] == pressed["audit"][k], (CAMERA[i], k)
    assert after["audit"]["plan"]["graph"] == pressed["audit"]["plan"]["graph"]
    assert _layout(after) == _layout(pressed), CAMERA[i]


def test_fit_and_the_0_key_fit_at_most_at_100_percent(runs: dict[str, Any]) -> None:
    """R-01: 配置を変えずに収める (the button and 0) is the old fit."""
    shots = runs["press"]
    fit = shots[3 + CAMERA.index("fit")]
    key0 = shots[3 + CAMERA.index("key0")]
    assert fit["audit"]["s"] == key0["audit"]["s"] == pytest.approx(min(1, fit["audit"]["fitScale"]))
    assert fit["transform"] == key0["transform"]


def test_new_data_keeps_the_chosen_widths_and_rows(runs: dict[str, Any]) -> None:
    """R-06: a new revision lays out at the chosen width with the recorded rows, without a search."""
    pressed, renewed = runs["revision"][1:]
    assert renewed["audit"]["plan"]["graph"] == pressed["audit"]["plan"]["graph"]
    assert renewed["audit"]["measures"] == pressed["audit"]["measures"]
    assert renewed["audit"]["routes"] == pressed["audit"]["routes"] + 1
    assert renewed["audit"]["rows"] == pressed["audit"]["rows"]
    assert len(renewed["boxes"]) == len(pressed["boxes"]) + 1


def test_a_new_height_alone_chooses_again_and_fits(runs: dict[str, Any]) -> None:
    """R-06: the height alone chooses again; not moved since the press, the world is fitted again."""
    pressed, lower = runs["height"][1:]
    assert lower["audit"]["measures"] > pressed["audit"]["measures"]
    assert lower["audit"]["plan"] is not None and lower["audit"]["plan"]["moved"] is False
    assert lower["audit"]["s"] == pytest.approx(lower["audit"]["fitScale"], rel=1e-9)
    # without a plan the height alone composes nothing again (as before)
    first, plain = runs["plain-width"]
    assert plain["audit"]["routes"] == first["audit"]["routes"] and plain["audit"]["measures"] == 0


def test_a_new_width_waiting_for_a_layout_chooses_again_after_it(runs: dict[str, Any]) -> None:
    """R-06 (D-03): the parent's own layout waits for the new width; the choice comes after it, not lost."""
    pressed, narrower = runs["width"][1:]
    a = narrower["audit"]
    assert a["busy"] is False and a["plan"] is not None
    assert a["measures"] > pressed["audit"]["measures"]
    assert a["routes"] > pressed["audit"]["routes"]  # the parent was laid out at the new width first
    assert a["view"]["width"] == 1200 - 16
    assert a["s"] == pytest.approx(a["fitScale"], rel=1e-9)


def test_a_moved_camera_keeps_its_zoom_and_the_selected_scope_through_a_new_size(runs: dict[str, Any]) -> None:
    """R-06, R-08: zoomed after the press, a new size chooses again, keeps the zoom and the selected Scope's place."""
    _, selected, _, zoomed, resized = runs["moved"]
    assert selected["audit"]["plan"] is None
    assert zoomed["audit"]["plan"]["moved"] is True
    assert resized["audit"]["measures"] > zoomed["audit"]["measures"]
    assert resized["audit"]["s"] == zoomed["audit"]["s"]
    assert resized["audit"]["plan"]["moved"] is True
    box = f"{key('b')}#iss-00007"
    assert _screen(resized, box) == pytest.approx(_screen(zoomed, box), abs=1e-6)


def test_another_range_drops_the_plan(runs: dict[str, Any]) -> None:
    """R-06: the plan belongs to its range; the default widths come back."""
    pressed, changed = runs["range"][1:]
    assert pressed["audit"]["plan"] is not None
    assert changed["audit"]["plan"] is None
    assert changed["audit"]["measures"] == pressed["audit"]["measures"]
    plain = runs["all"][1]
    assert _layout(changed) == _layout(plain)


def test_loading_disables_the_button_and_a_press_does_nothing(runs: dict[str, Any]) -> None:
    """R-07: disabled while any repository loads; a press then makes no plan; enabled once all are drawn."""
    first, pressed, released, arranged = runs["loading"]
    assert first["disabled"] is True and first["audit"]["busy"] is True
    assert pressed["audit"]["plan"] is None and pressed["audit"]["measures"] == 0
    assert released["disabled"] is False and released["audit"]["busy"] is False
    assert arranged["audit"]["plan"] is not None


@pytest.mark.parametrize("name", ["hidden", "tiny-room"])
def test_a_hidden_or_too_small_room_does_nothing(runs: dict[str, Any], name: str) -> None:
    """F-02."""
    before, pressed = runs[name][-2:]
    assert pressed["audit"]["measures"] == 0 and pressed["audit"]["plan"] is None
    assert pressed["audit"]["routes"] == before["audit"]["routes"]
    assert pressed["audit"]["last"] is None


def test_no_graph_in_the_range_chooses_only_the_shelves(runs: dict[str, Any]) -> None:
    """F-02: no repository shows a graph; the press does not throw and lays out nothing."""
    first, pressed = runs["nothing"]
    assert pressed["audit"]["measures"] == 0
    assert pressed["audit"]["routes"] == first["audit"]["routes"]
    assert pressed["audit"]["plan"] is None or pressed["audit"]["plan"]["graph"] == {}
