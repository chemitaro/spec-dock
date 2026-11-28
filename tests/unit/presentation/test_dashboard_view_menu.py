"""The bar's "表示" menu: the shape and the range in one button on a phone (iss-00685 T-03 to T-05).

`tests/js/dashboard_view_menu.mjs` draws `views/graph.js` (and `views/allgraph.js`) with the fake DOM, opens the menu,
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

from tests.unit.presentation.test_dashboard_allgraph_arrange_screen import _family
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node
from tests.unit.presentation.test_dashboard_graph_range import _next
from tests.unit.presentation.test_dashboard_graph_toolbar import _icon

if TYPE_CHECKING:
    from pathlib import Path

HARNESS = ROOT / "tests" / "js" / "dashboard_view_menu.mjs"
GRAPH_CSS = (ASSETS / "views" / "graph.css").read_text(encoding="utf-8")
V3 = "specdock.graph.v3"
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
def graph(tmp_path_factory: pytest.TempPathFactory) -> dict[str, list[dict[str, Any]]]:
    keys = ["ArrowDown", "ArrowDown", "End", "ArrowDown", "ArrowUp", "Home", "Escape"]
    runs = [
        {"name": "keys", "steps": [OPEN, *({"key": k} for k in keys)]},
        {"name": "toggle", "steps": [OPEN, {"click": VIEW}]},
        {"name": "keep", "steps": [{"tap": "iss-00002"}, OPEN, {"key": "Escape"}, {"key": "Escape"}]},
        {"name": "pick", "steps": [OPEN, {"click": _item("range", "all")}, OPEN, {"click": _item("mode", "tree")}]},
        {"name": "enter", "steps": [{"focus": VIEW}, {"key": "Enter"}, {"key": "ArrowDown"}, {"key": "Enter"}]},
        {"name": "same", "steps": [OPEN, {"click": _item("mode", "nest")}]},
        {"name": "outside", "steps": [OPEN, {"pointerdown": _item("range", "all")}, {"pointerdown": ".gx-view"}]},
        {"name": "tab", "steps": [OPEN, {"key": "Tab"}]},
        {"name": "redraw", "steps": [OPEN, {"key": "ArrowDown"}, {"render": True}]},
        {"name": "pc", "steps": [OPEN, {"hideView": True}, {"render": True}]},
        {"name": "dispose", "steps": [OPEN, {"dispose": True}]},
        {
            "name": "elsewhere",
            "steps": [OPEN, {"click": _item("range", "all")}, {"focus": ".gx-view"}, {"render": True}],
        },
        {"name": "button", "steps": [{"focus": VIEW}, {"render": True}, {"render": True}]},
        {"name": "tree", "saved": {"mode": "tree", "range": "next"}, "steps": [OPEN]},
    ]
    return _run(tmp_path_factory.mktemp("view-menu"), {"screen": "graph", "doc": _next(), "runs": runs})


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


def test_the_view_button_names_the_choice_and_controls_a_closed_menu(graph: dict[str, Any]) -> None:
    """R-04: one icon button with the current shape and range in its name; the menu is closed and hidden."""
    first = graph["keys"][0]
    view = _tag(first["tools"], 'data-act="view"')
    assert view["class"] == "tool is-icon"
    assert view["aria-haspopup"] == "menu" and view["aria-expanded"] == "false"
    assert view["aria-controls"] == "gx-view-menu"
    assert view["aria-label"] == view["title"] == "表示：入れ子・いま"
    assert _icon("sliders") in first["tools"]
    menu = _tag(first["tools"], 'role="menu"')
    assert menu["id"] == "gx-view-menu" and menu["aria-label"] == "表示"
    assert re.search(r'<div class="view-menu" role="menu"[^>]* hidden>', first["tools"])
    assert first["menuHidden"] is True
    tree = _tag(graph["tree"][0]["tools"], 'data-act="view"')
    assert tree["aria-label"] == tree["title"] == "表示：木・これから"


def test_the_menu_holds_the_shapes_and_the_ranges_with_names_and_a_mark(graph: dict[str, Any]) -> None:
    """R-04: two groups, each item a menuitemradio with its icon and name; the chosen ones checked and marked."""
    tools = graph["keys"][1]["tools"]
    menu = tools[tools.index('role="menu"') :]
    groups = re.findall(r'<div [^>]*role="group"[^>]*aria-label="([^"]+)"', menu)
    assert groups == ["表示の形", "見せる範囲"]
    items = _items(menu)
    assert [(i["data-act"], i.get("data-mode") or i.get("data-range")) for i in items] == [
        ("mode", "nest"),
        ("mode", "tree"),
        ("range", "all"),
        ("range", "now"),
        ("range", "next"),
    ]
    assert [i["words"] for i in items] == ["入れ子", "木", "全体", "いま", "これから"]
    assert [i["aria-checked"] for i in items] == ["true", "false", "false", "true", "false"]
    assert [i["checkmark"] for i in items] == [True, False, False, True, False]
    for item, icon in zip(items, ("nest", "tree", "layers", "clock", "ahead"), strict=True):
        assert item["type"] == "button" and item["tabindex"] == "-1"
        assert _icon(icon) in item["body"]


def test_picking_an_item_does_what_the_bar_button_does_and_closes(graph: dict[str, Any]) -> None:
    """R-04: a range and a shape picked in the menu change the graph and are saved; the menu closes."""
    _, opened, ranged, again, shaped = graph["pick"]
    assert opened["expanded"] == "true" and opened["menuHidden"] is False
    assert ranged["range"] == "all" and json.loads(ranged["saved"][V3])["range"] == "all"
    assert ranged["expanded"] == "false" and ranged["menuHidden"] is True
    assert again["expanded"] == "true"
    assert shaped["mode"] == "tree" and json.loads(shaped["saved"][V3]) == {
        "mode": "tree",
        "range": "all",
        "legend": False,
    }
    assert shaped["expanded"] == "false" and shaped["menuHidden"] is True
    # the pressed buttons of the bar follow
    assert re.findall(r'data-act="mode" data-mode="(\w+)" aria-pressed="true"', shaped["tools"]) == ["tree"]
    assert _tag(shaped["tools"], 'data-act="view"')["aria-label"] == "表示：木・全体"


def test_picking_the_chosen_shape_keeps_it(graph: dict[str, Any]) -> None:
    """R-02: the chosen one pressed again changes nothing; the menu still closes."""
    first, _, same = graph["same"]
    assert first["mode"] == same["mode"] == "nest"
    assert same["expanded"] == "false"


# --- T-04: the keys, the focus, the bar drawn again ----------------------------------------------------------------


def test_the_keys_move_in_the_menu_and_escape_returns_to_the_button(graph: dict[str, Any]) -> None:
    """R-05: opening focuses the first chosen item; ↓ ↑ go round, Home and End go to the ends; Esc closes back."""
    actives = [s["active"] for s in graph["keys"][1:]]
    assert actives == [
        "item:mode:nest",
        "item:mode:tree",
        "item:range:all",
        "item:range:next",
        "item:mode:nest",
        "item:range:next",
        "item:mode:nest",
        "tool:view",
    ]
    last = graph["keys"][-1]
    assert last["expanded"] == "false" and last["menuHidden"] is True


def test_the_button_pressed_again_closes(graph: dict[str, Any]) -> None:
    _, opened, closed = graph["toggle"]
    assert opened["expanded"] == "true" and closed["expanded"] == "false" and closed["menuHidden"] is True


def test_escape_in_the_menu_keeps_the_selection(graph: dict[str, Any]) -> None:
    """R-05: the menu's Esc is not the screen's; the next Esc (the menu closed) clears the selection as before."""
    _, tapped, opened, escaped, cleared = graph["keep"]
    assert tapped["selected"] == ["iss-00002"]
    assert opened["selected"] == ["iss-00002"]
    assert escaped["selected"] == ["iss-00002"] and escaped["expanded"] == "false"
    assert cleared["selected"] == []


def test_enter_opens_and_picks_and_the_focus_comes_back_after_the_redraw(graph: dict[str, Any]) -> None:
    """R-05: Enter on the button opens, ↓ then Enter picks the tree; the bar is drawn again and the button has focus."""
    _, focused, opened, moved, picked = graph["enter"]
    assert focused["active"] == "tool:view"
    assert opened["expanded"] == "true" and opened["active"] == "item:mode:nest"
    assert moved["active"] == "item:mode:tree"
    assert picked["mode"] == "tree" and picked["expanded"] == "false"
    assert picked["active"] == "tool:view"
    graph_picks = graph["pick"]
    assert graph_picks[2]["active"] == graph_picks[4]["active"] == "tool:view"


def test_a_press_outside_or_tab_closes(graph: dict[str, Any]) -> None:
    """R-05: a pointer pressed inside keeps the menu; outside it closes; Tab closes."""
    _, opened, inside, outside = graph["outside"]
    assert opened["expanded"] == inside["expanded"] == "true"
    assert outside["expanded"] == "false" and outside["menuHidden"] is True
    assert graph["tab"][-1]["expanded"] == "false"


def test_a_redraw_gives_the_button_its_focus_back_but_takes_no_other(graph: dict[str, Any]) -> None:
    """R-05: the bar drawn again keeps the focus on the "表示" button; a focus moved elsewhere stays there."""
    assert [s["active"] for s in graph["button"][1:]] == ["tool:view", "tool:view", "tool:view"]
    picked, moved, drawn = graph["elsewhere"][2:]
    assert picked["active"] == "tool:view"
    assert moved["active"] == drawn["active"] == "div"


def test_a_redraw_keeps_the_open_menu_and_its_focus(graph: dict[str, Any]) -> None:
    """R-05: new data draws the bar again; the menu stays open with the same item focused."""
    _, _, moved, drawn = graph["redraw"]
    assert moved["active"] == drawn["active"] == "item:mode:tree"
    assert drawn["expanded"] == "true" and drawn["menuHidden"] is False


def test_a_button_not_drawn_closes_the_menu_on_the_next_redraw(graph: dict[str, Any]) -> None:
    """F-01 (P2): under the PC width the button has no box; the next drawing of the bar is closed."""
    drawn = graph["pc"][-1]
    assert drawn["expanded"] == "false" and drawn["menuHidden"] is True


def test_leaving_the_screen_leaves_no_listener(graph: dict[str, Any]) -> None:
    """F-01: the menu's document listeners go with the screen."""
    opened, gone = graph["dispose"][1:]
    assert opened["listeners"]["pointerdown"] >= 1
    assert gone["listeners"] == {"keydown": 0, "pointerdown": 0}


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
    """R-04, R-05: the keys go round; Esc gives the focus back; a pick changes the range, saves it and closes."""
    assert [s["active"] for s in allgraph["keys"][1:]] == [
        "item:range:next",
        "item:range:all",
        "item:range:next",
        "item:range:all",
        "tool:view",
    ]
    picked = allgraph["pick"][-1]
    assert picked["expanded"] == "false" and picked["active"] == "tool:view"
    assert json.loads(picked["saved"]["specdock.allgraph.v1"]) == {"range": "all"}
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
