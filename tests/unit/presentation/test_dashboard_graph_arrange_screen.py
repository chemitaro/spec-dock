"""The structure graph's "整えて収める" on the page (iss-00682 T-03), with the fake DOM of `tests/js/fake_dom.mjs`.

`tests/js/dashboard_graph_arrange_screen.mjs` draws `views/graph.js`, presses its tools, zooms, pans, changes the room's
size and the data, and returns `window.specdockArrangeAudit()` with the boxes' places after each step.
"""

from __future__ import annotations

import json
import subprocess
from typing import Any

import pytest

from tests.support.dashboard import node, snapshot
from tests.support.dashboard_graph import document
from tests.unit.presentation.test_dashboard_graph_command import FIVE, structure
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node

HARNESS = ROOT / "tests" / "js" / "dashboard_graph_arrange_screen.mjs"
CAMERA = ("zin", "zout", "z100", "wheel", "drag", "fit", "key0", "tap")


def _tall() -> dict[str, Any]:
    """Sixty single Issues, a chain of four and an Epic with three children: tall at the width seen at 100%."""
    singles = [node(n, "issue") for n in range(1, 61)]
    chain = [node(61, "issue"), *(node(n, "issue", blocked_by=(n - 1,)) for n in range(62, 65))]
    epic = [node(70, "epic"), *(node(n, "issue", parent=70) for n in range(71, 74))]
    return document(snapshot(*singles, *chain, *epic))


def _tiny() -> dict[str, Any]:
    return document(snapshot(node(1, "issue"), node(2, "issue"), node(3, "issue", blocked_by=(2,))))


def _camera(name: str) -> dict[str, Any]:
    steps: dict[str, dict[str, Any]] = {
        "zin": {"act": "zin"},
        "zout": {"act": "zout"},
        "z100": {"act": "z100"},
        "wheel": {"wheel": {"dy": 3}},
        "drag": {"drag": True},
        "fit": {"act": "fit"},
        "key0": {"key": "0"},
        "tap": {"tap": "iss-00005"},
    }
    return steps[name]


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, list[dict[str, Any]]]:
    tall = _tall()
    arrange = {"act": "arrange"}
    request: dict[str, Any] = {
        "doc": tall,
        "runs": [
            {"name": "press", "steps": [{"act": "fit"}, arrange, *(_camera(n) for n in CAMERA)]},
            {"name": "revision", "steps": [arrange, {"revision": "r2"}]},
            {"name": "height", "steps": [arrange, {"view": {"width": 1200, "height": 500}}]},
            {
                "name": "moved",
                "steps": [
                    arrange,
                    {"act": "zin"},
                    {"view": {"width": 1200, "height": 500}},
                    {"view": {"width": 1200, "height": 900}},
                ],
            },
            {
                "name": "back",
                "steps": [arrange, {"view": {"width": 1201, "height": 800}}, {"view": {"width": 1200, "height": 800}}],
            },
            # iss-00690 T-03: a height alone within 25% of the chosen one keeps the plan
            {"name": "slight", "steps": [arrange, {"view": {"width": 1200, "height": 740}}]},
            {"name": "slight-moved", "steps": [arrange, {"act": "zin"}, {"view": {"width": 1200, "height": 740}}]},
            {
                "name": "slight-series",
                "steps": [
                    arrange,
                    {"view": {"width": 1200, "height": 720}},
                    {"view": {"width": 1200, "height": 660}},
                    {"view": {"width": 1200, "height": 580}},
                ],
            },
            {
                "name": "slight-back",
                "steps": [arrange, {"view": {"width": 1200, "height": 740}}, {"view": {"width": 1200, "height": 800}}],
            },
            {"name": "range", "steps": [arrange, {"range": "all"}]},
            {"name": "mode", "steps": [arrange, {"act": "mode"}]},
            {"name": "focus", "steps": [arrange, {"focus": "epic-00070"}]},
            {
                "name": "tree",
                "doc": _tiny(),
                "saved": {"mode": "tree", "range": "now"},
                "steps": [arrange, {"act": "fit"}],
            },
            {"name": "tiny", "doc": _tiny(), "steps": [arrange, {"act": "fit"}]},
            {"name": "hidden", "steps": [{"hiddenView": True}, arrange]},
            {
                "name": "band",
                "doc": structure(),
                "orca": {"summary": FIVE},
                "view": {"width": 1800, "height": 420},
                "steps": [arrange, {"view": {"width": 520, "height": 900}}],
            },
        ],
    }
    for run in request["runs"]:  # T-03 looks at each step's end: the moving is shown at once (reduced motion)
        run["reduced"] = True
    request["runs"] += [
        # T-05: the moving (not reduced)
        {
            "name": "motion",
            "steps": [arrange, {"observe": True}, {"advance": 100, "frames": 1}, {"advance": 150, "frames": 1}],
        },
        {"name": "motion-reduced", "reduced": True, "steps": [arrange]},
        {"name": "interrupt", "steps": [arrange, {"act": "zin"}]},
        {"name": "interrupt-data", "steps": [arrange, {"revision": "r2"}]},
        {"name": "keyboard", "steps": [{"focusBox": "iss-00005"}, arrange]},
    ]
    path = tmp_path_factory.mktemp("arrange") / "request.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    result = subprocess.run(
        [_node(), str(HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=600, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)["runs"]


def test_a_press_chooses_a_width_with_one_routing_and_fits_larger(runs: dict[str, Any]) -> None:
    """R-02: at most 24 layouts, one routing, a chosen width; larger than fitting the layout as it is."""
    first, fitted, pressed = runs["press"][:3]
    assert first["audit"]["plan"] is None and first["audit"]["measures"] == 0
    a = pressed["audit"]
    assert a["plan"] is not None and a["plan"]["moved"] is False
    assert 0 < a["measures"] <= 24 and a["last"]["count"] == a["measures"]
    assert a["routes"] == fitted["audit"]["routes"] + 1
    assert a["layoutWidth"] == a["plan"]["width"] != 1184
    assert a["last"]["kept"] is False and a["last"]["same"] is False
    assert a["s"] > fitted["audit"]["s"]
    assert a["s"] == pytest.approx(a["fitScale"], rel=1e-9) and a["s"] <= 2
    assert pressed["boxes"] != fitted["boxes"]


@pytest.mark.parametrize("i", range(len(CAMERA)))
def test_zooming_panning_and_fitting_keep_the_arrangement(runs: dict[str, Any], i: int) -> None:
    """R-03: no search, no routing, the same places and wraps after every camera move."""
    pressed = runs["press"][2]
    after = runs["press"][3 + i]
    for key in ("routes", "measures", "wraps", "layoutWidth", "plan"):
        if key == "plan":
            assert after["audit"]["plan"]["width"] == pressed["audit"]["plan"]["width"], CAMERA[i]
        else:
            assert after["audit"][key] == pressed["audit"][key], (CAMERA[i], key)
    assert after["boxes"] == pressed["boxes"], CAMERA[i]


def test_fit_and_the_0_key_fit_at_most_at_100_percent(runs: dict[str, Any]) -> None:
    """R-01: 配置を変えずに収める (the button and 0) is the old fit; the tiny graph shows it at 100%, arranged at 200%."""
    arranged, fitted = runs["tiny"][1:]
    assert arranged["audit"]["s"] == 2
    assert fitted["audit"]["s"] == 1
    assert fitted["boxes"] == arranged["boxes"]
    key0 = runs["press"][3 + CAMERA.index("key0")]
    fit = runs["press"][3 + CAMERA.index("fit")]
    assert key0["audit"]["s"] == fit["audit"]["s"] <= 1


def test_new_data_keeps_the_chosen_width(runs: dict[str, Any]) -> None:
    """R-04: a new revision lays out at the chosen width, without a search, and keeps the camera."""
    pressed, renewed = runs["revision"][1:]
    assert renewed["audit"]["layoutWidth"] == pressed["audit"]["plan"]["width"]
    assert renewed["audit"]["measures"] == pressed["audit"]["measures"]
    assert renewed["audit"]["routes"] == pressed["audit"]["routes"] + 1
    assert renewed["boxes"] == pressed["boxes"] and renewed["transform"] == pressed["transform"]


def test_a_new_height_alone_chooses_again_and_fits(runs: dict[str, Any]) -> None:
    """R-04: the height alone chooses again; not moved since the press, the graph is fitted again."""
    pressed, lower = runs["height"][1:]
    assert lower["audit"]["measures"] > pressed["audit"]["measures"]
    assert lower["audit"]["plan"] is not None
    assert lower["audit"]["s"] == pytest.approx(lower["audit"]["fitScale"], rel=1e-9)


def _same_plan(shot: dict[str, Any], pressed: dict[str, Any]) -> None:
    for key in ("measures", "routes", "wraps", "layoutWidth"):
        assert shot["audit"][key] == pressed["audit"][key], key
    assert shot["audit"]["plan"] == pressed["audit"]["plan"]
    assert shot["boxes"] == pressed["boxes"]


def test_a_slight_new_height_keeps_the_plan_and_fits_again(runs: dict[str, Any]) -> None:
    """iss-00690 R-02: 800→740 does not search, route or lay out; the whole graph is fitted in the new room."""
    pressed, lower = runs["slight"][1:]
    _same_plan(lower, pressed)
    assert lower["audit"]["view"] != pressed["audit"]["view"]
    assert lower["audit"]["s"] == pytest.approx(lower["audit"]["fitScale"], rel=1e-9)
    assert lower["audit"]["s"] <= 2


def test_a_slight_new_height_after_a_zoom_keeps_the_camera(runs: dict[str, Any]) -> None:
    """iss-00690 R-02: zoomed after the press, 800→740 keeps the zoom and the position."""
    pressed, zoomed, lower = runs["slight-moved"][1:]
    assert zoomed["audit"]["plan"]["moved"] is True
    assert lower["audit"]["measures"] == pressed["audit"]["measures"]
    assert lower["audit"]["routes"] == zoomed["audit"]["routes"]
    assert lower["audit"]["s"] == zoomed["audit"]["s"] and lower["transform"] == zoomed["transform"]
    assert lower["audit"]["plan"]["moved"] is True


def test_slight_heights_in_a_row_choose_again_past_a_quarter_of_the_chosen_one(runs: dict[str, Any]) -> None:
    """iss-00690 R-02: seen 784→704→644→564 (10%, 18%, 28% from the chosen height): the third chooses again."""
    pressed, first, second, third = runs["slight-series"][1:]
    _same_plan(first, pressed)
    _same_plan(second, pressed)
    assert third["audit"]["measures"] > pressed["audit"]["measures"]
    assert third["audit"]["s"] == pytest.approx(third["audit"]["fitScale"], rel=1e-9)


def test_a_slight_height_and_back_fit_the_room_each_time(runs: dict[str, Any]) -> None:
    """iss-00690 R-02: 800→740→800 keeps the plan both ways and fits the room each time."""
    pressed, lower, back = runs["slight-back"][1:]
    for shot in (lower, back):
        _same_plan(shot, pressed)
        assert shot["audit"]["s"] == pytest.approx(shot["audit"]["fitScale"], rel=1e-9)
    assert back["audit"]["s"] == pytest.approx(pressed["audit"]["s"], rel=1e-9)
    assert back["transform"] == pressed["transform"]


def test_a_moved_camera_keeps_its_zoom_through_two_new_sizes(runs: dict[str, Any]) -> None:
    """R-04: zoomed after the press, every later new size keeps the zoom and chooses again."""
    _, _, zoomed, first, second = runs["moved"]
    assert zoomed["audit"]["plan"]["moved"] is True
    for shot, before in ((first, zoomed), (second, first)):
        assert shot["audit"]["measures"] > before["audit"]["measures"]
        assert shot["audit"]["s"] == zoomed["audit"]["s"]
        assert shot["audit"]["plan"]["moved"] is True


def test_coming_back_to_the_first_size_chooses_again(runs: dict[str, Any]) -> None:
    """R-04 (review round 1): a size change that kept the wraps still records the new size."""
    pressed, wider, back = runs["back"][1:]
    assert wider["audit"]["measures"] > pressed["audit"]["measures"]
    assert back["audit"]["measures"] > wider["audit"]["measures"]


@pytest.mark.parametrize("name", ["range", "mode", "focus"])
def test_another_range_mode_or_focus_drops_the_width(runs: dict[str, Any], name: str) -> None:
    """R-04: the chosen width belongs to its range, mode and focus; the default width comes back."""
    pressed, changed = runs[name][1:]
    assert pressed["audit"]["plan"] is not None
    assert changed["audit"]["plan"] is None
    assert changed["audit"]["measures"] == pressed["audit"]["measures"]
    if name != "mode":
        assert changed["audit"]["layoutWidth"] == 1184


def test_the_tree_is_fitted_at_200_percent_without_a_search(runs: dict[str, Any]) -> None:
    """R-07: no search, no routing, no width; at most 200%."""
    first, arranged, fitted = runs["tree"]
    assert arranged["audit"]["measures"] == 0 and arranged["audit"]["routes"] == first["audit"]["routes"]
    assert arranged["audit"]["plan"] is None
    assert arranged["audit"]["s"] == 2 and fitted["audit"]["s"] == 1
    assert arranged["boxes"] == first["boxes"]


def test_a_hidden_graph_does_nothing(runs: dict[str, Any]) -> None:
    """F-02."""
    first, _, pressed = runs["hidden"]
    assert pressed["audit"]["measures"] == 0 and pressed["audit"]["plan"] is None
    assert pressed["audit"]["routes"] == first["audit"]["routes"]


def test_with_the_band_a_narrower_room_can_choose_a_narrower_width(runs: dict[str, Any]) -> None:
    """R-02 (review round 1 P1): the search measures the band's own row, not the layout's width it was drawn with."""
    first, wide, narrow = runs["band"]
    assert first["audit"]["shown"]["top"] < 0  # the band is there
    assert narrow["audit"]["plan"]["width"] < wide["audit"]["shown"]["width"]
    assert narrow["audit"]["plan"]["width"] < wide["audit"]["plan"]["width"]


# --- T-05: the moving of a new arrangement (R-06, F-01, F-03) ------------------------------------------------------


def _moved(shot: dict[str, Any]) -> int:
    return sum(1 for t in shot["moves"].values() if t not in ("translate(0px, 0px)", "translate(-0px, -0px)"))


def test_the_boxes_move_from_their_old_places_and_settle_in_200ms(runs: dict[str, Any]) -> None:
    """R-06: translated from the old places, the lines hidden, then nothing left after 200ms and the whole graph fitted."""
    first, pressed, observed, middle, end = runs["motion"]
    assert pressed["audit"]["animating"] is True and pressed["arranging"] is True
    assert _moved(pressed) > 0
    assert pressed["transform"] == first["transform"]  # the camera starts where it was
    assert middle["audit"]["animating"] is True and middle["moves"] != pressed["moves"]
    assert end["audit"]["animating"] is False and end["arranging"] is False
    assert end["moves"] == {} and end["opacity"] == {}
    assert end["audit"]["s"] == pytest.approx(end["audit"]["fitScale"], rel=1e-9)
    # the marks' measuring waits while the boxes move (no layout from it)
    assert observed["audit"]["routes"] == pressed["audit"]["routes"] == end["audit"]["routes"]
    assert end["boxes"] == pressed["boxes"]


def test_reduced_motion_shows_the_end_at_once(runs: dict[str, Any]) -> None:
    """R-06: with prefers-reduced-motion the press ends in its final state."""
    pressed = runs["motion-reduced"][1]
    assert pressed["audit"]["animating"] is False and pressed["arranging"] is False and pressed["moves"] == {}
    assert pressed["audit"]["s"] == pytest.approx(pressed["audit"]["fitScale"], rel=1e-9)


@pytest.mark.parametrize("name", ["interrupt", "interrupt-data"])
def test_a_zoom_or_new_data_ends_the_moving_first(runs: dict[str, Any], name: str) -> None:
    """F-01, F-03: the moving jumps to its end before the zoom or the drawing."""
    pressed, after = runs[name][1:]
    assert pressed["audit"]["animating"] is True
    assert after["audit"]["animating"] is False and after["arranging"] is False and after["moves"] == {}
    if name == "interrupt":
        assert after["audit"]["s"] == pytest.approx(min(2, pressed["audit"]["fitScale"] * 1.25), rel=1e-9)


def test_the_keyboard_focus_stays_on_the_same_scope(runs: dict[str, Any]) -> None:
    """R-06: the box drawn again for the focused Scope takes the focus."""
    focused, pressed = runs["keyboard"][1:]
    assert focused["focused"] == "iss-00005"
    assert pressed["focused"] == "iss-00005"


def test_the_moving_holds_back_the_marks_measuring() -> None:
    """R-06: checkRows and the marks' resize observer do nothing while the boxes move."""
    source = (ASSETS / "views" / "graph.js").read_text(encoding="utf-8")
    assert "if (!V.el || !V.EG || !V.data || !V.ctx || V.anim) return;" in source
    assert "if (V.rowsRaf || V.anim) return;" in source
