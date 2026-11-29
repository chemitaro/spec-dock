"""The cross-repository structure's "今の幅と倍率に合わせて並べ直す" on the page (iss-00692 T-06, T-07), with the fake DOM.

`tests/js/dashboard_allgraph_arrange_screen.mjs` draws `views/allgraph.js`, presses its tools ({act: "rewrap"} is the
new button), zooms, pans, changes the room's size, the range and the data, and returns `window.specdockArrangeAudit()`
with the frames' and boxes' places after each step. The room is 1440 × 900: the width seen at 100% is 1424. The family
is a parent showing no Scope in this range (depth 0) and three children of twenty single Issues each (depth 1).
"""

from __future__ import annotations

import json
import math
import subprocess
from typing import Any

import pytest

from tests.unit.presentation.test_dashboard_allgraph_arrange_screen import (
    CAMERA,
    HARNESS,
    KIDS,
    _camera,
    _camera_of,
    _family,
    _layout,
    _screen,
)
from tests.unit.presentation.test_dashboard_allgraph_screen import key
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, _node

SEEN = 1424
ARRANGE = {"act": "arrange"}
REWRAP = {"act": "rewrap"}
ANCHOR = [key("b"), "iss-00007"]
BOX = f"{key('b')}#iss-00007"
SELECT = {"tap": ANCHOR}
MARGIN, PAD, MIN_W = 8, 16, 360  # allgraph/compose.js REPO


def _width_at(s: float, seen: int = SEEN) -> int:
    """max(1, Math.round(seen ÷ s)) as the page rounds (half up)."""
    return max(1, math.floor(seen / s + 0.5))


def _body(width: int, depth: int) -> int:
    """allgraph/compose.js bodyWidth."""
    return max(MIN_W, width - 2 * MARGIN - 2 * PAD * (depth + 1))


def _limits(width: int) -> dict[str, int]:
    """Every frame's wrapping width: the parent at depth 0, the children at depth 1."""
    return {key("p"): _body(width, 0), **{key(c): _body(width, 1) for c in KIDS}}


def _runs() -> list[dict[str, Any]]:
    repos, docs = _family(20)
    _, renewed = _family(21)
    fam = {"repos": repos, "docs": docs}
    renew = {"revision": {key("a"): renewed[key("a")] | {"revision": "r2"}}}
    runs: list[dict[str, Any]] = [
        # T-06 (R-02, F-01, F-02)
        {"name": "plain", **fam, "steps": [{"act": "z100"}, REWRAP]},
        {"name": "arranged", **fam, "steps": [ARRANGE, SELECT, REWRAP]},
        {"name": "all", **fam, "steps": [{"range": "all"}, ARRANGE, REWRAP]},
        # R-07: in a room 400 wide the frames keep their least width (360); at 125% the world is wider than seen (384)
        {
            "name": "wide",
            **fam,
            "view": {"width": 400, "height": 900},
            "steps": [{"act": "z100"}, {"act": "zin"}, SELECT, REWRAP],
        },
        {"name": "zin", **fam, "steps": [ARRANGE, SELECT, {"act": "zin"}, REWRAP]},
        {"name": "zout", **fam, "steps": [ARRANGE, SELECT, {"act": "zout"}, REWRAP]},
        {"name": "loading", **fam, "hold": True, "steps": [REWRAP, {"release": True}, REWRAP]},
        {"name": "tiny-room", **fam, "view": {"width": 20, "height": 40}, "steps": [REWRAP]},
        {"name": "hidden", **fam, "steps": [ARRANGE, {"hiddenView": True}, REWRAP]},
        # T-07 (R-03)
        {"name": "camera", **fam, "steps": [ARRANGE, REWRAP, *(_camera(n) for n in CAMERA)]},
        {"name": "revision", **fam, "steps": [ARRANGE, REWRAP, renew]},
        {"name": "range", **fam, "steps": [ARRANGE, REWRAP, {"range": "all"}]},
        # zoomed out before the rewrap, the next "整えて収める" is better than it and replaces it
        {"name": "swap", **fam, "steps": [ARRANGE, {"act": "zout"}, REWRAP, ARRANGE, REWRAP]},
        # T-07 (R-04)
        {"name": "slight", **fam, "steps": [ARRANGE, SELECT, REWRAP, {"view": {"width": 1440, "height": 800}}]},
        {"name": "narrower", **fam, "steps": [ARRANGE, SELECT, REWRAP, {"view": {"width": 1200, "height": 900}}]},
        {
            # a repository waits for its layout (new data) while the room becomes narrower; chosen again after it
            "name": "waiting",
            **fam,
            "steps": [
                ARRANGE,
                SELECT,
                REWRAP,
                {"pauseLayouts": True},
                renew,
                {"view": {"width": 1200, "height": 900}},
                {"resumeLayouts": True},
            ],
        },
    ]
    for run in runs:  # each step's end: the moving is shown at once (reduced motion)
        run["reduced"] = True
    runs += [  # T-07 (R-06): the moving (not reduced)
        {
            "name": "motion",
            **fam,
            "steps": [ARRANGE, SELECT, REWRAP, {"advance": 100, "frames": 1}, {"advance": 150, "frames": 1}],
        },
        {"name": "motion-reduced", **fam, "reduced": True, "steps": [ARRANGE, SELECT, REWRAP]},
    ]
    return runs


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, list[dict[str, Any]]]:
    path = tmp_path_factory.mktemp("allgraph-rewrap") / "request.json"
    path.write_text(json.dumps({"runs": _runs()}), encoding="utf-8")
    result = subprocess.run(
        [_node(), str(HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=600, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)["runs"]


def _plan_at(width: int) -> dict[str, Any]:
    limits = _limits(width)
    return {
        "kind": "width",
        "width": width,
        "outer": width - 2 * MARGIN,
        "graph": {key(c): limits[key(c)] for c in KIDS},  # the graphs shown in this range (the parent shows none)
        "limits": limits,
        "moved": True,
    }


def _across(shot: dict[str, Any], room: int = 1440) -> None:
    """iss-00692 R-07 (T-10): the width camera across. The world (its left edge at x 0) fits the room's width centred
    as fitCamera does, or, wider than the width seen, starts at the left margin 8."""
    tx, _, s = _camera_of(shot)
    w = shot["audit"]["world"]["width"] * s
    if w <= room - 16:
        assert tx >= 8 - 1 and tx + w <= room - 8 + 1, (tx, w, room)
        assert tx == pytest.approx((room - w) / 2, abs=1e-6)
    else:
        assert tx == pytest.approx(8, abs=1), (tx, w, room)


def _same_screen(a: dict[str, Any], b: dict[str, Any], room: int = 1440) -> None:
    """R-07: after a rewrap the selected Scope keeps its height on the screen; across, the width camera."""
    assert _screen(a, BOX)[1] == pytest.approx(_screen(b, BOX)[1], abs=1)
    _across(a, room)


# --- T-06: the press (R-02, F-01, F-02) ------------------------------------------------------------------------------


def test_at_100_percent_without_a_plan_the_press_keeps_the_first_composition(runs: dict[str, Any]) -> None:
    """R-02: W is the width seen; the frames are where they were and nothing is laid out again."""
    first, at100, pressed = runs["plain"]
    assert first["audit"]["plan"] is None and at100["audit"]["s"] == 1
    a = pressed["audit"]
    assert a["plan"] == _plan_at(SEEN)
    assert a["last"]["kind"] == "width" and a["last"]["same"] is True and a["last"]["layouts"] == 0
    assert a["frames"] == at100["audit"]["frames"]
    assert a["routes"] == at100["audit"]["routes"]
    assert _layout(pressed) == _layout(at100)
    # R-07: the same composition: the height and the zoom stay; across, the width camera
    assert _camera_of(pressed)[1:] == pytest.approx(_camera_of(at100)[1:], abs=1e-6)
    _across(pressed)


def test_after_arranging_the_press_composes_at_the_seen_width_over_the_zoom(runs: dict[str, Any]) -> None:
    """R-02: outer W − 16, each graph bodyWidth(W, depth); the zoom stays; the selected Scope keeps its place."""
    _, arranged, selected, pressed = runs["arranged"]
    s = selected["audit"]["s"]
    assert arranged["audit"]["plan"]["kind"] == "fit" and s != 1
    a = pressed["audit"]
    assert a["plan"] == _plan_at(_width_at(s))
    assert a["s"] == s
    # the three graphs shown are laid out again; the parent shows no Scope in this range and keeps its width
    assert a["last"]["kind"] == "width" and a["last"]["same"] is False and a["last"]["layouts"] == len(KIDS)
    assert a["routes"] == selected["audit"]["routes"] + len(KIDS)
    assert a["frames"] != selected["audit"]["frames"]
    _same_screen(pressed, selected)


def test_in_all_the_parent_graph_folds_at_its_depth_too(runs: dict[str, Any]) -> None:
    """R-02: in all the parent shows its graph: it folds at bodyWidth(W, 0); nothing is left waiting."""
    arranged, pressed = runs["all"][2:]
    W = _width_at(arranged["audit"]["s"])
    assert pressed["audit"]["plan"]["graph"] == _limits(W) == pressed["audit"]["plan"]["limits"]
    assert pressed["audit"]["busy"] is False


def test_after_a_zoom_the_press_uses_that_zoom(runs: dict[str, Any]) -> None:
    before, pressed = runs["zout"][-2:]
    s = before["audit"]["s"]
    assert pressed["audit"]["s"] == s
    assert pressed["audit"]["plan"] == _plan_at(_width_at(s))
    _same_screen(pressed, before)


def test_after_zooming_in_the_press_fits_the_width(runs: dict[str, Any]) -> None:
    """R-07 (T-10): zoomed in after arranging, the world fits the width; the selected Scope keeps its height."""
    before, pressed = runs["zin"][-2:]
    assert pressed["audit"]["s"] == before["audit"]["s"]
    assert pressed["audit"]["plan"] == _plan_at(_width_at(before["audit"]["s"]))
    _same_screen(pressed, before)


def test_a_world_wider_than_the_room_starts_at_the_left_margin(runs: dict[str, Any]) -> None:
    """R-07 (T-10): wider than the width seen (384), the world's left edge is at 8; the selected Scope keeps its height."""
    before, pressed = runs["wide"][-2:]
    a = pressed["audit"]
    assert a["plan"]["kind"] == "width"
    assert a["world"]["width"] * a["s"] > 384
    assert _camera_of(pressed)[0] == pytest.approx(8, abs=1)
    _same_screen(pressed, before, room=400)


def test_loading_disables_the_button_and_a_press_does_nothing(runs: dict[str, Any]) -> None:
    """R-02: while a repository loads nothing is chosen; once all are drawn the press works."""
    first, pressed, released, rewrapped = runs["loading"]
    assert first["audit"]["busy"] is True
    assert pressed["audit"]["plan"] is None and pressed["audit"]["last"] is None
    assert released["audit"]["busy"] is False
    assert rewrapped["audit"]["plan"]["kind"] == "width"


@pytest.mark.parametrize("name", ["tiny-room", "hidden"])
def test_a_too_small_room_or_a_hidden_view_does_nothing(runs: dict[str, Any], name: str) -> None:
    """F-01: a room of no width or height; F-02: the view is hidden. The plan, the camera and the stats stay."""
    before, pressed = runs[name][-2:]
    if name == "tiny-room":
        assert pressed["audit"]["view"]["width"] <= 0 or pressed["audit"]["view"]["height"] <= 0
    for k in ("plan", "last", "routes", "measures", "composes", "s"):
        assert pressed["audit"][k] == before["audit"][k], k
    assert pressed["transform"] == before["transform"] and pressed["layouts"] == before["layouts"]


# --- T-07: the chosen width stays (R-03) -----------------------------------------------------------------------------


@pytest.mark.parametrize("i", range(len(CAMERA)))
def test_zooming_panning_and_fitting_keep_the_width_plan(runs: dict[str, Any], i: int) -> None:
    pressed = runs["camera"][2]
    after = runs["camera"][3 + i]
    assert pressed["audit"]["plan"]["kind"] == "width"
    assert after["audit"]["plan"] == pressed["audit"]["plan"], CAMERA[i]
    for k in ("routes", "measures"):
        assert after["audit"][k] == pressed["audit"][k], (CAMERA[i], k)
    assert _layout(after) == _layout(pressed), CAMERA[i]


def test_new_data_keeps_the_width_plan(runs: dict[str, Any]) -> None:
    """The new data lays out only its repository, at the plan's width (the others keep theirs: no layout for them)."""
    pressed, renewed = runs["revision"][2:]
    assert renewed["audit"]["plan"] == pressed["audit"]["plan"]
    assert renewed["audit"]["routes"] == pressed["audit"]["routes"] + 1
    assert renewed["audit"]["measures"] == pressed["audit"]["measures"]
    for c in KIDS[1:]:
        assert renewed["audit"]["wraps"][key(c)] == pressed["audit"]["wraps"][key(c)]
    assert len(renewed["boxes"]) == len(pressed["boxes"]) + 1


def test_another_range_drops_the_width_plan(runs: dict[str, Any]) -> None:
    pressed, changed = runs["range"][2:]
    assert pressed["audit"]["plan"]["kind"] == "width"
    assert changed["audit"]["plan"] is None


def test_each_button_puts_its_own_kind_of_plan(runs: dict[str, Any]) -> None:
    """R-03: arrange → fit, rewrap → width, arrange → fit again (not kept), rewrap → width again."""
    shots = [runs["swap"][i] for i in (1, 3, 4, 5)]
    kinds = [shot["audit"]["plan"]["kind"] for shot in shots]
    assert kinds == ["fit", "width", "fit", "width"]
    assert [shot["audit"]["last"]["kind"] for shot in shots] == kinds
    assert shots[2]["audit"]["last"]["kept"] is False
    assert all(shot["audit"]["busy"] is False for shot in runs["swap"])  # no repository is left waiting


# --- T-07: a new size of the room (R-04) ------------------------------------------------------------------------------


def test_a_slight_new_height_keeps_the_width_plan_the_zoom_and_the_place(runs: dict[str, Any]) -> None:
    """R-04: 900→800 composes, lays out and measures nothing again; the zoom and the position stay."""
    pressed, lower = runs["slight"][3:]
    for k in ("composes", "routes", "measures", "plan", "s"):
        assert lower["audit"][k] == pressed["audit"][k], k
    assert lower["layouts"] == pressed["layouts"]
    assert lower["transform"] == pressed["transform"]
    assert _layout(lower) == _layout(pressed)


def test_a_new_width_chooses_the_width_again_at_the_zoom(runs: dict[str, Any]) -> None:
    """R-04: 1440→1200 wide: W = round((1200 − 16) ÷ s), the zoom stays, the selected Scope keeps its place."""
    pressed, narrower = runs["narrower"][3:]
    s = pressed["audit"]["s"]
    assert narrower["audit"]["plan"] == _plan_at(_width_at(s, 1184))
    assert narrower["audit"]["s"] == s
    assert narrower["moves"] == {}  # no moving after a new size
    _same_screen(narrower, pressed, room=1200)


def test_a_new_width_while_a_layout_waits_chooses_the_width_after_it(runs: dict[str, Any]) -> None:
    """R-04: the size settles while a repository waits for its layout; after it the width plan takes the new W."""
    pressed, paused, renewed, narrower, resumed = runs["waiting"][3:]
    s = pressed["audit"]["s"]
    assert renewed["audit"]["busy"] is True
    assert narrower["audit"]["busy"] is True
    assert narrower["audit"]["plan"] == pressed["audit"]["plan"]  # it waits
    assert resumed["audit"]["busy"] is False
    assert resumed["audit"]["plan"] == _plan_at(_width_at(s, 1184))
    assert resumed["audit"]["s"] == s
    assert paused["audit"]["plan"] == pressed["audit"]["plan"]
    _across(resumed, room=1200)  # R-07 (the new data was drawn in between: the height is not compared with the press)


# --- T-07: the moving (R-06) ------------------------------------------------------------------------------------------


def _moved(shot: dict[str, Any]) -> int:
    return sum(1 for t in shot["moves"].values() if t not in ("translate(0px, 0px)", "translate(-0px, -0px)"))


def test_the_frames_and_boxes_move_to_the_new_composition_in_200ms(runs: dict[str, Any]) -> None:
    _, _, selected, pressed, middle, end = runs["motion"]
    assert pressed["audit"]["animating"] is True and pressed["arranging"] is True
    assert _moved(pressed) > 0
    assert pressed["transform"] == selected["transform"]  # the camera starts where it was
    assert middle["audit"]["animating"] is True
    assert end["audit"]["animating"] is False and end["arranging"] is False
    assert end["moves"] == {} and end["opacity"] == {}
    assert _camera_of(end)[2] == selected["audit"]["s"]
    _same_screen(end, selected)


def test_reduced_motion_shows_the_end_of_the_rewrap_at_once(runs: dict[str, Any]) -> None:
    selected, pressed = runs["motion-reduced"][2:]
    assert pressed["audit"]["animating"] is False and pressed["arranging"] is False and pressed["moves"] == {}
    assert pressed["audit"]["s"] == selected["audit"]["s"]
    _same_screen(pressed, selected)
