"""The cross-repository structure's frames, computed by `views/allgraph/compose.js` in node (iss-00614 T-01, T-02).

`tests/js/dashboard_allgraph_compose.mjs` loads the pure module without a DOM and returns its frames. The inputs are
synthetic: the nine registrations of the shape this PC has (company-os holding two businesses and their products,
spec-dock and orca-web outside), with keys only and no paths.
"""

from __future__ import annotations

from itertools import combinations, pairwise
import json
import subprocess
from typing import TYPE_CHECKING, Any

from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node

if TYPE_CHECKING:
    from pathlib import Path

HARNESS = ROOT / "tests" / "js" / "dashboard_allgraph_compose.mjs"
REPO = {
    "head": 40,
    "warn": 24,
    "line": 28,
    "pad": 16,
    "gap": 16,
    "minW": 360,
    "headW": 280,
    "margin": 8,
    # iss-00617 D-03: the command band of a frame and the band "ほかの場所" above every frame
    "band": 48,
    "bandTop": 16,
    "other": 56,
    "otherTop": 16,
}

SHAPE = {
    "company-os": None,
    "housing-lifecycle": "company-os",
    "taikyohiyou_project": "housing-lifecycle",
    "input-devices": "company-os",
    "generic-mona": "input-devices",
    "tenting-cradle": "input-devices",
    "yubisaki": "input-devices",
    "spec-dock": None,
    "orca-web": None,
}


def key(name: str) -> str:
    return f"github.com/o/{name}"


def repos(shape: dict[str, str | None] = SHAPE) -> list[dict[str, Any]]:
    """The list API's order: the keys sorted."""
    return [
        {"repository": key(n), "parent": key(p) if p else None, "owner": "o", "name": n}
        for n, p in sorted(shape.items(), key=lambda kv: key(kv[0]))
    ]


def ok(w: int = 600, h: int = 300, shown: int = 5, scopes: int | None = None, warns: int = 0, alerts: int = 0) -> dict:
    return {
        "status": "ok",
        "w": w,
        "h": h,
        "shown": shown,
        "scopes": shown if scopes is None else scopes,
        "warns": warns,
        "alerts": alerts,
    }


def quiet(scopes: int = 4, warns: int = 0, alerts: int = 0) -> dict:
    return ok(0, 0, 0, scopes, warns, alerts) | {"w": 500, "h": 200}


def empty() -> dict:
    return ok(0, 0, 0, 0)


def all_ok() -> dict[str, dict]:
    return {key(n): ok(500 + 40 * i, 200 + 30 * i) for i, n in enumerate(SHAPE)}


def run(
    tmp_path: Path,
    cases: dict[str, Any],
    body_width: list[list[int]] | None = None,
    anchor: list[list[Any]] | None = None,
) -> dict[str, Any]:
    path = tmp_path / "request.json"
    path.write_text(
        json.dumps({"cases": cases, "bodyWidth": body_width or [], "anchor": anchor or []}), encoding="utf-8"
    )
    result = subprocess.run(
        [_node(), str(HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=120, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def one(tmp_path: Path, case: dict[str, Any]) -> dict[str, Any]:
    return run(tmp_path, {"c": case})["cases"]["c"]


def inside(outer: dict, inner: dict) -> bool:
    return (
        outer["x1"] <= inner["x1"]
        and inner["x2"] <= outer["x2"]
        and outer["y1"] <= inner["y1"]
        and inner["y2"] <= outer["y2"]
    )


def apart(a: dict, b: dict) -> bool:
    return a["x2"] <= b["x1"] or b["x2"] <= a["x1"] or a["y2"] <= b["y1"] or b["y2"] <= a["y1"]


def body_rect(f: dict) -> dict:
    b = f["body"]
    return {"x1": b["x"], "y1": b["y"], "x2": b["x"] + b["w"], "y2": b["y"] + b["h"]}


def check_no_overlap(out: dict, shape: dict[str, str | None] = SHAPE) -> None:
    """A child is inside its parent, apart from the parent's body and from its siblings (iss-00629 R-01)."""
    frames = out["frames"]
    kids: dict[str | None, list[str]] = {}
    for n, p in shape.items():
        if key(n) in frames:
            kids.setdefault(key(p) if p and key(p) in frames else None, []).append(key(n))
    for parent, children in kids.items():
        for c in children:
            if parent:
                assert inside(frames[parent], frames[c]), (parent, c)
                assert apart(body_rect(frames[parent]), frames[c]), (parent, c)
        for a, b in combinations(children, 2):
            assert apart(frames[a], frames[b]), (a, b)


def check_rows(out: dict, width: int, shape: dict[str, str | None] = SHAPE) -> None:
    """iss-00629 R-01: in a frame, a row of two or more (the graph and the children) fits in bodyWidth of its depth."""
    frames = out["frames"]
    for f in frames.values():
        kids = [frames[key(n)] for n, p in shape.items() if p and key(p) == f["key"] and key(n) in frames]
        items = ([body_rect(f)] if f["body"]["kind"] == "graph" else []) + kids
        limit = max(REPO["minW"], width - 2 * REPO["margin"] - 2 * REPO["pad"] * (f["depth"] + 1))
        rows: dict[float, list[dict]] = {}
        for it in items:
            rows.setdefault(it["y1"], []).append(it)
        for row in rows.values():
            if len(row) > 1:
                assert max(it["x2"] for it in row) <= f["x1"] + REPO["pad"] + limit, f["key"]


# --- T-01: the nesting ------------------------------------------------------------------------------------------


def test_the_nine_registrations_nest_as_the_company_does(tmp_path: Path) -> None:
    out = run(tmp_path, {"pc": {"repos": repos(), "sizes": all_ok(), "options": {"range": "all", "width": 1400}}})
    assert out["REPO"] == REPO
    got = out["cases"]["pc"]
    f = got["frames"]
    assert set(f) == {key(n) for n in SHAPE}
    co = f[key("company-os")]
    for n in (
        "housing-lifecycle",
        "input-devices",
        "taikyohiyou_project",
        "generic-mona",
        "tenting-cradle",
        "yubisaki",
    ):
        assert inside(co, f[key(n)]), n
    assert inside(f[key("housing-lifecycle")], f[key("taikyohiyou_project")])
    for n in ("generic-mona", "tenting-cradle", "yubisaki"):
        assert inside(f[key("input-devices")], f[key(n)]), n
    for n in ("spec-dock", "orca-web"):
        assert apart(co, f[key(n)]), n
    check_no_overlap(got)
    check_rows(got, 1400)
    depth = {k: v["depth"] for k, v in f.items()}
    assert depth[key("company-os")] == 0 and depth[key("input-devices")] == 1 and depth[key("yubisaki")] == 2
    # depth first, a parent before its children, siblings in the list's order
    assert got["order"] == [
        key(n)
        for n in (
            "company-os",
            "housing-lifecycle",
            "taikyohiyou_project",
            "input-devices",
            "generic-mona",
            "tenting-cradle",
            "yubisaki",
            "orca-web",
            "spec-dock",
        )
    ]
    # every frame is inside the world's margin
    for v in f.values():
        assert v["x1"] >= REPO["margin"] and v["y1"] >= REPO["margin"]
        assert v["x2"] <= got["width"] - REPO["margin"] and v["y2"] <= got["height"] - REPO["margin"]


def test_a_frame_stacks_its_heading_warnings_band_body_and_shelf(tmp_path: Path) -> None:
    sizes = all_ok()
    sizes[key("input-devices")] = ok(700, 260, warns=2, alerts=1)
    got = one(tmp_path, {"repos": repos(), "sizes": sizes, "options": {"range": "all", "width": 1400}})
    f = got["frames"][key("input-devices")]
    assert f["head"] == {"x1": f["x1"], "y1": f["y1"], "x2": f["x2"], "y2": f["y1"] + REPO["head"]}
    assert f["warn"] == {"x1": f["x1"], "y1": f["y1"] + 40, "x2": f["x2"], "y2": f["y1"] + 40 + 48}
    assert f["band"] == {"x1": f["x1"], "y1": f["y1"] + 88, "x2": f["x2"], "y2": f["y1"] + 88}
    assert f["body"] == {"kind": "graph", "x": f["x1"] + REPO["pad"], "y": f["y1"] + 88, "w": 700, "h": 260}
    kids = [got["frames"][key(n)] for n in ("generic-mona", "tenting-cradle", "yubisaki")]
    assert min(k["y1"] for k in kids) == f["y1"] + 88 + 260 + REPO["pad"]
    assert min(k["x1"] for k in kids) == f["x1"] + REPO["pad"]
    assert f["y2"] == max(k["y2"] for k in kids) + REPO["pad"]
    # a frame without children: the body and the bottom padding
    leaf = got["frames"][key("spec-dock")]
    assert leaf["y2"] == leaf["body"]["y"] + leaf["body"]["h"] + REPO["pad"]
    assert leaf["x2"] - leaf["x1"] == max(REPO["headW"], leaf["body"]["w"]) + 2 * REPO["pad"]


def test_the_top_level_and_the_shelves_wrap_at_their_widths(tmp_path: Path) -> None:
    width = 1400
    got = one(tmp_path, {"repos": repos(), "sizes": all_ok(), "options": {"range": "all", "width": width}})
    f = got["frames"]
    tops = [f[key(n)] for n in ("company-os", "orca-web", "spec-dock")]
    # the top level wraps at the width less the margins: no frame past it unless alone on its row
    rows: dict[float, list[dict]] = {}
    for t in tops:
        rows.setdefault(t["y1"], []).append(t)
    for row in rows.values():
        if len(row) > 1:
            assert max(t["x2"] for t in row) <= width - REPO["margin"]
    assert len(rows) >= 2
    # a shelf wraps at its parent's usable body width (bodyWidth of the parent's depth), not at the body's width
    parent = f[key("input-devices")]
    limit = max(REPO["minW"], width - 2 * REPO["margin"] - 2 * REPO["pad"] * 2)
    kids = sorted((f[key(n)] for n in ("generic-mona", "tenting-cradle", "yubisaki")), key=lambda k: (k["y1"], k["x1"]))
    for k in kids:
        assert k["x2"] - (parent["x1"] + REPO["pad"]) <= limit or k["x1"] == parent["x1"] + REPO["pad"]
    assert len({k["y1"] for k in kids}) >= 2  # 692 + 732 + 772 and the gaps are wider than the limit 1320
    first_row = [k for k in kids if k["y1"] == kids[0]["y1"]]
    for a, b in pairwise(first_row):
        assert b["x1"] == a["x2"] + REPO["gap"]
    # iss-00629 R-01: the graph (620) + gap + generic-mona (692) = 1328 is past 1320, so the children start below it
    body = parent["body"]
    assert min(k["y1"] for k in kids) == body["y"] + body["h"] + REPO["gap"]
    check_no_overlap(got)
    check_rows(got, width)


SIDE = {"p": None, "a": "p", "b": "p", "c": "p"}


def test_children_that_fit_sit_right_of_the_parents_graph_and_the_rest_wrap(tmp_path: Path) -> None:
    # bodyWidth(1400, 0) = 1352; the graph 600, a and b 332 each: 600 + 16 + 332 + 16 + 332 = 1296 fit, c (432) not
    sizes = {key("p"): ok(600, 400), key("a"): ok(300, 100), key("b"): ok(300, 500), key("c"): ok(400, 100)}
    got = one(tmp_path, {"repos": repos(SIDE), "sizes": sizes, "options": {"range": "all", "width": 1400}})
    assert got["order"] == [key(n) for n in ("p", "a", "b", "c")]
    f = got["frames"]
    p, a, b, c = (f[key(n)] for n in ("p", "a", "b", "c"))
    assert p["body"] == {"kind": "graph", "x": p["x1"] + REPO["pad"], "y": p["y1"] + REPO["head"], "w": 600, "h": 400}
    assert a["y1"] == b["y1"] == p["body"]["y"]
    assert a["x1"] == p["body"]["x"] + 600 + REPO["gap"]
    assert b["x1"] == a["x2"] + REPO["gap"]
    # the row is as tall as its tallest: b (40 + 500 + 16 = 556)
    assert b["y2"] - b["y1"] == 556
    assert (c["x1"], c["y1"]) == (p["body"]["x"], p["body"]["y"] + 556 + REPO["gap"])
    assert p["y2"] == c["y2"] + REPO["pad"]
    assert p["x2"] - p["x1"] == 1296 + 2 * REPO["pad"]
    check_no_overlap(got, SIDE)
    check_rows(got, 1400, SIDE)


def test_a_graph_wider_than_the_body_width_puts_every_child_below_it(tmp_path: Path) -> None:
    # F-01: the graph alone is past bodyWidth(1400, 0) = 1352
    sizes = {key("p"): ok(1400, 400), key("a"): ok(300, 100), key("b"): ok(300, 100), key("c"): ok(300, 100)}
    got = one(tmp_path, {"repos": repos(SIDE), "sizes": sizes, "options": {"range": "all", "width": 1400}})
    f = got["frames"]
    p, a, b, c = (f[key(n)] for n in ("p", "a", "b", "c"))
    below = p["body"]["y"] + 400 + REPO["gap"]
    assert a["y1"] == b["y1"] == c["y1"] == below
    assert a["x1"] == p["body"]["x"] and b["x1"] == a["x2"] + REPO["gap"] and c["x1"] == b["x2"] + REPO["gap"]
    assert p["x2"] - p["x1"] == 1400 + 2 * REPO["pad"]
    assert inside(p, c)
    check_no_overlap(got, SIDE)
    check_rows(got, 1400, SIDE)


def test_a_parent_without_a_graph_puts_its_children_below_its_line(tmp_path: Path) -> None:
    # loading, empty and quiet in all: one line, then the padding; in next, an empty body: right below the heading
    narrow = {key(n): ok(300, 100) for n in ("a", "b", "c")}
    cases = {
        "loading": {
            "repos": repos(SIDE),
            "sizes": {**narrow, key("p"): {"status": "loading"}},
            "options": {"range": "all", "width": 1400},
        },
        "empty": {
            "repos": repos(SIDE),
            "sizes": {**narrow, key("p"): empty()},
            "options": {"range": "all", "width": 1400},
        },
        "quiet": {
            "repos": repos(SIDE),
            "sizes": {**narrow, key("p"): quiet()},
            "options": {"range": "all", "width": 1400},
        },
        "next": {
            "repos": repos(SIDE),
            "sizes": {**narrow, key("p"): quiet()},
            "options": {"range": "next", "width": 1400},
        },
    }
    out = run(tmp_path, cases)["cases"]
    for name, top in (
        ("loading", REPO["line"] + REPO["pad"]),
        ("empty", REPO["line"] + REPO["pad"]),
        ("quiet", REPO["line"] + REPO["pad"]),
        ("next", 0),
    ):
        f = out[name]["frames"]
        p = f[key("p")]
        assert p["body"]["kind"] != "graph", name
        assert {f[key(n)]["y1"] for n in ("a", "b", "c")} == {p["y1"] + REPO["head"] + top}, name
        assert f[key("a")]["x1"] == p["x1"] + REPO["pad"], name
        check_no_overlap(out[name], SIDE)


def test_body_width_is_the_width_less_the_margins_and_paddings_with_a_floor(tmp_path: Path) -> None:
    out = run(tmp_path, {}, [[1400, 0], [1400, 1], [1400, 2], [450, 2], [300, 0], [600, 2]])
    assert out["bodyWidth"] == [1400 - 16 - 32, 1400 - 16 - 64, 1400 - 16 - 96, 360, 360, 600 - 16 - 96]


def test_a_parent_not_in_the_list_or_a_cycle_puts_the_repository_at_the_top_once(tmp_path: Path) -> None:
    shape = {"a": "missing", "b": "c", "c": "b", "d": "b", "e": None}
    rs = repos(shape)
    for r in rs:
        if r["name"] == "a":
            r["parent"] = "github.com/o/not-listed"
    sizes = {key(n): ok(400, 200) for n in shape}
    got = one(tmp_path, {"repos": rs, "sizes": sizes, "options": {"range": "all", "width": 1400}})
    assert got["order"] == [key("a"), key("b"), key("d"), key("c"), key("e")]
    assert len(got["order"]) == len(set(got["order"]))
    f = got["frames"]
    assert f[key("a")]["depth"] == 0 and f[key("b")]["depth"] == 0 and f[key("c")]["depth"] == 0
    assert f[key("d")]["depth"] == 1 and inside(f[key("b")], f[key("d")])


def test_only_the_keys_and_the_parents_are_needed(tmp_path: Path) -> None:
    rs = [{"repository": r["repository"], "parent": r["parent"]} for r in repos()]
    got = one(tmp_path, {"repos": rs, "sizes": all_ok(), "options": {"range": "all", "width": 1400}})
    assert len(got["order"]) == 9
    check_no_overlap(got)


# --- T-02: what next shows, and the band ------------------------------------------------------------------------


def _next_sizes() -> dict[str, dict]:
    sizes = {key(n): quiet() for n in SHAPE}
    sizes[key("company-os")] = empty()  # no Scope: an empty container
    sizes[key("housing-lifecycle")] = quiet()  # Scopes, none shown: a quiet container of a visible grandchild
    sizes[key("taikyohiyou_project")] = ok(500, 220)
    sizes[key("input-devices")] = quiet(warns=1)  # an info warning only: not shown without a visible child
    sizes[key("generic-mona")] = quiet(warns=1)  # info only, no child: hidden
    sizes[key("tenting-cradle")] = quiet(warns=1, alerts=1)  # a warning that is not info: shown
    sizes[key("spec-dock")] = {"status": "loading"}
    del sizes[key("orca-web")]  # no size yet: loading
    sizes[key("yubisaki")] = {"status": "failed", "warns": 1, "alerts": 1}
    return sizes


def test_next_hides_what_has_nothing_to_show_and_keeps_the_containers(tmp_path: Path) -> None:
    got = one(tmp_path, {"repos": repos(), "sizes": _next_sizes(), "options": {"range": "next", "width": 1400}})
    f = got["frames"]
    assert key("generic-mona") not in f
    assert set(f) == {key(n) for n in SHAPE} - {key("generic-mona")}
    assert f[key("company-os")]["body"] == {
        "kind": "empty",
        "x": f[key("company-os")]["x1"] + 16,
        "y": f[key("company-os")]["y1"] + 40,
        "w": 0,
        "h": 0,
    }
    assert f[key("housing-lifecycle")]["body"]["kind"] == "quiet" and f[key("housing-lifecycle")]["body"]["h"] == 0
    assert f[key("input-devices")]["body"]["kind"] == "quiet" and f[key("input-devices")]["body"]["h"] == 0
    assert f[key("tenting-cradle")]["body"]["kind"] == "quiet" and f[key("tenting-cradle")]["body"]["h"] == 0
    assert f[key("taikyohiyou_project")]["body"]["kind"] == "graph"
    assert f[key("spec-dock")]["body"]["kind"] == "loading" and f[key("spec-dock")]["body"]["h"] == REPO["line"]
    assert f[key("orca-web")]["body"]["kind"] == "loading"
    assert f[key("yubisaki")]["body"]["kind"] == "failed" and f[key("yubisaki")]["body"]["h"] == 0
    # a container's shelf starts right below its heading (no padding after a body of height 0), children side by side
    co = f[key("company-os")]
    hl, ind = f[key("housing-lifecycle")], f[key("input-devices")]
    assert hl["y1"] == co["y1"] + REPO["head"] == ind["y1"]
    assert hl["x2"] + REPO["gap"] == ind["x1"]
    kids = [f[key(n)] for n in ("tenting-cradle", "yubisaki")]
    assert kids[0]["y1"] == kids[1]["y1"] == ind["y1"] + REPO["head"] + REPO["warn"]
    # a frame with no body and no child: heading, warnings and the bottom padding
    yb = f[key("yubisaki")]
    assert yb["y2"] - yb["y1"] == REPO["head"] + REPO["warn"] + REPO["pad"]
    check_no_overlap(got)


def test_next_with_nothing_anywhere_shows_no_frame(tmp_path: Path) -> None:
    sizes = {key(n): quiet() for n in SHAPE}
    got = one(tmp_path, {"repos": repos(), "sizes": sizes, "options": {"range": "next", "width": 1400}})
    assert got["order"] == [] and got["frames"] == {}


def test_all_and_now_show_every_frame_with_a_line_for_no_scope_and_nothing_shown(tmp_path: Path) -> None:
    sizes = _next_sizes()
    cases = {r: {"repos": repos(), "sizes": sizes, "options": {"range": r, "width": 1400}} for r in ("all", "now")}
    out = run(tmp_path, cases)["cases"]
    for r in ("all", "now"):
        f = out[r]["frames"]
        assert set(f) == {key(n) for n in SHAPE}, r
        assert f[key("company-os")]["body"]["kind"] == "empty" and f[key("company-os")]["body"]["h"] == REPO["line"]
        assert f[key("generic-mona")]["body"]["kind"] == "quiet" and f[key("generic-mona")]["body"]["h"] == REPO["line"]
        assert f[key("generic-mona")]["body"]["w"] == 0
        co = f[key("company-os")]
        # with a body of one line, the shelf is the padding below it
        assert min(f[key(n)]["y1"] for n in ("housing-lifecycle", "input-devices")) == co["y1"] + 40 + 28 + 16
        check_no_overlap(out[r])


def test_a_band_moves_the_body_and_the_shelf_down_and_no_band_is_zero(tmp_path: Path) -> None:
    plain: dict[str, Any] = {"range": "all", "width": 1400}
    base: dict[str, Any] = {"repos": repos(), "sizes": all_ok(), "options": plain}
    zeros = {key(n): 0 for n in SHAPE}
    cases = {
        "none": {"repos": base["repos"], "sizes": base["sizes"]},
        "plain": base,
        "empty": {**base, "options": {**plain, "bands": {}}},
        "zeros": {**base, "options": {**plain, "bands": zeros}},
        "band": {**base, "options": {**plain, "bands": {key("input-devices"): 30}}},
        "next_none": {**base, "options": {"range": "next", "width": 1400}},
        "next_zeros": {**base, "options": {"range": "next", "width": 1400, "bands": zeros}},
    }
    out = run(tmp_path, cases)["cases"]
    assert out["plain"] == out["empty"] == out["zeros"]
    assert out["next_none"] == out["next_zeros"]
    # without options: all and no wrap width given still composes (the defaults)
    assert len(out["none"]["order"]) == 9
    a = out["plain"]["frames"][key("input-devices")]
    b = out["band"]["frames"][key("input-devices")]
    assert b["band"] == {"x1": b["x1"], "y1": b["y1"] + REPO["head"], "x2": b["x2"], "y2": b["y1"] + REPO["head"] + 30}
    assert b["body"]["y"] - b["y1"] == a["body"]["y"] - a["y1"] + 30
    assert (b["y2"] - b["y1"]) == (a["y2"] - a["y1"]) + 30
    for n in ("generic-mona", "tenting-cradle", "yubisaki"):
        assert out["band"]["frames"][key(n)]["y1"] - b["y1"] == out["plain"]["frames"][key(n)]["y1"] - a["y1"] + 30
    check_no_overlap(out["band"])


def test_a_band_moves_the_graph_the_children_beside_it_and_their_children_down(tmp_path: Path) -> None:
    # T-02 with iss-00629's rows: p's graph with a (and a's child g) and b beside it
    shape = {"p": None, "a": "p", "b": "p", "g": "a"}
    sizes = {key("p"): ok(500, 600), key("a"): ok(300, 100), key("b"): ok(300, 100), key("g"): ok(200, 80)}
    opts: dict[str, Any] = {"range": "all", "width": 1400}
    cases = {
        "plain": {"repos": repos(shape), "sizes": sizes, "options": opts},
        "zeros": {"repos": repos(shape), "sizes": sizes, "options": {**opts, "bands": {key(n): 0 for n in shape}}},
        "band": {"repos": repos(shape), "sizes": sizes, "options": {**opts, "bands": {key("p"): 30}}},
    }
    out = run(tmp_path, cases)["cases"]
    assert out["plain"] == out["zeros"]
    pa, pb = out["plain"]["frames"], out["band"]["frames"]
    assert pa[key("a")]["y1"] == pa[key("p")]["body"]["y"]  # a sits beside the graph
    p = pb[key("p")]
    assert p["band"] == {"x1": p["x1"], "y1": p["y1"] + REPO["head"], "x2": p["x2"], "y2": p["y1"] + REPO["head"] + 30}
    assert p["body"]["y"] == pa[key("p")]["body"]["y"] + 30
    assert p["y2"] - p["y1"] == pa[key("p")]["y2"] - pa[key("p")]["y1"] + 30
    for n in ("a", "b", "g"):
        assert pb[key(n)]["y1"] == pa[key(n)]["y1"] + 30, n
        assert pb[key(n)]["y2"] == pa[key(n)]["y2"] + 30, n
        assert pb[key(n)]["x1"] == pa[key(n)]["x1"], n
    check_no_overlap(out["band"], shape)
    check_rows(out["band"], 1400, shape)


# --- iss-00617 T-02: the band's width, the frames kept, the band above every frame, and the anchor ------------------


def test_without_the_new_options_the_result_is_todays_with_no_other(tmp_path: Path) -> None:
    plain: dict[str, Any] = {"range": "all", "width": 1400}
    cases = {
        "plain": {"repos": repos(SIDE), "sizes": {key(n): ok(300, 100) for n in SIDE}, "options": plain},
        "empty": {
            "repos": repos(SIDE),
            "sizes": {key(n): ok(300, 100) for n in SIDE},
            "options": {**plain, "bands": {}, "keep": [], "other": None},
        },
    }
    out = run(tmp_path, cases)["cases"]
    assert out["plain"]["other"] is None
    assert out["plain"] == out["empty"]


def test_a_band_with_a_width_widens_its_frame_only_when_wider(tmp_path: Path) -> None:
    sizes = {key(n): ok(300, 100) for n in SIDE}
    opts: dict[str, Any] = {"range": "all", "width": 1400}
    cases = {
        "plain": {"repos": repos(SIDE), "sizes": sizes, "options": opts},
        "narrow": {"repos": repos(SIDE), "sizes": sizes, "options": {**opts, "bands": {key("a"): {"h": 48, "w": 100}}}},
        "wide": {"repos": repos(SIDE), "sizes": sizes, "options": {**opts, "bands": {key("a"): {"h": 48, "w": 700}}}},
        "number": {"repos": repos(SIDE), "sizes": sizes, "options": {**opts, "bands": {key("a"): 48}}},
    }
    out = run(tmp_path, cases)["cases"]
    a0, an, aw = (out[c]["frames"][key("a")] for c in ("plain", "narrow", "wide"))
    assert an["x2"] - an["x1"] == a0["x2"] - a0["x1"]
    assert out["narrow"] == out["number"]
    assert aw["x2"] - aw["x1"] == 700
    assert aw["band"] == {
        "x1": aw["x1"],
        "y1": aw["y1"] + REPO["head"],
        "x2": aw["x2"],
        "y2": aw["y1"] + REPO["head"] + 48,
    }
    assert aw["body"]["y"] == a0["body"]["y"] + 48 and aw["body"]["w"] == 300
    check_no_overlap(out["wide"], SIDE)


def test_keep_shows_a_frame_with_nothing_in_next_and_its_parent(tmp_path: Path) -> None:
    shape = {"p": None, "a": "p", "b": None}
    sizes = {key("p"): quiet(), key("a"): quiet(), key("b"): ok(300, 100)}
    opts: dict[str, Any] = {"range": "next", "width": 1400}
    cases = {
        "plain": {"repos": repos(shape), "sizes": sizes, "options": opts},
        "keep": {
            "repos": repos(shape),
            "sizes": sizes,
            "options": {**opts, "keep": [key("a")], "bands": {key("a"): 48}},
        },
        "keepB": {"repos": repos(shape), "sizes": sizes, "options": {**opts, "keep": [key("b")]}},
    }
    out = run(tmp_path, cases)["cases"]
    assert out["plain"]["order"] == [key("b")]
    assert out["keep"]["order"] == [key("b"), key("p"), key("a")]
    a = out["keep"]["frames"][key("a")]
    assert a["body"]["kind"] == "quiet" and a["body"]["h"] == 0
    assert a["y2"] - a["y1"] == REPO["head"] + 48 + REPO["pad"]
    assert out["keepB"] == out["plain"]  # keeping a frame already shown changes nothing


def test_other_moves_every_frame_down_and_can_widen_the_world(tmp_path: Path) -> None:
    sizes = {key(n): ok(300, 100) for n in SIDE}
    opts: dict[str, Any] = {"range": "all", "width": 1400}
    cases = {
        "plain": {"repos": repos(SIDE), "sizes": sizes, "options": opts},
        "other": {"repos": repos(SIDE), "sizes": sizes, "options": {**opts, "other": {"h": 56, "w": 200}}},
        "wide": {"repos": repos(SIDE), "sizes": sizes, "options": {**opts, "other": {"h": 56, "w": 3000}}},
    }
    out = run(tmp_path, cases)["cases"]
    p, o, w = out["plain"], out["other"], out["wide"]
    for k in p["frames"]:
        assert o["frames"][k]["y1"] == p["frames"][k]["y1"] + 56
        assert o["frames"][k]["x1"] == p["frames"][k]["x1"]
    assert o["height"] == p["height"] + 56 and o["width"] == p["width"]
    m = REPO["margin"]
    assert o["other"] == {"x1": m, "y1": m, "x2": m + p["width"] - 2 * m, "y2": m + 56}
    assert w["width"] == 3000 + 2 * m and w["other"]["x2"] == m + 3000


def _view(f: dict[str, Any], dy: float = 0) -> dict[str, float]:
    return {"x1": 0, "y1": f["body"]["y"] + dy, "x2": 1400, "y2": f["body"]["y"] + dy + 400}


def test_anchor_shift_keeps_the_top_most_visible_graph_frame(tmp_path: Path) -> None:
    # p's graph with a beside it, z beside p (after it in the list); a band appears in z and above every frame
    shape = {"p": None, "a": "p", "z": None}
    sizes = {key("p"): ok(500, 600), key("a"): ok(300, 100), key("z"): ok(300, 100)}
    opts: dict[str, Any] = {"range": "all", "width": 1400}
    cases = {
        "prev": {"repos": repos(shape), "sizes": sizes, "options": opts},
        "next": {
            "repos": repos(shape),
            "sizes": sizes,
            "options": {**opts, "bands": {key("z"): 48}, "other": {"h": 56, "w": 200}},
        },
        "aband": {"repos": repos(shape), "sizes": sizes, "options": {**opts, "bands": {key("p"): 48}}},
    }
    first = one(tmp_path, cases["prev"])
    pa = first["frames"][key("a")]
    pp = first["frames"][key("p")]
    view_a = {"x1": pa["x1"], "y1": pa["body"]["y"] + 10, "x2": pa["x2"], "y2": pa["body"]["y"] + 50}
    out = run(
        tmp_path,
        cases,
        anchor=[
            ["prev", "next", _view(pp, 20)],  # p's body is the top-most visible: it moves by the band above
            ["prev", "aband", view_a],  # only a's body is in view: a band in p moves it 48 down
            ["prev", "next", {"x1": -500, "y1": -500, "x2": -400, "y2": -400}],  # nothing in view
            ["prev", "prev", _view(pp)],  # nothing changed
        ],
    )
    assert out["anchor"][0] == {"dx": 0, "dy": 56}
    assert out["anchor"][1] == {"dx": 0, "dy": 48}
    assert out["anchor"][2] == {"dx": 0, "dy": 0}
    assert out["anchor"][3] == {"dx": 0, "dy": 0}
    # after the shift the anchored body's origin is where it was on the screen
    s, tx, ty = 0.5, 30.0, 70.0
    nxt = out["cases"]["next"]["frames"][key("p")]["body"]
    d = out["anchor"][0]
    assert (tx - d["dx"] * s + nxt["x"] * s, ty - d["dy"] * s + nxt["y"] * s) == (
        tx + pp["body"]["x"] * s,
        ty + pp["body"]["y"] * s,
    )


def test_anchor_shift_ignores_a_frame_missing_from_the_next_frames(tmp_path: Path) -> None:
    shape: dict[str, str | None] = {"p": None, "b": None}
    alone: dict[str, str | None] = {"b": None}
    cases = {
        "prev": {
            "repos": repos(shape),
            "sizes": {key("p"): ok(300, 100), key("b"): ok(300, 100)},
            "options": {"range": "all", "width": 1400},
        },
        "next": {
            "repos": repos(alone),
            "sizes": {key("b"): ok(300, 100)},
            "options": {"range": "all", "width": 1400},
        },
    }
    first = one(tmp_path, cases["prev"])
    out = run(tmp_path, cases, anchor=[["prev", "next", _view(first["frames"][key("p")])]])
    assert key("p") not in out["cases"]["next"]["frames"]
    assert out["anchor"][0] == {"dx": 0, "dy": 0}


def test_plan_outer_and_inner_limits_wrap_independently(tmp_path: Path) -> None:
    shape = {"p": None, "a": "p", "b": "p", "z": None}
    sizes = {key(n): ok(300, 100) for n in shape}
    opts = {"range": "all", "width": 500}
    base = {"repos": repos(shape), "sizes": sizes}
    out = run(
        tmp_path,
        {
            "default": base | {"options": opts},
            "inner": base | {"options": opts | {"plan": {"limits": {key("p"): 1000}}}},
            "outer": base | {"options": opts | {"plan": {"outer": 1400}}},
        },
    )["cases"]
    default, inner, outer = (out[k]["frames"] for k in ("default", "inner", "outer"))
    assert default[key("a")]["y1"] < default[key("b")]["y1"]
    assert default[key("p")]["y1"] < default[key("z")]["y1"]
    assert inner[key("a")]["y1"] == inner[key("b")]["y1"] == inner[key("p")]["body"]["y"]
    assert inner[key("p")]["y1"] < inner[key("z")]["y1"]
    assert outer[key("p")]["y1"] == outer[key("z")]["y1"]
    assert outer[key("a")]["y1"] < outer[key("b")]["y1"]


def test_compose_records_only_nonempty_containers_and_their_row_starts(tmp_path: Path) -> None:
    shape = {"p": None, "a": "p", "b": "p", "c": "b", "z": None}
    sizes = {key(n): ok(300, 100) for n in ("p", "a", "c")}
    out = one(tmp_path, {"repos": repos(shape), "sizes": sizes, "options": {"width": 700}})
    assert out["rows"] == {
        "": {"ids": [key("p"), key("z")], "starts": [key("p"), key("z")]},
        key("p"): {"ids": ["@", key("a"), key("b")], "starts": ["@", key("b")]},
        key("b"): {"ids": [key("c")], "starts": [key("c")]},
        key("a"): {"ids": ["@"], "starts": ["@"]},
        key("c"): {"ids": ["@"], "starts": ["@"]},
    }


def test_compose_reuses_recorded_rows_after_items_grow(tmp_path: Path) -> None:
    shape = {"p": None, "a": "p", "b": "p", "z": None}
    sizes = {key(n): ok(300, 100) for n in shape}
    base = {"repos": repos(shape), "options": {"width": 700, "plan": {"outer": 1400}}}
    old = one(tmp_path, base | {"sizes": sizes})
    assert old["rows"][key("p")]["starts"] == ["@", key("b")]
    assert old["rows"][""]["starts"] == [key("p")]

    grown = sizes | {key("p"): ok(900, 200)}
    for limit in (500, 2000):
        replay = one(
            tmp_path,
            base
            | {
                "sizes": grown,
                "options": {"width": 500, "plan": {"limits": {key("p"): limit}, "breaks": old["rows"]}},
            },
        )
        assert replay["rows"] == old["rows"]
        frames = replay["frames"]
        p, a, b, z = (frames[key(n)] for n in ("p", "a", "b", "z"))
        assert (a["x1"], a["y1"]) == (p["body"]["x"] + 900 + REPO["gap"], p["body"]["y"])
        assert b["y1"] == a["y1"] + 200 + REPO["gap"]
        assert z["y1"] == p["y1"]
        check_no_overlap(replay, shape)


def test_compose_falls_back_to_width_when_the_recorded_item_order_changes(tmp_path: Path) -> None:
    shape = {"p": None, "a": "p", "b": "p", "x": None, "z": None}
    sizes = {key(n): ok(300, 100) for n in shape}
    listed = repos(shape)
    base = {"repos": listed, "sizes": sizes}
    width = {"outer": 1800, "limits": {key("p"): 1000}}
    old = one(tmp_path, base | {"options": {"width": 500, "plan": width}})
    assert old["rows"][key("p")]["starts"] == ["@"]
    assert old["rows"][""]["starts"] == [key("p")]

    result = one(
        tmp_path,
        base
        | {
            "repos": listed[::-1],
            "options": {"width": 1800, "plan": {"outer": 484, "limits": {key("p"): 452}, "breaks": old["rows"]}},
        },
    )
    assert result["rows"][key("p")] == {"ids": ["@", key("b"), key("a")], "starts": ["@", key("b"), key("a")]}
    top = [key(n) for n in ("z", "x", "p")]
    assert result["rows"][""] == {"ids": top, "starts": top}


def test_compose_without_plan_matches_the_previous_geometry(tmp_path: Path) -> None:
    p, a = key("p"), key("a")
    result = one(
        tmp_path,
        {
            "repos": repos({"p": None, "a": "p"}),
            "sizes": {p: ok(300, 100, warns=1), a: ok(300, 100)},
            "options": {"width": 700, "bands": {p: 48}, "other": {"w": 500, "h": 56}},
        },
    )
    geometry = {name: value for name, value in result.items() if name != "rows"}
    assert geometry == {
        "frames": {
            p: {
                "key": p,
                "depth": 0,
                "x1": 8,
                "y1": 64,
                "x2": 688,
                "y2": 348,
                "head": {"x1": 8, "y1": 64, "x2": 688, "y2": 104},
                "warn": {"x1": 8, "y1": 104, "x2": 688, "y2": 128},
                "band": {"x1": 8, "y1": 128, "x2": 688, "y2": 176},
                "bandWidth": None,  # iss-00704 D-03: a band without its row in numbers does not wrap
                "body": {"kind": "graph", "x": 24, "y": 176, "w": 300, "h": 100},
            },
            a: {
                "key": a,
                "depth": 1,
                "x1": 340,
                "y1": 176,
                "x2": 672,
                "y2": 332,
                "head": {"x1": 340, "y1": 176, "x2": 672, "y2": 216},
                "warn": {"x1": 340, "y1": 216, "x2": 672, "y2": 216},
                "band": {"x1": 340, "y1": 216, "x2": 672, "y2": 216},
                "bandWidth": None,  # iss-00704 D-03: a band without its row in numbers does not wrap
                "body": {"kind": "graph", "x": 356, "y": 216, "w": 300, "h": 100},
            },
        },
        "order": [p, a],
        "width": 696,
        "height": 356,
        "other": {"x1": 8, "y1": 8, "x2": 688, "y2": 64},
    }


# --- iss-00704: a band carrying its row in numbers wraps at the frame's and the world's width -------------------

LEAD_W = 59  # labelWidth("Unscoped") 53 and the label's gap 6


def _wrap(n: int, w: int = 200, h: int = 28, lead: int = LEAD_W) -> dict[str, Any]:
    return {"lead": lead, "items": [[w, h]] * n}


def test_a_frames_band_wraps_at_its_contents_width(tmp_path: Path) -> None:
    """T-02 / R-01: the frame is as wide as its contents; the band's lines push the body down."""
    p = key("p")
    wide = {"h": 48, "w": 1500}  # one line, as before
    got = run(
        tmp_path,
        {
            "one": {
                "repos": repos({"p": None}),
                "sizes": {p: ok(300, 100)},
                "options": {"width": 700, "bands": {p: wide}},
            },
            "wrap": {
                "repos": repos({"p": None}),
                "sizes": {p: ok(300, 100)},
                "options": {"width": 700, "bands": {p: {**wide, "wrap": _wrap(6)}}},
            },
        },
    )["cases"]
    one_f, f = got["one"]["frames"][p], got["wrap"]["frames"][p]
    assert one_f["x2"] - one_f["x1"] == 1500 and one_f["bandWidth"] is None
    # contents 300 wide: 300 - 59 leaves room for one 200 item a line; six lines 28 high, 8 apart
    lines = 6 * 28 + 5 * 8
    assert f["bandWidth"] == 300
    assert f["x2"] - f["x1"] == 300 + 2 * REPO["pad"]
    assert f["band"]["y2"] - f["band"]["y1"] == REPO["band"] + lines - 28
    assert f["body"]["y"] == f["band"]["y2"]
    assert f["y2"] - f["y1"] == (one_f["y2"] - one_f["y1"]) + lines - 28


def test_a_band_that_fits_is_as_before_and_a_wide_item_widens_the_frame(tmp_path: Path) -> None:
    """T-02 / R-01, F-01, F-02: a row within the contents' width is one line as before; an item wider than the
    contents is a line of its own and widens the frame to it; a number band is as before."""
    p = key("p")
    got = run(
        tmp_path,
        {
            "fits": {
                "repos": repos({"p": None}),
                "sizes": {p: ok(600, 100)},
                "options": {"width": 900, "bands": {p: {"h": 48, "w": 59 + 210 + 32, "wrap": _wrap(1, 210)}}},
            },
            "plain": {
                "repos": repos({"p": None}),
                "sizes": {p: ok(600, 100)},
                "options": {"width": 900, "bands": {p: {"h": 48, "w": 59 + 210 + 32}}},
            },
            "wide": {
                "repos": repos({"p": None}),
                "sizes": {p: ok(300, 100)},
                "options": {"width": 700, "bands": {p: {"h": 48, "w": 1000, "wrap": _wrap(2, 500)}}},
            },
            "number": {
                "repos": repos({"p": None}),
                "sizes": {p: ok(300, 100)},
                "options": {"width": 700, "bands": {p: 48}},
            },
        },
    )["cases"]
    fits, plain = got["fits"]["frames"][p], got["plain"]["frames"][p]
    assert {k: v for k, v in fits.items() if k != "bandWidth"} == {k: v for k, v in plain.items() if k != "bandWidth"}
    wide = got["wide"]["frames"][p]
    assert wide["x2"] - wide["x1"] == 59 + 500 + 2 * REPO["pad"]
    assert wide["band"]["y2"] - wide["band"]["y1"] == REPO["band"] + 28 + 8
    number = got["number"]["frames"][p]
    assert number["band"]["y2"] - number["band"]["y1"] == 48 and number["bandWidth"] is None


def test_the_other_band_wraps_at_the_outer_shelfs_width(tmp_path: Path) -> None:
    """T-03 / R-02: "ほかの場所" wraps at the outer shelf's width; the world keeps the shelf's width; the frames move
    down by its lines."""
    p = key("p")
    base = {"repos": repos({"p": None}), "sizes": {p: ok(300, 100)}}
    got = run(
        tmp_path,
        {
            "one": {**base, "options": {"width": 700, "other": {"h": 56, "w": 2000}}},
            "wrap": {**base, "options": {"width": 700, "other": {"h": 56, "w": 2000, "wrap": _wrap(5, 200, lead=90)}}},
        },
    )["cases"]
    one, wrap = got["one"], got["wrap"]
    assert one["width"] == 2000 + 2 * REPO["margin"] and "wrapWidth" not in one["other"]
    frame_w = wrap["frames"][p]["x2"] - wrap["frames"][p]["x1"]
    assert wrap["other"]["wrapWidth"] == frame_w - 2 * REPO["pad"]
    assert wrap["width"] == frame_w + 2 * REPO["margin"]
    # room frame_w - 32 - 90 (210) holds one 200 item a line
    lines = 5 * 28 + 4 * 8
    assert wrap["other"]["y2"] - wrap["other"]["y1"] == REPO["other"] + lines - 28
    assert wrap["frames"][p]["y1"] == wrap["other"]["y2"]
