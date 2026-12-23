"""The shared drawing of the command lines and the band (iss-00616 T-04).

The shipped CSS: the command tokens in the three theme blocks of `app.css` (their hue and contrast computed here), the
layers, the flowing dots, the ripples, the reduced motion and the box rule in `graph.css`, and the legend's rows. The
screen itself is drawn in test_dashboard_allgraph_command_screen.py.
"""

from __future__ import annotations

import colorsys
import json
import re
import subprocess
from typing import Any

import pytest

from tests.unit.presentation.test_dashboard_graph_js import ASSETS, _node

APP_CSS = (ASSETS / "app.css").read_text(encoding="utf-8")
GRAPH_CSS = (ASSETS / "views" / "graph.css").read_text(encoding="utf-8")
GRAPH_JS = (ASSETS / "views" / "allgraph.js").read_text(encoding="utf-8")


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
def legend() -> dict[str, str]:
    """The legend's HTML by renderLegend's options."""
    script = f"""const D = await import({json.dumps((ASSETS / "views" / "graph" / "draw.js").as_uri())});
const html = (...args) => {{ const el = {{ dataset: {{}} }}; D.renderLegend(el, ...args); return el.innerHTML; }};
process.stdout.write(JSON.stringify({{ plain: html(true), off: html(true, {{ cmd: false }}), on: html(true, {{ cmd: true }}),
  closed: html(false), closedOn: html(false, {{ cmd: true }}) }}));"""
    result = subprocess.run(
        [_node(), "--input-type=module", "-e", script], capture_output=True, text=True, timeout=600, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_the_legend_by_default_is_unchanged(legend: dict[str, str]) -> None:
    """T-04 / R-05: renderLegend's default and cmd false draw the same; cmd adds only the two rows to "そのほか"."""
    assert legend["plain"] == legend["off"]
    assert "指揮" not in legend["plain"]
    rows = (
        '<li class="wide"><span><span class="lg-cmd"></span></span>指揮（親 → 子）</li>'
        '<li><span><span class="lg-cr"></span></span>指揮している親（波紋）</li>'
    )
    assert legend["on"] == legend["plain"].replace("終わった依存</li></ul>", f"終わった依存</li>{rows}</ul>")
    assert legend["closedOn"].replace(rows, "") == legend["closed"]


def test_the_structure_leaves_the_input_to_view_input() -> None:
    """R-06: no copy of the wheel's or the keys' rules in the screen; it uses views/graph/view_input.js."""
    src = (ASSETS / "views" / "allgraph.js").read_text(encoding="utf-8")
    assert 'from "./graph/view_input.js"' in src
    for word in ("ctrlKey", "deltaX", "deltaY", "ArrowLeft", "wheelDelta", '"wheel"'):
        assert word not in src, word
