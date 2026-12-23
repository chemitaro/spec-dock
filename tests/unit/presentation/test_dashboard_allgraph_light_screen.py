"""The cross-repository structure's light drawing on a touch device (iss-00696 T-03 to T-07), with the fake DOM.

`tests/js/dashboard_allgraph_light_screen.mjs` draws `views/allgraph.js` with `matchMedia("(hover: none) and (pointer:
coarse)")` matching or not, moves the camera, presses the parts and the tools, and returns after each step
`specdockArrangeAudit()` (with its `drawn`), the drawn parts of every graph area in their order with their places in the
world, and the line check. A touch run and a PC run of the same data and steps are compared: the PC run draws every part,
so its places give the parts a touch device is to draw for its window.
"""

from __future__ import annotations

from dataclasses import replace
import json
import re
import subprocess
from typing import Any

import pytest

from tests.support.dashboard import node
from tests.support.dashboard_graph import document, generated
from tests.unit.presentation.test_dashboard_allgraph_arrange_screen import _family, _repo
from tests.unit.presentation.test_dashboard_allgraph_screen import doc_of, key
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node

HARNESS = ROOT / "tests" / "js" / "dashboard_allgraph_light_screen.mjs"
BIG, SMALL = key("big"), key("small")
VIEW = {"width": 390, "height": 664}
BAR = 40  # the bar's bottom in the harness


def _docs() -> dict[str, Any]:
    big = replace(generated(160), repository=BIG)
    doc = document(big) | {"revision": "r1"}
    done = [s["id"] for s in doc["scopes"] if s["state"] == "done" and s["kind"] == "issue"][:3]
    doc["cleanup"] = [{"id": i, "text": "worktree が残っている"} for i in done]
    small = doc_of("small", node(1, "epic"), node(2, "issue", parent=1), node(3, "issue", parent=1, blocked_by=(2,)))
    return {BIG: doc, SMALL: small}


DOCS = _docs()
REPOS = [_repo("big"), _repo("small")]
# the generated structure's places at 390 px (seed 532): an Epic and an Issue of the first view, an Issue far below it
EPIC, FIRST, LAST, OTHER = "epic-00098", "iss-00100", "iss-00068", "iss-00101"


def _run(runs: list[dict[str, Any]], tmp: Any) -> dict[str, list[dict[str, Any]]]:
    path = tmp / "request.json"
    path.write_text(json.dumps({"runs": runs}), encoding="utf-8")
    result = subprocess.run(
        [_node(), str(HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=600, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)["runs"]


def _pair(name: str, steps: list[dict[str, Any]], **extra: Any) -> list[dict[str, Any]]:
    base = {"repos": REPOS, "docs": DOCS, "view": VIEW, "orca": {BIG: {}}, "steps": steps, **extra}
    return [{"name": f"{name}:touch", "touch": True, **base}, {"name": f"{name}:pc", "touch": False, **base}]


SCENES: dict[str, list[dict[str, Any]]] = {
    # T-04, T-05: the first view of "all" (74%), a pan past the window, the whole world fitted, the zoom's levels
    "camera": [
        {"range": "all"},  # 1
        {"drag": {"dx": 0, "dy": -1500}},  # 2: past the window
        {"act": "fit"},  # 3: the whole world, below 10%
        {"act": "z100"},  # 4: 100%
        *[{"act": "zout"}] * 6,  # 5-10: 80% 64% 51% 41% 33% 26%
        {"act": "zin"},  # 11: 33% (still lite: between 0.3 and 0.34)
        {"act": "zin"},  # 12: 41% (detail)
        {"act": "zout"},  # 13: 33% (still detail)
    ],
    # T-06: the placements, step by step
    "arrange": [
        {"range": "all"},  # 1
        {"orca": {BIG: {LAST: [80, 80, 80], FIRST: [60]}}},  # 2: a far part takes three marks
        {"act": "zin"},  # 3
        {"drag": {"dx": -40, "dy": -900}},  # 4
        {"act": "fit"},  # 5
        {"act": "arrange"},  # 6: the moving's first step
        {"advance": 400, "frames": 3},  # 7: its end
        {"act": "rewrap"},  # 8
        {"advance": 400, "frames": 3},  # 9
        {"view": {"width": 390, "height": 740}},  # 10
        {"view": {"width": 390, "height": 664}},  # 11
        {"edgeAudit": True},  # 12
    ],
    # T-07: pressing, the panel, the focus
    "press": [
        {"range": "all"},  # 1
        {"tap": [BIG, FIRST], "again": True},  # 2: detail
        {"drag": {"dx": 0, "dy": -2500}},  # 3: far from the selection
        {"panelGoto": LAST},  # 4: a far Scope from the panel's list
        {"focus": [BIG, LAST]},  # 5
        {"drag": {"dx": 0, "dy": 2500}},  # 6: far from the focus
        {"act": "fit"},  # 7: lite
        {"tap": [BIG, FIRST]},  # 8: a plain box pressed
        {"tap": [BIG, EPIC]},  # 9: a plain frame's heading pressed
        {"click": '[data-hl="ready"]'},  # 10: the state chip
        {"edgeAudit": True},  # 11
        {"auditThrows": True},  # 12
        {"focus": [BIG, OTHER]},  # 13: a plain box takes the focus
        {"keyFocused": "Enter"},  # 14: and is chosen by the key
        {"wheel": {"dy": 2}},  # 15: a small pan inside the window
    ],
    # T-07, F-02: a new revision draws while a moving runs
    "revision": [
        {"range": "all"},  # 1
        {"act": "arrange"},  # 2
        {"revision": {BIG: DOCS[BIG] | {"revision": "r2"}}},  # 3
        {"advance": 400, "frames": 3},  # 4
    ],
    # T-07: "整えて収める" from the first view's detail to the whole world's plain parts
    "move": [
        {"range": "all"},  # 1: 74%, detail
        {"act": "arrange"},  # 2: the moving's first step
        {"advance": 400, "frames": 3},  # 3: its end
    ],
    # T-07: the cleanup button's focus
    "chip": [
        {"range": "now"},  # 1: the cleanup buttons are below the first view
        {"drag": {"dx": 0, "dy": -1700}},  # 2
        {"focusChip": BIG},  # 3
        {"drag": {"dx": 0, "dy": 3000}},  # 4: far from it
    ],
}


# iss-00696 T-11 (R-08): the routing workers, the press made ahead and a press
WORKER: list[dict[str, Any]] = [
    {"answer": True},  # first layout of the default range
    {"range": "all"},
    {"answer": True},  # first layout of "all" (index 1 after dropping the two waiting snapshots)
    {"idle": True},  # 2: an idle moment: a PC prepares the press ahead
    {"act": "arrange"},  # 3: the press
    {"answer": True},  # 4: the workers answer: the new arrangement is drawn
    {"advance": 400, "frames": 3},  # 5: the moving ends
    {"sleep": 3300},  # 6: no work for longer than the touch device's idle time
    {"act": "rewrap"},  # 7
    {"act": "arrange"},  # 8: again, with its worker stopped
    {"answer": True},  # 9
]


# iss-00696 T-11 (R-08, D-08): the routings kept per repository, 2 on a touch device and 4 on a PC (iss-00693 R-03's
# runs, on the page's own routing): arrange, rewrap, arrange; and arrange, another range and back, arrange
ARRANGE = {"act": "arrange"}
KEEP: dict[str, list[dict[str, Any]]] = {
    "keep-rewrap": [ARRANGE, {"act": "rewrap"}, ARRANGE],
    "keep-range": [ARRANGE, {"range": "all"}, {"range": "next"}, ARRANGE],
}


@pytest.fixture(scope="module")
def out(tmp_path_factory: pytest.TempPathFactory) -> dict[str, list[dict[str, Any]]]:
    runs: list[dict[str, Any]] = []
    for name, steps in SCENES.items():
        runs += _pair(name, steps)
    runs += _pair("worker", WORKER, worker=True)
    fam_repos, fam_docs = _family(20)
    for name, steps in KEEP.items():
        for on in (True, False):
            runs.append({
                "name": f"{name}:{'touch' if on else 'pc'}",
                "touch": on,
                "repos": fam_repos,
                "docs": fam_docs,
                "view": {"width": 1440, "height": 900},
                "steps": steps,
            })
    for touch in ("throw", "none"):
        runs.append({
            "name": f"camera:{touch}",
            "touch": touch,
            "repos": REPOS,
            "docs": DOCS,
            "view": VIEW,
            "steps": SCENES["camera"][:4],
        })
    runs.append({
        "name": "hidden",
        "touch": True,
        "hidden": True,
        "repos": REPOS,
        "docs": DOCS,
        "view": VIEW,
        "steps": [{"range": "all"}, {"wheel": {"dy": 30}}, {"show": True}, {"wheel": {"dy": 30}}],
    })
    return _run(runs, tmp_path_factory.mktemp("light"))


# --- helpers ----------------------------------------------------------------------------------------------------


def meets(a: list[float] | dict[str, float], b: dict[str, float]) -> bool:
    x1, y1, x2, y2 = a if isinstance(a, list) else (a["x1"], a["y1"], a["x2"], a["y2"])
    return max(x1, b["x1"]) < min(x2, b["x2"]) and max(y1, b["y1"]) < min(y2, b["y2"])


def parts(shot: dict[str, Any], repo: str) -> list[dict[str, Any]]:
    return [k for k in shot["repos"][repo]["kids"] if "key" in k]


def keys(shot: dict[str, Any], repo: str) -> list[str]:
    return [k["key"] for k in parts(shot, repo)]


def view_of(shot: dict[str, Any]) -> dict[str, float]:
    m = re.match(r"translate\((-?[\d.e+-]+)px, (-?[\d.e+-]+)px\) scale\((-?[\d.e+-]+)\)", shot["transform"])
    assert m, shot["transform"]
    tx, ty, s = (float(v) for v in m.groups())
    return {"x1": -tx / s, "y1": (BAR - ty) / s, "x2": (VIEW["width"] - tx) / s, "y2": (VIEW["height"] - ty) / s}


def window_of(v: dict[str, float]) -> dict[str, float]:
    dx, dy = (v["x2"] - v["x1"]) / 2, (v["y2"] - v["y1"]) / 2
    return {"x1": v["x1"] - dx, "y1": v["y1"] - dy, "x2": v["x2"] + dx, "y2": v["y2"] + dy}


def expected(touch: dict[str, Any], pc: dict[str, Any], repo: str, pinned: set[str]) -> list[str]:
    """The PC's parts, in its order, that the touch device's window draws: those it meets, and the kept ones."""
    win = touch["audit"]["drawn"]["window"]
    body = pc["repos"][repo]["body"]
    if not meets(body, win):
        return [k["key"] for k in parts(pc, repo) if k["key"] in pinned]
    if touch["audit"]["drawn"]["level"] == "lite":
        return keys(pc, repo)
    return [k["key"] for k in parts(pc, repo) if k["key"] in pinned or meets(k["rect"], win)]


def compact(pc: dict[str, Any], repo: str) -> set[str]:
    return {k["key"] for k in parts(pc, repo) if "is-compact" in k["cls"]}


def same_order(touch: dict[str, Any], pc: dict[str, Any], repo: str) -> None:
    kids = touch["repos"][repo]["kids"]
    assert "edges" in kids[-1]  # the lines' SVG stays the last child
    assert all("tree" not in k for k in kids[1:])  # the tree lines stay the first
    drawn = keys(touch, repo)
    assert drawn == [k for k in keys(pc, repo) if k in set(drawn)]


# --- T-03 -------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("touch", ["pc", "throw", "none"])
def test_a_pc_and_a_page_without_the_media_query_draw_every_part_as_now(out: dict[str, Any], touch: str) -> None:
    shots = out[f"camera:{touch}"]
    pc = out["camera:pc"]
    for i, shot in enumerate(shots):
        d = shot["audit"]["drawn"]
        assert d["light"] is False and d["window"] is None and d["level"] == "detail"
        assert d["nodes"] == d["total"]
        for repo in shot["repos"]:
            assert not any(k["lite"] for k in parts(shot, repo))
            assert keys(shot, repo) == keys(pc[i], repo)
            assert [k["html"] for k in parts(shot, repo)] == [k["html"] for k in parts(pc[i], repo)]
        assert shot["transform"] == pc[i]["transform"]


def test_a_hidden_graph_area_draws_every_part_until_it_is_seen(out: dict[str, Any]) -> None:
    first, ranged, wheeled, _shown, seen = out["hidden"]
    for shot in (first, ranged, wheeled):
        d = shot["audit"]["drawn"]
        assert d["light"] is True and d["window"] is None and d["nodes"] == d["total"]
    d = seen["audit"]["drawn"]
    assert d["window"] is not None and d["nodes"] < d["total"]


# --- T-04 -------------------------------------------------------------------------------------------------------


def test_the_first_view_draws_the_parts_near_what_is_seen(out: dict[str, Any]) -> None:
    touch, pc = out["camera:touch"][1], out["camera:pc"][1]
    assert touch["transform"] == pc["transform"] and "scale(0.74)" in touch["transform"]
    d = touch["audit"]["drawn"]
    assert d["light"] is True and d["level"] == "detail"
    assert d["window"] == pytest.approx(window_of(view_of(touch)))
    assert 0 < d["nodes"] < d["total"] == pc["audit"]["drawn"]["total"]
    for repo in pc["repos"]:
        want = expected(touch, pc, repo, compact(pc, repo))
        assert keys(touch, repo) == want, repo
    assert d["nodes"] == sum(len(expected(touch, pc, r, compact(pc, r))) for r in pc["repos"])
    # the parts drawn are the PC's, in the same place and HTML
    at = {k["key"]: k for k in parts(pc, BIG)}
    for k in parts(touch, BIG):
        assert k["rect"] == at[k["key"]]["rect"] and not k["lite"]


def test_a_pan_past_the_window_draws_the_new_parts_and_keeps_the_others(out: dict[str, Any]) -> None:
    before, after = out["camera:touch"][1], out["camera:touch"][2]
    pc = out["camera:pc"][2]
    assert after["audit"]["drawn"]["window"] != before["audit"]["drawn"]["window"]
    old = {k["key"]: k["uid"] for k in parts(before, BIG)}
    new = {k["key"]: k["uid"] for k in parts(after, BIG)}
    assert set(new) - set(old) and set(old) - set(new)  # new parts in, far parts out
    kept = set(old) & set(new)
    assert kept and all(old[k] == new[k] for k in kept)  # the same elements
    assert keys(after, BIG) == expected(after, pc, BIG, compact(pc, BIG))
    for repo in after["repos"]:
        same_order(after, pc, repo)


# --- T-05 -------------------------------------------------------------------------------------------------------


def test_the_whole_world_fitted_draws_plain_parts_and_merged_lines(out: dict[str, Any]) -> None:
    touch, pc = out["camera:touch"][3], out["camera:pc"][3]
    assert touch["transform"] == pc["transform"]
    d = touch["audit"]["drawn"]
    assert d["level"] == "lite" and d["nodes"] == d["total"]
    for repo, r in touch["repos"].items():
        pinned = compact(pc, repo)
        for k in parts(touch, repo):
            assert k["lite"] is (k["key"] not in pinned), k
            if k["lite"]:
                assert k["html"] == "" or (k["html"].startswith('<div class="gx-fh"') and k["html"].endswith("></div>"))
        classes = next(k for k in pc["repos"][repo]["kids"] if "edges" in k)["classes"]
        edges = next(k for k in r["kids"] if "edges" in k)
        assert edges["edges"] <= 3 * len(classes) + 1
        assert d["repos"][repo]["edges"] == edges["edges"] and d["repos"][repo]["lite"] == len(
            parts(touch, repo)
        ) - len(pinned)
        same_order(touch, pc, repo)


def test_the_level_follows_the_zoom_with_a_band_between(out: dict[str, Any]) -> None:
    shots = out["camera:touch"]
    levels = [s["audit"]["drawn"]["level"] for s in shots[4:]]
    scales = [s["audit"]["s"] for s in shots[4:]]
    assert scales == pytest.approx([1, 0.8, 0.64, 0.512, 0.4096, 0.32768, 0.262144, 0.32768, 0.4096, 0.32768])
    assert levels == ["detail"] * 6 + ["lite", "lite", "detail", "detail"]
    for s in shots[4:]:
        lite = s["audit"]["drawn"]["level"] == "lite"
        assert all(k["lite"] is lite for r in s["repos"] for k in parts(s, r) if "is-compact" not in k["cls"])


# --- T-06 -------------------------------------------------------------------------------------------------------

PLACED = ("frames", "wraps", "rows", "plan", "world")


def test_the_placement_is_the_pcs_at_every_step(out: dict[str, Any]) -> None:
    touch, pc = out["arrange:touch"], out["arrange:pc"]
    assert len(touch) == len(pc)
    for i, (t, p) in enumerate(zip(touch, pc, strict=True)):
        for name in PLACED:
            assert t["audit"][name] == p["audit"][name], (i, name)
        assert t["transform"] == p["transform"], i
        assert t["cmd"] == p["cmd"], i
        assert t["audit"]["drawn"]["light"] and not p["audit"]["drawn"]["light"]
        # every drawn part stands where the PC's does
        for repo in t["repos"]:
            at = {k["key"]: k["rect"] for k in parts(p, repo)}
            assert all(k["rect"] == at[k["key"]] for k in parts(t, repo)), (i, repo)


def test_a_far_part_that_takes_a_mark_is_drawn_and_measured(out: dict[str, Any]) -> None:
    before, marked = out["arrange:touch"][1], out["arrange:touch"][2]
    pc = out["arrange:pc"][2]
    assert LAST not in [k[2:] for k in keys(before, BIG)]  # far from the first view
    mine = next(k for k in parts(marked, BIG) if k["key"] == f"n:{LAST}")
    theirs = next(k for k in parts(pc, BIG) if k["key"] == f"n:{LAST}")
    assert not mine["lite"] and mine["marks"] == theirs["marks"] == 3
    assert mine["rect"] == theirs["rect"]
    assert marked["audit"]["drawn"]["pinned"] == pc["audit"]["drawn"]["pinned"] >= 2
    for later in out["arrange:touch"][3:]:
        assert f"n:{LAST}" in keys(later, BIG) and f"n:{FIRST}" in keys(later, BIG)  # kept wherever the camera goes


def test_zoom_and_pan_lay_out_route_and_compose_nothing(out: dict[str, Any]) -> None:
    shots = out["arrange:touch"]
    for i in (3, 4):  # zin, drag
        for name in ("routes", "measures", "composes"):
            assert shots[i]["audit"][name] == shots[i - 1]["audit"][name], (i, name)
    cam = out["camera:touch"]
    for i in (2, 3, 4, *range(5, 14)):
        for name in ("routes", "measures", "composes"):
            assert cam[i]["audit"][name] == cam[i - 1]["audit"][name], (i, name)


# --- T-07 -------------------------------------------------------------------------------------------------------


def test_pressing_selects_and_opens_the_panel_in_either_level(out: dict[str, Any]) -> None:
    touch, pc = out["press:touch"], out["press:pc"]
    tapped = touch[2]
    assert tapped["panel"] and tapped["audit"]["drawn"]["level"] == "detail"
    for i in (2, 8, 9, 10):
        t, p = touch[i], pc[i]
        assert t["panel"] == p["panel"], i
        at = {k["key"]: k["cls"] for k in parts(p, BIG)}
        assert all(k["cls"] == at[k["key"]] for r in t["repos"] for k in parts(t, r) if r == BIG), i
    plain = touch[8]
    assert plain["audit"]["drawn"]["level"] == "lite"
    sel = next(k for k in parts(plain, BIG) if k["key"] == f"n:{FIRST}")
    assert not plain["panel"]
    assert "is-sel" in sel["cls"] and not sel["lite"]  # the selection is drawn as now
    assert all("is-poff" in k["cls"] for k in parts(plain, SMALL)) and all(
        k["lite"] for k in parts(plain, SMALL)
    )  # the other frames fade
    head = next(k for k in parts(touch[9], BIG) if k["key"] == f"n:{EPIC}")
    assert "is-sel" in head["cls"] and not touch[9]["panel"]
    hl = touch[10]
    assert any("is-hl" in k["cls"] for k in parts(hl, BIG) if k["lite"]) and any(
        "is-dim" in k["cls"] for k in parts(hl, BIG)
    )


def test_the_selection_and_the_focus_stay_drawn_and_the_panel_list_brings_its_part(out: dict[str, Any]) -> None:
    shots = out["press:touch"]
    assert f"n:{FIRST}" in keys(shots[3], BIG)  # the selection after a far pan
    went = shots[4]
    assert f"n:{LAST}" in keys(went, BIG) and went["transform"] != shots[3]["transform"]
    assert went["transform"] == out["press:pc"][4]["transform"]  # the camera goes to it as on a PC
    part = next(k for k in parts(went, BIG) if k["key"] == f"n:{LAST}")
    v = view_of(went)
    cx, cy = (part["rect"][0] + part["rect"][2]) / 2, (part["rect"][1] + part["rect"][3]) / 2
    assert v["x1"] < cx < v["x2"] and v["y1"] < cy < v["y2"]
    assert shots[5]["focused"] == f"{BIG}#n:{LAST}"
    far = shots[6]
    assert f"n:{LAST}" in keys(far, BIG) and far["focused"] == f"{BIG}#n:{LAST}"
    assert not meets(
        next(k for k in parts(far, BIG) if k["key"] == f"n:{LAST}")["rect"], far["audit"]["drawn"]["window"]
    )


def test_the_line_check_draws_every_part_and_comes_back(out: dict[str, Any]) -> None:
    touch, pc = out["press:touch"], out["press:pc"]
    t, p = touch[11], pc[11]
    assert t["edge"] == p["edge"] and t["edge"]["total"]["missing"] == 0
    assert t["audit"]["drawn"]["nodes"] == touch[10]["audit"]["drawn"]["nodes"]
    a, b = out["arrange:touch"][12], out["arrange:pc"][12]
    assert a["edge"] == b["edge"] and a["edge"]["total"]["missing"] == 0
    assert a["audit"]["drawn"]["nodes"] == out["arrange:touch"][11]["audit"]["drawn"]["nodes"]
    thrown = touch[12]
    assert thrown["edge"] == {"threw": "the measuring failed"}
    assert thrown["audit"]["drawn"]["nodes"] == touch[10]["audit"]["drawn"]["nodes"]
    assert [k["uid"] for k in parts(thrown, BIG)] != [] and keys(thrown, BIG) == keys(touch[10], BIG)


def test_a_moving_draws_both_ends_and_ends_at_the_end_window(out: dict[str, Any]) -> None:
    shots, pc = out["arrange:touch"], out["arrange:pc"]
    start, end = shots[6], shots[7]
    assert start["audit"]["animating"] and not end["audit"]["animating"]
    end_view = view_of(end)
    for repo in end["repos"]:
        want = {k["key"] for k in parts(pc[7], repo) if meets(k["rect"], end_view)}
        assert want <= set(keys(start, repo)), repo
    assert end["audit"]["drawn"]["window"] == pytest.approx(window_of(end_view))
    for repo in end["repos"]:
        assert keys(end, repo) == expected(
            end, pc[7], repo, compact(pc[7], repo) | {f"n:{LAST}", f"n:{FIRST}"} & set(keys(pc[7], repo))
        )


def test_a_layout_changed_under_the_drawn_parts_is_drawn_again(out: dict[str, Any]) -> None:
    shots, pc = out["revision:touch"], out["revision:pc"]
    for t, p in zip(shots, pc, strict=True):
        assert t["audit"]["frames"] == p["audit"]["frames"]
    last = shots[-1]
    for repo in last["repos"]:
        assert keys(last, repo) == expected(last, pc[-1], repo, compact(pc[-1], repo))


def test_the_focused_cleanup_button_stays(out: dict[str, Any]) -> None:
    shots = out["chip:touch"]
    assert not any(k.startswith("c:") for k in keys(shots[1], BIG))
    chip = shots[3]["focused"]
    assert chip and chip.startswith(f"{BIG}#c:")
    far = shots[4]
    assert not meets(
        next(k for k in parts(far, BIG) if k["key"] == chip.split("#", 1)[1])["rect"], far["audit"]["drawn"]["window"]
    )
    assert far["focused"] == chip and chip.split("#", 1)[1] in keys(far, BIG)


def test_the_plain_parts_css_drops_their_shadow_and_adds_no_colour() -> None:
    css = (ASSETS / "views" / "allgraph.css").read_text(encoding="utf-8")
    shadow = ".gx .ax-body > .gx-box.is-lite:not(.is-sel):not(.is-hl), .gx .ax-body > .gx-frame.is-lite:not(.is-sel) { box-shadow: none; }"
    assert shadow in css
    assert ".gx .gx-box.is-lite { padding: 0; }" in css
    assert ".gx .gx-frame.is-lite > .gx-fh { min-height: 22px; }" in css


def test_a_focused_plain_box_chosen_by_its_key_is_drawn_as_now_and_keeps_the_focus(out: dict[str, Any]) -> None:
    shots, pc = out["press:touch"], out["press:pc"]
    focused, chosen, panned = shots[13], shots[14], shots[15]
    assert focused["audit"]["drawn"]["level"] == "lite" and focused["focused"] == f"{BIG}#n:{OTHER}"
    part = next(k for k in parts(chosen, BIG) if k["key"] == f"n:{OTHER}")
    assert not part["lite"] and "is-sel" in part["cls"] and not chosen["panel"]
    assert (
        part["html"] is None and part["cls"] == next(k for k in parts(pc[14], BIG) if k["key"] == f"n:{OTHER}")["cls"]
    )
    assert chosen["focused"] == f"{BIG}#n:{OTHER}"
    assert next(k for k in parts(panned, BIG) if k["key"] == f"n:{OTHER}")["uid"] == part["uid"]
    for shot in (chosen, panned):
        d = shot["audit"]["drawn"]["repos"][BIG]
        assert d["lite"] == sum(k["lite"] for k in parts(shot, BIG)) == d["nodes"] - len(compact(pc[14], BIG)) - 1


def test_a_moving_from_the_detail_level_draws_its_end_at_its_first_step(out: dict[str, Any]) -> None:
    shots, pc = out["move:touch"], out["move:pc"]
    first, start, end = shots[1], shots[2], shots[3]
    assert (
        first["audit"]["drawn"]["level"] == "detail"
        and first["audit"]["drawn"]["nodes"] < first["audit"]["drawn"]["total"]
    )
    assert start["audit"]["animating"] and not end["audit"]["animating"]
    assert end["audit"]["s"] < 0.3 and end["audit"]["drawn"]["level"] == "lite"
    end_view = view_of(end)
    for repo in end["repos"]:
        want = {k["key"] for k in parts(pc[3], repo) if meets(k["rect"], end_view)}
        assert want and want <= set(keys(start, repo)), repo
    assert end["audit"]["drawn"]["window"] == pytest.approx(window_of(end_view))


# --- T-11 (R-08) ------------------------------------------------------------------------------------------------


def test_a_touch_device_has_one_worker_prepares_nothing_and_still_arranges_on_it(out: dict[str, Any]) -> None:
    shots = out["worker:touch"][2:]
    assert all(s["audit"]["workers"] == 1 for s in shots)
    idle = shots[2]
    assert idle["posts"] == shots[1]["posts"] == 2 and idle["audit"]["prepared"] is False and idle["made"] == 1
    pressed = shots[3]
    assert pressed["audit"]["pending"] and pressed["waiting"] >= 1 and pressed["busyAttr"] == "true"
    assert pressed["audit"]["workersAlive"] == 1
    drawn = shots[4]
    assert not drawn["audit"]["pending"] and drawn["busyAttr"] is None and drawn["waiting"] == 0
    assert drawn["audit"]["plan"]["kind"] == "fit" and drawn["audit"]["frames"] != shots[2]["audit"]["frames"]
    rested = shots[6]
    assert rested["terminated"] >= 1 and rested["audit"]["workersAlive"] == 0
    assert rested["posts"] == drawn["posts"]  # nothing asked ahead while it rested
    again, answered = shots[8], shots[9]
    assert again["made"] == rested["made"] + 1 and again["audit"]["pending"] and again["busyAttr"] == "true"
    assert not answered["audit"]["pending"] and answered["busyAttr"] is None
    # the placement is the PC's
    pc = out["worker:pc"][2:]
    for i in (4, 5, 7, 9):
        for name in ("frames", "wraps", "rows", "plan", "world"):
            assert shots[i]["audit"][name] == pc[i]["audit"][name], (i, name)


def test_a_pc_keeps_its_workers_and_prepares_ahead(out: dict[str, Any]) -> None:
    shots = out["worker:pc"][2:]
    size = shots[0]["audit"]["workers"]
    assert size >= 1 and all(s["audit"]["workers"] == size for s in shots)
    assert shots[2]["posts"] > shots[1]["posts"]  # the press made ahead in the idle moment
    assert shots[6]["terminated"] == 0 and shots[6]["audit"]["workersAlive"] == shots[6]["made"]  # never stopped


def test_a_touch_device_keeps_two_routings_per_repository_and_a_pc_four(out: dict[str, Any]) -> None:
    for side in ("touch", "pc"):
        _, _pressed, rewrapped, again = out[f"keep-rewrap:{side}"]
        # arrange, rewrap, arrange: the second arrange draws a new arrangement and routes nothing (two kept suffice)
        assert rewrapped["audit"]["last"]["kind"] == "width" and again["audit"]["last"]["kind"] == "fit"
        assert again["audit"]["last"]["same"] is False and again["audit"]["routes"] == rewrapped["audit"]["routes"]
    # arrange, another range and back, arrange: a PC kept the first arrangement's routings, a touch device let them go
    _, pressed, other, back, again = out["keep-range:pc"]
    assert again["audit"]["routes"] == back["audit"]["routes"] == other["audit"]["routes"]
    _, tpressed, tother, tback, tagain = out["keep-range:touch"]
    assert tback["audit"]["routes"] > tother["audit"]["routes"] and tagain["audit"]["routes"] > tback["audit"]["routes"]
    assert (
        tagain["audit"]["wraps"] == again["audit"]["wraps"] == pressed["audit"]["wraps"] == tpressed["audit"]["wraps"]
    )
    for name in ("frames", "rows", "plan", "world"):
        assert tagain["audit"][name] == again["audit"][name], name
