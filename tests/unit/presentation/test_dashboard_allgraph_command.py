"""The cross-repository command lines' pure computation (iss-00617 T-01, T-03), run in node.

`views/allgraph/command.js` maps each worktree of orca-web's summary to a shown repository (a listed path first, then
the project of such a worktree), places each end in that repository's layout or band, or in the band "ほかの場所"
above every frame, decides the frames kept for their band alone, and moves the layouts into the world for
`graph/command.js`'s commandModel. `tests/js/dashboard_allgraph_command.mjs` runs the page's pipeline without a DOM.
Every value is synthetic: no real path, address, session id or name of the user's environment.
"""

from __future__ import annotations

import copy
import json
import subprocess
from typing import TYPE_CHECKING, Any

import pytest

from tests.support.dashboard import closed, node, snapshot
from tests.support.dashboard_graph import document
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node

if TYPE_CHECKING:
    from pathlib import Path

HARNESS = ROOT / "tests" / "js" / "dashboard_allgraph_command.mjs"
SCHEMA = "orca-web.worktree-summary/v1"
W = 36  # a mark's width
GAP = 2
BAND = {"top": -16, "h": 28, "left": 8, "border": 1, "pad": 6, "gap": 10, "labelGap": 6, "slot": 52}
LEAD = "Unscoped"
LEAD_W = 53 + 6  # labelWidth("Unscoped") and the label's gap
REPO_BAND = 48
REPO_BAND_TOP = 16
REPO_OTHER = 56
REPO_OTHER_TOP = 16
PAD = 16
OTHER = "ほかの場所"


def run(tmp_path: Path, request: dict[str, Any]) -> dict[str, Any]:
    path = tmp_path / "request.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    result = subprocess.run(
        [_node(), str(HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=600, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def key(name: str) -> str:
    return f"github.com/o/{name}"


def ag(agent_id: str, mark: str = "working", parent: str | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": agent_id,
        "mark": mark,
        "workingMode": "monitoring" if mark == "working" else None,
        "agentType": "claude",
        "detail": f"/embed/agent?id={agent_id}",
    }
    if parent:
        out["parent"] = {"id": parent, "worktreeId": None}
    return out


def wt(
    worktree_id: str,
    path: str,
    branch: str | None,
    agents: list[dict[str, Any]],
    project: tuple[str, str | None] | None,
    *,
    main: bool = False,
) -> dict[str, Any]:
    return {
        "id": worktree_id,
        "path": path,
        "branch": branch,
        "project": None if project is None else {"id": project[0], "name": project[1]},
        "main": main,
        "agents": agents,
        "counts": {},
    }


def summary(*worktrees: dict[str, Any]) -> dict[str, Any]:
    return {"schema": SCHEMA, "connection": {"state": "connected"}, "worktrees": list(worktrees)}


def _scopes(done: bool = False) -> dict[str, Any]:
    if done:
        return document(snapshot(closed(1, "epic"), closed(2, "issue", parent=1), closed(3, "issue", parent=1)))
    return document(
        snapshot(
            node(1, "epic"),
            node(2, "issue", parent=1),
            node(3, "issue", parent=1, blocked_by=(2,)),
            closed(5, "issue", parent=1),
        )
    )


def git_row(path: str, branch: str | None, *, main: bool = False) -> dict[str, Any]:
    return {
        "path": path,
        "branch": branch,
        "head": "0123456789abcdef",
        "main": main,
        "detached": branch is None,
        "locked": False,
    }


def structure(
    main: str,
    records: dict[str, str] | None = None,
    *,
    status: str = "ok",
    done: bool = False,
    git: tuple[tuple[str, str | None], ...] | None = None,
) -> dict[str, Any]:
    """A repository of Epic 1 with Issues 2, 3 (open) and 5 (closed), its main checkout at `main`.

    `git` (iss-00668): the structure API's worktree list `items`, the main checkout, the records and these (path, branch)
    rows; without it the structure is an old server's (F-01).
    """
    doc = copy.deepcopy(_scopes(done))
    records = records or {}
    doc["worktrees"] = {"status": status, "paths": [main, *records.values()]}
    if git is not None:
        rows = [git_row(main, "main", main=True), *(git_row(p, sid) for sid, p in records.items())]
        rows += [git_row(p, b) for p, b in git]
        doc["worktrees"]["items"] = rows
        doc["worktrees"]["paths"] += [p for p, _ in git]
    for scope in doc["scopes"]:
        if scope["id"] in records:
            scope["worktrees"] = [{"path": records[scope["id"]], "branch": scope["id"]}]
    return doc


def tall(main: str, last: int, worktree: str) -> dict[str, Any]:
    """A repository of Epic 1 with Issues 2..last (open, no dependency), the last one's worktree at `worktree`."""
    doc = copy.deepcopy(document(snapshot(node(1, "epic"), *(node(n, "issue", parent=1) for n in range(2, last + 1)))))
    doc["worktrees"] = {"status": "ok", "paths": [main, worktree]}
    for scope in doc["scopes"]:
        if scope["id"] == f"iss-{last:05d}":
            scope["worktrees"] = [{"path": worktree, "branch": scope["id"]}]
    return doc


def folded(main: str, worktree: str) -> dict[str, Any]:
    """A repository of the open Epics 1 (Issue 2) and 8 (only the done Issue 9, at `worktree`): "now" folds Issue 9."""
    doc = copy.deepcopy(
        document(snapshot(node(1, "epic"), node(2, "issue", parent=1), node(8, "epic"), closed(9, "issue", parent=8)))
    )
    doc["worktrees"] = {"status": "ok", "paths": [main, worktree]}
    for scope in doc["scopes"]:
        if scope["id"] == "iss-00009":
            scope["worktrees"] = [{"path": worktree, "branch": scope["id"]}]
    return doc


def mark(*ids: str) -> dict[str, Any]:
    return {"items": [W] * len(ids), "gap": GAP, "ids": list(ids)}


PROJ_P = ("p-p", "repo-p")
PROJ_C = ("p-c", "repo-c")
PROJ_X = ("p-x", "repo-x")
REPO_P = {"key": key("p"), "parent": None, "structure": structure("/w/p")}
REPO_C = {
    "key": key("c"),
    "parent": None,
    "structure": structure("/w/c", {"iss-00002": "/w/c-2", "iss-00005": "/w/c-5"}),
}

# a coordinator in p's main checkout directs two agents in c's Issue 2 worktree, which direct each other (one arc)
CROSS = summary(
    wt("wt-p", "/w/p", "main", [ag("a-coord")], PROJ_P, main=True),
    wt("wt-c2", "/w/c-2", "iss-00002", [ag("a-own", parent="a-coord"), ag("a-impl", "waiting", "a-own")], PROJ_C),
)
CROSS_MARKS = {key("c"): {"iss-00002": mark("a-own", "a-impl")}}

# iss-00676 T-01: the real shape (three repositories, one coordinator in p's main checkout)
REAL_C = structure("/w/c", {"iss-00002": "/w/c-2", "iss-00005": "/w/c-5"}, git=(("/w/c-x", "topic-x"),))
REAL = summary(
    wt("wt-p", "/w/p", "main", [ag("a-coord")], PROJ_P, main=True),
    wt("wt-c2", "/w/c-2", "iss-00002", [ag("c-own", parent="a-coord"), ag("c-impl", "waiting", "c-own")], PROJ_C),
    wt("wt-c5", "/w/c-5", "iss-00005", [ag("c-five", parent="a-coord")], PROJ_C),
    wt("wt-cx", "/w/c-x", "topic-x", [ag("x-free")], PROJ_C),
    wt("wt-d", "/w/d", "main", [ag("d-one", parent="a-coord")], ("p-d", "repo-d"), main=True),
)
REAL_PAIRS = [["c-own", "c-impl"], ["a-coord", "c-own"], ["a-coord", "c-five"], ["a-coord", "d-one"]]


def _sc(**kw: Any) -> dict[str, Any]:
    base: dict[str, Any] = {"repos": [REPO_C, REPO_P], "range": "all", "width": 1400}
    return base | kw


SCENARIOS: dict[str, dict[str, Any]] = {
    "cross": _sc(summary=CROSS, marks=CROSS_MARKS),
    # F-03: the marks of c are not measured
    "unmeasured": _sc(summary=CROSS),
    # a worktree in no repository: "ほかの場所"; one without a project; two ends both there; two ends in one band
    "other": _sc(
        summary=summary(
            wt("wt-x", "/x/one", "topic-x", [ag("x-coord")], PROJ_X, main=True),
            wt("wt-n", "/n/one", "topic-n", [ag("n-a", parent="x-coord")], None),
            wt("wt-p", "/w/p", "main", [ag("p-a", parent="x-coord"), ag("p-b", parent="p-a")], PROJ_P, main=True),
        ),
    ),
    # F-02: c is still loading, so the worktree in no repository may be c's: its pairs are not made
    "unknownLoading": _sc(
        repos=[{**REPO_C, "structure": None}, REPO_P],
        summary=summary(
            wt("wt-x", "/x/one", "topic-x", [ag("x-coord")], PROJ_X, main=True),
            wt("wt-p", "/w/p", "main", [ag("p-a", parent="x-coord"), ag("p-b", parent="p-a")], PROJ_P, main=True),
        ),
    ),
    # F-02: c's list of worktrees could not be read
    "unknownStatus": _sc(
        repos=[{**REPO_C, "structure": structure("/w/c", status="unreadable")}, REPO_P],
        summary=summary(
            wt("wt-x", "/x/one", "topic-x", [ag("x-coord")], PROJ_X, main=True),
            wt("wt-p", "/w/p", "main", [ag("p-a", parent="x-coord")], PROJ_P, main=True),
        ),
    ),
    # R-03 (iss-00676 R-03): e has nothing to show in "next"; its main checkout's coordinator (Primary, a pair's parent)
    # keeps its frame for its row
    "keep": _sc(
        range="next",
        repos=[
            {**REPO_C, "structure": structure("/w/c", {"iss-00002": "/w/c-2", "iss-00005": "/w/c-5"}, git=())},
            {"key": key("e"), "parent": None, "structure": structure("/w/e", done=True, git=())},
        ],
        summary=summary(
            wt("wt-e", "/w/e", "main", [ag("e-coord")], ("p-e", "repo-e"), main=True),
            wt("wt-c2", "/w/c-2", "iss-00002", [ag("c-own", parent="e-coord")], PROJ_C),
        ),
        marks={key("c"): {"iss-00002": mark("c-own")}},
    ),
    # R-03: only a child in e: no frame for e; the child's end goes to "ほかの場所" (iss-00676 R-03)
    "childOnly": _sc(
        range="next",
        repos=[
            {**REPO_C, "structure": structure("/w/c", {"iss-00002": "/w/c-2", "iss-00005": "/w/c-5"}, git=())},
            {"key": key("e"), "parent": None, "structure": structure("/w/e", done=True, git=())},
        ],
        summary=summary(
            wt("wt-e", "/w/e", "main", [ag("e-child", parent="c-own")], ("p-e", "repo-e"), main=True),
            wt("wt-c2", "/w/c-2", "iss-00002", [ag("c-own")], PROJ_C),
        ),
        marks={key("c"): {"iss-00002": mark("c-own")}},
    ),
    # R-03: e is kept for its coordinator; m (e's parent repository, nothing to show) appears around it with its row
    "keepParent": _sc(
        range="next",
        repos=[
            REPO_C,
            {"key": key("e"), "parent": key("m"), "structure": structure("/w/m/e", done=True, git=())},
            {"key": key("m"), "parent": None, "structure": structure("/w/m", done=True, git=())},
        ],
        summary=summary(
            wt("wt-e", "/w/m/e", "main", [ag("e-coord")], ("p-e", "repo-e"), main=True),
            wt("wt-m", "/w/m", "main", [ag("m-child", parent="e-coord")], ("p-m", "repo-m"), main=True),
        ),
    ),
    # two repositories with the same ids: their groups' ends on one edge are not spread as one edge's ("now" folds the
    # done Issue 9 of the open Epic 8 into the group root.f in both)
    "sameIds": _sc(
        range="now",
        repos=[
            {"key": key("c"), "parent": None, "structure": folded("/w/c", "/w/c-9")},
            {"key": key("d"), "parent": None, "structure": folded("/w/d", "/w/d-9")},
            REPO_P,
        ],
        summary=summary(
            wt("wt-p", "/w/p", "main", [ag("a-coord")], PROJ_P, main=True),
            wt("wt-c9", "/w/c-9", "iss-00009", [ag("c-nine", parent="a-coord")], PROJ_C),
            wt("wt-d9", "/w/d-9", "iss-00009", [ag("d-nine", parent="a-coord")], ("p-d", "repo-d")),
        ),
    ),
    # iss-00668 R-07: every repository's frame has its Unscoped row from git, with no pair and no summary
    "rows": _sc(
        repos=[
            {**REPO_C, "structure": structure("/w/c", {"iss-00002": "/w/c-2"}, git=(("/w/c-x", "topic-x"),))},
            {**REPO_P, "structure": structure("/w/p", git=())},
        ],
        summary=None,
    ),
    # iss-00704: a narrow world; p has eight Unlinked worktrees with agents and "ほかの場所" six worktrees
    "wraprows": _sc(
        repos=[
            {
                **REPO_P,
                "structure": structure(
                    "/w/p", git=tuple((f"/w/p-{i}", f"chemitaro/long-topic-name-{i}") for i in range(8))
                ),
            }
        ],
        width=520,
        summary=summary(
            wt("wt-p", "/w/p", "main", [ag("p-main")], PROJ_P, main=True),
            *(wt(f"wt-p{i}", f"/w/p-{i}", f"chemitaro/long-topic-name-{i}", [ag(f"p-{i}")], PROJ_P) for i in range(8)),
            *(
                wt(f"wt-x{i}", f"/x/other-{i}", f"other-topic-{i}", [ag(f"x-{i}", parent="p-main")], PROJ_X, main=True)
                for i in range(6)
            ),
        ),
    ),
    # iss-00668 R-09: five agents in p's main checkout wrap; five in "ほかの場所" wrap too
    "wrap": _sc(
        repos=[{**REPO_P, "structure": structure("/w/p", git=())}],
        summary=summary(
            wt("wt-p", "/w/p", "main", [ag(f"p-{i}") for i in range(5)], PROJ_P, main=True),
            wt("wt-x", "/x/one", "topic-x", [ag("x-0"), *(ag(f"x-{i}", parent="x-0") for i in range(1, 5))], PROJ_X),
        ),
    ),
    # iss-00676 T-01: the real shape in each range (one rule for the lines, R-01): p's main checkout directs c's Issue 2
    # worktree (whose agents direct each other: an arc), c's done Issue 5 (hidden in "next": Epic 1's frame) and d's
    # main checkout; c's Unscoped row has an Unlinked worktree whose agent directs nobody (R-02)
    **{
        f"real-{rng}": _sc(
            range=rng,
            repos=[
                {**REPO_C, "structure": REAL_C},
                {**REPO_P, "structure": structure("/w/p", git=())},
                {"key": key("d"), "parent": None, "structure": structure("/w/d", git=())},
            ],
            summary=REAL,
            marks={key("c"): {"iss-00002": mark("c-own", "c-impl")}},
        )
        for rng in ("next", "now", "all")
    },
    # iss-00648 F-02: "ほかの場所" at the world's top directs an agent in a box far below (and one beside the band)
    "deep": _sc(
        repos=[{"key": key("t"), "parent": None, "structure": tall("/w/t", 60, "/w/t-60")}],
        summary=summary(
            wt("wt-x", "/x/one", "topic-x", [ag("x-coord"), ag("x-help", parent="x-coord")], PROJ_X, main=True),
            wt("wt-t60", "/w/t-60", "iss-00060", [ag("t-own", parent="x-coord")], ("p-t", "repo-t")),
        ),
        marks={key("t"): {"iss-00060": mark("t-own")}},
    ),
}


@pytest.fixture(scope="module")
def got(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    return run(tmp_path_factory.mktemp("allcmd"), {"scenarios": SCENARIOS, "key": True})


def _sc_of(got: dict[str, Any], name: str) -> dict[str, Any]:
    return got["scenarios"][name]


def _link(entry: dict[str, Any], link_id: str) -> dict[str, Any]:
    found = [link for link in entry["model"]["links"] if link["id"] == link_id]
    assert len(found) == 1, (link_id, [link["id"] for link in entry["model"]["links"]])
    return found[0]


# --- T-01: the repository of each worktree ------------------------------------------------------------------------


def test_a_listed_path_comes_before_the_project_and_the_first_repository_wins(tmp_path: Path) -> None:
    a = {"key": "a", "structure": {"worktrees": {"status": "ok", "paths": ["/w/a", "/w/both"]}}}
    b = {"key": "b", "structure": {"worktrees": {"status": "ok", "paths": ["/w/b", "/w/b-x", "/w/both/"]}}}
    s = summary(
        wt("wt-a", "/w/a", "main", [], ("p-x", "x"), main=True),
        wt("wt-bx", "/w/b-x", "topic", [], ("p-x", "x")),  # p-x is a's project too: the path wins
        wt("wt-y", "/w/y", "topic", [], ("p-x", "x")),  # no path: the first repository with the project
        wt("wt-both", "/w/both", "topic", [], ("p-z", "z")),  # both list it: the first in the list's order
        wt("wt-none", "/w/none", "topic", [], ("p-q", "q")),
    )
    out = run(tmp_path, {"repoOf": [{"repos": [a, b], "summary": s}, {"repos": [b, a], "summary": s}]})["repoOf"]
    assert out[0] == {"of": {"wt-a": "a", "wt-bx": "b", "wt-y": "a", "wt-both": "a"}, "unknown": False}
    assert out[1] == {"of": {"wt-a": "a", "wt-bx": "b", "wt-y": "b", "wt-both": "b"}, "unknown": False}


def test_a_repository_not_read_or_without_its_worktrees_is_unknown(tmp_path: Path) -> None:
    ok = {"key": "a", "structure": {"worktrees": {"status": "ok", "paths": ["/w/a"]}}}
    s = summary(wt("wt-a", "/w/a", "main", [], ("p-a", "a"), main=True))
    cases = [
        {"repos": [ok], "summary": s},
        {"repos": [ok, {"key": "b", "structure": None}], "summary": s},
        {"repos": [ok, {"key": "b", "structure": {"worktrees": {"status": "unreadable", "paths": []}}}], "summary": s},
        {"repos": [ok], "summary": {"schema": "other", "worktrees": s["worktrees"]}},
    ]
    out = run(tmp_path, {"repoOf": cases})["repoOf"]
    assert [o["unknown"] for o in out] == [False, True, True, False]
    assert out[1]["of"] == {"wt-a": "a"} and out[2]["of"] == {"wt-a": "a"}
    assert out[3]["of"] == {}


# --- T-01: the places, the rows and the frames kept -----------------------------------------------------------------


def test_a_line_across_two_repositories(got: dict[str, Any]) -> None:
    sc = _sc_of(got, "cross")
    assert sc["of"] == {"wt-p": key("p"), "wt-c2": key("c")}
    assert sc["pairs"] == sc["allPairs"] == [["a-own", "a-impl"], ["a-coord", "a-own"]]
    assert sc["places"]["a-coord"] == {"kind": "band", "repo": key("p"), "row": key("p"), "key": "wt-p"}
    assert sc["places"]["a-own"] == {
        "kind": "mark",
        "repo": key("c"),
        "row": None,
        "id": "iss-00002",
        "scope": "iss-00002",
    }
    assert sc["rows"] == {
        key("p"): [
            {"key": "wt-p", "label": "main", "own": True, "main": True, "agents": ["a-coord"], "badge": "primary"}
        ]
    }
    assert sc["keep"] == []
    assert [link["kind"] for link in sc["model"]["links"]] == ["arc", "curve"]


def test_the_ends_of_a_line_across_repositories_are_their_bodies_origins_plus_the_layout(got: dict[str, Any]) -> None:
    sc = _sc_of(got, "cross")
    fc = sc["comp"]["frames"][key("c")]
    fp = sc["comp"]["frames"][key("p")]
    spot = next(s for s in sc["spots"][key("c")]["iss-00002"] if s["id"] == "a-own")
    box = sc["nodes"][key("c")]["iss-00002"]
    link = _link(sc, "a-coord>a-own")
    # the child's end: right above its mark on the top of its box, moved by c's body origin (iss-00648 D-01)
    assert link["to"] == {"x": fc["body"]["x"] + spot["x"] + spot["w"] / 2, "y": fc["body"]["y"] + box["y1"]}
    # the parent's end: the top of its slot's item in p's band row, below p's heading
    row = sc["model"]["band"]["rows"][0]
    assert row["key"] == key("p")
    assert row["left"] == fp["x1"] + PAD and row["top"] == fp["band"]["y1"] + REPO_BAND_TOP
    slot = row["items"][0]["agents"][0]
    assert link["from"] == {"x": slot["x"] + slot["w"] / 2, "y": row["top"]}
    assert row["items"][0]["y"] == row["top"]
    # the hop of one box: both marks moved by the same origin, on the box's top, no stub
    arc = _link(sc, "a-own>a-impl")
    assert arc["kind"] == "arc"
    assert arc["from"]["y"] == arc["to"]["y"] == fc["body"]["y"] + box["y1"]
    mids = [fc["body"]["x"] + s["x"] + s["w"] / 2 for s in sc["spots"][key("c")]["iss-00002"]]
    assert [arc["from"]["x"], arc["to"]["x"]] == mids
    assert arc["stubs"] == [] and link["stubs"] == []


def test_the_band_moves_the_body_down_and_widens_nothing_narrow(got: dict[str, Any]) -> None:
    sc = _sc_of(got, "cross")
    a = sc["plain"]["frames"][key("p")]
    b = sc["comp"]["frames"][key("p")]
    assert b["band"]["y2"] - b["band"]["y1"] == REPO_BAND
    assert b["body"]["y"] - b["y1"] == a["body"]["y"] - a["y1"] + REPO_BAND
    # iss-00704 D-02: the band also carries its row in numbers (wrap)
    assert {k: {n: v for n, v in b.items() if n != "wrap"} for k, b in sc["shape"]["bands"].items()} == {
        key("p"): {"h": REPO_BAND, "w": sc["shape"]["bands"][key("p")]["w"]}
    }
    assert sc["shape"]["bands"][key("p")]["wrap"]["lead"] == LEAD_W
    item = sc["model"]["band"]["rows"][0]["items"][0]
    assert sc["shape"]["bands"][key("p")]["w"] == LEAD_W + item["w"] + 2 * PAD  # iss-00668: after the lead
    assert sc["shape"]["other"] is None and sc["comp"]["other"] is None
    assert sc["shapeAgain"] is True
    # c has no band: its frame is the same size
    pc, cc = sc["plain"]["frames"][key("c")], sc["comp"]["frames"][key("c")]
    assert (pc["y2"] - pc["y1"], pc["x2"] - pc["x1"]) == (cc["y2"] - cc["y1"], cc["x2"] - cc["x1"])


def test_a_worktree_in_no_repository_goes_to_the_other_places_band(got: dict[str, Any]) -> None:
    sc = _sc_of(got, "other")
    assert sc["of"] == {"wt-p": key("p")}
    assert sorted(sc["pairs"]) == sorted(sc["allPairs"])
    assert sc["places"]["x-coord"] == {"kind": "band", "repo": None, "row": "", "key": "wt-x"}
    assert sc["places"]["n-a"]["row"] == ""
    assert sc["places"]["p-a"]["row"] == sc["places"]["p-b"]["row"] == key("p")
    labels = {it["key"]: it["label"] for it in sc["rows"][""]}
    assert labels == {"wt-x": "repo-x · topic-x", "wt-n": "ほかのリポジトリ · topic-n"}
    assert all(not it["own"] for it in sc["rows"][""])
    # both ends in "ほかの場所", both ends in p's band: arcs or curves, all drawn
    assert {link["id"] for link in sc["model"]["links"]} == {"x-coord>n-a", "x-coord>p-a", "p-a>p-b"}
    assert _link(sc, "p-a>p-b")["kind"] == "arc"


def test_the_other_places_band_sits_above_every_frame_with_its_lead(got: dict[str, Any]) -> None:
    sc = _sc_of(got, "other")
    other = sc["comp"]["other"]
    assert other["y1"] == 8 and other["y2"] - other["y1"] == REPO_OTHER
    for k in (key("p"), key("c")):
        assert sc["comp"]["frames"][k]["y1"] == sc["plain"]["frames"][k]["y1"] + REPO_OTHER
    assert sc["comp"]["height"] == sc["plain"]["height"] + REPO_OTHER + REPO_BAND
    row = next(r for r in sc["model"]["band"]["rows"] if r["key"] == "")
    assert row["lead"] == OTHER and row["top"] == other["y1"] + REPO_OTHER_TOP and row["left"] == other["x1"] + PAD
    assert row["items"][0]["x"] == row["left"] + row["leadWidth"] + BAND["labelGap"]
    assert sc["shape"]["other"]["h"] == REPO_OTHER
    lead = row["leadWidth"] + BAND["labelGap"]
    items = sum(it["w"] for it in row["items"]) + BAND["gap"] * (len(row["items"]) - 1)
    assert sc["shape"]["other"]["w"] == lead + items + 2 * PAD


@pytest.mark.parametrize("name", ["unknownLoading", "unknownStatus"])
def test_while_a_repository_is_unknown_no_end_goes_to_the_other_places(got: dict[str, Any], name: str) -> None:
    sc = _sc_of(got, name)
    assert sc["unknown"] is True
    assert all(p[0] != "x-coord" for p in sc["pairs"])
    assert "" not in sc["rows"] and sc["comp"]["other"] is None
    if name == "unknownLoading":
        assert sc["pairs"] == [["p-a", "p-b"]]  # the pair of known ends stays


def test_a_repository_with_nothing_shown_is_kept_for_its_coordinator(got: dict[str, Any]) -> None:
    """iss-00617 R-03 (iss-00676 R-03): "next" keeps the frame whose band has a pair's parent; its line is drawn."""
    sc = _sc_of(got, "keep")
    assert key("e") not in sc["visible"]
    assert sc["keep"] == [key("e")] and sc["shape"]["keep"] == [key("e")]
    f = sc["comp"]["frames"][key("e")]
    assert f["body"]["kind"] in {"quiet", "empty"} and f["body"]["h"] == 0
    assert f["band"]["y2"] - f["band"]["y1"] == REPO_BAND
    assert sc["pairs"] == [["e-coord", "c-own"]]
    assert sc["places"]["e-coord"] == {"kind": "band", "repo": key("e"), "row": key("e"), "key": "wt-e"}
    assert sc["places"]["c-own"]["kind"] == "mark"
    assert [link["id"] for link in sc["model"]["links"]] == ["e-coord>c-own"]
    assert sc["rows"][key("e")] == [
        {"key": "wt-e", "label": "main", "own": True, "main": True, "agents": ["e-coord"], "badge": "primary"}
    ]
    assert sc["rows"][key("c")] == [
        {"key": "git:/w/c", "label": "main", "own": True, "main": True, "agents": [], "badge": "primary", "idle": True}
    ]
    rows = {r["key"]: r for r in sc["model"]["band"]["rows"]}
    assert rows[key("e")]["lead"] == LEAD and rows[key("e")]["leadTitle"] == "Worktrees not shown as a Scope box"


def test_a_repository_with_nothing_shown_and_only_a_child_is_not_kept(got: dict[str, Any]) -> None:
    """iss-00617 R-03 (iss-00676 R-03): the child's end sits in "ほかの場所"; the line is drawn."""
    sc = _sc_of(got, "childOnly")
    assert sc["keep"] == [] and key("e") not in sc["comp"]["frames"]
    assert sc["places"]["e-child"] == {"kind": "band", "repo": key("e"), "row": "", "key": "wt-e"}
    assert [it["agents"] for it in sc["rows"][""]] == [["e-child"]]
    assert sc["comp"]["other"] is not None
    assert list(sc["rows"]) == ["", key("c")]
    assert [link["id"] for link in sc["model"]["links"]] == ["c-own>e-child"]


def test_the_parent_repository_of_a_kept_frame_keeps_its_childs_end(got: dict[str, Any]) -> None:
    sc = _sc_of(got, "keepParent")
    assert sc["keep"] == [key("e")]
    assert set(sc["comp"]["order"]) >= {key("m"), key("e")}
    assert sc["rows"][key("e")][0]["agents"] == ["e-coord"]
    assert sc["rows"][key("m")][0]["agents"] == ["m-child"]
    assert all("count" not in it for items in sc["rows"].values() for it in items)
    assert sc["comp"]["other"] is None
    assert {r["key"] for r in sc["model"]["band"]["rows"]} == {key("e"), key("m")}
    assert [link["id"] for link in sc["model"]["links"]] == ["e-coord>m-child"]


@pytest.mark.parametrize("rng", ["next", "now", "all"])
def test_every_range_keeps_every_pair_of_the_real_shape(got: dict[str, Any], rng: str) -> None:
    """iss-00676 T-01 / R-01: one rule for the lines in every range; only the boxes and frames differ."""
    sc = _sc_of(got, f"real-{rng}")
    assert sc["unknown"] is False and sc["keep"] == []
    assert sorted(sc["pairs"]) == sorted(sc["allPairs"]) == sorted(REAL_PAIRS)
    assert sc["places"]["a-coord"] == {"kind": "band", "repo": key("p"), "row": key("p"), "key": "wt-p"}
    assert sc["places"]["d-one"] == {"kind": "band", "repo": key("d"), "row": key("d"), "key": "wt-d"}
    for agent in ("c-own", "c-impl"):
        assert sc["places"][agent] == {
            "kind": "mark",
            "repo": key("c"),
            "row": None,
            "id": "iss-00002",
            "scope": "iss-00002",
        }
    kinds = [link["kind"] for link in sc["model"]["links"]]
    assert len(kinds) == 4 and kinds.count("arc") == 1
    assert {link["id"] for link in sc["model"]["links"]} == {f"{p}>{c}" for p, c in REAL_PAIRS}
    assert sc["model"]["audit"]["links"] == 4 and sc["model"]["audit"]["arcs"] == 1


def test_next_puts_the_hidden_scopes_end_on_its_nearest_shown_ancestors_frame(got: dict[str, Any]) -> None:
    """iss-00676 T-01 / R-01: c's done Issue 5 is hidden in "next": its agent's end is Epic 1's frame."""
    assert "iss-00005" not in _sc_of(got, "real-next")["nodes"][key("c")]
    assert _sc_of(got, "real-next")["places"]["c-five"] == {
        "kind": "frame",
        "repo": key("c"),
        "row": None,
        "id": "epic-00001",
    }
    assert _sc_of(got, "real-all")["places"]["c-five"]["kind"] == "mark"


def test_every_range_has_the_same_unscoped_rows(got: dict[str, Any]) -> None:
    """iss-00676 T-01 / R-02: the rows of "next" are those of "now" and "all", with no count."""
    rows = [_sc_of(got, f"real-{rng}")["rows"] for rng in ("next", "now", "all")]
    assert rows[0] == rows[1] == rows[2]
    assert [(it["label"], it.get("badge"), it["agents"]) for it in rows[0][key("c")]] == [
        ("main", "primary", []),
        ("topic-x", "unlinked", ["x-free"]),
    ]
    assert rows[0][key("p")][0]["agents"] == ["a-coord"] and rows[0][key("d")][0]["agents"] == ["d-one"]
    assert all("count" not in it for items in rows[0].values() for it in items)


@pytest.mark.parametrize("name", ["keep", "childOnly", "keepParent", "real-next"])
def test_next_draws_its_lines_through_the_bands_shape(got: dict[str, Any], name: str) -> None:
    """iss-00676 T-01 / R-01, F-02: the frames composed with the bands' shape draw every placed pair."""
    sc = _sc_of(got, name)
    assert len(sc["model"]["links"]) == len(sc["pairs"]) > 0


def test_groups_of_the_same_key_in_two_repositories_are_not_one_edge(got: dict[str, Any]) -> None:
    sc = _sc_of(got, "sameIds")
    assert sc["places"]["c-nine"]["kind"] == sc["places"]["d-nine"]["kind"] == "group"
    assert sc["places"]["c-nine"]["key"] == sc["places"]["d-nine"]["key"] == "root.f"
    for agent, repo in (("c-nine", key("c")), ("d-nine", key("d"))):
        link = _link(sc, f"a-coord>{agent}")
        f = sc["comp"]["frames"][repo]["body"]
        (g,) = [g for g in sc["groups"][repo] if g["key"] == "root.f"]
        x1, y1, x2 = f["x"] + g["x1"], f["y"] + g["y1"], f["x"] + g["x2"]
        # the middle of the upper edge: not moved along it by a spread with the other repository's group
        assert link["to"] == {"x": (x1 + x2) / 2, "y": y1}, (agent, link["to"])


def test_hops_from_the_other_places_band_stay_below_the_ceiling(got: dict[str, Any]) -> None:
    """iss-00648 T-01 / F-02: crossModel passes ceiling 4: the hop to a box 500px or more below peaks at 4 - 0.5 or
    lower, and the band item's own hop as well."""
    sc = _sc_of(got, "deep")
    link = _link(sc, "x-coord>t-own")
    assert link["kind"] == "curve"
    assert link["to"]["y"] - link["from"]["y"] >= 500
    assert link["from"]["y"] - 56 < 4  # without the ceiling it would rise above the world
    assert link["peak"] >= 4 - 0.5 and link["peak"] == pytest.approx(4, abs=0.5)
    own = _link(sc, "x-coord>x-help")
    assert own["kind"] == "arc" and own["peak"] >= 4 - 0.5
    assert all(link["peak"] >= 4 - 0.5 for link in sc["model"]["links"])


# --- T-03: the world's model ------------------------------------------------------------------------------------------


def test_the_synthetic_inputs_have_no_overlap(got: dict[str, Any]) -> None:
    for name, sc in got["scenarios"].items():
        assert sc["model"]["audit"]["boxOverlaps"] == 0, name
        assert sc["model"]["audit"]["edgeOverlaps"] == 0, name


def test_unmeasured_marks_end_on_the_edge_and_make_no_arc(got: dict[str, Any]) -> None:
    sc = _sc_of(got, "unmeasured")
    assert [link["id"] for link in sc["model"]["links"]] == ["a-coord>a-own"]
    fc = sc["comp"]["frames"][key("c")]["body"]
    box = sc["nodes"][key("c")]["iss-00002"]
    assert _link(sc, "a-coord>a-own")["to"] == {"x": fc["x"] + (box["x1"] + box["x2"]) / 2, "y": fc["y"] + box["y1"]}


def test_without_a_band_row_in_the_frames_the_band_ends_are_not_drawn(got: dict[str, Any]) -> None:
    # F-05's limit: the frames composed without the band have no row for p's coordinator
    sc = _sc_of(got, "cross")
    assert sc["flat"] == {"links": 0, "band": False}


def test_every_frame_has_its_unscoped_row_without_a_pair(got: dict[str, Any]) -> None:
    """iss-00668 T-03 / R-02, R-07: crossPlace's rows from git alone; the shape's widths after the lead "Unscoped"."""
    sc = _sc_of(got, "rows")
    assert sc["pairs"] == [] and sc["places"] == {}
    assert [(it["label"], it.get("badge")) for it in sc["rows"][key("c")]] == [
        ("main", "primary"),
        ("topic-x", "unlinked"),
    ]
    assert [(it["label"], it.get("badge")) for it in sc["rows"][key("p")]] == [("main", "primary")]
    rows = {r["key"]: r for r in sc["model"]["band"]["rows"]}
    for k in (key("c"), key("p")):
        row = rows[k]
        assert row["lead"] == LEAD and row["leadWidth"] + 6 == LEAD_W
        width = LEAD_W + sum(it["w"] for it in row["items"]) + 10 * (len(row["items"]) - 1)
        band = sc["shape"]["bands"][k]
        assert {n: v for n, v in band.items() if n != "wrap"} == {"h": REPO_BAND, "w": width + 2 * PAD}
        # iss-00704 D-02: the row in numbers, each item [w, h] in order after the lead's width
        assert band["wrap"] == {"lead": LEAD_W, "items": [[it["w"], it["h"]] for it in row["items"]]}
        f = sc["comp"]["frames"][k]
        assert f["band"]["y2"] - f["band"]["y1"] == REPO_BAND
        assert row["items"][0]["x"] == row["left"] + LEAD_W


def test_a_wrapped_row_makes_its_band_taller(got: dict[str, Any]) -> None:
    """iss-00668 T-03 / R-09: the frame's band and "ほかの場所" grow by the wrapped line (24px)."""
    sc = _sc_of(got, "wrap")
    assert sc["shape"]["bands"][key("p")]["h"] == REPO_BAND + 24
    assert sc["shape"]["other"]["h"] == REPO_OTHER + 24
    f = sc["comp"]["frames"][key("p")]
    assert f["band"]["y2"] - f["band"]["y1"] == REPO_BAND + 24
    assert sc["comp"]["other"]["y2"] - sc["comp"]["other"]["y1"] == REPO_OTHER + 24
    rows = {r["key"]: r for r in sc["model"]["band"]["rows"]}
    assert rows[key("p")]["h"] == rows[""]["h"] == 52
    assert sc["rows"][key("p")][0]["agents"] == [f"p-{i}" for i in range(5)]


def test_band_row_width(tmp_path: Path) -> None:
    out = run(
        tmp_path,
        {
            "rowWidth": [
                [[{"label": "main", "agents": 1}], None],
                [[{"label": "main", "agents": 1}, {"label": "ab", "agents": 2}], None],
                [[{"label": "main", "agents": 1}], OTHER],
            ]
        },
    )["rowWidth"]
    # border 2, padding 12, labelWidth("main") = ceil(4 * 6.6) = 27, labelGap 6, one slot 52
    assert out[0] == 2 + 12 + 27 + 6 + 52
    assert out[1] == out[0] + BAND["gap"] + (2 + 12 + 24 + 6 + 104)  # labelWidth("ab") is at least 24
    assert out[2] == out[0] + 58 + BAND["labelGap"]  # labelWidth("ほかの場所") = ceil(5 * 11.5) = 58


def test_command_model_rows_place_the_items_after_the_lead_and_end_at_the_rows_bottom(tmp_path: Path) -> None:
    layout = {
        "nodes": [{"type": "box", "id": "b1", "x1": 100, "y1": 300, "x2": 278, "y2": 388, "rows": 2}],
        "width": 2000,
        "height": 2000,
    }
    rc = {
        "layout": layout,
        "pairs": [
            ["o1", "o2", {"o1": {"band": "k-o"}, "o2": {"band": "k-o"}}],
            ["o1", "c1", {"o1": {"band": "k-o"}, "c1": {"band": "k-r"}}],
        ],
        "rows": [
            {
                "key": "",
                "left": 24,
                "top": 24,
                "lead": OTHER,
                "items": [{"key": "k-o", "label": "x · y", "agents": ["o1", "o2"]}],
            },
            {
                "key": "r",
                "left": 40,
                "top": 140,
                "lead": None,
                "items": [{"key": "k-r", "label": "main", "agents": ["c1"]}],
            },
        ],
    }
    out = run(tmp_path, {"rows": [rc]})["rows"][0]
    band = out["band"]
    assert band["top"] == 24 and out["top"] == min(0, *(link["peak"] - 6 for link in out["links"]))
    first, second = band["rows"]
    assert (
        first["leadWidth"] == 58
        and first["items"][0]["x"] == 24 + 58 + BAND["labelGap"]
        and first["items"][0]["y"] == 24
    )
    assert second["items"][0]["x"] == 40 and second["items"][0]["y"] == 140
    arc = next(link for link in out["links"] if link["id"] == "o1>o2")
    assert arc["kind"] == "arc" and arc["from"]["y"] == 24 and arc["to"]["y"] == 24
    curve = next(link for link in out["links"] if link["id"] == "o1>c1")
    assert curve["from"]["y"] == 24 and curve["to"]["y"] == 140  # iss-00648 D-01: the items' upper edges
    assert band["right"] == max(it["x"] + it["w"] for r in band["rows"] for it in r["items"])


def test_bounds_of_limit_a_hops_height_above_a_box(tmp_path: Path) -> None:
    node_ = {"type": "box", "id": "b1", "x1": 100, "y1": 300, "x2": 278, "y2": 388, "rows": 2}
    base = {
        "layout": {"nodes": [node_], "width": 2000, "height": 2000},
        "pairs": [["m1", "m2", {"m1": {"mark": "b1"}, "m2": {"mark": "b1"}}]],
        "rows": [],
        "marks": {"b1": mark("m1", "m2")},
    }
    out = run(tmp_path, {"rows": [base, base | {"bounds": {"x1": 0, "y1": 300 - 13, "x2": 2000, "y2": 2000}}]})["rows"]
    free, bounded = out[0]["links"][0], out[1]["links"][0]
    assert free["bulge"] == 18 and bounded["bulge"] == 10  # 13px of room: 13 - 3


def test_placer_gives_place_agents_places(tmp_path: Path) -> None:
    s = structure("/w/c", {"iss-00002": "/w/c-2", "iss-00005": "/w/c-5"})
    sm = summary(
        wt("wt-c", "/w/c", "main", [ag("a-coord")], PROJ_C, main=True),
        wt("wt-c2", "/w/c-2", "iss-00002", [ag("a-own", parent="a-coord")], PROJ_C),
        wt("wt-c5", "/w/c-5", "iss-00005", [ag("a-five", parent="a-coord")], PROJ_C),
    )
    out = run(tmp_path, {"placer": [{"structure": s, "summary": sm, "layout": {"mode": "nest", "range": "next"}}]})[
        "placer"
    ][0]
    assert out["same"] is True and out["count"] == 3
    assert {p["kind"] for p in out["places"].values()} == {"band", "mark", "frame"}


def test_the_key_is_the_same_for_the_same_inputs(got: dict[str, Any]) -> None:
    k = got["key"]
    # iss-00724 R-01: an equal summary in another object is the same summary
    assert k["same"] and k["copied"] and k["withoutCompSame"] and k["sameRange"] and k["otherSummary"]
    for name in (
        "otherRange",  # iss-00668 D-06
        "otherEg",
        "otherStructure",
        "otherMarks",
        "otherIds",
        "otherComp",
        "otherVisible",
        "withoutComp",
    ):
        assert k[name] is False, name


def test_the_cross_key_leaves_out_only_the_fetch_times(tmp_path: Path) -> None:
    """iss-00724 T-01 / R-01: crossKey reads the summary's content without generatedAt and connection.checkedAt."""

    def timed(at: str, branch: str = "main", parent: Any = None) -> dict[str, Any]:
        agents = [
            {"id": "p", "mark": "c"},
            {"id": "c", "mark": "w", "parent": parent if parent is not None else {"id": "p"}},
        ]
        return {
            "schema": "orca-summary/v1",
            "generatedAt": at,
            "connection": {"status": "ok", "checkedAt": at},
            "worktrees": [{"id": "wt-a", "path": "/w/a", "branch": branch, "agents": agents}],
        }

    got = run(
        tmp_path,
        {
            "crossSummaryKeys": [
                [timed("t0"), timed("t12")],
                [timed("t0"), timed("t0", branch="topic")],
                [timed("t0"), timed("t0", parent={"id": "x"})],
                [None, None],
                [None, timed("t0")],
            ]
        },
    )["crossSummaryKeys"]
    assert got == [True, False, False, True, False]


# --- iss-00704: the rows wrap at the frame's and the world's width ------------------------------------------------


def test_a_frames_row_wraps_at_its_contents_width_and_stays_in_its_band(got: dict[str, Any]) -> None:
    """T-02, T-05 / R-01, R-04: the frame is as wide as its contents, not its one-line row; the row is drawn at the
    width the frame was measured with, on two or more lines, inside the frame's band."""
    sc = _sc_of(got, "wraprows")
    p = key("p")
    band = sc["shape"]["bands"][p]
    f = sc["comp"]["frames"][p]
    assert f["bandWidth"] is not None
    assert f["x2"] - f["x1"] < band["w"]  # the one-line row no longer widens the frame
    row = next(r for r in sc["model"]["band"]["rows"] if r["key"] == p)
    assert row["width"] == f["bandWidth"]
    assert len({it["y"] for it in row["items"]}) >= 2
    first_x = row["items"][0]["x"]
    for it in row["items"]:
        assert f["band"]["y1"] <= it["y"] and it["y"] + it["h"] <= f["band"]["y2"]
        if it["x"] != first_x:  # a line's later items end within the row's width
            assert it["x"] + it["w"] <= row["left"] + row["width"]
    # the frame's band is taller than one line's, and the body starts below it
    assert f["band"]["y2"] - f["band"]["y1"] > REPO_BAND
    assert f["body"]["y"] == f["band"]["y2"]


def test_the_other_row_wraps_at_the_outer_shelfs_width(got: dict[str, Any]) -> None:
    """T-03, T-05 / R-02, R-04: "ほかの場所" wraps at the outer shelf's width; the world is not widened by it."""
    sc = _sc_of(got, "wraprows")
    other = sc["comp"]["other"]
    assert other is not None and other.get("wrapWidth")
    assert sc["shape"]["other"]["w"] > sc["comp"]["width"]  # one line would be wider than the world
    row = next(r for r in sc["model"]["band"]["rows"] if r["key"] == "")
    assert row["width"] == other["wrapWidth"]
    assert len({it["y"] for it in row["items"]}) >= 2
    for it in row["items"]:
        assert other["y1"] <= it["y"] and it["y"] + it["h"] <= other["y2"]
    # the frames sit below the wrapped row
    f = sc["comp"]["frames"][key("p")]
    assert f["y1"] >= other["y2"]
