"""The bar's "表示" menu: the shape and the range in one button on a phone (iss-00685 T-03 to T-05).

`tests/js/dashboard_view_menu.mjs` draws `views/allgraph.js` with the fake DOM, opens the menu,
moves in it with the keys, picks an item, presses outside it, draws the bar again and leaves the screen, and returns the
bar's HTML, the menu's state and the focused element after each step. The CSS rules that show the menu only on a phone
are read from `views/graph.css`.
"""

from __future__ import annotations

import json
import re
import subprocess
from typing import TYPE_CHECKING, Any

import pytest

from tests.unit.presentation.test_dashboard_allgraph_arrange_screen import _family, _icon
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node

if TYPE_CHECKING:
    from pathlib import Path

HARNESS = ROOT / "tests" / "js" / "dashboard_view_menu.mjs"
GRAPH_CSS = (ASSETS / "views" / "graph.css").read_text(encoding="utf-8")
VIEW = '[data-act="view"]'


def _item(act: str, value: str) -> str:
    return f'.view-menu [data-act="{act}"][data-{act}="{value}"]'


def _run(tmp: Path, request: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    path = tmp / "request.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    result = subprocess.run(
        [_node(), str(HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=600, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)["runs"]


OPEN = {"click": VIEW}


@pytest.fixture(scope="module")
def allgraph(tmp_path_factory: pytest.TempPathFactory) -> dict[str, list[dict[str, Any]]]:
    repos, docs = _family(2)
    runs = [
        {
            "name": "keys",
            "steps": [OPEN, {"key": "ArrowDown"}, {"key": "End"}, {"key": "ArrowDown"}, {"key": "Escape"}],
        },
        {"name": "pick", "steps": [OPEN, {"click": _item("range", "all")}]},
        {"name": "outside", "steps": [OPEN, {"pointerdown": ".gx-view"}]},
        {"name": "redraw", "steps": [OPEN, {"key": "ArrowUp"}, {"render": True}]},
        {"name": "pc", "steps": [OPEN, {"hideView": True}, {"render": True}]},
        {"name": "dispose", "steps": [OPEN, {"dispose": True}]},
    ]
    request = {"screen": "allgraph", "repos": repos, "docs": docs, "runs": runs}
    return _run(tmp_path_factory.mktemp("view-menu-all"), request)


def _tag(html: str, pattern: str) -> dict[str, str]:
    found = re.search(rf"<(?:button|div)\b[^>]*{pattern}[^>]*>", html)
    assert found, pattern
    return dict(re.findall(r'([\w-]+)="([^"]*)"', found.group(0)))


def _items(html: str) -> list[dict[str, str]]:
    out = []
    for tag, body in re.findall(r'(<button [^>]*role="menuitemradio"[^>]*>)(.*?)</button>', html):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        out.append({**attrs, "words": re.sub(r"<[^>]+>", "", body), "checkmark": _icon("check") in body, "body": body})
    return out


# --- T-03: the "表示" button and its menu ------------------------------------------------------------------------


# --- T-04: the keys, the focus, the bar drawn again ----------------------------------------------------------------


# --- T-03, T-04: the cross-repository structure ---------------------------------------------------------------------


def test_the_cross_repository_menu_holds_only_the_ranges(allgraph: dict[str, Any]) -> None:
    """R-04: the same button and menu with its own id; one group of ranges, no shapes."""
    first, opened = allgraph["keys"][:2]
    view = _tag(first["tools"], 'data-act="view"')
    assert view["aria-controls"] == "ax-view-menu" and view["aria-expanded"] == "false"
    assert view["aria-label"] == view["title"] == "表示：これから"
    menu = opened["tools"][opened["tools"].index('role="menu"') :]
    assert _tag(opened["tools"], 'role="menu"')["id"] == "ax-view-menu"
    assert re.findall(r'<div [^>]*role="group"[^>]*aria-label="([^"]+)"', menu) == ["見せる範囲"]
    items = _items(menu)
    assert [i["data-range"] for i in items] == ["all", "now", "next"]
    assert [i["aria-checked"] for i in items] == ["false", "false", "true"]
    assert 'data-act="mode"' not in menu


def test_the_cross_repository_menu_keys_pick_and_close(allgraph: dict[str, Any]) -> None:
    """R-04, R-05: the keys go round; Esc gives the focus back; a pick changes the range and closes."""
    assert [s["active"] for s in allgraph["keys"][1:]] == [
        "item:range:next",
        "item:range:all",
        "item:range:next",
        "item:range:all",
        "tool:view",
    ]
    picked = allgraph["pick"][-1]
    assert picked["expanded"] == "false" and picked["active"] == "tool:view"
    assert picked["saved"]["specdock.range.v1"] == "now"  # "all" is never stored
    assert re.findall(r'data-act="range" data-range="(\w+)" aria-pressed="true"', picked["tools"]) == ["all"]
    assert allgraph["outside"][-1]["expanded"] == "false"


def test_the_cross_repository_menu_lasts_through_a_redraw_and_goes_with_the_screen(allgraph: dict[str, Any]) -> None:
    """R-05, F-01: a refresh keeps it open and focused; a button not drawn closes it; leaving removes the listeners."""
    _, _, moved, drawn = allgraph["redraw"]
    assert moved["active"] == drawn["active"] == "item:range:now"
    assert drawn["expanded"] == "true"
    assert allgraph["pc"][-1]["expanded"] == "false"
    assert allgraph["dispose"][-1]["listeners"] == {"keydown": 0, "pointerdown": 0}


# --- T-05: the CSS rules ---------------------------------------------------------------------------------------------


def _rules(css: str) -> list[tuple[str, str]]:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(m.group(1).strip(), m.group(2)) for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)]


def _body(css: str, selector: str) -> str:
    found = [body for sel, body in _rules(css) if sel == selector]
    assert found, selector
    return " ".join(found)


def _phone_blocks(css: str) -> str:
    """The bodies of every `@container app (max-width: 640px)` block."""
    out = []
    for m in re.finditer(r"@container app \(max-width: 640px\) \{", css):
        depth, i = 1, m.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        out.append(css[m.end() : i - 1])
    return "\n".join(out)


def test_the_css_shows_the_view_menu_only_on_a_phone() -> None:
    """R-04 (T-05): on a PC the "表示" button is hidden; under 640px the bar's shape and range groups are hidden and
    the "表示" button is shown."""
    phone = _phone_blocks(GRAPH_CSS)
    outside = re.sub(r"@container[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", GRAPH_CSS)
    assert "display: none" in _body(outside, ".gx .tool-view")
    assert "display: none" in _body(phone, ".gx .gx-tools .tools-pc")
    assert "display: inline-flex" in _body(phone, ".gx .tool-view")
    assert "display: none" in _body(GRAPH_CSS, ".gx .view-menu[hidden]")
    assert "min-height: 36px" in _body(phone, '.gx .view-menu [role="menuitemradio"]')
