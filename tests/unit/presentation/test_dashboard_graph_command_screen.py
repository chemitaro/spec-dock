"""The command lines and the band on the structure graph (iss-00616 T-04, T-05).

T-04 reads the shipped CSS: the command tokens in the three theme blocks of `app.css` (their hue and contrast computed
here), the layers, the flowing dots, the ripples, the reduced motion and the box rule in `graph.css`, and the legend's
rows. T-05 draws `views/graph.js` with the fake DOM and the fake orca (`tests/js/dashboard_graph_command_screen.mjs`):
the layers and their order, a summary's news that never lays out again, the band's chat, the highlight, the first
view and "fit". Every value is synthetic.
"""

from __future__ import annotations

import colorsys
import copy
import json
import re
import subprocess
from typing import TYPE_CHECKING, Any

import pytest

from tests.unit.presentation.test_dashboard_graph_command import FIVE, _peak, ag, structure, summary, wt
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node

if TYPE_CHECKING:
    from pathlib import Path

HARNESS = ROOT / "tests" / "js" / "dashboard_graph_command_screen.mjs"
APP_CSS = (ASSETS / "app.css").read_text(encoding="utf-8")
GRAPH_CSS = (ASSETS / "views" / "graph.css").read_text(encoding="utf-8")
GRAPH_JS = (ASSETS / "views" / "graph.js").read_text(encoding="utf-8")
PANEL_CSS = (ASSETS / "views" / "_shared" / "panel.css").read_text(encoding="utf-8")


def _run(tmp_path: Path, request: dict[str, Any]) -> dict[str, Any]:
    path = tmp_path / "request.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    result = subprocess.run(
        [_node(), str(HARNESS), str(ASSETS), str(path)], capture_output=True, text=True, timeout=600, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


# --- T-04: the colour tokens -----------------------------------------------------------------------------------


def _blocks() -> dict[str, str]:
    """The light :root block, the dark block of prefers-color-scheme and the explicit dark block of app.css."""
    media = APP_CSS.index("@media (prefers-color-scheme: dark)")
    explicit = APP_CSS.index(':root[data-theme="dark"] {')
    return {"light": APP_CSS[:media], "dark": APP_CSS[media:explicit], "explicit": APP_CSS[explicit : explicit + 6000]}


def _token(block: str, name: str) -> str:
    found = re.findall(rf"{re.escape(name)}:\s*([^;]+);", block)
    assert found, name
    return found[0].strip()


def _rgb(value: str) -> tuple[float, float, float]:
    assert re.fullmatch(r"#[0-9a-f]{6}", value), value
    r, g, b = (int(value[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return r, g, b


def _hue(value: str) -> float:
    return colorsys.rgb_to_hls(*_rgb(value))[0] * 360


def _luminance(value: str) -> float:
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in _rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a: str, b: str) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_the_command_tokens_in_the_three_theme_blocks() -> None:
    """T-04 / R-05: --sd-cmd and --sd-cmd-glow in light, dark and the explicit dark theme."""
    blocks = _blocks()
    assert APP_CSS.count("--sd-cmd:") == 3 and APP_CSS.count("--sd-cmd-glow:") == 3
    assert {name: _token(b, "--sd-cmd") for name, b in blocks.items()} == {
        "light": "#8a8100",
        "dark": "#fff04d",
        "explicit": "#fff04d",
    }
    assert _token(blocks["light"], "--sd-cmd-glow") == "rgb(255 236 64 / 45%)"
    assert (
        _token(blocks["dark"], "--sd-cmd-glow")
        == _token(blocks["explicit"], "--sd-cmd-glow")
        == "rgb(255 240 77 / 22%)"
    )


def test_the_command_colour_is_yellower_than_blocked_and_readable() -> None:
    """T-04 / R-05: 10° or more toward yellow than --sd-blocked; 3:1 or more against the graph's --ds-bg-2."""
    for name, block in _blocks().items():
        cmd, blocked, bg = (_token(block, t) for t in ("--sd-cmd", "--sd-blocked", "--ds-bg-2"))
        assert _hue(cmd) - _hue(blocked) >= 10, (name, _hue(cmd), _hue(blocked))
        assert _contrast(cmd, bg) >= 3, (name, _contrast(cmd, bg))
    light = _blocks()["light"]
    assert _hue("#8a8100") == pytest.approx(56.1, abs=0.05)
    assert _hue(_token(light, "--sd-blocked")) == pytest.approx(39.3, abs=0.05)
    assert _contrast("#8a8100", _token(light, "--ds-bg-2")) == pytest.approx(3.75, abs=0.005)
    assert _contrast("#fff04d", _token(_blocks()["dark"], "--ds-bg-2")) == pytest.approx(15.1, abs=0.05)


# --- T-04: graph.css ------------------------------------------------------------------------------------------------


def _rules(css: str) -> list[tuple[str, str]]:
    """(selector, body) of every innermost rule (inside an @media too), comments left out."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(m.group(1).strip(), m.group(2)) for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)]


def _rule(selector: str) -> str:
    found = [body for sel, body in _rules(GRAPH_CSS) if sel == selector]
    assert found, selector
    return " ".join(found)


COMMAND = re.compile(r"\.gx-cmd|\.gx-band|\.lg-cmd|\.lg-cr|\.cl(?![\w-])|\.cr(?![\w-])")


def test_the_layers_stack_and_never_take_a_press() -> None:
    """T-04 / R-03, R-06: the lines above the frames and under the boxes, the ends above the groups and under the lines."""
    both = _rule(".gx .gx-world > .gx-cmd, .gx .gx-world > .gx-cmd-top")
    assert "pointer-events: none" in both and "position: absolute" in both and "overflow: visible" in both
    assert "z-index: 1" in _rule(".gx .gx-world > .gx-cmd")
    assert "z-index: 3" in _rule(".gx .gx-world > .gx-cmd-top")
    assert "z-index: 6" in _rule(".gx .gx-world > .gx-band")
    # the frames make no stacking context (iss-00617 D-06: their headings over the lines), the boxes and groups 2,
    # the dependency lines 5 (unchanged)
    assert "z-index: auto" in _rule(".gx .gx-world > .gx-frame")
    assert "z-index: 2" in _rule(".gx .gx-world > .gx-box, .gx .gx-world > .gx-clean")
    assert "z-index: 5" in _rule(".gx .gx-edges")


def test_the_dots_flow_and_the_ripples_grow() -> None:
    """T-04 / R-04, iss-00646 T-02 / R-01, iss-00657 T-02 / R-01–R-03: the flowing dots are pairs 24px apart in twelve
    still pictures switched by opacity alone (0.1s each, steps); waiting stands still; done is faint; the ripples are
    HTML rings that scale on the compositor (3.6s, the second 1.8s behind)."""
    flow = _rule('.gx .cl[data-state="flow"] :is(.cl-line, .cl-stub)')
    assert "stroke-dasharray: 0.1 23.9" in flow and "animation" not in flow
    wait = _rule('.gx .cl[data-state="wait"] :is(.cl-line, .cl-stub)')
    assert "stroke-dasharray: 0.1 7.9" in wait and "animation: none" in wait
    done = _rule('.gx .cl[data-state="done"] :is(.cl-line, .cl-stub)')
    assert "opacity: .35" in done and "animation: none" in done and "dasharray" not in done
    assert "@keyframes sd-cmd-flow" not in GRAPH_CSS and "stroke-dashoffset" not in GRAPH_CSS
    assert "animation: sd-cmd-phase 1.2s steps(1, end) infinite" in _rule(".gx .cl-ph")
    phase = re.search(r"@keyframes sd-cmd-phase \{(.*?)\}\s*\}", GRAPH_CSS, re.S)
    assert phase
    assert set(re.findall(r"([a-z-]+):", phase.group(1))) == {"opacity"}
    assert re.findall(r"([\d.]+%) \{ ([a-z-]+): ([\d.]+);", phase.group(1)) == [
        ("0%", "opacity", "1"),
        ("8.334%", "opacity", "0"),
        ("100%", "opacity", "0"),
    ]
    ripple = re.search(r"@keyframes sd-cmd-ripple \{(.*?)\}\s*\}", GRAPH_CSS, re.S)
    assert ripple
    props = set(re.findall(r"([a-z-]+):", ripple.group(1)))
    assert props == {"transform", "opacity"}
    assert "transform: scale(.4); opacity: .9;" in ripple.group(
        1
    ) and "transform: scale(2.2); opacity: 0;" in ripple.group(1)
    ring = _rule(".gx .cr > i")
    for part in (
        "position: absolute",
        "inset: 0",
        "box-sizing: border-box",
        "border: 1.5px solid var(--sd-cmd)",
        "border-radius: 50%",
        "animation: sd-cmd-ripple 3.6s ease-out infinite",
    ):
        assert part in ring, part
    # today's circle of radius 7 and stroke 1.5: 15.5 across outside, centred at its place
    centre = _rule(".gx .cr")
    assert "position: absolute" in centre and "width: 15.5px" in centre and "height: 15.5px" in centre
    assert "margin: -7.75px 0 0 -7.75px" in centre
    assert "animation-delay: 1.8s" in _rule(".gx .cr .cr-b")
    assert "position: absolute" in _rule(".gx .cl-svg") and "overflow: visible" in _rule(".gx .cl-svg")


def test_a_pair_is_a_large_head_and_a_small_faint_tail() -> None:
    """iss-00657 T-02 / R-01: the head 3.5 and opaque, the tail 2 and .45, both round and --sd-cmd (the .cl-line rule);
    a chosen line's 4.5 and 3, after the chosen line's 3 so they win at the same specificity."""
    line = _rule(".gx .cl-line, .gx .cl-stub")
    assert "stroke: var(--sd-cmd)" in line and "stroke-linecap: round" in line and "stroke-width: 2" in line
    head, tail = _rule(".gx .cl-hd"), _rule(".gx .cl-tl")
    assert "stroke-width: 3.5" in head and "opacity" not in head
    assert "stroke-width: 2" in tail and "opacity: .45" in tail
    assert "stroke-width: 4.5" in _rule(".gx .cl.is-cmd-hl .cl-hd")
    assert "stroke-width: 3" in _rule(".gx .cl.is-cmd-hl .cl-tl")
    order = [sel for sel, _ in _rules(GRAPH_CSS)]
    at = order.index
    assert at(".gx .cl-line, .gx .cl-stub") < at(".gx .cl-hd") and at(".gx .cl-line, .gx .cl-stub") < at(".gx .cl-tl")
    assert at(".gx .cl.is-cmd-hl .cl-line") < at(".gx .cl.is-cmd-hl .cl-hd")
    assert at(".gx .cl.is-cmd-hl .cl-line") < at(".gx .cl.is-cmd-hl .cl-tl")
    assert "stroke-width: 3" in _rule(".gx .cl.is-cmd-hl .cl-line")  # the stubs' chosen width, unchanged


def test_a_flowing_line_has_a_still_solid_base_under_its_dots() -> None:
    """iss-00721 T-02 / R-01: the base is a solid --sd-cmd line, thinner and fainter than the dots (head 3.5, tail 2),
    never dashed and never animated; a chosen line's base is wider, and the faded lines fade it with their group."""
    base = _rule(".gx .cl-base")
    for part in ("fill: none", "stroke: var(--sd-cmd)", "stroke-width: 1.5", "stroke-linecap: round", "opacity: .55"):
        assert part in base, part
    assert "dasharray" not in base and "animation" not in base
    width = re.search(r"stroke-width: ([\d.]+)", base)
    assert width and float(width.group(1)) < 2  # under the tail's 2 and the head's 3.5
    assert "stroke-width: 2.25" in _rule(".gx .cl.is-cmd-hl .cl-base")
    every = [(sel, body) for sel, body in _rules(GRAPH_CSS) if "cl-base" in sel]
    assert {sel for sel, _ in every} == {".gx .cl-base", ".gx .cl.is-cmd-hl .cl-base"}
    assert not any("dasharray" in body or "animation" in body for _, body in every)
    # not in the dashed rule of the flowing line, so it stays solid
    assert "cl-base" not in '.gx .cl[data-state="flow"] :is(.cl-line, .cl-stub)'
    order = [sel for sel, _ in _rules(GRAPH_CSS)]
    assert order.index(".gx .cl-base") < order.index(".gx .cl.is-cmd-hl .cl-base")
    # the faded lines fade the whole group (the base with it)
    assert "opacity: .15" in _rule(".gx .has-cmd-sel .cl.is-cmd-off, .gx .has-cmd-sel .cr.is-cmd-off")


def _motion() -> dict[str, Any]:
    """MOTION as command_motion.js exports it, read in node."""
    url = (ASSETS / "views" / "graph" / "command_motion.js").as_uri()
    script = f"const M = await import({json.dumps(url)}); process.stdout.write(JSON.stringify(M.MOTION));"
    result = subprocess.run(
        [_node(), "--input-type=module", "-e", script], capture_output=True, text=True, timeout=600, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_the_css_copies_the_motion() -> None:
    """iss-00657 T-02 / R-02: one round's seconds = phases·tick, the dash period = gap, the shown part ≈ 100/phases %
    (rounded up, so no gap between two pictures), the tail's offset of MOTION.tail stays inside a period."""
    m = _motion()
    seconds = re.search(r"animation: sd-cmd-phase ([\d.]+)s steps\(1, end\) infinite", _rule(".gx .cl-ph"))
    assert seconds and float(seconds.group(1)) == pytest.approx(m["phases"] * m["tick"])
    dash = re.search(
        r"stroke-dasharray: ([\d.]+) ([\d.]+);", _rule('.gx .cl[data-state="flow"] :is(.cl-line, .cl-stub)')
    )
    assert dash and float(dash.group(1)) + float(dash.group(2)) == pytest.approx(m["gap"])
    assert m["phases"] * m["step"] == m["gap"] and 0 < m["tail"] < m["gap"]
    phase = re.search(r"@keyframes sd-cmd-phase \{(.*?)\}\s*\}", GRAPH_CSS, re.S)
    assert phase
    shown = float(re.findall(r"([\d.]+)% \{ opacity: 0;", phase.group(1))[0])
    assert 100 / m["phases"] <= shown < 100 / m["phases"] + 0.001
    ripple = re.search(r"sd-cmd-ripple ([\d.]+)s", _rule(".gx .cr > i"))
    assert ripple and float(ripple.group(1)) == pytest.approx(3 * m["phases"] * m["tick"])  # three rounds of the dots


def test_the_arrowhead_and_the_ring_take_the_command_colour() -> None:
    """iss-00648 T-02 / R-04: the arrowhead's fill and the ring's 1.5px line are --sd-cmd, faint when done, faded with
    the other lines when an agent is chosen (in the band's layer too), the same with reduced motion; no dot rule."""
    arrow = _rule(".gx .cl-arrow")
    assert "fill: var(--sd-cmd)" in arrow and "stroke: none" in arrow
    ring = _rule(".gx .cl-in")
    assert "fill: none" in ring and "stroke: var(--sd-cmd)" in ring and "stroke-width: 1.5" in ring
    assert "opacity: .35" in _rule('.gx .cl[data-state="done"] :is(.cl-arrow, .cl-in)')
    assert [sel for sel, _ in _rules(GRAPH_CSS) if "cl-dot" in sel] == []
    assert "opacity: .15" in _rule(".gx .has-cmd-sel .cl.is-cmd-off, .gx .has-cmd-sel .cr.is-cmd-off")
    media = GRAPH_CSS[GRAPH_CSS.rindex("@media (prefers-reduced-motion: reduce)") :]
    assert "cl-arrow" not in media and "cl-in" not in media
    for sel in (".gx .cl-arrow", ".gx .cl-in"):
        assert "animation" not in _rule(sel)


def test_the_motion_stops_while_the_graph_moves_off_the_screen_and_at_the_back() -> None:
    """iss-00646 T-02 / R-03, R-04: the still mark of the graph area and each picture's or ripple's off mark pause."""
    paused = _rule(".gx .gx-view.is-still :is(.cl-ph, .cr > i), .gx .cl-ph.is-off, .gx .cr.is-off > i")
    assert paused.strip() == "animation-play-state: paused;"


def test_a_busy_page_shows_one_still_picture_and_still_rings() -> None:
    """iss-00724 T-04 / R-02, F-03: is-busy hides the pictures but data-ph 0, shows that one unmoving, stills the rings.

    The busy rules outrank the reduced motion's (.gx .cl-ph: opacity 0) by their selector, so with both data-ph 0 shows.
    """
    assert _rule('.gx .gx-view.is-busy .cl-ph:not([data-ph="0"])').strip() == "display: none;"
    one = _rule(".gx .gx-view.is-busy .cl-ph")
    assert "animation: none" in one and "opacity: 1" in one and "display" not in one
    ring = _rule(".gx .gx-view.is-busy .cr > i")
    assert "animation: none" in ring and "transform: scale(1.4)" in ring and "opacity: .6" in ring
    assert _rule(".gx .gx-view.is-busy .cr-b").strip() == "display: none;"
    # no rule moves a line's dashes (iss-00646): the busy rules only stop and hide
    busy = " ".join(body for sel, body in _rules(GRAPH_CSS) if "is-busy" in sel)
    assert "stroke-dash" not in busy and "@keyframes" not in busy


def test_reduced_motion_stops_the_dots_and_the_ripples() -> None:
    """T-04 / R-04, iss-00646 T-02 / R-05: no switching, only the picture shifted by 0, and one still ring."""
    media = GRAPH_CSS[GRAPH_CSS.rindex("@media (prefers-reduced-motion: reduce)") :]
    rules = dict(_rules(media))
    assert "animation: none" in rules[".gx .cl-ph"] and "opacity: 0" in rules[".gx .cl-ph"]
    assert "opacity: 1" in rules['.gx .cl-ph[data-ph="0"]']
    ring = rules[".gx .cr > i"]
    assert "animation: none" in ring and "transform: scale(1.4)" in ring and "opacity: .6" in ring
    assert "display: none" in rules[".gx .cr-b"]


def test_a_box_never_shrinks_its_rows() -> None:
    """T-04 / D-02: in the column a two-line title (and every row) keeps its height; the rest goes to the agents' margin."""
    assert "flex-shrink: 0" in _rule(".gx .gx-box > *")


def test_the_band_ripples_rule() -> None:
    """T-04 / R-04: the band's own ripple layer lies over its items and takes no press."""
    rule = _rule(".gx .gx-band > .gx-band-cr")
    assert "position: absolute" in rule and "pointer-events: none" in rule and "overflow: visible" in rule


def test_a_box_puts_its_agents_on_its_lower_edge() -> None:
    """T-04 / D-02: the box is a column and its row of agents takes the rest (the coordinator's decision)."""
    box = _rule(".gx .gx-box")
    assert "display: flex" in box and "flex-direction: column" in box
    agents = _rule(".gx .gx-box > .gx-agents")
    assert "margin-top: auto" in agents and "padding-top: 4px" in agents
    assert "display: flex; margin-top: 4px;" in _rule(".gx .gx-agents")  # the frames' rule stays


def test_the_band_follows_the_band_constants() -> None:
    """T-04 / D-05: the item's border 1, padding 6, the label's gap 6 and the buttons 52 wide (command.js BAND)."""
    item = _rule(".gx .gx-band-item")
    assert "padding: 0 6px" in item and "border: 1px solid var(--ds-border)" in item and "white-space: nowrap" in item
    assert "margin-right: 6px" in _rule(".gx .gx-band-lab") and "text-overflow: ellipsis" in _rule(".gx .gx-band-lab")
    assert "width: 52px" in _rule(".gx .gx-band-agent")
    assert "box-shadow: inset 0 -2px 0 var(--sd-cmd)" in _rule('.gx .gx-band-agent[aria-pressed="true"]')


def test_the_command_rules_use_no_forbidden_drawing() -> None:
    """T-04 / R-04: no SVG animate, animateMotion, canvas or blur in the command rules and their keyframes."""
    bodies = [f"{sel}{{{body}}}" for sel, body in _rules(GRAPH_CSS) if COMMAND.search(sel)]
    frames = re.findall(r"@keyframes sd-cmd-[\w-]+ \{.*?\}\s*\}", GRAPH_CSS, re.S)
    assert len(bodies) >= 15 and len(frames) == 2
    text = "\n".join(bodies + frames)
    for word in ("<animate", "animateMotion", "canvas", "blur("):
        assert word not in text, word
    assert "<animate" not in GRAPH_JS and "animateMotion" not in GRAPH_JS
    # iss-00646 R-01: the motion is CSS's; no clock of the page draws it
    for name in ("command_view.js", "command_motion.js"):
        text = (ASSETS / "views" / "graph" / name).read_text(encoding="utf-8")
        for word in ("<animate", "animateMotion", "canvas", "blur(", "setInterval", "requestAnimationFrame"):
            assert word not in text, (name, word)


def test_the_command_colours_are_only_the_tokens() -> None:
    """T-04 / R-05: the command rules colour with --sd-cmd, --sd-cmd-glow and the design system's variables only."""
    colours = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(")
    assert [sel for sel, body in _rules(GRAPH_CSS) if COMMAND.search(sel) and colours.search(body)] == []


# --- T-04: the legend ---------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def legend(tmp_path_factory: pytest.TempPathFactory) -> dict[str, str]:
    return _run(tmp_path_factory.mktemp("legend"), {"legend": True})["legend"]


def test_the_legend_by_default_is_unchanged(legend: dict[str, str]) -> None:
    """T-04 / R-05: renderLegend's default and cmd false draw the same; cmd adds only the two rows to "そのほか"."""
    assert legend["plain"] == legend["off"]
    assert "指揮" not in legend["plain"]
    rows = (
        '<li class="wide"><span><span class="lg-cmd"></span></span>指揮（親 → 子）</li>'
        '<li><span><span class="lg-cr"></span></span>指揮している親（波紋）</li>'
    )
    assert legend["on"] == legend["plain"].replace("親子（木）</li></ul>", f"親子（木）</li>{rows}</ul>")
    assert legend["closedOn"].replace(rows, "") == legend["closed"]


# --- T-05: the page -----------------------------------------------------------------------------------------------

NO_PARENT = copy.deepcopy(FIVE)
for _w in NO_PARENT["worktrees"]:
    for _a in _w["agents"]:
        _a.pop("parent", None)
# the same agents, the researcher now working: a new summary whose rows of marks do not change
WORKING = copy.deepcopy(FIVE)
WORKING["worktrees"][0]["agents"][1]["mark"] = "working"
# the coordinator without a chat to frame (iss-00650 F-01)
NO_CHAT = copy.deepcopy(FIVE)
for _w in NO_CHAT["worktrees"]:
    for _a in _w["agents"]:
        if _a["id"] == "a-coord":
            _a.pop("detail")
# the coordinator gone
GONE = summary(*[w | {"agents": [a for a in w["agents"] if a["id"] != "a-coord"]} for w in FIVE["worktrees"]])


# iss-00724 T-02: orca-web's next summary, new in every field it fetched again but its times
def _at(at: str, since: str = "t0") -> dict[str, Any]:
    s = copy.deepcopy(FIVE)
    s["generatedAt"] = at
    s["connection"]["checkedAt"] = at
    s["worktrees"][0]["agents"][0]["since"] = since
    return s


BAND = '[data-cmd-agent="a-coord"]'
RUNS: list[dict[str, Any]] = [
    {
        "name": "times",
        "orca": {"summary": _at("t0")},
        "steps": [{"summary": _at("t12")}, {"summary": _at("t24", "t1")}],
    },
    {"name": "plain", "orca": {"summary": NO_PARENT}},
    {"name": "noorca", "orca": False},
    {
        "name": "news",
        "orca": {"summary": FIVE},
        "steps": [{"news": True}, {"render": True}, {"summary": WORKING}, {"summary": NO_PARENT}, {"summary": FIVE}],
    },
    {
        "name": "band",
        "orca": {"summary": FIVE},
        "steps": [
            {"tap": BAND},  # 1: open
            {"revision": "r2"},  # 2: the structure again
            {"summary": WORKING},  # 3: the lines again
            {"key": "Escape"},  # 4
            {"key": "Enter", "on": BAND},  # 5
            {"click": '.panel [data-act="close"]'},  # 6
            {"tap": BAND},  # 7
            {"tap": BAND},  # 8: the same agent again
            {"key": " ", "on": BAND},  # 9
            {"tap": ".gx-view"},  # 10: an empty place
            {"tap": BAND},  # 11
            {"summary": GONE},  # 12: the coordinator left
        ],
    },
    {"name": "nochat", "orca": {"summary": NO_CHAT}, "steps": [{"tap": BAND}]},
    # iss-00650 D-03: the phone sheet (390 × 844: half 490px, full 844px) moves the same whatever the panel shows
    {
        "name": "sheet-band",
        "orca": {"summary": FIVE},
        "width": 390,
        "height": 844,
        "steps": [
            {"tap": BAND},  # 1: open at half
            {"grab": True},  # 2: full
            {"grab": True},  # 3: half
            {"sheet": {"on": ".panel .pn-head b", "dy": 300}},  # 4: up: full
            {"sheet": {"on": ".panel .pn-head b", "dy": -800}},  # 5: down: closed
            {"tap": BAND},  # 6: open again at half
            {"sheet": {"on": ".panel .pn-body", "dy": 300}},  # 7: the contents do not move the sheet
            {"sheet": {"on": ".panel .pn-grab", "dy": -800}},  # 8: the grab down: closed
        ],
    },
    {
        "name": "sheet-clean",
        "orca": {"summary": FIVE},
        "width": 390,
        "height": 844,
        "steps": [
            {"tap": ".gx-clean"},  # 1
            {"grab": True},  # 2
            {"sheet": {"on": ".panel .pn-head b", "dy": -300}},  # 3: down to half
            {"sheet": {"on": ".panel .pn-head b", "dy": -800}},  # 4: closed
        ],
    },
    {
        "name": "sheet-scope",
        "orca": {"summary": FIVE},
        "width": 390,
        "height": 844,
        "steps": [
            {"tap": '.gx-box[data-id="iss-00024"]'},
            {"tap": '.gx-box[data-id="iss-00024"]'},
            {"grab": True},  # 3
            {"sheet": {"on": ".panel .pn-cover", "dy": -300}},  # 4
            {"sheet": {"on": ".panel .pn-cover", "dy": -800}},  # 5
        ],
    },
    {
        "name": "sheet-pc",
        "orca": {"summary": FIVE},
        "steps": [{"tap": BAND}, {"grab": True}, {"sheet": {"on": ".panel .pn-head b", "dy": -800}}],
    },
    {
        "name": "phone-mark",
        "scope": {"id": "iss-00021"},
        "width": 390,
        "height": 844,
        "orca": {"summary": FIVE},
        "steps": [
            {"tap": '.gx-box[data-id="iss-00021"]'},
            {"tap": '[data-orca-scope="iss-00021"] [data-agent-id="a-own21"]'},
            {"key": "Escape"},
            {"tap": '[data-orca-scope="iss-00021"] [data-agent-id="a-own21"]'},
        ],
    },
    {
        "name": "mark",
        "orca": {"summary": FIVE},
        "steps": [
            {"tap": '[data-orca-scope="iss-00021"] [data-agent-id="a-own21"]'},
            {"tap": '.gx-box[data-id="iss-00024"]'},
        ],
    },
    {
        "name": "view",
        "orca": {"summary": NO_PARENT},
        "steps": [{"styled": True}, {"summary": FIVE}, {"act": "fit"}, {"summary": NO_PARENT}, {"act": "fit"}],
    },
    {"name": "first", "orca": {"summary": FIVE}, "steps": [{"styled": True}]},
    {"name": "again", "orca": {"summary": FIVE}, "styled": True},
    {
        "name": "order",
        "orca": {
            "summary": summary(
                wt(
                    "wt-main",
                    "/w/r",
                    "main",
                    [ag("a-coord"), ag("a-idle"), ag("a-research", parent="a-coord")],
                    main=True,
                ),
                wt("wt-21", "/w/r-21", "iss-00021", [ag("a-own21", parent="a-coord")]),
            ),
            "order": ["a-research", "a-idle", "a-coord"],
        },
    },
]


RUNS += [
    {
        # iss-00646 T-03: the still mark after a move (no IntersectionObserver: F-01)
        "name": "still",
        "orca": {"summary": FIVE},
        "steps": [
            {"advance": 400},  # 1: the first view's 0.3s are over
            {"drag": True},  # 2
            {"advance": 200},  # 3: still
            {"wheel": {"dx": 0, "dy": 20}},  # 4: moved again
            {"advance": 200},  # 5: 0.2s after the last move: still
            {"advance": 150},  # 6: 0.35s after it: moving
            {"hidden": True},  # 7: at the back
            {"hidden": False},  # 8: back to the front
            {"wheel": {"dx": 5, "dy": 0}},  # 9
            {"hidden": True},  # 10
            {"advance": 400},  # 11: the clock comes at the back: still
            {"hidden": False},  # 12
            {"wheel": {"dx": 5, "dy": 0}},  # 13
            {"hidden": True},  # 14
            {"hidden": False},  # 15: the clock is still to come: still
            {"advance": 400},  # 16
        ],
    },
    {
        # iss-00646 T-03: the IntersectionObserver of the graph area
        "name": "watch",
        "io": True,
        "orca": {"summary": FIVE},
        "steps": [
            {"tell": {"sel": ".cl-ph, .cr", "hit": False}},  # 1: everything off the screen
            {"tell": {"sel": ".cl-ph", "hit": True}},  # 2: the pictures back on it
            {"summary": WORKING},  # 3: the layers drawn again
            {"wheel": {"dx": 0, "dy": 20}},  # 4
            {"summary": NO_PARENT},  # 5: the layers gone: no watching, no still mark
            {"summary": FIVE},  # 6
            {"hidden": True},  # 7
            {"summary": NO_PARENT},  # 8: the layers gone at the back: the back keeps its mark
            {"hidden": False},  # 9
        ],
    },
]


# iss-00655 T-03: the mouse wheel, the trackpad and the keys
MOUSE_UP = {"dx": 0, "dy": -100, "mode": 0, "wy": 120, "x": 300, "y": 200}
TWO_FINGERS = {"dx": 3, "dy": 7, "mode": 0, "wy": -21, "x": 300, "y": 200}
RUNS += [
    {
        "name": "input",
        "orca": {"summary": FIVE},
        "steps": [
            {"advance": 400},  # 1: the first view's quiet time over
            {"wheel": MOUSE_UP},  # 2: a mouse wheel's notch zooms at the cursor
            {"advance": 400},  # 3
            {"wheel": TWO_FINGERS},  # 4: two fingers pan
            {"advance": 400},  # 5
            {"key": "ArrowRight"},  # 6
            {"key": "ArrowDown", "shift": True},  # 7
            {"key": "+"},  # 8
            {"act": "fit"},  # 9
            {"key": "ArrowLeft"},  # 10
            {"key": "0"},  # 11: like the fit button
            {"key": "ArrowRight", "on": "input"},  # 12: an input keeps its keys
            {"key": "ArrowRight", "on": "main"},  # 13: the screen's container focused on a move
            {"viewHidden": True},  # 14
            {"key": "ArrowRight"},  # 15: a hidden graph takes no key
            {"viewHidden": False},  # 16
            {"key": "Escape"},  # 17: Escape is not the graph's
        ],
    },
]


# iss-00721 T-04: the reader keeps the last ok summary for the lines and the band while Orca is not ok
RUNS += [
    {
        "name": "hold",
        "orca": {"summary": FIVE, "command": True},
        "steps": [
            {"orcaStatus": "unreachable"},  # 1: a failed read: the lines and the band stay
            {"orcaStatus": "orca-starting"},  # 2: still kept
            {"expire": True},  # 3: the hold is over: the layers go
            {"orcaStatus": "ok"},  # 4: back
        ],
    },
    {
        # F-04: a reader without commandSummary: today's behaviour, the layers go at once
        "name": "holdless",
        "orca": {"summary": FIVE},
        "steps": [{"orcaStatus": "unreachable"}, {"orcaStatus": "ok"}],
    },
    # iss-00724 T-03: the page's long tasks: 600ms (not busy), 600ms more (busy), the lines drawn again (still busy)
    {
        "name": "busy",
        "longTasks": True,
        "orca": {"summary": FIVE},
        "steps": [{"longTask": 600}, {"longTask": 600}, {"summary": WORKING}],
    },
    {"name": "busyless", "orca": {"summary": FIVE}, "steps": [{"longTask": 1200}]},  # F-01: no longtask type
]


@pytest.fixture(scope="module")
def drawn(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    return _run(tmp_path_factory.mktemp("screen"), {"doc": structure(), "runs": RUNS})


@pytest.fixture(scope="module")
def runs(drawn: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    return drawn["runs"]


LAYERS = ("gx-cmd", "gx-cmd-top", "gx-band")


def _plain(layers: list[str]) -> list[str]:
    return [c for c in layers if c.split()[0] not in LAYERS]


def test_without_a_pair_there_is_no_layer(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-02, F-01: no parent or no Orca: no layer, no band; the pairs leaving restore the same world HTML."""
    for name in ("plain", "noorca"):
        shot = runs[name][0]
        assert shot["layers"] == _plain(shot["layers"]) and shot["cmd"] is None and shot["band"] is None, name
    news = runs["news"]
    assert news[4]["layers"] == _plain(news[4]["layers"])
    assert news[4]["html"] == runs["plain"][0]["html"]
    assert news[5]["band"] is not None


def test_the_layers_in_their_order(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-03: frames, .gx-cmd, boxes, groups, .gx-cmd-top, the dependency lines, the band."""
    layers = [c.split()[0] for c in runs["news"][0]["layers"]]
    cmd, top = layers.index("gx-cmd"), layers.index("gx-cmd-top")
    assert all(c == "gx-frame" for c in layers[:cmd]) and cmd > 0
    assert layers[cmd + 1] == "gx-box"
    assert "gx-frame" not in layers[cmd:]
    assert layers[top + 1 :] == ["gx-edges", "gx-band"]
    assert all(c in ("gx-box", "gx-clean") for c in layers[cmd + 1 : top])
    assert runs["news"][0]["audit"]["layers"] == runs["news"][0]["layers"]


def test_news_never_lays_out_again_and_the_same_input_draws_nothing(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-08: the same summary keeps the layers' elements; a new one draws only the layers, not the layout."""
    news = runs["news"]
    first = news[0]
    for shot in news[1:3]:  # the same summary's news, the shell's render
        assert (shot["edges"], shot["cmd"], shot["top"], shot["band"]) == (
            first["edges"],
            first["cmd"],
            first["top"],
            first["band"],
        )
    working = news[3]
    assert working["edges"] == first["edges"]  # routeLayout was not called again
    assert working["cmd"] != first["cmd"]
    assert first["states"]["a-coord>a-research"] == "wait" and working["states"]["a-coord>a-research"] == "flow"
    assert all(shot["edges"] == first["edges"] for shot in news)


def test_a_summary_new_only_in_its_times_keeps_the_layers(runs: dict[str, list[dict[str, Any]]]) -> None:
    """iss-00724 T-02 / R-01: only generatedAt and connection.checkedAt new keep every layer's element; a since draws."""
    first, times, since = runs["times"]
    assert first["cmd"] is not None and first["top"] is not None and first["band"] is not None
    assert (times["cmd"], times["top"], times["band"]) == (first["cmd"], first["top"], first["band"])
    assert since["cmd"] != first["cmd"]


def test_the_band_shows_its_items(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-02: the main checkout with the coordinator and the researcher, then the other repository.

    iss-00668: the row starts after its lead "Unscoped" (53 + 6); the main checkout is its branch with the Primary badge
    (38 + 6 wider, F-01: the structure has no git list, so the summary's main is Primary).
    """
    shot = runs["news"][0]
    assert shot["bandItems"] == [
        "left:83px;top:-16px;width:195px;height:28px",
        "left:288px;top:-16px;width:157px;height:28px",
    ]
    assert shot["bandLabels"] == [
        "main：label a-coord",
        "main：label a-research",
        "other · main：label x-coord",
    ]
    assert list(runs["order"][0]["pressed"]) == ["a-research", "a-coord"]  # orderAgents' order


def _hl(shot: dict[str, Any]) -> dict[str, Any]:
    return {key: {k: v for k, v in shot[key].items() if v} for key in ("lines", "ends", "ripples")}


OFF_ALL: dict[str, dict[str, str]] = {key: {} for key in ("lines", "ends", "ripples")}


def test_pressing_the_band_agent_opens_its_chat(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-06: its lines stand out in both layers, the others fade; the panel frames /embed/agent?id=…."""
    shot = runs["band"][1]
    hl = {
        "a-coord>a-e30": "is-cmd-hl",
        "a-own21>a-impl21": "is-cmd-off",
        "a-coord>a-own21": "is-cmd-hl",
        "x-coord>a-own22": "is-cmd-off",
        "a-coord>a-research": "is-cmd-hl",
    }
    assert _hl(shot) == {
        "lines": hl,
        "ends": hl,
        "ripples": {"a-coord": "is-cmd-hl", "a-own21": "is-cmd-off", "x-coord": "is-cmd-off"},
    }
    assert shot["cmdSel"] == [True, True]
    assert shot["pressed"] == {"a-coord": "true", "a-research": "false", "x-coord": "false"}
    panel = shot["panel"]
    assert panel["open"] and panel["agent"] == "a-coord"
    assert panel["iframe"]["src"] == "http://192.0.2.1:8791/embed/agent?id=a-coord&theme=light"
    assert panel["iframe"]["sandbox"] == "allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox"
    assert panel["iframe"]["referrer"] == "no-referrer"
    assert panel["text"] == "claude · main"  # iss-00668: the branch, not 「main のチェックアウト」
    # iss-00650 R-01: the body follows the agents tab's column rule of panel.css, so the frame fills the panel
    assert panel["bodyTab"] == "agents" and panel["none"] is None
    column = '.sd-pn .pn-body:is([data-tab="docs"], [data-tab="explanation"], [data-tab="agents"])'
    rules = re.findall(rf"{re.escape(column)} {{([^}}]*)}}", PANEL_CSS)
    assert "display: flex; flex-direction: column;" in rules[0] and len(rules) == 2  # the wide panel and the sheet


def test_a_band_agent_without_a_chat_keeps_the_plain_body(runs: dict[str, list[dict[str, Any]]]) -> None:
    """iss-00650 F-01 / R-02: no frame, no data-tab: the message keeps the panel body's own padding."""
    panel = runs["nochat"][1]["panel"]
    assert panel["open"] and panel["agent"] == "a-coord" and panel["iframe"] is None
    assert panel["none"] == "チャットを開けません。" and panel["bodyTab"] is None


def test_the_chat_stays_while_the_graph_draws_again(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-06: a new revision and new lines keep the same iframe and the highlight."""
    band = runs["band"]
    frame = band[1]["panel"]["iframe"]["id"]
    assert band[2]["panel"]["iframe"]["id"] == frame and band[3]["panel"]["iframe"]["id"] == frame
    assert band[2]["panel"]["bodyTab"] == band[3]["panel"]["bodyTab"] == "agents"
    assert band[3]["cmd"] != band[1]["cmd"]  # the lines were drawn again
    assert _hl(band[3]) == _hl(band[1])


def test_escape_close_again_and_an_empty_place_end_it(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-06: Esc, the close button, the same agent again and an empty tap; Enter and Space open as a tap does."""
    band = runs["band"]
    opened = band[1]
    for i in (4, 6, 8, 10):
        shot = band[i]
        assert not shot["panel"]["open"] and shot["panel"]["iframe"] is None, i
        assert _hl(shot) == OFF_ALL and shot["cmdSel"] == [False, False], i
        assert shot["pressed"]["a-coord"] == "false", i
    for i in (5, 7, 9, 11):
        assert _hl(band[i]) == _hl(opened) and band[i]["panel"]["iframe"]["src"] == opened["panel"]["iframe"]["src"], i


def test_a_gone_agent_ends_the_highlight_and_its_chat(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-06: the coordinator leaves the summary: the panel closes."""
    shot = runs["band"][12]
    assert not shot["panel"]["open"] and shot["panel"]["agent"] is None
    assert "a-coord" not in shot["pressed"]
    assert all(not v for v in shot["lines"].values())


def test_a_mark_in_a_box_highlights_its_agent(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-06: the box is selected, its agent's lines stand out; a tap on a box without a mark ends it."""
    mark, other = runs["mark"][1], runs["mark"][2]
    assert mark["selected"] == ["iss-00021"]
    assert {k for k, v in mark["lines"].items() if v == "is-cmd-hl"} == {"a-own21>a-impl21", "a-coord>a-own21"}
    assert mark["ripples"]["a-own21"] == "is-cmd-hl" and mark["ripples"]["a-coord"] == "is-cmd-hl"
    assert mark["panel"]["open"] and mark["panel"]["agent"] is None
    assert other["selected"] == ["iss-00024"] and _hl(other) == OFF_ALL


def test_a_band_parent_ripples_inside_the_band_over_its_items(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-04, D-03: a parent in the band ripples in the band's last child, at its button's middle; a box's
    parent still ripples in .gx-cmd-top. The highlight changes the band's ripples too."""
    shot = runs["news"][0]
    assert sorted(shot["bandRipples"]) == ["a-coord", "x-coord"]
    assert shot["topRipples"] == ["a-own21"]
    assert shot["bandLast"] == "gx-band-cr"
    for x, y in shot["bandRippleAt"]:
        assert y == -2  # the band's slot middle: top -16 + 28 / 2
        assert 24 < x < 273 or 283 < x < 440
    opened = runs["band"][1]
    assert opened["ripples"]["a-coord"] == "is-cmd-hl" and opened["ripples"]["x-coord"] == "is-cmd-off"
    assert opened["bandSel"] == [True]
    assert runs["band"][4]["bandSel"] == [False]


def test_the_first_view_on_a_return_holds_the_band(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-07: the screen's CSS already there (the first view placed at once) still starts above the band."""
    shot = runs["again"][0]
    _, ty, s = _transform(shot)
    assert ty == pytest.approx(48 - _cmd_top(shot) * s, abs=0.5)


def test_the_legend_row_only_with_orca(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-05."""
    assert runs["plain"][0]["legend"] is True
    assert runs["noorca"][0]["legend"] is False


def _cmd_top(shot: dict[str, Any]) -> float:
    """iss-00648 D-05: the world's top: the band's top -32, or 6 above the highest drawn hop."""
    assert shot["paths"]
    return min(-32, min(_peak(d) for d in shot["paths"].values()) - 6)


def _transform(shot: dict[str, Any]) -> tuple[float, float, float]:
    m = re.fullmatch(r"translate\(([-\d.]+)px, ([-\d.]+)px\) scale\(([-\d.]+)\)", shot["transform"])
    assert m, shot["transform"]
    return float(m.group(1)), float(m.group(2)), float(m.group(3))


def test_the_band_never_moves_the_boxes_and_fit_shows_it(runs: dict[str, list[dict[str, Any]]]) -> None:
    """T-05 / R-07, R-08: the band coming and going keeps the zoom and the position; fit shows the band's top."""
    view = runs["view"]
    assert _transform(view[2]) == _transform(view[1])  # the band came
    assert view[2]["edges"] == view[1]["edges"] and view[2]["html"] != view[1]["html"]
    # fit with the band: from the top above its hops (iss-00648 D-05) to the layout's bottom inside 48..792
    _, ty, s = _transform(view[3])
    height = float(view[3]["size"][1].removesuffix("px"))
    assert ty + _cmd_top(view[3]) * s >= 48 - 0.5 and ty + height * s <= 800 - 8 + 0.5
    assert _transform(view[4]) == _transform(view[3])  # the band went
    _, ty0, s0 = _transform(view[5])  # fit without it
    assert s0 >= s and ty0 >= 48 - 0.5
    # the first view of a summary with pairs starts above the band's top
    _, ty1, s1 = _transform(runs["first"][1])
    assert ty1 == pytest.approx(48 - _cmd_top(runs["first"][1]) * s1, abs=0.5)


# --- iss-00648 T-03: the arrowheads and the rings of the child's marks ------------------------------------------------


def test_the_ends_have_an_arrowhead_and_ring_the_childs_mark(runs: dict[str, list[dict[str, Any]]]) -> None:
    """iss-00648 T-03 / R-04: a box's or a frame heading's child: its ring and the arrowhead in .gx-cmd-top; a band
    child: the arrowhead there and its ring in the band's .gx-band-cr; no dot anywhere."""
    shot = runs["news"][0]
    parts = shot["endParts"]
    for line in ("a-coord>a-own21", "a-own21>a-impl21", "a-coord>a-e30"):
        assert parts[line] == ["cl-in", "cl-arrow"], line
    assert parts["a-coord>a-research"] == ["cl-arrow"]
    assert shot["bandMarks"] == {"a-coord>a-research": ""}
    assert all(p[-1] == "cl-arrow" for p in parts.values())
    assert "cl-dot" not in shot["html"]


def test_the_choice_reaches_the_band_childs_ring(runs: dict[str, list[dict[str, Any]]]) -> None:
    """iss-00648 T-03 / R-04: the band coordinator chosen: its child's ring stands out; another agent: it fades."""
    opened = runs["band"][1]
    assert opened["bandMarks"] == {"a-coord>a-research": "is-cmd-hl"} and opened["bandSel"] == [True]
    other = runs["mark"][1]
    assert other["bandMarks"] == {"a-coord>a-research": "is-cmd-off"}
    assert runs["band"][4]["bandMarks"] == {"a-coord>a-research": ""}


# --- iss-00646 T-03: the lines in SVGs of their own, the still mark and the watching -----------------------------------


def test_the_layers_hold_one_svg_per_picture_and_none_is_as_big_as_the_world(
    runs: dict[str, list[dict[str, Any]]],
) -> None:
    shot = runs["news"][0]
    assert shot["layerTags"] == ["div", "div", "div"]  # .gx-cmd, .gx-cmd-top, .gx-band-cr
    assert shot["worldSvgs"] == ["gx-edges"]  # only the dependency lines' SVG is as big as the world
    width, height = (v.removesuffix("px") for v in shot["size"])
    for svg in shot["svgs"]:
        assert (svg["width"], svg["height"]) != (width, height), svg
        m = re.fullmatch(r"left:(-?\d+)px;top:(-?\d+)px(;animation-delay:-?[\d.]+s)?", svg["style"])
        assert m, svg
        assert svg["viewBox"] == f"{m.group(1)} {m.group(2)} {svg['width']} {svg['height']}"
        assert svg["layer"] in ("gx-cmd", "gx-cmd-top", "gx-band-cr")
    body: dict[str, int] = {}
    for svg in shot["svgs"]:
        if svg["layer"] == "gx-cmd":
            body[svg["id"]] = body.get(svg["id"], 0) + 1
    assert body == {k: 13 if v == "flow" else 1 for k, v in shot["states"].items()}  # still 1 + pictures 12
    assert set(shot["states"].values()) >= {"flow", "wait"}
    phases = [svg for svg in shot["svgs"] if svg["cls"] == "cl-svg cl-ph"]
    flowing = sum(v == "flow" for v in shot["states"].values())
    assert len(phases) == shot["phases"] == 12 * flowing  # iss-00657 T-03: twelve pictures a flowing line
    assert sorted({svg["ph"] for svg in phases}, key=int) == [str(i) for i in range(12)]
    body_phases = [svg for svg in phases if svg["layer"] == "gx-cmd"]
    assert body_phases and all(svg["paths"] == ["cl-line cl-hd", "cl-line cl-tl"] for svg in body_phases)
    assert all(r == "span:i.cr-a,i.cr-b" for r in shot["rings"])
    assert len(shot["rings"]) == 3


def test_the_highlight_reaches_every_picture_of_a_line(runs: dict[str, list[dict[str, Any]]]) -> None:
    shot = runs["band"][1]
    seen: dict[str, set[str]] = {}
    for line, classes in shot["every"]:
        seen.setdefault(line, set()).add(classes)
    assert all(len(v) == 1 for v in seen.values()), seen
    assert {k: next(iter(v)) for k, v in seen.items()} == _hl(shot)["lines"]
    assert len(shot["every"]) > len(seen)  # the pictures and the ends carry the classes too


def test_a_move_stills_the_motion_for_its_quiet_time(drawn: dict[str, Any]) -> None:
    shots = drawn["runs"]["still"]
    assert shots[0]["still"]  # the first view is placed: a move too
    expect = [True, False, True, True, True, True, False, True, False, True, True, True, False, True, True, True, False]
    assert [shot["still"] for shot in shots] == expect
    assert shots[6]["audit"]["motion"] == {
        "phases": 0,
        "ripples": 0,
        "off": 0,
        "still": False,
        "busy": False,
    }  # no observer (F-01)
    assert shots[2]["audit"]["motion"]["still"] is True
    assert shots[16]["phases"] > 0 and shots[16]["off"] == []
    left = drawn["after"]["still"]
    assert left == {
        "observed": left["observed"],
        "timers": 0,
        "listeners": 0,
        "still": False,
        "busy": False,
        "longWatching": 0,
    }


def test_a_busy_page_marks_the_area_without_drawing_again(drawn: dict[str, Any]) -> None:
    """iss-00724 T-03 / R-02: 1200ms of long tasks add is-busy and draw nothing again; drawn again it stays; F-01, F-02."""
    first, little, busy, working = drawn["runs"]["busy"]
    assert [s["busy"] for s in (first, little, busy, working)] == [False, False, True, True]
    for shot in (little, busy):
        assert (shot["html"], shot["edges"], shot["cmd"], shot["top"], shot["band"]) == (
            first["html"],
            first["edges"],
            first["cmd"],
            first["top"],
            first["band"],
        )
    assert busy["audit"]["motion"]["busy"] is True
    assert working["cmd"] != first["cmd"] and working["edges"] == first["edges"]
    assert drawn["after"]["busy"]["busy"] is False and drawn["after"]["busy"]["longWatching"] == 0  # F-02
    assert [s["busy"] for s in drawn["runs"]["busyless"]] == [False, False]


def test_the_watching_of_the_graph_area(drawn: dict[str, Any]) -> None:
    shots = drawn["runs"]["watch"]
    first = shots[0]
    n = first["phases"] + len(first["rings"])
    assert first["phases"] > 0
    assert first["observed"]["live"] == 1 and first["observed"]["count"] == n and first["observed"]["gone"] == 0
    assert first["observed"]["roots"][0].split()[0] == "gx-view" and first["observed"]["threshold"] == [0]
    assert first["audit"]["motion"] == {"phases": first["phases"], "ripples": 3, "off": 0, "still": True, "busy": False}
    off = shots[1]
    assert sorted(off["off"]) == sorted(["ph"] * first["phases"] + ["cr"] * 3)
    assert off["audit"]["motion"]["off"] == n
    assert sorted(shots[2]["off"]) == ["cr"] * 3  # the pictures back on the screen
    again = shots[3]  # drawn again: the new elements watched, the old ones no more
    assert again["observed"]["live"] == 1 and again["observed"]["made"] == first["observed"]["made"] + 1
    assert again["observed"]["gone"] == 0 and again["observed"]["count"] == again["phases"] + len(again["rings"])
    assert shots[4]["still"]
    gone = shots[5]  # the layers removed: no watching, the still mark and its clock gone (F-02)
    assert gone["layers"] == _plain(gone["layers"])
    assert gone["observed"]["live"] == 0 and not gone["still"]
    assert gone["audit"]["motion"] == {"phases": 0, "ripples": 0, "off": 0, "still": False, "busy": False}
    back = shots[6]
    assert back["observed"]["live"] == 1 and back["observed"]["gone"] == 0
    assert shots[7]["still"] and shots[8]["still"] and shots[8]["observed"]["live"] == 0
    assert not shots[9]["still"]
    left = drawn["after"]["watch"]
    assert left["observed"]["live"] == 0 and left["timers"] == 0 and left["listeners"] == 0 and not left["still"]


# --- iss-00655 T-03: the wheel, the trackpad and the keys on the page ---------------------------------------------------

LABEL = "構造の図。ドラッグ・2本指・矢印キーで移動、ホイール・ピンチ・+ と - で拡大・縮小、0 で配置を変えずに全体"  # iss-00682


def _under(shot: dict[str, Any], x: float, y: float) -> tuple[float, float]:
    """The world's point under (x, y) of the graph area."""
    tx, ty, s = _transform(shot)
    return (x - tx) / s, (y - ty) / s


def test_a_mouse_wheel_zooms_at_the_cursor_and_two_fingers_pan(runs: dict[str, list[dict[str, Any]]]) -> None:
    shots = runs["input"]
    _, _, s1 = _transform(shots[1])
    _, _, s2 = _transform(shots[2])
    assert s2 == pytest.approx(s1 * 1.15)
    assert _under(shots[2], 300, 200) == pytest.approx(_under(shots[1], 300, 200))
    tx3, ty3, s3 = _transform(shots[3])
    tx4, ty4, s4 = _transform(shots[4])
    assert s4 == s3
    assert (tx4, ty4) == pytest.approx((tx3 - 3, ty3 - 7))


def test_the_keys_pan_zoom_and_fit(runs: dict[str, list[dict[str, Any]]]) -> None:
    shots = runs["input"]
    t = [_transform(shot) for shot in shots]
    assert (t[6][0], t[6][1], t[6][2]) == pytest.approx((t[5][0] - 80, t[5][1], t[5][2]))
    assert (t[7][0], t[7][1], t[7][2]) == pytest.approx((t[6][0], t[6][1] - 320, t[6][2]))
    assert t[8][2] == pytest.approx(t[7][2] * 1.25)
    assert _under(shots[8], 600, 400) == pytest.approx(_under(shots[7], 600, 400))  # the middle of the area
    assert t[10][0] == pytest.approx(t[9][0] + 80)
    assert shots[11]["transform"] == shots[9]["transform"]  # 0 is the fit button
    for i in (6, 7, 8, 10, 11, 13):
        assert shots[i]["keyPrevented"] is True, i
    assert shots[12]["transform"] == shots[11]["transform"] and shots[12]["keyPrevented"] is False
    assert t[13][0] == pytest.approx(t[12][0] - 80)
    assert shots[15]["transform"] == shots[13]["transform"] and shots[15]["keyPrevented"] is False
    assert shots[17]["keyPrevented"] is False


def test_every_wheel_and_key_move_stills_the_motion(runs: dict[str, list[dict[str, Any]]]) -> None:
    shots = runs["input"]
    assert not shots[1]["still"] and not shots[3]["still"] and not shots[5]["still"]
    for i in (2, 4, 6, 7, 8, 10, 11, 13):
        assert shots[i]["still"], i


def test_the_graph_area_tells_the_new_controls(runs: dict[str, list[dict[str, Any]]]) -> None:
    assert runs["input"][0]["label"] == LABEL


def test_the_screens_leave_the_input_to_view_input() -> None:
    """R-06: no copy of the wheel's or the keys' rules in either screen; both use views/graph/view_input.js."""
    for name, imp in (("graph.js", "./graph/view_input.js"), ("allgraph.js", "./graph/view_input.js")):
        src = (ASSETS / "views" / name).read_text(encoding="utf-8")
        assert f'from "{imp}"' in src, name
        for word in ("ctrlKey", "deltaX", "deltaY", "ArrowLeft", "wheelDelta", '"wheel"'):
            assert word not in src, (name, word)


# --- iss-00650 D-03: the phone sheet of the band's and the cleanup's panels -------------------------------------

HALF, FULL = "490px", "844px"


def _sheet(shot: dict[str, Any]) -> tuple[bool, str | None, str | None]:
    return shot["panel"]["open"], shot["panel"]["snap"], shot["panel"]["pnH"]


def test_the_band_panel_moves_on_a_phone_like_the_scope_panel(runs: dict[str, list[dict[str, Any]]]) -> None:
    """iss-00650 R-03: the grab's tap switches half and full, the heading moves it up, a pull down closes it."""
    band = runs["sheet-band"]
    assert band[1]["panel"]["grab"] == "button"  # the Scope panel's grab (SHEET_GRAB)
    assert [_sheet(band[i]) for i in (1, 2, 3, 4)] == [
        (True, None, None),  # the CSS's own height (58%): no sheet was shown before
        (True, "full", FULL),
        (True, "half", HALF),
        (True, "full", FULL),
    ]
    closed = band[5]
    assert not closed["panel"]["open"] and closed["panel"]["agent"] is None and closed["panel"]["iframe"] is None
    assert _hl(closed) == OFF_ALL and closed["cmdSel"] == [False, False] and closed["pressed"]["a-coord"] == "false"
    assert _sheet(band[6]) == (True, "half", HALF) and band[6]["panel"]["agent"] == "a-coord"
    assert _sheet(band[7]) == (True, "half", HALF)  # F-02: the chat's body scrolls, the sheet stays
    assert not band[8]["panel"]["open"] and band[8]["panel"]["agent"] is None


def test_the_cleanup_panel_moves_on_a_phone_like_the_scope_panel(runs: dict[str, list[dict[str, Any]]]) -> None:
    """iss-00650 R-03: the cleanup list keeps the same sheet; a pull down closes it as its close button does."""
    clean = runs["sheet-clean"]
    assert clean[1]["panel"]["clean"] and clean[1]["panel"]["grab"] == "button"
    assert [_sheet(clean[i]) for i in (1, 2, 3)] == [(True, None, None), (True, "full", FULL), (True, "half", HALF)]
    assert not clean[4]["panel"]["open"]  # as the close button leaves it (the list stays in the closed aside)


def test_the_scope_panel_still_moves_on_a_phone(runs: dict[str, list[dict[str, Any]]]) -> None:
    """iss-00650 R-02: the Scope panel's sheet is what it was."""
    scope = runs["sheet-scope"]
    assert not scope[1]["panel"]["open"] and scope[1]["selected"] == ["iss-00024"]
    assert [_sheet(scope[i]) for i in (2, 3, 4)] == [(True, "half", HALF), (True, "full", FULL), (True, "half", HALF)]
    assert not scope[5]["panel"]["open"] and scope[5]["selected"] == ["iss-00024"]


def test_the_wide_panel_does_not_move(runs: dict[str, list[dict[str, Any]]]) -> None:
    """iss-00650 F-02: on a wide screen the grab and the pull change nothing."""
    pc = runs["sheet-pc"]
    for shot in pc[1:]:
        assert shot["panel"]["open"] and shot["panel"]["agent"] == "a-coord"
        assert shot["panel"]["snap"] is None and shot["panel"]["pnH"] is None


def test_the_lines_and_the_band_stay_while_the_reader_keeps_the_summary(runs: dict[str, list[dict[str, Any]]]) -> None:
    """iss-00721 T-04 / R-02, R-03: while Orca is not ok the kept summary keeps every line and the band; when the hold
    is over the layers go as today, and an ok summary draws them again."""
    hold = runs["hold"]
    first = hold[0]
    assert first["band"] is not None and first["lines"]
    # the arc inside one box needs both agents' marks (iss-00648 F-01), and the marks are not shown while Orca is not
    # ok (out of iss-00721's scope): it alone waits for Orca; every line between two places stays
    same_box = "a-own21>a-impl21"
    assert same_box in first["lines"]
    kept = {k: v for k, v in first["states"].items() if k != same_box}
    for shot in hold[1:3]:
        assert shot["band"] is not None
        assert shot["lines"].keys() == kept.keys()
        assert shot["states"] == kept
        assert [c.split()[0] for c in shot["layers"] if c.split()[0] in LAYERS] == list(LAYERS)
    assert hold[2]["cmd"] == hold[1]["cmd"]  # the same kept summary draws nothing again
    gone = hold[3]
    assert gone["layers"] == _plain(gone["layers"]) and gone["cmd"] is None and gone["band"] is None
    back = hold[4]
    assert back["band"] is not None and back["lines"].keys() == first["lines"].keys()


def test_a_reader_without_command_summary_drops_the_lines_at_once(runs: dict[str, list[dict[str, Any]]]) -> None:
    """iss-00721 T-04 / F-04: without commandSummary only an ok status gives the summary (today's behaviour)."""
    holdless = runs["holdless"]
    assert holdless[0]["band"] is not None and holdless[0]["lines"]
    off = holdless[1]
    assert off["layers"] == _plain(off["layers"]) and off["cmd"] is None and off["band"] is None
    assert holdless[2]["band"] is not None and holdless[2]["lines"].keys() == holdless[0]["lines"].keys()


def test_phone_mark_opens_an_already_selected_scope(runs: dict[str, Any]) -> None:
    _, selected, opened, closed, reopened = runs["phone-mark"]
    for shot in (selected, opened, closed, reopened):
        assert shot["selected"] == ["iss-00021"]
    assert not selected["panel"]["open"] and not closed["panel"]["open"]
    for shot in (opened, reopened):
        assert shot["panel"]["open"] and shot["panel"]["bodyTab"] == "agents"
