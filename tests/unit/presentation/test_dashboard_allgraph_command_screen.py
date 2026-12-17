"""The command lines and the bands on the cross-repository structure, and the headings over the lines (iss-00617 T-04, T-05).

T-04 reads the shipped CSS: the frames that make no stacking context, the heading and meta rows over the lines with an
underlay of their frame's colour, the repository frames' headings likewise, and the band's lead "ほかの場所".
T-05 draws `views/allgraph.js` with the fake DOM and the fake orca's summary
(`tests/js/dashboard_allgraph_command_screen.mjs`): the layers, the bands in the frames and above them, the frame kept
for its band, the news that never lays out again, the composing again only for a new band shape and its anchor, F-05's
limit, the band's chat, the mark's highlight, the legend and specdockCmdAudit. Every value is synthetic.
"""

from __future__ import annotations

import json
import re
import subprocess
from typing import Any

import pytest

from tests.unit.presentation.test_dashboard_allgraph_command import ag as _ag, key, structure, summary, wt
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node

HARNESS = ROOT / "tests" / "js" / "dashboard_allgraph_command_screen.mjs"
VIEWS = ASSETS / "views"
GRAPH_CSS = (VIEWS / "graph.css").read_text(encoding="utf-8")
ALL_CSS = (VIEWS / "allgraph.css").read_text(encoding="utf-8")
BAND_H = 48
BAND_TOP = 16
OTHER_H = 56
OTHER_TOP = 16
ITEM_H = 28


def _rules(css: str) -> list[tuple[str, str]]:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(m.group(1).strip(), m.group(2)) for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)]


def _rule(css: str, selector: str) -> str:
    found = [body for sel, body in _rules(css) if sel == selector]
    assert found, selector
    return " ".join(found)


# --- T-04: the headings over the lines ---------------------------------------------------------------------------


def test_the_frames_make_no_stacking_context_and_the_rows_are_over_the_lines() -> None:
    assert "z-index: auto" in _rule(GRAPH_CSS, ".gx .gx-world > .gx-frame")
    rows = _rule(GRAPH_CSS, ".gx :is(.gx-ini, .gx-epic) > :is(.gx-fh, .gx-fm)")
    assert "position: relative" in rows and "z-index: 2" in rows and "background" not in rows
    # the layers, the boxes and the dependency lines keep their order
    assert "z-index: 1" in _rule(GRAPH_CSS, ".gx .gx-world > .gx-cmd")
    assert "z-index: 3" in _rule(GRAPH_CSS, ".gx .gx-world > .gx-cmd-top")
    assert "z-index: 6" in _rule(GRAPH_CSS, ".gx .gx-world > .gx-band")
    assert "z-index: 2" in _rule(GRAPH_CSS, ".gx .gx-world > .gx-box, .gx .gx-world > .gx-clean")
    assert "z-index: 5" in _rule(GRAPH_CSS, ".gx .gx-edges")


def test_the_frames_colour_is_one_variable_of_todays_values() -> None:
    assert "--gx-fbg: color-mix(in srgb, var(--ds-surface) 55%, var(--ds-bg-2))" in _rule(GRAPH_CSS, ".gx .gx-ini")
    assert "--gx-fbg: var(--ds-surface)" in _rule(GRAPH_CSS, ".gx .gx-epic")
    assert "--gx-fbg: var(--ds-surface-2)" in _rule(GRAPH_CSS, '.gx .gx-frame[data-st="done"]')


def test_the_heading_parts_have_their_frames_underlay() -> None:
    under = _rule(
        GRAPH_CSS, ".gx :is(.gx-ini, .gx-epic) > .gx-fh > :not(.gx-agents), .gx :is(.gx-ini, .gx-epic) > .gx-fm > *"
    )
    assert "background-color: var(--gx-fbg)" in under
    # the parts with a colour of their own: that colour over the underlay, as today
    for sel, colour in (
        (".gx :is(.gx-ini, .gx-epic) > .gx-fh > .ds-docid", "var(--ds-accent-soft)"),
        (".gx :is(.gx-ini, .gx-epic) > .gx-fm > .sbar", "var(--ds-surface-3)"),
        (".gx :is(.gx-ini, .gx-epic) > .gx-fm > .hm", "var(--sd-blocked-bg)"),
        (".gx :is(.gx-ini, .gx-epic) > .gx-fm > .dn", "var(--ds-surface-2)"),
    ):
        assert f"background: linear-gradient({colour}, {colour}) var(--gx-fbg)" in _rule(GRAPH_CSS, sel), sel


def test_the_repository_headings_are_over_the_lines_with_their_frames_colour() -> None:
    assert "z-index: auto" in _rule(ALL_CSS, ".gx .ax-body > .gx-frame")
    assert "z-index: 2" in _rule(ALL_CSS, ".gx .ax-head")
    kids = _rule(ALL_CSS, ".gx .ax-head > *")
    assert "position: relative" in kids and "background-color: var(--ds-bg-2)" in kids
    assert "background-color: var(--ds-surface-2)" in _rule(
        ALL_CSS, '.gx .ax-repo:is([data-depth="1"], [data-depth="3"]) .ax-head > *'
    )
    assert "background: var(--ds-surface)" in _rule(ALL_CSS, ".gx .ax-repo:is([data-depth]) .ax-head > .ax-link:hover")
    # no colour value and no variable of its own (iss-00614)
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(", ALL_CSS)
    assert not re.search(r"--[\w-]+\s*:", ALL_CSS)


def test_the_bands_lead_rule() -> None:
    lead = _rule(GRAPH_CSS, ".gx .gx-band-lead")
    for part in ("position: absolute", "height: 28px", "line-height: 28px", "font-size: 11.5px", "white-space: nowrap"):
        assert part in lead, part
    assert "color: var(--ds-text-2)" in lead


def test_the_shared_drawing_uses_no_forbidden_drawing() -> None:
    for name in ("graph/command_view.js", "allgraph.js", "allgraph/command.js"):
        text = (VIEWS / name).read_text(encoding="utf-8")
        for word in ("<animate", "animateMotion", "canvas", "blur("):
            assert word not in text, (name, word)


# --- T-05: the page -------------------------------------------------------------------------------------------------


def ag(agent_id: str, mark: str = "working", parent: str | None = None) -> dict[str, Any]:
    return _ag(agent_id, mark, parent) | {"w": 36}


def listed(name: str, parent: str | None = None) -> dict[str, Any]:
    return {"repository": key(name), "parent": key(parent) if parent else None, "owner": "o", "name": name}


def doc(*args: Any, **kw: Any) -> dict[str, Any]:
    return structure(*args, **kw) | {"revision": "r1"}


PROJ = {n: (f"p-{n}", f"repo-{n}") for n in ("a", "b", "c", "e", "x")}
DOCS = {
    key("a"): doc("/w/a", {"iss-00002": "/w/a-2"}),
    key("c"): doc("/w/c", {"iss-00002": "/w/c-2"}),
}
REPOS = [listed("a"), listed("c")]

# a coordinator in a's main checkout directs an agent in c's Issue 2 worktree
CROSS = summary(
    wt("wt-a", "/w/a", "main", [ag("a-coord")], PROJ["a"], main=True),
    wt("wt-c2", "/w/c-2", "iss-00002", [ag("c-own", parent="a-coord")], PROJ["c"]),
)
# the same agents, no parent
FLAT = summary(
    wt("wt-a", "/w/a", "main", [ag("a-coord")], PROJ["a"], main=True),
    wt("wt-c2", "/w/c-2", "iss-00002", [ag("c-own")], PROJ["c"]),
)
# a coordinator in no shown repository: "ほかの場所"
OTHER = summary(
    wt("wt-x", "/x/one", "topic-x", [ag("x-coord")], PROJ["x"], main=True),
    wt("wt-a", "/w/a", "main", [ag("a-coord")], PROJ["a"], main=True),
    wt("wt-c2", "/w/c-2", "iss-00002", [ag("c-own", parent="x-coord")], PROJ["c"]),
)
# e has nothing to show in "next": its coordinator keeps its frame
E_DOCS = DOCS | {key("e"): doc("/w/e", done=True)}
# iss-00668 R-07: the same with the git worktree lists, so that each frame has its Unscoped row
E_GIT_DOCS = {
    key("a"): doc("/w/a", {"iss-00002": "/w/a-2"}, git=()),
    key("c"): doc("/w/c", {"iss-00002": "/w/c-2"}, git=()),
    key("e"): doc("/w/e", done=True, git=()),
}
KEEP = summary(
    wt("wt-e", "/w/e", "main", [ag("e-coord")], PROJ["e"], main=True),
    wt("wt-c2", "/w/c-2", "iss-00002", [ag("c-own", parent="e-coord")], PROJ["c"]),
)
KEEP_GONE = summary(
    wt("wt-e", "/w/e", "main", [ag("e-coord")], PROJ["e"], main=True),
    wt("wt-c2", "/w/c-2", "iss-00002", [ag("c-own")], PROJ["c"]),
)
# F-05: a worktree whose path differs at every read of the same summary
FLIP = summary(
    wt("wt-f", "/w/a", "topic-f", [ag("f-coord")], None),
    wt("wt-c2", "/w/c-2", "iss-00002", [ag("c-own", parent="f-coord")], PROJ["c"]),
)
FLIP_OTHER = json.loads(json.dumps(FLIP))
FLIP_OTHER["worktrees"][0]["branch"] = "topic-f2"


# iss-00724 T-02: orca-web's next summary, new in every field it fetched again but its times
def _at(at: str, branch: str = "iss-00002") -> dict[str, Any]:
    s = json.loads(json.dumps(CROSS))
    s["generatedAt"] = at
    s["connection"]["checkedAt"] = at
    for w in s["worktrees"]:
        if w["id"] == "wt-c2":
            w["branch"] = branch
    return s


# iss-00648: the coordinator directs a helper in its own band item too (a band child)
BAND_KID = summary(
    wt("wt-a", "/w/a", "main", [ag("a-coord"), ag("a-help", parent="a-coord")], PROJ["a"], main=True),
    wt("wt-c2", "/w/c-2", "iss-00002", [ag("c-own", parent="a-coord")], PROJ["c"]),
)
BAND_BTN = '[data-cmd-agent="a-coord"]'
RUNS: list[dict[str, Any]] = [
    {
        "name": "times",
        "orca": {"summary": _at("t0")},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [{"summary": _at("t12")}, {"summary": _at("t24", "iss-00002-b")}],
    },
    {"name": "off", "orca": False, "repos": REPOS, "docs": DOCS},
    {"name": "flat", "orca": {"summary": FLAT}, "repos": REPOS, "docs": DOCS},
    # a pair comes and goes
    {
        "name": "gone",
        "orca": {"summary": FLAT},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [{"summary": CROSS}, {"summary": FLAT}],
    },
    {
        "name": "repository-agent",
        "scope": {"id": "iss-00002"},
        "orca": {"summary": CROSS},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [
            {"tap": '[data-repo="github.com/o/c"] [data-id="iss-00002"] .orca-mark'},
            {"tap": '[data-repo="github.com/o/a"] .gx-box[data-id="iss-00002"]'},
            {"tap": '[data-repo="github.com/o/a"] .gx-box[data-id="iss-00002"]'},
        ],
    },
    {
        "name": "repository-gutter",
        "scope": {"id": "iss-00002"},
        "orca": {
            "summary": summary(
                wt("wt-c2", "/w/c-2", "iss-00002", [ag("c-own")], PROJ["c"]),
                wt("wt-a2", "/w/a-2", "iss-00002", [ag("a-own")], PROJ["a"]),
            ),
        },
        "repos": REPOS,
        "docs": DOCS,
        "steps": [
            {"tap": '[data-repo="github.com/o/c"] [data-id="iss-00002"] .orca-mark'},
            {"tap": '[data-repo="github.com/o/c"] [data-id="iss-00002"] .sd-orca'},
            {"tap": '[data-repo="github.com/o/a"] [data-id="iss-00002"] .sd-orca'},
            {"tap": '[data-repo="github.com/o/c"] [data-id="iss-00002"] .sd-orca'},
        ],
    },
    {
        "name": "phone-mark",
        "scope": {"id": "iss-00002"},
        "width": 390,
        "height": 844,
        "orca": {"summary": CROSS},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [
            {"tap": '[data-repo="github.com/o/c"] .gx-box[data-id="iss-00002"]'},
            {"tap": '[data-repo="github.com/o/c"] [data-id="iss-00002"] .orca-mark'},
            {"key": "Escape"},
            {"tap": '[data-repo="github.com/o/c"] [data-id="iss-00002"] .orca-mark'},
        ],
    },
    {
        "name": "cross",
        "orca": {"summary": FLAT},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [
            {"summary": CROSS},  # 1: the band and the line appear
            {"news": True},  # 2: the same summary
            {"summary": json.loads(json.dumps(CROSS))},  # 3: a new summary of the same shape
            {"tap": BAND_BTN},  # 4: the band's agent: its chat and its lines
            {"tap": BAND_BTN},  # 5: again: closed
            {"tap": BAND_BTN},  # 6
            {"key": "Escape"},  # 7: closed
            {"tap": BAND_BTN},  # 8
            {"click": '.panel [data-act="close"]'},  # 9: closed
            {"tap": '[data-repo="github.com/o/c"] [data-id="iss-00002"] .orca-mark'},  # 10: the mark in the box
            {"summary": FLAT},  # 11: the pair is gone
        ],
    },
    {
        "name": "other",
        "orca": {"summary": FLAT},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [
            {"wheel": {"dx": 0, "dy": 30}},  # 1: the reader moves the graph
            {"summary": OTHER},  # 2: "ほかの場所" above every frame: the frames move, the top-most stays on the screen
        ],
    },
    {
        "name": "otherFirst",
        "styled": True,
        "orca": {"summary": FLAT},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [{"summary": OTHER}],
    },
    {
        "name": "bandKid",
        "orca": {"summary": FLAT},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [
            {"summary": BAND_KID},  # 1
            {"tap": BAND_BTN},  # 2: the coordinator chosen
            {"tap": '[data-repo="github.com/o/c"] [data-id="iss-00002"] .orca-mark'},  # 3: the box's agent chosen
        ],
    },
    {
        "name": "keep",
        "range": "next",
        "orca": {"summary": KEEP_GONE},
        "repos": [*REPOS, listed("e")],
        "docs": E_GIT_DOCS,
        "steps": [{"summary": KEEP}, {"summary": KEEP_GONE}],
    },
    {
        # F-05: a summary whose worktree is in a's band and in "ほかの場所" by turns at every read; news of it again;
        # another such summary (the count starts again); a plain summary
        "name": "flip",
        "orca": {"summary": FLAT},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [
            {"flip": {"summary": FLIP, "worktree": "wt-f", "paths": ["/z/none", "/w/a"]}},
            {"news": True},
            # iss-00724: another summary is one whose content differs (here the worktree's branch), not another object
            {"flip": {"summary": FLIP_OTHER, "worktree": "wt-f", "paths": ["/z/none", "/w/a"]}},
            {"summary": json.loads(json.dumps(FLIP))},
        ],
    },
]


# c's closed Issue 5 is a cleanup candidate (iss-00650: the cleanup list's panel)
CLEAN_DOCS = DOCS | {key("c"): DOCS[key("c")] | {"cleanup": [{"id": "iss-00005", "text": "worktree が残っている"}]}}

RUNS += [
    # iss-00650 D-03: the phone sheet (390 × 844: half 490px, full 844px) of the band's and the cleanup's panels
    {
        "name": "sheet",
        "orca": {"summary": FLAT},
        "range": "now",  # the cleanup candidates fold into one button
        "repos": REPOS,
        "docs": CLEAN_DOCS,
        "width": 390,
        "height": 844,
        "steps": [
            {"summary": CROSS},  # 1
            {"tap": BAND_BTN},  # 2: open at half
            {"grab": True},  # 3: full
            {"sheet": {"on": ".panel .pn-head b", "dy": -800}},  # 4: closed
            {"tap": ".gx-clean"},  # 5: the cleanup list at half
            {"grab": True},  # 6: full
            {"sheet": {"on": ".panel .pn-head b", "dy": -800}},  # 7: closed
        ],
    },
    {
        # iss-00646 T-03: the still mark and the watching on the cross-repository structure
        "name": "motion",
        "io": True,
        "styled": True,  # iss-00664: the first view at the first draw, not at the real clock's limit of the wait
        "orca": {"summary": CROSS},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [
            {"advance": 400},  # 1
            {"wheel": {"dx": 0, "dy": 30}},  # 2
            {"advance": 200},  # 3
            {"advance": 150},  # 4
            {"tell": {"sel": ".cl-ph, .cr", "hit": False}},  # 5
            {"hidden": True},  # 6
            {"hidden": False},  # 7
            {"wheel": {"dx": 0, "dy": 30}},  # 8
            {"summary": FLAT},  # 9: the layers gone
        ],
    },
]


# iss-00655 T-03: the mouse wheel, the trackpad and the keys on the cross-repository structure
RUNS += [
    {
        "name": "input",
        "styled": True,  # iss-00664: likewise
        "orca": {"summary": FLAT},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [
            {"advance": 400},  # 1
            {"key": "ArrowRight"},  # 2: the reader moves the graph by a key
            {"summary": OTHER},  # 3: drawn again: the first view is not placed again (A.moved)
            {"advance": 400},  # 4
            {"wheel": {"dx": 0, "dy": -100, "mode": 0, "wy": 120, "x": 300, "y": 200}},  # 5: a mouse wheel's notch
            {"advance": 400},  # 6
            {"wheel": {"dx": 3, "dy": 7, "mode": 0, "wy": -21, "x": 300, "y": 200}},  # 7: two fingers
            {"key": "+"},  # 8
            {"key": "0"},  # 9
            {"click": '[data-act="fit"]'},  # 10
            {"key": "ArrowRight", "on": "input"},  # 11
            {"key": "ArrowRight", "on": "main"},  # 12
            {"viewHidden": True},  # 13
            {"key": "ArrowRight"},  # 14
        ],
    },
]


# the runs about the lines draw "all" (iss-00668); "next" draws them by the same rule (iss-00676, its own tests)
for _run_def in RUNS:
    _run_def.setdefault("range", "all")


# iss-00721 T-04: the kept summary keeps the lines and the band while Orca is not ok
RUNS += [
    {
        "name": "hold",
        "orca": {"summary": CROSS, "command": True},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [
            {"orcaStatus": "unreachable"},
            {"orcaStatus": "orca-unreachable"},
            {"expire": True},
            {"orcaStatus": "ok"},
        ],
    },
    {
        "name": "holdless",  # F-04
        "orca": {"summary": CROSS},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [{"orcaStatus": "unreachable"}, {"orcaStatus": "ok"}],
    },
    # iss-00724 T-03: the page's long tasks: 600ms (not busy), 600ms more (busy), the lines drawn again (still busy)
    {
        "name": "busy",
        "longTasks": True,
        "orca": {"summary": FLAT},
        "repos": REPOS,
        "docs": DOCS,
        "steps": [{"summary": CROSS}, {"longTask": 600}, {"longTask": 600}, {"summary": OTHER}],
    },
]


@pytest.fixture(scope="module")
def drawn(tmp_path_factory: pytest.TempPathFactory) -> dict[str, list[dict[str, Any]]]:
    path = tmp_path_factory.mktemp("allcmdscreen") / "request.json"
    path.write_text(json.dumps({"runs": RUNS}), encoding="utf-8")
    result = subprocess.run(
        [_node(), str(HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=600, check=False
    )
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)["runs"]
    assert all(r["audit"] == "gone" for r in out.values())
    return out


@pytest.fixture(scope="module")
def runs(drawn: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    return {name: r["shots"] for name, r in drawn.items()}


def _sec(shot: dict[str, Any], name: str) -> dict[str, Any]:
    return next(s for s in shot["sections"] if s["key"] == key(name))


def test_without_a_pair_there_is_no_layer_and_the_world_is_as_today(runs: dict[str, Any]) -> None:
    off, flat = runs["off"][0], runs["flat"][0]
    for shot in (off, flat):
        assert shot["layers"] == [] and shot["leads"] == [] and shot["bandItems"] == []
        assert "gx-cmd" not in shot["html"] and "gx-band" not in shot["html"]
    # a pair that goes away leaves the world as it was
    first, came, gone = runs["gone"]
    assert came["layers"] and gone["layers"] == [] and gone["html"] == first["html"]
    assert runs["cross"][11]["layers"] == []


def test_a_pair_draws_one_of_each_layer_and_a_band_in_its_frame(runs: dict[str, Any]) -> None:
    before, shot = runs["cross"][0], runs["cross"][1]
    assert shot["layers"] == ["gx-cmd", "gx-cmd-top", "gx-band"]
    a0, a1 = _sec(before, "a"), _sec(shot, "a")
    assert a1["h"] == a0["h"] + BAND_H and a1["body"]["y"] == a0["body"]["y"] + BAND_H
    item = shot["bandItems"][0]
    assert item["label"] == "main" and item["badge"] == "primary"  # iss-00668: the branch and the Primary badge
    assert item["y"] == a1["y"] + 40 + BAND_TOP and item["x"] == a1["x"] + 16 + 53 + 6  # after the lead "Unscoped"
    assert a1["y"] + 40 <= item["y"] and item["y"] + ITEM_H <= a1["body"]["y"]
    # iss-00646 R-02: the layers are not SVGs; each line has SVGs of its own box, none as big as the world
    assert len(shot["layerTags"]) >= 2 and set(shot["layerTags"]) == {"div"} and shot["svgSizes"]
    world = [shot["size"][0].removesuffix("px"), shot["size"][1].removesuffix("px")]
    assert all(size != world for size in shot["svgSizes"])


def test_the_line_runs_from_the_band_to_the_mark_in_the_other_repository(runs: dict[str, Any]) -> None:
    shot = runs["cross"][1]
    d = shot["paths"]["a-coord>c-own"]
    start = [float(v) for v in d.split()[1:3]]
    item = shot["bandItems"][0]
    assert item["x"] <= start[0] <= item["x"] + item["w"] and start[1] == item["y"]  # iss-00648: the item's top
    c = _sec(shot, "c")
    box = c["boxes"]["iss-00002"]
    end = shot["arrows"]["a-coord>c-own"]  # the arrowhead's tip on the box's top
    assert c["body"]["x"] + box["x1"] < end[0] < c["body"]["x"] + box["x2"]
    assert end[1] == c["body"]["y"] + box["y1"]
    assert [float(v) for v in d.split()[-2:]] == end
    assert shot["endParts"]["a-coord>c-own"] == ["cl-in", "cl-arrow"] and shot["dots"] == 0


def test_a_band_childs_ring_is_in_the_band_and_follows_the_choice(runs: dict[str, Any]) -> None:
    """iss-00648 T-03 / R-04: the band child's arrowhead in .gx-cmd-top and its ring in .gx-band-cr, highlighted with
    its coordinator, faded when the box's agent is chosen."""
    shot, chosen, other = runs["bandKid"][1], runs["bandKid"][2], runs["bandKid"][3]
    assert shot["endParts"] == {"a-coord>a-help": ["cl-arrow"], "a-coord>c-own": ["cl-in", "cl-arrow"]}
    assert shot["bandMarks"] == {"a-coord>a-help": ""} and shot["dots"] == 0
    assert chosen["bandMarks"] == {"a-coord>a-help": "is-cmd-hl"}
    assert other["bandMarks"] == {"a-coord>a-help": "is-cmd-off"}


def test_news_never_lays_out_or_composes_again_for_the_same_shape(runs: dict[str, Any]) -> None:
    shots = runs["cross"]
    first, same, copied = shots[1], shots[2], shots[3]
    assert same["stats"]["layouts"] == first["stats"]["layouts"] == copied["stats"]["layouts"]
    assert same["stats"]["composes"] == first["stats"]["composes"] == copied["stats"]["composes"]
    assert [s["id"] for s in same["sections"]] == [s["id"] for s in first["sections"]]
    assert [s["id"] for s in copied["sections"]] == [s["id"] for s in first["sections"]]
    assert same["cmd"] == first["cmd"]  # the same summary draws nothing again
    assert copied["lines"] == first["lines"]


def test_a_summary_new_only_in_its_times_keeps_the_layers(runs: dict[str, Any]) -> None:
    """iss-00724 T-02 / R-01: only generatedAt and connection.checkedAt new keep every layer's element; a branch draws."""
    first, times, branch = runs["times"]
    assert first["cmd"] is not None and first["top"] is not None and first["band"] is not None
    assert (times["cmd"], times["top"], times["band"]) == (first["cmd"], first["top"], first["band"])
    assert times["stats"]["composes"] == first["stats"]["composes"]
    assert branch["cmd"] != first["cmd"]


def test_a_busy_page_marks_the_area_without_drawing_again(drawn: dict[str, Any]) -> None:
    """iss-00724 T-03 / R-02: 1200ms of long tasks add is-busy and draw nothing again; drawn again it stays; F-02."""
    _, cross, little, busy, other = drawn["busy"]["shots"]
    assert [s["busy"] for s in (cross, little, busy, other)] == [False, False, True, True]
    for shot in (little, busy):
        assert (shot["cmd"], shot["top"], shot["band"], shot["stats"]) == (
            cross["cmd"],
            cross["top"],
            cross["band"],
            cross["stats"],
        )
    assert other["cmd"] != cross["cmd"]
    assert drawn["busy"]["left"]["busy"] is False and drawn["busy"]["left"]["longWatching"] == 0


def test_pressing_the_band_agent_opens_its_chat_and_highlights_its_lines(runs: dict[str, Any]) -> None:
    shots = runs["cross"]
    on = shots[4]
    assert on["panel"]["open"] and on["panel"]["agent"] == "a-coord"
    assert "/embed/agent?id=a-coord" in on["panel"]["iframe"]["src"]
    assert on["panel"]["bodyTab"] == "agents"  # iss-00650 R-01: the agents tab's column rule of panel.css
    assert on["pressed"] == {"a-coord": "true"}
    assert on["lines"] == {"a-coord>c-own": "is-cmd-hl"}
    for closed in (shots[5], shots[7], shots[9]):
        assert not closed["panel"]["open"] and closed["panel"]["agent"] is None
        assert closed["pressed"] == {"a-coord": "false"} and closed["lines"] == {"a-coord>c-own": ""}
    assert shots[6]["panel"]["agent"] == "a-coord" and shots[8]["panel"]["agent"] == "a-coord"


def test_a_mark_in_a_box_selects_its_scope_opens_the_agents_tab_and_highlights(runs: dict[str, Any]) -> None:
    shot = runs["cross"][10]
    assert shot["selected"] == ["iss-00002"]
    assert shot["panel"]["open"] and shot["panel"]["agent"] is None
    assert shot["lines"] == {"a-coord>c-own": "is-cmd-hl"}


def test_the_other_places_band_sits_above_every_frame(runs: dict[str, Any]) -> None:
    before, shot = runs["otherFirst"][0], runs["otherFirst"][1]
    assert [lead["text"] for lead in shot["leads"]] == ["ほかの場所"]
    for name in ("a", "c"):
        assert _sec(shot, name)["y"] == _sec(before, name)["y"] + OTHER_H
    item = next(it for it in shot["bandItems"] if it["label"] == "repo-x · topic-x")
    assert item["y"] == 8 + OTHER_TOP
    # without the reader's move, the first view is placed again (the same transform)
    assert shot["t"] == before["t"]


def test_a_new_band_shape_keeps_the_top_most_frame_on_the_screen_after_a_move(runs: dict[str, Any]) -> None:
    moved, shot = runs["other"][1], runs["other"][2]
    assert shot["leads"] and shot["stats"]["composes"] > moved["stats"]["composes"]
    top = min(moved["sections"], key=lambda s: s["body"]["y"] if s["body"] else 1e9)
    after = _sec(shot, top["key"].rsplit("/", 1)[1])
    assert after["body"]["y"] == top["body"]["y"] + OTHER_H
    t0, t1 = moved["t"], shot["t"]
    assert t0 and t1 and t0["s"] == t1["s"]
    assert t1["tx"] + after["body"]["x"] * t1["s"] == pytest.approx(t0["tx"] + top["body"]["x"] * t0["s"])
    assert t1["ty"] + after["body"]["y"] * t1["s"] == pytest.approx(t0["ty"] + top["body"]["y"] * t0["s"])


def test_a_repository_with_nothing_in_next_is_kept_for_its_coordinator(runs: dict[str, Any]) -> None:
    """iss-00617 R-03 (iss-00676 R-03): "next" keeps the frame whose band has a pair's parent, and draws its line."""
    before, kept, gone = runs["keep"]
    assert key("e") not in {s["key"] for s in before["sections"]}
    e = _sec(kept, "e")
    assert e["kind"] in {"quiet", "empty"} and e["body"] is None
    assert e["h"] == 40 + BAND_H + 16
    (item,) = [it for it in kept["bandItems"] if it["y"] == e["y"] + 40 + BAND_TOP]
    assert (item["label"], item["badge"], item["count"], item["countTitle"]) == ("main", "primary", None, None)
    assert kept["lines"] == {"e-coord>c-own": ""} and kept["layers"][-3:] == ["gx-cmd", "gx-cmd-top", "gx-band"]
    # the shown frames keep their rows (their main checkouts, Primary and idle) without a count
    assert {(it["label"], it["badge"], it["count"], it["idle"]) for it in before["bandItems"]} == {
        ("main", "primary", None, True)
    }
    assert len(before["bandItems"]) == 2
    assert key("e") not in {s["key"] for s in gone["sections"]} and gone["lines"] == {}


def test_the_band_shape_composes_again_at_most_twice_for_the_same_places(runs: dict[str, Any]) -> None:
    first, flipped, again, reset, plain = runs["flip"]
    assert flipped["stats"]["composes"] - first["stats"]["composes"] == 2
    # at the limit the frames have a's band and the parent sits in "ほかの場所" (no row there): its pair is not drawn
    assert flipped["lines"] == {} and flipped["leads"] == []
    assert again["stats"]["composes"] == flipped["stats"]["composes"]
    # another summary: the count starts again
    assert reset["stats"]["composes"] - again["stats"]["composes"] == 2
    # a summary that holds still: its line in a's band, without composing again (the shape is a's band)
    assert plain["lines"] == {"f-coord>c-own": ""}
    assert plain["stats"]["layouts"] == first["stats"]["layouts"]


def test_the_legend_row_only_with_orca(runs: dict[str, Any]) -> None:
    assert runs["flat"][0]["legend"] is True
    assert runs["off"][0]["legend"] is False


def test_the_cmd_audit(runs: dict[str, Any]) -> None:
    audit = runs["cross"][1]["audit"]
    for name in ("links", "arcs", "boxOverlaps", "edgeOverlaps", "crowded", "spotMissing", "heads"):
        assert isinstance(audit[name], (int, float)), name
    assert "spotDrift" in audit  # the fake DOM has no offsets: measured in the browser (T-06)
    assert audit["links"] == 1 and audit["boxOverlaps"] == 0 and audit["edgeOverlaps"] == 0
    assert audit["layers"][-3:] == ["gx-cmd", "gx-cmd-top", "gx-band"]
    assert len(audit["pointer"]) == 2
    flat = runs["flat"][0]["audit"]
    assert flat["links"] == 0 and flat["layers"] == ["ax-repo", "ax-repo"]


def test_the_motion_stills_and_watches_on_the_cross_repository_structure(drawn: dict[str, Any]) -> None:
    """iss-00646 T-03 / R-03, R-04, F-02: the same part as the structure graph's, on this screen."""
    shots = drawn["motion"]["shots"]
    assert [s["still"] for s in shots] == [True, False, True, True, False, False, True, False, True, False]
    first = shots[1]
    assert first["phases"] > 0
    assert first["observed"]["live"] == 1 and first["observed"]["count"] == first["phases"] + 1
    assert first["observed"]["roots"][0].split()[0] == "gx-view"
    assert first["motion"] == {"phases": first["phases"], "ripples": 1, "off": 0, "still": False, "busy": False}
    assert shots[5]["off"] == first["phases"] + 1 and shots[5]["motion"]["off"] == first["phases"] + 1
    gone = shots[9]
    assert gone["layers"] == [] and gone["observed"]["live"] == 0 and not gone["still"]
    assert drawn["motion"]["left"] == {
        "observed": 0,
        "timers": 0,
        "listeners": 0,
        "still": False,
        "busy": False,
        "longWatching": 0,
    }
    for name, run in drawn.items():
        assert run["left"]["observed"] == 0 and run["left"]["timers"] == 0, name


# --- iss-00655 T-03 -----------------------------------------------------------------------------------------------------

LABEL = "横断の構造。ドラッグ・2本指・矢印キーで移動、ホイール・ピンチ・+ と - で拡大・縮小、0 で配置を変えずに全体"


def _under(t: dict[str, float], x: float, y: float) -> tuple[float, float]:
    return (x - t["tx"]) / t["s"], (y - t["ty"]) / t["s"]


def test_a_key_move_keeps_the_readers_view_when_drawn_again(runs: dict[str, Any]) -> None:
    shots = runs["input"]
    t0, t1, t2 = shots[1]["t"], shots[2]["t"], shots[3]["t"]
    assert (t1["tx"], t1["ty"], t1["s"]) == pytest.approx((t0["tx"] - 80, t0["ty"], t0["s"]))
    assert shots[2]["keyPrevented"] is True and shots[2]["still"]
    top = min(shots[2]["sections"], key=lambda s: s["body"]["y"] if s["body"] else 1e9)
    after = _sec(shots[3], top["key"].rsplit("/", 1)[1])
    assert t2["s"] == t1["s"]
    assert t2["tx"] + after["body"]["x"] * t2["s"] == pytest.approx(t1["tx"] + top["body"]["x"] * t1["s"])
    assert t2["tx"] != pytest.approx(t0["tx"])  # not the first view again


def test_the_wheel_and_the_keys_on_the_cross_structure(runs: dict[str, Any]) -> None:
    shots = runs["input"]
    t = [shot["t"] for shot in shots]
    assert t[5]["s"] == pytest.approx(t[4]["s"] * 1.15)
    assert _under(t[5], 300, 200) == pytest.approx(_under(t[4], 300, 200))
    assert (t[7]["tx"], t[7]["ty"], t[7]["s"]) == pytest.approx((t[6]["tx"] - 3, t[6]["ty"] - 7, t[6]["s"]))
    assert t[8]["s"] == pytest.approx(t[7]["s"] * 1.25)
    assert t[9] == t[10]  # 0 is the fit button
    assert t[11] == t[10] and shots[11]["keyPrevented"] is False
    assert t[12]["tx"] == pytest.approx(t[11]["tx"] - 80) and shots[12]["keyPrevented"] is True
    assert t[14] == t[12] and shots[14]["keyPrevented"] is False
    for i in (2, 5, 7, 8, 9, 12):
        assert shots[i]["still"], i
    assert shots[0]["label"] == LABEL


def test_the_band_and_cleanup_panels_move_on_a_phone(runs: dict[str, Any]) -> None:
    """iss-00650 R-03: the grab switches half and full; a pull down closes them as their close button does."""
    shots = runs["sheet"]
    sheet = lambda i: (shots[i]["panel"]["open"], shots[i]["panel"]["snap"], shots[i]["panel"]["pnH"])  # noqa: E731
    assert shots[2]["panel"]["agent"] == "a-coord" and shots[2]["panel"]["grab"] == "button"
    assert [sheet(2), sheet(3)] == [(True, None, None), (True, "full", "844px")]
    closed = shots[4]
    assert not closed["panel"]["open"] and closed["panel"]["agent"] is None
    assert closed["pressed"] == {"a-coord": "false"} and closed["lines"] == {"a-coord>c-own": ""}
    assert shots[5]["panel"]["clean"] and shots[5]["panel"]["grab"] == "button"
    assert [sheet(5), sheet(6)] == [
        (True, "half", "490px"),
        (True, "full", "844px"),
    ]  # the last sheet's height is reset
    assert not shots[7]["panel"]["open"]


def test_the_lines_and_the_band_stay_while_the_reader_keeps_the_summary(runs: dict[str, Any]) -> None:
    """iss-00721 T-04 / R-02, R-03: the kept summary keeps the line and the band while Orca is not ok; past the hold
    the layers go as today, and an ok summary draws them again."""
    hold = runs["hold"]
    first = hold[0]
    assert first["layers"] == ["gx-cmd", "gx-cmd-top", "gx-band"] and first["lines"] and first["bandItems"]
    for shot in hold[1:3]:
        assert shot["layers"] == first["layers"]
        assert shot["lines"].keys() == first["lines"].keys()
        assert [i["label"] for i in shot["bandItems"]] == [i["label"] for i in first["bandItems"]]
    assert hold[2]["cmd"] == hold[1]["cmd"]  # the same kept summary draws nothing again
    gone = hold[3]
    assert gone["layers"] == [] and gone["bandItems"] == [] and "gx-cmd" not in gone["html"]
    assert hold[4]["layers"] == first["layers"] and hold[4]["lines"].keys() == first["lines"].keys()


def test_a_reader_without_command_summary_drops_the_lines_at_once(runs: dict[str, Any]) -> None:
    """iss-00721 T-04 / F-04: without commandSummary only an ok status gives the summary (today's behaviour)."""
    holdless = runs["holdless"]
    assert holdless[0]["layers"] == ["gx-cmd", "gx-cmd-top", "gx-band"]
    assert holdless[1]["layers"] == [] and holdless[1]["bandItems"] == []
    assert holdless[2]["layers"] == holdless[0]["layers"]


def test_phone_mark_opens_an_already_selected_scope(runs: dict[str, Any]) -> None:
    _, selected, opened, closed, reopened = runs["phone-mark"]
    for shot in (selected, opened, closed, reopened):
        assert shot["selected"] == ["iss-00002"]
    assert not selected["panel"]["open"] and not closed["panel"]["open"]
    for shot in (opened, reopened):
        assert shot["panel"]["open"] and shot["panel"]["bodyTab"] == "agents"


def test_repository_agent_does_not_follow_the_same_id_to_another_repo(runs: dict[str, Any]) -> None:
    _, marked, selected, opened = runs["repository-agent"]
    assert "c-own" in marked["panel"]["detailHref"]
    assert not selected["panel"]["open"]
    assert opened["panel"]["open"]
    assert "agent=" not in opened["panel"]["detailHref"]


def test_direct_gutter_switch_keeps_the_agent_of_each_repository(runs: dict[str, Any]) -> None:
    _, marked, same, other, back = runs["repository-gutter"]
    for shot, agent in ((marked, "c-own"), (same, "c-own"), (other, "a-own"), (back, "c-own")):
        panel = shot["panel"]
        assert panel["open"] and panel["bodyTab"] == "agents"
        assert f"agent={agent}" in panel["detailHref"]
        assert f"id={agent}" in panel["iframe"]["src"]
