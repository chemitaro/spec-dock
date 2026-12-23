"""The Unscoped row on the structure (iss-00668 T-04).

`views/allgraph.js` draws each repository's row of worktrees not shown as a Scope box with the fake
DOM and the fake orca (`tests/js/dashboard_allgraph_command_screen.mjs`):
the main checkout (Primary) with no pair and no summary, the Unlinked worktrees, the faint idle one and "+N", the
worktree's panel, "next" with the row and the lines of "all" (iss-00676). The CSS's own rules are read here. Every value
is synthetic.
"""

from __future__ import annotations

import json
import re
import subprocess
from typing import Any

import pytest

from tests.unit.presentation import (
    test_dashboard_allgraph_command_screen as AS,
    test_dashboard_graph_command_screen as GS,
)
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, _node

GRAPH_CSS = GS.GRAPH_CSS


# --- the cross-repository structure ---------------------------------------------------------------------------

A_DOCS = {
    AS.key("a"): AS.doc(
        "/w/a", {"iss-00002": "/w/a-2"}, git=(("/w/a-x", "topic-x"), ("/w/a-o1", "old-1"), ("/w/a-o2", "old-2"))
    ),
    AS.key("c"): AS.doc("/w/c", {"iss-00002": "/w/c-2"}, git=(("/w/c-o1", "old-1"), ("/w/c-o2", "old-2"))),
}
A_SUMMARY = AS.summary(
    AS.wt("wt-a", "/w/a", "main", [AS.ag("a-coord")], AS.PROJ["a"], main=True),
    AS.wt("wt-ax", "/w/a-x", "topic-x", [AS.ag("x-1", parent="a-coord")], AS.PROJ["a"]),
    AS.wt("wt-c2", "/w/c-2", "iss-00002", [AS.ag("c-own", parent="a-coord")], AS.PROJ["c"]),
)
A_RUNS: list[dict[str, Any]] = [
    {"name": "x-none", "orca": False, "repos": AS.REPOS, "docs": A_DOCS, "range": "all"},
    {
        "name": "x-all",
        "orca": {"summary": A_SUMMARY},
        "repos": AS.REPOS,
        "docs": A_DOCS,
        "range": "all",
        "steps": [
            {"tap": '[data-cmd-wt="wt-ax"]'},
            {"tap": '[data-cmd-fold="fold|github.com/o/c"]'},
            {"key": "Escape"},
        ],
    },
    {"name": "x-next", "orca": {"summary": A_SUMMARY}, "repos": AS.REPOS, "docs": A_DOCS, "range": "next"},
]


@pytest.fixture(scope="module")
def cross(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    path = tmp_path_factory.mktemp("unscoped-cross") / "request.json"
    path.write_text(json.dumps({"runs": A_RUNS}), encoding="utf-8")
    result = subprocess.run(
        [_node(), str(AS.HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=600, check=False
    )
    assert result.returncode == 0, result.stderr
    return {name: r["shots"] for name, r in json.loads(result.stdout)["runs"].items()}


def _labels(shot: dict[str, Any]) -> list[tuple[str, str | None, str | None]]:
    return [(it["label"], it["badge"], it["count"]) for it in shot["bandItems"]]


def test_every_frame_has_its_row_without_orca(cross: dict[str, Any]) -> None:
    """T-04 / R-02, R-07: each repository's frame its own row under its heading, with its lead."""
    shot = cross["x-none"][0]
    assert _labels(shot) == [
        ("main", "primary", None),
        ("+3", None, None),
        ("main", "primary", None),
        ("+2", None, None),
    ]
    assert shot["leadTexts"] == [["Unscoped", "Worktrees not shown as a Scope box"]] * 2
    for name in ("a", "c"):
        sec = AS._sec(shot, name)
        assert any(sec["y"] + 40 + AS.BAND_TOP == it["y"] for it in shot["bandItems"])


def test_the_cross_rows_and_their_panels(cross: dict[str, Any]) -> None:
    """T-04 / R-03, R-05: the Unlinked worktree with its agent and its line; one +N per frame by its own key."""
    first, wtp, fold, closed = cross["x-all"]
    assert _labels(first) == [
        ("main", "primary", None),
        ("topic-x", "unlinked", None),
        ("+2", None, None),
        ("main", "primary", None),
        ("+2", None, None),
    ]
    assert set(first["lines"]) == {"a-coord>x-1", "a-coord>c-own"}
    assert "fold|github.com/o/a" in first["rowKeys"] and "fold|github.com/o/c" in first["rowKeys"]
    assert (
        wtp["panel"]["wt"] == "wt-ax"
        and wtp["panel"]["dd"][:2] == ["topic-x", "/w/a-x"]
        and wtp["panel"]["openBtn"] == "wt-ax"
    )
    assert fold["panel"]["wt"] == "fold|github.com/o/c" and fold["panel"]["list"] == ["old-1/w/c-o1", "old-2/w/c-o2"]
    assert not closed["panel"]["open"]


def test_the_cross_next_has_the_rows_and_the_lines_of_all(cross: dict[str, Any]) -> None:
    """iss-00676 T-03 / R-01, R-02: no count; the Unlinked worktree and the folds as in "all"."""
    shot, every = cross["x-next"][0], cross["x-all"][0]
    assert _labels(shot) == _labels(every)
    assert shot["lines"] == every["lines"] and set(shot["lines"]) == {"a-coord>x-1", "a-coord>c-own"}


# --- the CSS ----------------------------------------------------------------------------------------------------


def test_the_row_css_uses_only_the_variables() -> None:
    """T-04 / R-02..R-04: the badge and the faint item; colours only from the design system's variables.
    iss-00676 T-03 / R-02: no rule of the count."""
    rules = dict(GS._rules(GRAPH_CSS))
    for sel in (
        ".gx .gx-band-badge",
        '.gx .gx-band-badge[data-badge="primary"]',
        '.gx .gx-band-badge[data-badge="unlinked"]',
        ".gx .gx-band-item.is-idle",
        ".gx .gx-band-lab:focus-visible",
    ):
        assert sel in rules, sel
    assert "opacity: .55" in rules[".gx .gx-band-item.is-idle"]
    assert "var(--ds-accent-soft)" in rules['.gx .gx-band-badge[data-badge="primary"]']
    assert "var(--ds-warn-bg)" in rules['.gx .gx-band-badge[data-badge="unlinked"]']
    assert not any("gx-band-count" in sel for sel, _ in GS._rules(GRAPH_CSS))
    assert "gx-band-count" not in GRAPH_CSS
    colours = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(")
    band = [body for sel, body in GS._rules(GRAPH_CSS) if ".gx-band" in sel or ".pn-wt" in sel]
    assert band and not any(colours.search(body) for body in band)
    assert "position: absolute" in rules[".gx .gx-band-agent"] and "width: 52px" in rules[".gx .gx-band-agent"]
