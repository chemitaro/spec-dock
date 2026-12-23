"""The agents' kinds named by orca-web's marks component on the graphs (iss-00674 T-02).

`views/allgraph.js` with the fake DOM and the fake orca (`tests/js/dashboard_allgraph_command_screen.mjs`): with a component that knows antigravity (a run's `orca.names`) the
worktree's panel lists the agent and the agent's panel heads and titles its chat as "Antigravity" in every range;
without one they keep the raw text. The Unscoped row has no count (iss-00676 R-02), so no kind is named there.
`agentTypeLabel` itself is checked in `tests/unit/infra/test_dashboard_agents_logic_js.py`. Every value is synthetic.
"""

from __future__ import annotations

import json
import subprocess
from typing import TYPE_CHECKING, Any

import pytest

from tests.unit.presentation import (
    test_dashboard_allgraph_command_screen as AS,
)
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, _node

if TYPE_CHECKING:
    from pathlib import Path


A_DOCS = {
    AS.key("a"): AS.doc("/w/a", {"iss-00002": "/w/a-2"}, git=(("/w/a-x", "topic-x"),)),
    AS.key("c"): AS.doc("/w/c", {"iss-00002": "/w/c-2"}),
}


def _a_ag(agent_id: str, parent: str | None = None) -> dict[str, Any]:
    return AS.ag(agent_id, parent=parent) | {"agentType": "antigravity"}


A_SUMMARY = AS.summary(
    AS.wt("wt-a", "/w/a", "main", [_a_ag("a-coord")], AS.PROJ["a"], main=True),
    AS.wt("wt-ax", "/w/a-x", "topic-x", [_a_ag("x-1", parent="a-coord")], AS.PROJ["a"]),
)


@pytest.mark.parametrize(("names", "kind"), [(True, "Antigravity"), (False, "antigravity")])
def test_the_cross_panels_name_the_kind(tmp_path: Path, names: bool, kind: str) -> None:
    """R-01, R-02: the cross-repository structure's worktree's panel and agent's panel name the kind too ("next"); its
    bands have no count (iss-00676 R-02)."""
    run = {
        "name": "x",
        "orca": {"summary": A_SUMMARY, "names": names},
        "repos": AS.REPOS,
        "docs": A_DOCS,
        "range": "next",
        "steps": [{"tap": '[data-cmd-wt="wt-ax"]'}, {"tap": '[data-cmd-agent="a-coord"]'}],
    }
    path = tmp_path / "request.json"
    path.write_text(json.dumps({"runs": [run]}), encoding="utf-8")
    done = subprocess.run(
        [_node(), str(AS.HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=600, check=False
    )
    assert done.returncode == 0, done.stderr
    first, wtp, chat = json.loads(done.stdout)["runs"]["x"]["shots"]
    assert all(it["count"] is None and it["countTitle"] is None for it in first["bandItems"])
    assert wtp["panel"]["wt"] == "wt-ax" and wtp["panel"]["agentTexts"] == [kind]
    assert chat["panel"]["agent"] == "a-coord" and chat["panel"]["head"].startswith(f"{kind} · ")


def test_the_cross_panels_show_orcas_names_and_follow_a_rename(tmp_path: Path) -> None:
    """The worktree's panel and the chat's heading show the agent's name with its small text; a rename changes both."""

    def named(name: str) -> dict[str, Any]:
        return AS.summary(
            AS.wt(
                "wt-a", "/w/a", "main", [_a_ag("a-coord") | {"name": name, "subtitle": "Home"}], AS.PROJ["a"], main=True
            ),
            AS.wt("wt-ax", "/w/a-x", "topic-x", [_a_ag("x-1", parent="a-coord") | {"name": "a task"}], AS.PROJ["a"]),
        )

    run = {
        "name": "x",
        "orca": {"summary": named("Alpha"), "names": True},
        "repos": AS.REPOS,
        "docs": A_DOCS,
        "range": "next",
        "steps": [
            {"tap": '[data-cmd-wt="wt-ax"]'},
            {"tap": '[data-cmd-agent="a-coord"]'},
            {"summary": named("Bravo")},
        ],
    }
    path = tmp_path / "request.json"
    path.write_text(json.dumps({"runs": [run]}), encoding="utf-8")
    done = subprocess.run(
        [_node(), str(AS.HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=600, check=False
    )
    assert done.returncode == 0, done.stderr
    _, wtp, chat, renamed = json.loads(done.stdout)["runs"]["x"]["shots"]
    assert wtp["panel"]["agentTexts"] == ["a task"]
    assert chat["panel"]["head"] == "AlphaHome"
    assert renamed["panel"]["head"] == "BravoHome"
