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

HARNESS = ROOT / "tests" / "js" / "dashboard_allgraph_arrange_screen.mjs"
TITLES = {
    "all": "見せる範囲：全体（終わったものも、片付けの候補も出す）",
    "now": "見せる範囲：いま（開いている親の中の終わったものを灰色で出し、片付けの候補は畳む）",
    "next": "見せる範囲：これから（着手できる・作業中・止められている・不明だけを出す）",
}
LABELS = {"all": "全体", "now": "いま", "next": "これから"}
ICONS = {"all": "layers", "now": "clock", "next": "ahead"}
CAMERA = ("zin", "zout", "z100", "wheel", "drag", "fit", "key0", "tap")
KIDS = ("a", "b", "c")
ARRANGE = {"act": "arrange"}


def _icon(name: str) -> str:
    source = (ASSETS / "core" / "ui.js").read_text(encoding="utf-8")
    found = re.search(rf"^\s*{name}: '([^']+)'", source, re.M)
    assert found, name
    return found.group(1)


def _range_group(tools: str) -> str:
    found = re.search(
        r'<span class="tool-group tools-pc" role="group" aria-label="見せる範囲">(.*?)</span>(?=<span class="tool-group|<button|$)',
        tools,
    )
    assert found, tools
    return found.group(1)


def _range_buttons(tools: str) -> dict[str, dict[str, str]]:
    out = {}
    for tag, body in re.findall(r'(<button [^>]*data-act="range"[^>]*>)(.*?)</button>', _range_group(tools)):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        out[attrs["data-range"]] = {**attrs, "body": body}
    return out


def _words(html: str) -> str:
    """The text of an HTML fragment without its tags (a button's words)."""
    return re.sub(r"<[^>]+>", "", html).strip()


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
    small_repos, small_docs = _family(5)  # This size still exercises the fallback with the combined search.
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
        # iss-00690 T-04: a height alone within 25% of the chosen one keeps the plan
        {"name": "slight", **fam, "steps": [ARRANGE, {"view": {"width": 1440, "height": 800}}]},
        {"name": "slight-moved", **fam, "steps": [ARRANGE, {"act": "zin"}, {"view": {"width": 1440, "height": 800}}]},
        {
            "name": "slight-series",
            **fam,
            "steps": [
                ARRANGE,
                {"view": {"width": 1440, "height": 800}},
                {"view": {"width": 1440, "height": 720}},
                {"view": {"width": 1440, "height": 640}},
            ],
        },
        {
            "name": "slight-back",
            **fam,
            "steps": [ARRANGE, {"view": {"width": 1440, "height": 800}}, {"view": {"width": 1440, "height": 900}}],
        },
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
    # iss-00693 T-05: the routings kept by contents and wraps
    same_a = {"revision": {key("a"): docs[key("a")] | {"revision": "r2"}}}
    runs += [
        {"name": "reuse", **fam, "steps": [ARRANGE, {"act": "rewrap"}, ARRANGE]},
        {"name": "reuse-range", **fam, "steps": [ARRANGE, {"range": "all"}, {"range": "next"}, ARRANGE]},
        {"name": "reuse-width", **fam, "steps": [{"view": {"width": 1430, "height": 900}}]},
        {"name": "reuse-data", **fam, "steps": [ARRANGE, {"range": "all"}, {"range": "next"}, same_a, ARRANGE]},
    ]
    # iss-00693 T-06, T-07: the routings on (fake) workers
    answer: dict[str, Any] = {"answer": {}}
    renew_a = {"revision": {key("a"): renewed[key("a")] | {"revision": "r2"}}}
    wk = {"worker": True, **fam}
    runs += [
        {"name": "w-press", **wk, "steps": [ARRANGE, answer]},
        {
            "name": "w-fail",
            **wk,
            "steps": [
                ARRANGE,
                {"answer": {"count": 1, "mode": "fail"}},
                {"answer": {"count": 1, "mode": "error"}},
                {"answer": {"count": 1, "mode": "shape"}},
                {"sleep": 300},  # D-09: the broken worker is made again after 250 ms
            ],
        },
        {"name": "w-range", **wk, "steps": [ARRANGE, {"range": "all"}, answer]},
        {"name": "w-data", **wk, "steps": [ARRANGE, renew_a, answer, answer]},
        {"name": "w-again", **wk, "steps": [ARRANGE, ARRANGE, answer]},
        {"name": "w-stale", **wk, "steps": [ARRANGE, {"range": "all"}, ARRANGE, {"answer": {"count": 3}}, answer]},
        {"name": "w-rewrap", **wk, "steps": [ARRANGE, {"act": "rewrap"}, answer]},
        {"name": "w-leave", **wk, "steps": [ARRANGE, {"remount": True}, answer]},
        {"name": "w-hide", **wk, "steps": [ARRANGE, {"hiddenView": True}, answer, {"hiddenView": False}]},
        {"name": "w-zoom", **wk, "steps": [ARRANGE, {"act": "zin"}, {"drag": True}, answer]},
        {"name": "w-resize", **wk, "steps": [ARRANGE, {"view": {"width": 1200, "height": 900}}, answer, answer]},
        {
            "name": "w-resize-plan",
            **wk,
            "steps": [
                ARRANGE,
                answer,
                {"act": "rewrap"},
                {"view": {"width": 1440, "height": 500}},
                ARRANGE,
                {"view": {"width": 1300, "height": 500}},
                answer,
                answer,
            ],
        },
    ]
    # iss-00693 T-08: the press made ahead
    idle = {"idle": True}
    runs += [
        {"name": "p-ready", **wk, "steps": [idle, answer, ARRANGE]},
        {"name": "p-data", **wk, "steps": [idle, answer, renew_a, ARRANGE]},
        {"name": "p-range", **wk, "steps": [idle, answer, {"range": "all"}, ARRANGE]},
        {"name": "p-parent", **wk, "steps": [idle, answer, {"reparent": [key("c"), None]}, ARRANGE]},
        {
            "name": "p-height",
            **wk,
            "steps": [
                idle,
                answer,
                {"view": {"width": 1440, "height": 800}},
                idle,
                answer,
                {"view": {"width": 1440, "height": 900}},
                idle,
                ARRANGE,
            ],
        },
        {"name": "p-share", **wk, "steps": [idle, ARRANGE, answer]},
    ]
    # iss-00693 T-11, T-12 (D-08): the press goes on with the inputs of now until it is drawn or cancelled
    ck = {"clock": True, **wk}

    def data(rev: str) -> dict[str, Any]:
        return {"revision": {key("a"): renewed[key("a")] | {"revision": rev}}}

    def size(w: int, h: int) -> dict[str, Any]:
        return {"width": w, "height": h}

    settle = {"settleResize": True}
    runs += [
        {"name": "i-early", **ck, "steps": [ARRANGE, {"resize": size(1440, 830)}, answer, settle, answer]},
        {
            "name": "i-drag",
            **ck,
            "steps": [
                ARRANGE,
                {"resize": size(1400, 900)},
                {"resize": size(1300, 900)},
                answer,
                {"resize": size(1200, 900)},
                settle,
                answer,
                answer,
            ],
        },
        {"name": "i-data", **ck, "steps": [ARRANGE, data("r2"), answer, answer]},
        {"name": "i-data-settled", **ck, "steps": [{"view": size(1300, 900)}, ARRANGE, data("r2"), answer, answer]},
        {
            "name": "i-mismatch",
            **ck,
            "steps": [{"view": size(1440, 880)}, ARRANGE, {"room": size(1440, 820)}, answer, answer],
        },
        {"name": "i-busy", **ck, "hold": True, "steps": [ARRANGE, {"release": True}, answer, answer]},
        {
            "name": "i-busy-settled",
            **ck,
            "hold": True,
            "steps": [{"view": size(1300, 900)}, ARRANGE, {"release": True}, answer, answer],
        },
        {
            "name": "i-busy-layout",
            **ck,
            "steps": [{"pauseLayouts": True}, data("r2"), ARRANGE, {"resumeLayouts": True}, answer, answer],
        },
        {"name": "c-cap", **ck, "steps": [ARRANGE, data("r2"), data("r3"), data("r4"), answer, answer]},
        {"name": "c-range", **ck, "steps": [ARRANGE, data("r2"), {"range": "all"}, answer]},
        {"name": "c-press", **ck, "steps": [ARRANGE, data("r2"), ARRANGE, answer, answer]},
        {"name": "c-rewrap", **ck, "steps": [ARRANGE, data("r2"), {"act": "rewrap"}, answer]},
        {"name": "c-leave", **ck, "steps": [ARRANGE, data("r2"), {"remount": True}, answer]},
        {
            "name": "c-settling-range",
            **ck,
            "steps": [ARRANGE, {"resize": size(1300, 900)}, {"range": "all"}, settle, answer],
        },
    ]
    for run in runs:  # T-03 looks at each step's end: the moving is shown at once (reduced motion)
        run["reduced"] = True
    renew = {"revision": {key("a"): renewed[key("a")] | {"revision": "r2"}}}
    runs += [  # T-05: the moving (not reduced)
        {
            "name": "motion",
            "frozenClock": True,
            **fam,
            "steps": [ARRANGE, {"observe": True}, {"advance": 100, "frames": 1}, {"advance": 150, "frames": 1}],
        },
        {"name": "motion-reduced", **fam, "reduced": True, "steps": [ARRANGE]},
        {"name": "interrupt-zoom", **fam, "steps": [ARRANGE, {"act": "zin"}]},
        {"name": "interrupt-data", **fam, "steps": [ARRANGE, renew]},
        {"name": "interrupt-again", **fam, "steps": [ARRANGE, ARRANGE]},
        {"name": "interrupt-leave", **fam, "steps": [ARRANGE, {"remount": True}, {"advance": 300, "frames": 3}]},
        {"name": "keyboard", **fam, "steps": [{"focusBox": [key("b"), "iss-00007"]}, ARRANGE]},
    ]
    large = {
        "repos": [_repo("large")],
        "docs": {key("large"): doc_of("large", *(node(i, "issue") for i in range(1, 201)))},
    }
    runs.extend([
        {"name": "large", **large, "worker": True, "steps": [{"answer": {}}, {"act": "fit"}]},
        {"name": "large-sync", **large, "steps": []},
        {"name": "large-back", **large, "worker": True, "steps": [{"answer": {}}, {"remount": True}]},
        {"name": "large-left", **large, "worker": True, "steps": [{"remount": True}, {"answer": {}}]},
        {"name": "large-failure", **large, "worker": True, "steps": [{"answer": {"mode": "fail"}}]},
    ])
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
    """R-01: 整えて収める, then the icon that fits as it is composed, in one tool-group; the view's label names 0.
    iss-00685 R-01, R-03 (T-06): both are icons without words, then the ranges as the structure graph's."""
    first = runs["press"][0]
    pair = re.search(
        r'</span><span class="tool-group">(<button [^>]*data-act="arrange"[^>]*>)(.*?)</button>'
        r'(<button [^>]*data-act="rewrap"[^>]*>)(.*?)</button>'
        r'(<button [^>]*data-act="fit"[^>]*>)(.*?)</button></span><span class="tool-group tools-pc" role="group" aria-label="見せる範囲">',
        first["tools"],
    )
    assert pair, first["tools"]
    assert 'class="tool is-icon"' in pair.group(1) and "disabled" not in pair.group(1)
    assert 'title="配置を整えて画面に収める"' in pair.group(
        1
    ) and 'aria-label="配置を整えて画面に収める"' in pair.group(1)
    assert _words(pair.group(2)) == "" and _icon("sparkle") in pair.group(2)
    # iss-00692 R-05 (T-01): the rewrap between them, an icon only
    rewrap = dict(re.findall(r'([\w-]+)="([^"]*)"', pair.group(3)))
    assert rewrap["class"] == "tool is-icon" and "disabled" not in pair.group(3)
    assert rewrap["title"] == rewrap["aria-label"] == "今の幅と倍率に合わせて並べ直す"
    assert re.fullmatch(r"<svg [^>]*>.*</svg>", pair.group(4)) and _icon("fitWidth") in pair.group(4)
    assert 'class="tool is-icon"' in pair.group(5)
    assert 'title="配置を変えずに収める"' in pair.group(5) and 'aria-label="配置を変えずに収める"' in pair.group(5)
    assert 'class="lab"' not in pair.group(6) and _icon("fit") in pair.group(6)
    assert first["label"].endswith("0 で配置を変えずに全体")
    buttons = _range_buttons(first["tools"])
    assert list(buttons) == ["all", "now", "next"]
    for k, attrs in buttons.items():
        assert attrs["class"] == "tool is-icon"
        assert attrs["aria-label"] == f"見せる範囲：{LABELS[k]}" and attrs["title"] == TITLES[k]
        assert _words(attrs["body"]) == "" and _icon(ICONS[k]) in attrs["body"]
    bar = re.sub(r'<div class="view-menu".*</div>', "", first["tools"])
    icons = re.findall(r"<svg [^>]*>(.*?)</svg>", bar)
    # minus, plus, sparkle, fitWidth, fit, layers, clock, ahead, sliders
    assert len(icons) == 9 and len(set(icons)) == 9
    assert 'data-act="mode"' not in first["tools"]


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


def _same_plan(shot: dict[str, Any], pressed: dict[str, Any]) -> None:
    for name in ("measures", "routes", "composes", "plan"):
        assert shot["audit"][name] == pressed["audit"][name], name
    assert _layout(shot) == _layout(pressed)


def test_a_slight_new_height_keeps_the_plan_and_fits_again(runs: dict[str, Any]) -> None:
    """iss-00690 R-02: 900→800 does not search, route or compose; the whole world is fitted in the new room."""
    pressed, lower = runs["slight"][1:]
    _same_plan(lower, pressed)
    assert lower["audit"]["view"] != pressed["audit"]["view"]
    assert lower["audit"]["s"] == pytest.approx(lower["audit"]["fitScale"], rel=1e-9)
    assert lower["audit"]["s"] <= 2


def test_a_slight_new_height_after_a_zoom_keeps_the_camera(runs: dict[str, Any]) -> None:
    """iss-00690 R-02: zoomed after the press, 900→800 keeps the zoom and the position."""
    _, zoomed, lower = runs["slight-moved"][1:]
    assert zoomed["audit"]["plan"]["moved"] is True
    _same_plan(lower, zoomed)
    assert lower["transform"] == zoomed["transform"]


def test_slight_heights_in_a_row_choose_again_past_a_quarter_of_the_chosen_one(runs: dict[str, Any]) -> None:
    """iss-00690 R-02: seen 884→784→704→624 (11%, 20%, 29% from the chosen height): the third chooses again."""
    pressed, first, second, third = runs["slight-series"][1:]
    _same_plan(first, pressed)
    _same_plan(second, pressed)
    assert third["audit"]["measures"] > pressed["audit"]["measures"]
    assert third["audit"]["s"] == pytest.approx(third["audit"]["fitScale"], rel=1e-9)


def test_a_slight_height_and_back_fit_the_room_each_time(runs: dict[str, Any]) -> None:
    """iss-00690 R-02: 900→800→900 keeps the plan both ways and fits the room each time."""
    pressed, lower, back = runs["slight-back"][1:]
    for shot in (lower, back):
        _same_plan(shot, pressed)
        assert shot["audit"]["s"] == pytest.approx(shot["audit"]["fitScale"], rel=1e-9)
    assert back["transform"] == pressed["transform"]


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
    # iss-00692 R-02 (T-01): the rewrap is disabled with it while a repository loads
    rewrap = re.compile(r'<button [^>]*data-act="rewrap"[^>]*>')
    assert "disabled" in rewrap.search(first["tools"]).group(0)  # type: ignore[union-attr]
    assert "disabled" not in rewrap.search(released["tools"]).group(0)  # type: ignore[union-attr]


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


# --- T-05: the moving of a new arrangement (R-08, F-01) ---------------------------------------------------------------


def _moved(shot: dict[str, Any]) -> int:
    return sum(1 for t in shot["moves"].values() if t not in ("translate(0px, 0px)", "translate(-0px, -0px)"))


def test_the_frames_and_boxes_move_from_their_old_places_and_settle_in_200ms(runs: dict[str, Any]) -> None:
    """R-08: translated from the old places with the lines hidden, then nothing left after 200ms and the world fitted."""
    first, pressed, observed, middle, end = runs["motion"]
    assert pressed["audit"]["animating"] is True and pressed["arranging"] is True
    assert _moved(pressed) > 0
    assert any(k in pressed["moves"] for k in (key(c) for c in KIDS))  # the frames move too
    assert pressed["transform"] == first["transform"]  # the camera starts where it was
    assert middle["audit"]["animating"] is True and middle["moves"] != pressed["moves"]
    assert end["audit"]["animating"] is False and end["arranging"] is False
    assert end["moves"] == {} and end["opacity"] == {}
    assert end["audit"]["s"] == pytest.approx(end["audit"]["fitScale"], rel=1e-9)
    # the marks' measuring waits while the frames move (no layout from it)
    assert observed["audit"]["routes"] == pressed["audit"]["routes"] == end["audit"]["routes"]
    assert end["boxes"] == pressed["boxes"] and end["sections"] == pressed["sections"]


def test_reduced_motion_shows_the_end_at_once(runs: dict[str, Any]) -> None:
    """R-08: with prefers-reduced-motion the press ends in its final state."""
    pressed = runs["motion-reduced"][1]
    assert pressed["audit"]["animating"] is False and pressed["arranging"] is False and pressed["moves"] == {}
    assert pressed["audit"]["s"] == pytest.approx(pressed["audit"]["fitScale"], rel=1e-9)


@pytest.mark.parametrize("name", ["interrupt-zoom", "interrupt-data", "interrupt-again", "interrupt-leave"])
def test_a_zoom_new_data_a_press_or_leaving_ends_the_moving_first(runs: dict[str, Any], name: str) -> None:
    """F-01: the moving jumps to its end (or stops with the screen) before the zoom, the drawing or the press."""
    pressed, after = runs[name][1:3]
    assert pressed["audit"]["animating"] is True
    assert after["audit"]["animating"] is False and after["arranging"] is False and after["moves"] == {}
    if name == "interrupt-zoom":
        assert after["audit"]["s"] == pytest.approx(min(2, pressed["audit"]["fitScale"] * 1.25), rel=1e-9)
    if name == "interrupt-again":
        assert after["audit"]["last"]["same"] is True
    if name == "interrupt-leave":
        assert after["audit"]["plan"] is None
        later = runs[name][3]
        assert later["moves"] == {} and later["audit"]["animating"] is False


def test_the_keyboard_focus_stays_on_the_same_scope(runs: dict[str, Any]) -> None:
    """D-04 step 5: the box drawn again for the focused Scope takes the focus."""
    focused, pressed = runs["keyboard"][1:]
    box = f"{key('b')}#iss-00007"
    assert focused["focused"] == box and pressed["focused"] == box
    assert pressed["audit"]["animating"] is True


def test_the_moving_holds_back_the_marks_measuring() -> None:
    """D-06, R-10: checkRows and the marks' observer wait; the screen moves with graph/move.js; the CSS hides lines."""
    source = (ASSETS / "views" / "allgraph.js").read_text(encoding="utf-8")
    assert "if (!A.el || A.anim) return;" in source
    assert "if (A.rowsRaf || A.anim) return;" in source
    assert 'import { moveItems, reducedMotion } from "./graph/move.js";' in source
    move = (ASSETS / "views" / "graph" / "move.js").read_text(encoding="utf-8")
    assert "export const MOVE_MS = 200;" in move and "1 - (1 - k) ** 3" in move
    css = (ASSETS / "views" / "allgraph.css").read_text(encoding="utf-8")
    assert ".gx .gx-world.is-arranging .ax-body > .gx-edges { opacity: 0; transition: none; }" in css
    assert ".gx .gx-world.is-arranging :is(.ax-repo, .gx-box, .gx-frame, .gx-clean) { transition: none; }" in css


# --- iss-00693 T-05: the routings kept by contents and wraps (R-03), without a Worker -----------------------------------


def test_arrange_after_a_rewrap_uses_the_kept_routings(runs: dict[str, Any]) -> None:
    """R-03: arrange → rewrap → arrange: the second arrange draws a new arrangement and routes nothing."""
    _, pressed, rewrapped, again = runs["reuse"]
    assert rewrapped["audit"]["last"]["kind"] == "width" and rewrapped["audit"]["last"]["same"] is False
    assert rewrapped["audit"]["wraps"] != pressed["audit"]["wraps"]
    assert again["audit"]["last"]["kind"] == "fit" and again["audit"]["last"]["same"] is False
    assert again["audit"]["routes"] == rewrapped["audit"]["routes"]
    assert again["reuses"] - rewrapped["reuses"] == len(KIDS)


def test_the_same_choice_after_a_round_trip_uses_the_first_arranges_routings(runs: dict[str, Any]) -> None:
    """R-03: arrange, another range and back (the plan dropped), arrange: the same choice again routes nothing."""
    _, pressed, other, back, again = runs["reuse-range"]
    assert other["audit"]["routes"] > pressed["audit"]["routes"]  # the other range's graphs are routed
    assert back["audit"]["plan"] is None and back["audit"]["routes"] == other["audit"]["routes"]
    assert again["audit"]["routes"] == back["audit"]["routes"]
    assert again["audit"]["wraps"] == pressed["audit"]["wraps"]
    assert _layout(again) == _layout(pressed)


def test_another_width_folding_the_same_way_is_not_routed_again(runs: dict[str, Any]) -> None:
    """R-03: a new width without a plan lays every graph out at its new width; the same wraps route nothing."""
    first, wider = runs["reuse-width"]
    assert wider["audit"]["busy"] is False
    assert wider["audit"]["view"]["width"] == 1430 - 16
    assert wider["audit"]["routes"] == first["audit"]["routes"]
    assert wider["reuses"] - first["reuses"] >= len(KIDS)
    assert wider["audit"]["wraps"] == first["audit"]["wraps"]


def test_new_data_routes_again_and_drops_the_kept_routings(runs: dict[str, Any]) -> None:
    """R-03: after a new revision the repository routes again, also for wraps it had routed before."""
    _, pressed, _, back, renewed, again = runs["reuse-data"]
    a = key("a")
    assert renewed["repoStats"][a]["layouts"] == back["repoStats"][a]["layouts"] + 1
    assert again["audit"]["wraps"] == pressed["audit"]["wraps"]
    assert again["repoStats"][a]["layouts"] == renewed["repoStats"][a]["layouts"] + 1
    for c in ("b", "c"):
        assert again["repoStats"][key(c)]["layouts"] == renewed["repoStats"][key(c)]["layouts"]
        assert again["repoStats"][key(c)]["reuses"] == renewed["repoStats"][key(c)]["reuses"] + 1


def test_the_search_counts_only_the_layouts_it_runs(runs: dict[str, Any]) -> None:
    """D-02: a second press takes the widths measured before from the kept sizes: only the new ones are counted."""
    _, pressed, again = runs["same"]
    assert pressed["audit"]["last"]["measures"] > 0
    assert again["audit"]["last"]["measures"] < pressed["audit"]["last"]["measures"]
    assert again["audit"]["measures"] == pressed["audit"]["measures"] + again["audit"]["last"]["measures"]


# --- iss-00693 T-06, T-07: the routings on workers (R-04, F-01 to F-03) ---------------------------------------------------


def _waiting(shot: dict[str, Any]) -> bool:
    return shot["disabled"] is True and shot["busyAttr"] == "true" and shot["rewrapDisabled"] is True


def _idle(shot: dict[str, Any]) -> bool:
    return shot["disabled"] is False and shot["busyAttr"] is None and shot["rewrapDisabled"] is False


def test_a_press_waits_for_the_workers_then_draws_once(runs: dict[str, Any]) -> None:
    """R-04: right after the press nothing moves and the button waits; the workers' results draw once, as on the page."""
    first, pressed, answered = runs["w-press"]
    assert first["workers"] == 1 and _idle(first)
    assert pressed["posts"] == len(KIDS) and _waiting(pressed)
    assert _layout(pressed) == _layout(first) and pressed["transform"] == first["transform"]
    assert pressed["audit"]["plan"] is None and pressed["audit"]["routes"] == first["audit"]["routes"]
    assert _idle(answered)
    assert answered["audit"]["composes"] == pressed["audit"]["composes"] + 1  # one drawing
    assert answered["audit"]["routes"] == pressed["audit"]["routes"]  # nothing routed on the page
    last = answered["audit"]["last"]
    assert last["worker"] == len(KIDS) and last["sync"] == 0 and last["reused"] == len(KIDS) and last["waited"] >= 0
    # the same arrangement as the page's own routing (the run without workers)
    assert _layout(answered) == _layout(runs["same"][1])
    assert answered["audit"]["s"] == pytest.approx(answered["audit"]["fitScale"], rel=1e-9)


def test_a_failed_worker_routes_that_graph_on_the_page(runs: dict[str, Any]) -> None:
    """F-01: ok false, the error event and a result of the wrong shape: each graph is routed on the page and drawn."""
    _, pressed, fail, error, shape, later = runs["w-fail"]
    assert _waiting(fail) and _waiting(error) and _layout(error) == _layout(pressed)
    assert _idle(shape)
    assert shape["audit"]["last"]["sync"] == len(KIDS)
    assert shape["audit"]["routes"] == pressed["audit"]["routes"] + len(KIDS)
    assert _layout(shape) == _layout(runs["same"][1])
    # iss-00693 D-09: the broken worker is made again after a wait, not at once
    assert shape["workers"] == pressed["workers"] and later["workers"] > pressed["workers"]


@pytest.mark.parametrize(("name", "at"), [("w-range", 2), ("w-rewrap", 2), ("w-hide", 2)])
def test_late_results_after_a_change_draw_nothing(runs: dict[str, Any], name: str, at: int) -> None:
    """F-02, R-04: another range, another arrangement or a hidden view drop the wait (iss-00693 D-08: new data
    goes on with the press, test_new_data_while_waiting_draws_the_press_with_the_new_data)."""
    shots = runs[name]
    changed, late = shots[at], shots[at + 1]
    assert _idle(late) and (name == "w-hide" or _idle(changed))
    assert _layout(late) == _layout(changed)
    assert late["audit"]["plan"] == changed["audit"]["plan"]
    assert late["audit"]["composes"] == changed["audit"]["composes"]
    if name == "w-hide":
        shown = shots[at + 2]
        assert _layout(shown) == _layout(shots[0])


def test_a_second_press_shares_the_asked_routings(runs: dict[str, Any]) -> None:
    """D-02, D-04: the second press waits for the same routings (not asked again) and draws once they come."""
    _, pressed, again, answered = runs["w-again"]
    assert pressed["posts"] == again["posts"] == len(KIDS) and _waiting(again)
    assert _idle(answered) and answered["audit"]["plan"] is not None
    assert answered["audit"]["composes"] == again["audit"]["composes"] + 1
    assert _layout(answered) == _layout(runs["w-press"][2])


def test_an_old_waits_results_leave_the_new_wait(runs: dict[str, Any]) -> None:
    """T-07: the first press's routings come while the second (another range) waits for its own: it still waits."""
    _, pressed, other, again, old, answered = runs["w-stale"]
    assert other["audit"]["plan"] is None and _idle(other)
    # the three workers are busy with the first press's routings: the second's wait in the pool's queue
    assert _waiting(again) and again["posts"] == pressed["posts"] and again["workers"] == 3
    assert _waiting(old) and _layout(old) == _layout(again) and old["posts"] > again["posts"]
    assert _idle(answered) and answered["audit"]["plan"] is not None


def test_leaving_the_screen_while_waiting_throws_nothing(runs: dict[str, Any]) -> None:
    """D-04 step 6: after dispose the results come to terminated workers; the page opened again is as new."""
    _, pressed, left, late = runs["w-leave"]
    assert _waiting(pressed)
    assert _idle(left) and left["audit"]["plan"] is None
    assert _idle(late) and _layout(late) == _layout(left)


def test_the_graph_moves_while_the_press_waits(runs: dict[str, Any]) -> None:
    """R-04: zooming and panning work during the wait; the drawing starts from the camera of that moment."""
    _, pressed, zoomed, dragged, answered = runs["w-zoom"]
    assert _waiting(zoomed) and _waiting(dragged)
    assert _camera_of(zoomed)[2] > _camera_of(pressed)[2] and dragged["transform"] != zoomed["transform"]
    assert _idle(answered) and answered["audit"]["plan"] is not None
    assert answered["audit"]["s"] == pytest.approx(answered["audit"]["fitScale"], rel=1e-9)


def test_a_new_size_while_waiting_presses_again_for_it(runs: dict[str, Any]) -> None:
    """D-04 step 6: the first press (no plan) waits, the room narrows: the wait is dropped and the press goes on."""
    _, pressed, resized, first, second = runs["w-resize"]
    assert _waiting(pressed)
    assert resized["audit"]["view"]["width"] == 1200 - 16
    assert _waiting(resized)  # the press again, waiting for routings (those asked before are shared)
    final = second if second["audit"]["plan"] else first
    assert _idle(final) and final["audit"]["plan"] is not None and final["audit"]["plan"]["moved"] is False
    assert final["audit"]["view"]["width"] == 1200 - 16
    assert final["audit"]["s"] == pytest.approx(final["audit"]["fitScale"], rel=1e-9)


def test_a_new_size_while_waiting_with_a_plan_presses_again(runs: dict[str, Any]) -> None:
    """D-04 step 6 with a plan: a width plan, a new height, a press that waits, then a new width: drawn at the new size."""
    shots = runs["w-resize-plan"]
    waiting, resized = shots[5], shots[6]
    assert _waiting(waiting) or waiting["audit"]["last"]["worker"] == 0
    assert resized["audit"]["view"]["width"] == 1300 - 16
    final = shots[-1]
    assert _idle(final) and final["audit"]["plan"]["kind"] == "fit"
    assert final["audit"]["view"]["width"] == 1300 - 16
    assert final["audit"]["s"] == pytest.approx(final["audit"]["fitScale"], rel=1e-9)


def test_the_worker_routes_with_the_structure_graphs_routing_as_a_module() -> None:
    """D-03: a same-origin module worker importing graph/layout.js; its answer is the page's routing, an error is ok false."""
    pool = (ASSETS / "views" / "allgraph" / "route_pool.js").read_text(encoding="utf-8")
    assert 'new Worker(new URL("./route_worker.js", import.meta.url), { type: "module" })' in pool
    worker = ASSETS / "views" / "allgraph" / "route_worker.js"
    assert 'import { routeLayout } from "../graph/layout.js";' in worker.read_text(encoding="utf-8")
    script = f"""
      const out = [];
      globalThis.self = {{ postMessage: (m) => out.push(m) }};
      await import({json.dumps(worker.as_uri())});
      const {{ routeLayout }} = await import({json.dumps((ASSETS / "views" / "graph" / "layout.js").as_uri())});
      const scopes = {json.dumps(doc_of("a", *(node(i, "issue") for i in range(1, 6)))["scopes"])};
      const options = {{ mode: "nest", range: "next", focus: null, width: 900, height: 800, marks: {{}}, heads: {{}} }};
      self.onmessage({{ data: {{ id: 7, scopes, cleanup: [], options }} }});
      self.onmessage({{ data: {{ id: 8, scopes: null, cleanup: [], options }} }});
      const page = routeLayout(scopes, [], options);
      const {{ ms, ...eg }} = out[0].eg;
      process.stdout.write(JSON.stringify({{ ids: out.map((m) => [m.id, m.ok]), same: JSON.stringify(structuredClone(eg)) === JSON.stringify(page), ms: typeof ms, error: typeof out[1].error }}));
    """
    result = subprocess.run(
        [_node(), "--input-type=module", "-e", script], capture_output=True, text=True, timeout=60, check=False
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {
        "ids": [[7, True], [8, False]],
        "same": True,
        "ms": "number",
        "error": "string",
    }


# --- iss-00693 T-08: the press made ahead (R-05, R-06, D-06) ------------------------------------------------------------


def test_the_settled_page_prepares_the_press_without_changing_the_screen(runs: dict[str, Any]) -> None:
    """R-05: the idle moment searches and asks the workers; the plan, the frames and the camera stay; then a press draws
    at once with no new routing asked."""
    first, idled, answered, pressed = runs["p-ready"]
    assert first["audit"]["workers"] == 3 and first["audit"]["prepared"] is False and first["posts"] == 0
    assert idled["posts"] == len(KIDS) and idled["audit"]["pending"] is False and _idle(idled)
    assert idled["audit"]["prepared"] is False  # the routings are not back yet
    for shot in (idled, answered):
        assert _layout(shot) == _layout(first) and shot["transform"] == first["transform"]
        assert shot["audit"]["plan"] is None and shot["audit"]["composes"] == first["audit"]["composes"]
    assert answered["audit"]["prepared"] is True
    # the press: no new search, no new routing asked, drawn in the same call
    assert pressed["posts"] == answered["posts"] and _idle(pressed) and pressed["audit"]["pending"] is False
    last = pressed["audit"]["last"]
    assert last["prepared"] is True and last["measures"] == 0 and last["worker"] == 0 and last["sync"] == 0
    assert last["reused"] == len(KIDS) and pressed["audit"]["reuses"] >= len(KIDS)
    assert pressed["audit"]["routes"] == first["audit"]["routes"]
    assert _layout(pressed) == _layout(runs["w-press"][2])


@pytest.mark.parametrize(("name", "at"), [("p-data", 3), ("p-range", 3), ("p-parent", 3)])
def test_new_data_or_another_range_or_parent_does_not_use_the_old_preparation(
    runs: dict[str, Any], name: str, at: int
) -> None:
    """R-05, F-02: the inputs changed after the preparation: it is not used."""
    shots = runs[name]
    assert shots[2]["audit"]["prepared"] is True
    changed, pressed = shots[at], shots[at + 1]
    assert changed["audit"]["prepared"] is False
    assert pressed["audit"]["last"]["prepared"] is False


def test_a_slight_new_height_still_uses_the_kept_routings(runs: dict[str, Any]) -> None:
    """T-08: the routings are kept by contents and wraps, not by the room's height: after 900→800→900 the first
    preparation's routings serve the press again, asked of no worker and drawn at once."""
    _, _, answered, lower, _, lower_answered, back, idled, pressed = runs["p-height"]
    assert answered["audit"]["prepared"] is True and lower["audit"]["prepared"] is False
    assert lower_answered["audit"]["prepared"] is True
    assert back["audit"]["prepared"] is False  # the room changed again
    assert idled["posts"] == lower_answered["posts"] and idled["audit"]["prepared"] is True
    assert pressed["posts"] == idled["posts"] and _idle(pressed)
    assert pressed["audit"]["last"]["prepared"] is True and pressed["audit"]["last"]["worker"] == 0
    assert pressed["audit"]["plan"] is not None
    assert _layout(pressed) == _layout(runs["p-ready"][3])


def test_a_press_during_the_preparation_shares_its_routings(runs: dict[str, Any]) -> None:
    """T-07: pressed while the preparation's routings are out: the same graphs are not asked twice."""
    _, idled, pressed, answered = runs["p-share"]
    assert idled["posts"] == len(KIDS)
    assert pressed["posts"] == len(KIDS) and _waiting(pressed) and pressed["audit"]["pending"] is True
    assert pressed["audit"]["last"]["prepared"] is True and pressed["audit"]["last"]["worker"] == len(KIDS)
    assert _idle(answered) and answered["audit"]["plan"] is not None and answered["audit"]["pending"] is False
    assert _layout(answered) == _layout(runs["w-press"][2])


def test_new_data_while_waiting_draws_the_press_with_the_new_data(runs: dict[str, Any]) -> None:
    """T-07, R-08: the old wait's results are not used; the press goes on with the new data and is drawn."""
    _, pressed, changed, _, final = runs["w-data"]
    assert _waiting(pressed)
    assert changed["audit"]["intent"] == {"kind": "fit", "tries": 1}
    assert _idle(final) and final["audit"]["plan"]["kind"] == "fit" and final["audit"]["intent"] is None
    assert final["audit"]["last"]["tries"] == 1
    assert final["audit"]["s"] == pytest.approx(final["audit"]["fitScale"], rel=1e-9)


# --- iss-00693 T-11, T-12: the press goes on until it is drawn (R-08, F-03, F-04, D-08) ----------------------------------


def _drawn(shot: dict[str, Any], tries: int | tuple[int, ...]) -> None:
    a = shot["audit"]
    assert _idle(shot) and a["pending"] is False
    assert a["plan"] is not None and a["plan"]["kind"] == "fit"
    assert a["intent"] is None
    assert a["last"]["tries"] in (tries if isinstance(tries, tuple) else (tries,))
    assert a["last"]["final"] is (a["last"]["tries"] >= 3)
    assert a["s"] == pytest.approx(a["fitScale"], rel=1e-9)


def _final(shots: list[dict[str, Any]]) -> dict[str, Any]:
    return shots[-1]


def test_results_before_the_new_size_holds_go_on_after_it(runs: dict[str, Any]) -> None:
    """R-08: the results come while the size settles: not used, the press waits; the settled size draws it once."""
    _, pressed, resized, early, settled, final = runs["i-early"]
    assert _waiting(pressed) and _waiting(resized) and resized["posts"] == pressed["posts"]
    assert _idle(early) and early["audit"]["plan"] is None and _layout(early) == _layout(pressed)
    assert early["audit"]["intent"] == {"kind": "fit", "tries": 0}
    assert settled["audit"]["intent"] in ({"kind": "fit", "tries": 1}, None)
    assert settled["posts"] - early["posts"] <= len(KIDS)
    _drawn(final, 1)
    assert final["audit"]["view"]["height"] == 830 - 40 - 8 - 16


def test_a_dragged_size_goes_on_once_with_the_last_size(runs: dict[str, Any]) -> None:
    """R-08: sizes in a row (a drag) and results among them: nothing goes on until the size holds; then one going on
    for the last size, asking the workers only for it."""
    shots = runs["i-drag"]
    pressed = shots[1]
    for shot in shots[2:6]:
        assert shot["posts"] == pressed["posts"] and shot["audit"]["plan"] is None
        assert shot["audit"]["intent"] == {"kind": "fit", "tries": 0}
    settled = shots[6]
    assert settled["posts"] - shots[5]["posts"] <= len(KIDS)
    final = _final(shots)
    # the new width goes on once the size holds and once more after the repositories' layouts for it (stepLayout)
    _drawn(final, (1, 2))
    assert final["audit"]["view"]["width"] == 1200 - 16


@pytest.mark.parametrize("name", ["i-data", "i-data-settled", "i-mismatch"])
def test_new_data_or_a_mismatch_goes_on_and_draws(runs: dict[str, Any], name: str) -> None:
    """R-08: new data during the wait, or a room changed with no resize event (the check of the results fails), also
    after a size that settled first (A.settling does not stay): the press is drawn once, with the inputs of now."""
    final = _final(runs[name])
    _drawn(final, 1)
    if name == "i-mismatch":
        assert final["audit"]["view"]["height"] == 820 - 40 - 8 - 16


@pytest.mark.parametrize("name", ["i-busy", "i-busy-settled", "i-busy-layout"])
def test_a_press_while_loading_or_laying_out_goes_on_after_it(runs: dict[str, Any], name: str) -> None:
    """R-08: pressed while a repository loads or waits for its layout: drawn once they are done."""
    shots = runs[name]
    at = next(i for i, s in enumerate(shots) if s["audit"] and s["audit"]["intent"] is not None)
    assert shots[at]["audit"]["plan"] is None
    _drawn(_final(shots), 1)


def test_the_third_going_on_routes_on_the_page_and_draws(runs: dict[str, Any]) -> None:
    """R-08, F-04: new data at every going on: the third routes on the page, asks no worker, and is drawn; the old
    workers' results draw nothing after it."""
    _, pressed, r2, r3, r4, *late = runs["c-cap"]
    assert pressed["posts"] == len(KIDS)
    assert r2["audit"]["intent"] == {"kind": "fit", "tries": 1} and _waiting(r2)
    assert r3["audit"]["intent"] == {"kind": "fit", "tries": 2} and _waiting(r3)
    _drawn(r4, 3)
    assert r4["audit"]["last"]["worker"] == 0 and r4["audit"]["last"]["sync"] >= 1
    # the workers were asked for the press and the two goings on (those queued behind the busy workers come out as
    # the old answers free them), and for nothing after
    assert late[-1]["posts"] == len(KIDS) + 2 and late[-1]["waiting"] == 0
    for shot in late:
        assert _layout(shot) == _layout(r4) and shot["audit"]["composes"] == r4["audit"]["composes"]


@pytest.mark.parametrize(("name", "at"), [("c-range", 3), ("c-rewrap", 3), ("c-leave", 3), ("c-settling-range", 3)])
def test_a_cancelled_press_draws_nothing_later(runs: dict[str, Any], name: str, at: int) -> None:
    """R-08: another range, another arrangement, leaving the screen cancel the press going on: nothing of it is drawn."""
    shots = runs[name]
    cancelled = shots[at]
    assert cancelled["audit"]["intent"] is None
    for shot in shots[at + 1 :]:
        assert shot["audit"]["intent"] is None and _idle(shot)
        assert _layout(shot) == _layout(cancelled)
        assert shot["audit"]["plan"] == cancelled["audit"]["plan"]
        assert (shot["audit"]["plan"] or {}).get("kind") != "fit"


def test_a_second_press_takes_the_place_of_the_one_going_on(runs: dict[str, Any]) -> None:
    """R-08: the second press is a new intent (tries 0) and is the one drawn."""
    shots = runs["c-press"]
    assert shots[2]["audit"]["intent"] == {"kind": "fit", "tries": 1}
    assert shots[3]["audit"]["intent"] == {"kind": "fit", "tries": 0}
    _drawn(_final(shots), 0)


def test_large_initial_layout_routes_once_off_thread(runs: dict[str, Any]) -> None:
    initial, done, fit = runs["large"]
    assert initial["audit"]["busy"] is True
    assert initial["boxes"]
    assert initial["waiting"] == 1
    assert initial["audit"]["routes"] == 0
    assert done["audit"]["busy"] is False
    assert _layout(done) == _layout(runs["large-sync"][0])
    assert fit["posts"] == 1
    assert fit["audit"]["routes"] == 0


def test_large_initial_layout_falls_back_once_on_worker_failure(runs: dict[str, Any]) -> None:
    done = runs["large-failure"][-1]
    assert done["posts"] == done["audit"]["routes"] == 1
    assert done["audit"]["busy"] is False
    assert _layout(done) == _layout(runs["large-sync"][0])


def test_coming_back_reuses_the_finished_routes(runs: dict[str, Any]) -> None:
    _, done, back = runs["large-back"]
    assert back["posts"] == done["posts"] == 1
    assert back["audit"]["routes"] == 0 and back["audit"]["busy"] is False
    assert _layout(back) == _layout(done)


def test_leaving_cancels_the_worker_and_coming_back_routes_again(runs: dict[str, Any]) -> None:
    initial, back, done = runs["large-left"]
    assert initial["audit"]["busy"] is True and back["audit"]["busy"] is True
    assert back["posts"] == 2
    assert done["audit"]["busy"] is False and _layout(done) == _layout(runs["large-sync"][0])
