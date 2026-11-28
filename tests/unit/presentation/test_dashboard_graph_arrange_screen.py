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
    request = {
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
