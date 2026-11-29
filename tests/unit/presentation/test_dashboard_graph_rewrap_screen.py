"""The structure graph's "今の幅と倍率に合わせて並べ直す" on the page (iss-00692 T-02 to T-05), with the fake DOM.

`tests/js/dashboard_graph_arrange_screen.mjs` draws `views/graph.js`, presses its tools ({act: "rewrap"} is the new
button), zooms, pans, changes the room's size and the data, and returns `window.specdockArrangeAudit()` with the boxes'
places after each step. The room is 1200 × 800, so the width seen at 100% is 1184.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
from typing import Any

import pytest

from tests.unit.presentation.test_dashboard_graph_arrange_screen import CAMERA, HARNESS, _camera, _tall, _tiny
from tests.unit.presentation.test_dashboard_graph_command import structure
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, _node

SEEN = 1184
ANCHOR = "iss-00005"
ARRANGE = {"act": "arrange"}
REWRAP = {"act": "rewrap"}
SELECT = {"tap": ANCHOR}


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, list[dict[str, Any]]]:
    request: dict[str, Any] = {
        "doc": _tall(),
        "runs": [
            # T-02 (R-01)
            {"name": "plain", "steps": [{"act": "z100"}, REWRAP]},
            # "整えて収める" fits this structure's height in the room (its width is the seen one at 75%): the rewrap's
            # width, seen ÷ zoom, wraps otherwise
            {"name": "arranged", "doc": structure(), "steps": [ARRANGE, SELECT, REWRAP]},
            # the tall graph's arrangement fills the width: the rewrap's width wraps the same, nothing is drawn again
            {"name": "arranged-same", "steps": [ARRANGE, SELECT, REWRAP]},
            {"name": "zout", "steps": [ARRANGE, SELECT, {"act": "zout"}, REWRAP]},
            {"name": "zin", "steps": [{"act": "z100"}, {"act": "zin"}, REWRAP]},
            # R-07: at 156% the graph is 892 × 1.5625 = 1394 wide, wider than the width seen (1184): left at 8
            {"name": "wide", "steps": [{"act": "z100"}, {"act": "zin"}, {"act": "zin"}, SELECT, REWRAP]},
            {"name": "tree", "doc": _tiny(), "saved": {"mode": "tree", "range": "now"}, "steps": [REWRAP]},
            {"name": "tiny-room", "view": {"width": 1200, "height": 60}, "steps": [REWRAP]},
            {"name": "hidden", "steps": [ARRANGE, {"hiddenView": True}, REWRAP]},
            # T-03 (R-03)
            {"name": "camera", "steps": [ARRANGE, REWRAP, *(_camera(n) for n in CAMERA)]},
            {"name": "revision", "steps": [ARRANGE, REWRAP, {"revision": "r2"}]},
            {"name": "range", "steps": [ARRANGE, REWRAP, {"range": "all"}]},
            {"name": "swap", "steps": [ARRANGE, REWRAP, ARRANGE, REWRAP]},
            # T-04 (R-04)
            {"name": "slight", "steps": [ARRANGE, SELECT, REWRAP, {"view": {"width": 1200, "height": 740}}]},
            {"name": "narrower", "steps": [ARRANGE, SELECT, REWRAP, {"view": {"width": 900, "height": 800}}]},
            {"name": "lower", "steps": [ARRANGE, SELECT, REWRAP, {"view": {"width": 1200, "height": 500}}]},
        ],
    }
    for run in request["runs"]:  # each step's end: the moving is shown at once (reduced motion)
        run["reduced"] = True
    request["runs"] += [
        # T-05 (R-06): the moving (not reduced); the arrangement's own moving ends when the rewrap is pressed
        {
            "name": "motion",
            "doc": structure(),
            "steps": [ARRANGE, SELECT, REWRAP, {"advance": 100, "frames": 1}, {"advance": 150, "frames": 1}],
        },
        {"name": "motion-reduced", "doc": structure(), "reduced": True, "steps": [ARRANGE, SELECT, REWRAP]},
    ]
    path = tmp_path_factory.mktemp("rewrap") / "request.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    result = subprocess.run(
        [_node(), str(HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=600, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)["runs"]


def _camera_of(shot: dict[str, Any]) -> tuple[float, float, float]:
    m = re.fullmatch(r"translate\((-?[\d.e+-]+)px, (-?[\d.e+-]+)px\) scale\(([\d.e+-]+)\)", shot["transform"])
    assert m, shot["transform"]
    return float(m.group(1)), float(m.group(2)), float(m.group(3))


def _screen(shot: dict[str, Any], box: str = ANCHOR) -> tuple[float, float]:
    """The middle of a box on the screen."""
    tx, ty, s = _camera_of(shot)
    x, y, w, h = (float(v) for v in re.findall(r"(-?[\d.]+)px", shot["boxes"][box]))
    return tx + s * (x + w / 2), ty + s * (y + h / 2)


def _width_at(s: float, seen: int = SEEN) -> int:
    """max(1, Math.round(seen ÷ s)) as the page rounds (half up, not Python's half to even)."""
    return max(1, math.floor(seen / s + 0.5))


def _across(shot: dict[str, Any], room: int = 1200) -> None:
    """iss-00692 R-07 (T-10): the width camera across. The whole graph (shown(), its left edge at x 0) fits the room's
    width centred as fitCamera does, or, wider than the width seen, starts at the left margin 8."""
    tx, _, s = _camera_of(shot)
    w = shot["audit"]["shown"]["width"] * s
    if w <= room - 16:
        assert tx >= 8 - 1 and tx + w <= room - 8 + 1, (tx, w, room)
        assert tx == pytest.approx((room - w) / 2, abs=1e-6)
    else:
        assert tx == pytest.approx(8, abs=1), (tx, w, room)


def _same_screen(a: dict[str, Any], b: dict[str, Any], room: int = 1200) -> None:
    """R-07: after a rewrap the selected Scope keeps its height on the screen; across, the width camera."""
    (_, ay), (_, by) = _screen(a), _screen(b)
    assert abs(ay - by) <= 1, (ay, by)
    _across(a, room)


def _same_height(a: dict[str, Any], b: dict[str, Any], room: int = 1200) -> None:
    """R-07: without an anchor (the same wraps) the height of the camera stays; across, the width camera."""
    assert _camera_of(a)[1] == pytest.approx(_camera_of(b)[1], abs=1e-6)
    assert _camera_of(a)[2] == _camera_of(b)[2]
    _across(a, room)


# --- T-02: the press (R-01, F-01, F-02) ------------------------------------------------------------------------------


def test_at_100_percent_without_a_plan_the_press_keeps_the_first_layout(runs: dict[str, Any]) -> None:
    """R-01: the width is the one seen, the wraps are the first ones, no routing, the camera stays."""
    first, at100, pressed = runs["plain"]
    assert first["audit"]["plan"] is None and at100["audit"]["s"] == 1
    a = pressed["audit"]
    assert a["plan"] == {"kind": "width", "width": SEEN, "moved": True}
    assert a["last"]["kind"] == "width" and a["last"]["same"] is True and a["last"]["width"] == SEEN
    assert a["layoutWidth"] == SEEN
    assert a["wraps"] == first["audit"]["wraps"]
    assert a["routes"] == at100["audit"]["routes"] and a["measures"] == at100["audit"]["measures"] + 1
    assert pressed["boxes"] == at100["boxes"]
    _same_height(pressed, at100)


def test_after_arranging_the_press_wraps_at_the_seen_width_over_the_zoom(runs: dict[str, Any]) -> None:
    """R-01: W = round(seenWidth ÷ s), the zoom stays, the layout takes W, the selected Scope keeps its place."""
    _, arranged, selected, pressed = runs["arranged"]
    s = selected["audit"]["s"]
    assert arranged["audit"]["plan"]["kind"] == "fit" and s != 1
    a = pressed["audit"]
    assert a["plan"] == {"kind": "width", "width": _width_at(s), "moved": True}
    assert a["s"] == s
    assert a["layoutWidth"] == _width_at(s)
    assert a["last"]["kind"] == "width" and a["last"]["same"] is False
    assert a["routes"] == selected["audit"]["routes"] + 1
    assert pressed["boxes"] != selected["boxes"]
    _same_screen(pressed, selected)


def test_after_arranging_to_the_width_the_same_wraps_draw_nothing_again(runs: dict[str, Any]) -> None:
    """R-01: the wraps at round(seenWidth ÷ s) are the arranged ones: the plan takes the width, nothing else moves."""
    _, _, selected, pressed = runs["arranged-same"]
    s = selected["audit"]["s"]
    a = pressed["audit"]
    assert a["plan"] == {"kind": "width", "width": _width_at(s), "moved": True}
    assert a["last"]["same"] is True
    assert a["wraps"] == selected["audit"]["wraps"] and a["routes"] == selected["audit"]["routes"]
    assert pressed["boxes"] == selected["boxes"]
    _same_height(pressed, selected)


@pytest.mark.parametrize("name", ["zout", "zin"])
def test_after_a_zoom_the_press_uses_that_zoom(runs: dict[str, Any], name: str) -> None:
    """R-01: zoomed out after arranging, or zoomed in at 100% without a plan, the width is the one of that zoom."""
    before, pressed = runs[name][-2:]
    s = before["audit"]["s"]
    assert pressed["audit"]["s"] == s
    assert pressed["audit"]["plan"]["width"] == pressed["audit"]["layoutWidth"] == _width_at(s)
    if name == "zout":
        _same_screen(pressed, before)
    else:  # no Scope selected: the one nearest the middle keeps its height; across, the width camera
        _across(pressed)


def test_a_graph_wider_than_the_room_starts_at_the_left_margin(runs: dict[str, Any]) -> None:
    """R-07 (T-10): wider than the width seen, the left edge is at 8; the selected Scope keeps its height."""
    before, pressed = runs["wide"][-2:]
    a = pressed["audit"]
    assert a["shown"]["width"] * a["s"] > SEEN
    assert _camera_of(pressed)[0] == pytest.approx(8, abs=1)
    _same_screen(pressed, before)


def test_the_tree_has_the_button_disabled_and_a_press_changes_nothing(runs: dict[str, Any]) -> None:
    """R-01: the tree uses no width."""
    first, pressed = runs["tree"]
    assert re.search(r'<button [^>]*data-act="rewrap"[^>]*disabled', first["tools"])
    assert pressed["audit"]["plan"] is None and pressed["audit"]["last"] is None
    assert pressed["audit"]["measures"] == first["audit"]["measures"]
    assert pressed["audit"]["routes"] == first["audit"]["routes"]
    assert pressed["boxes"] == first["boxes"] and pressed["transform"] == first["transform"]


@pytest.mark.parametrize("name", ["tiny-room", "hidden"])
def test_a_too_small_room_or_a_hidden_view_does_nothing(runs: dict[str, Any], name: str) -> None:
    """F-01: a room of no height; F-02: the view is hidden. The plan, the camera and the counts stay."""
    before, pressed = runs[name][-2:]
    if name == "tiny-room":
        assert pressed["audit"]["view"]["height"] <= 0
    for key in ("plan", "last", "measures", "routes", "s", "wraps"):
        assert pressed["audit"][key] == before["audit"][key], key
    assert pressed["transform"] == before["transform"] and pressed["boxes"] == before["boxes"]


# --- T-03: the chosen width stays (R-03) -----------------------------------------------------------------------------


@pytest.mark.parametrize("i", range(len(CAMERA)))
def test_zooming_panning_and_fitting_keep_the_width_plan(runs: dict[str, Any], i: int) -> None:
    pressed = runs["camera"][2]
    after = runs["camera"][3 + i]
    assert pressed["audit"]["plan"]["kind"] == "width"
    assert after["audit"]["plan"]["kind"] == "width", CAMERA[i]
    assert after["audit"]["plan"]["width"] == pressed["audit"]["plan"]["width"], CAMERA[i]
    for key in ("routes", "measures", "wraps", "layoutWidth"):
        assert after["audit"][key] == pressed["audit"][key], (CAMERA[i], key)
    assert after["boxes"] == pressed["boxes"], CAMERA[i]


def test_new_data_keeps_the_width_plan(runs: dict[str, Any]) -> None:
    """As the fit plan's test_new_data_keeps_the_chosen_width: laid out at the plan's width, one routing for the data."""
    pressed, renewed = runs["revision"][2:]
    assert renewed["audit"]["plan"] == pressed["audit"]["plan"]
    assert renewed["audit"]["layoutWidth"] == pressed["audit"]["plan"]["width"]
    assert renewed["audit"]["measures"] == pressed["audit"]["measures"]
    assert renewed["audit"]["routes"] == pressed["audit"]["routes"] + 1
    assert renewed["boxes"] == pressed["boxes"] and renewed["transform"] == pressed["transform"]


def test_another_range_drops_the_width_plan(runs: dict[str, Any]) -> None:
    pressed, changed = runs["range"][2:]
    assert pressed["audit"]["plan"]["kind"] == "width"
    assert changed["audit"]["plan"] is None
    assert changed["audit"]["layoutWidth"] == SEEN


def test_each_button_puts_its_own_kind_of_plan(runs: dict[str, Any]) -> None:
    """R-03: arrange → fit, rewrap → width, arrange → fit again, rewrap → width again."""
    kinds = [shot["audit"]["plan"]["kind"] for shot in runs["swap"][1:]]
    assert kinds == ["fit", "width", "fit", "width"]
    assert [shot["audit"]["last"]["kind"] for shot in runs["swap"][1:]] == kinds


# --- T-04: a new size of the room (R-04) ------------------------------------------------------------------------------


def test_a_slight_new_height_keeps_the_width_plan_the_zoom_and_the_place(runs: dict[str, Any]) -> None:
    """R-04: 800→740 does not measure or route; the zoom and the position stay."""
    pressed, lower = runs["slight"][3:]
    for key in ("measures", "routes", "wraps", "layoutWidth", "plan", "s"):
        assert lower["audit"][key] == pressed["audit"][key], key
    assert lower["transform"] == pressed["transform"] and lower["boxes"] == pressed["boxes"]


def test_a_new_width_chooses_the_width_again_at_the_zoom(runs: dict[str, Any]) -> None:
    """R-04: 1200→900 wide: W = round((900 − 16) ÷ s), the zoom stays, the selected Scope keeps its place."""
    pressed, narrower = runs["narrower"][3:]
    s = pressed["audit"]["s"]
    a = narrower["audit"]
    assert a["plan"] == {"kind": "width", "width": _width_at(s, 884), "moved": True}
    assert a["s"] == s and a["layoutWidth"] == _width_at(s, 884)
    assert a["routes"] == pressed["audit"]["routes"] + 1
    assert narrower["moves"] == {}  # no moving after a new size
    _same_screen(narrower, pressed, room=900)


def test_a_new_height_past_a_quarter_chooses_again_at_the_zoom(runs: dict[str, Any]) -> None:
    """R-04: 800→500: chosen again from the same width and zoom; the zoom and the place stay."""
    pressed, lower = runs["lower"][3:]
    s = pressed["audit"]["s"]
    assert lower["audit"]["plan"]["kind"] == "width" and lower["audit"]["plan"]["width"] == _width_at(s)
    assert lower["audit"]["s"] == s
    assert lower["audit"]["measures"] == pressed["audit"]["measures"] + 1
    assert lower["boxes"] == pressed["boxes"] and lower["transform"] == pressed["transform"]


# --- T-05: the moving (R-06) ------------------------------------------------------------------------------------------


def _moved(shot: dict[str, Any]) -> int:
    return sum(1 for t in shot["moves"].values() if t not in ("translate(0px, 0px)", "translate(-0px, -0px)"))


def test_the_boxes_move_to_the_new_wraps_in_200ms(runs: dict[str, Any]) -> None:
    _, _, selected, pressed, middle, end = runs["motion"]
    assert pressed["audit"]["animating"] is True and pressed["arranging"] is True
    assert _moved(pressed) > 0
    assert pressed["transform"] == selected["transform"]  # the camera starts where it was
    assert middle["audit"]["animating"] is True
    assert end["audit"]["animating"] is False and end["arranging"] is False
    assert end["moves"] == {} and end["opacity"] == {}
    assert end["audit"]["s"] == selected["audit"]["s"]
    _same_screen(end, selected)  # the moving ends at the width camera


def test_reduced_motion_shows_the_end_of_the_rewrap_at_once(runs: dict[str, Any]) -> None:
    selected, pressed = runs["motion-reduced"][2:]
    assert pressed["audit"]["animating"] is False and pressed["arranging"] is False and pressed["moves"] == {}
    assert pressed["audit"]["s"] == selected["audit"]["s"]
    _same_screen(pressed, selected)
