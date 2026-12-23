"""The panel's "open in VS Code" button and the shell's link interception under node (iss-00709 T-08, T-09)."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
import textwrap

import pytest

ROOT = Path(__file__).resolve().parents[3]
DASHBOARD = ROOT / "src" / "spec_dock" / "assets" / "dashboard"
SHARED = DASHBOARD / "views" / "_shared"
FAKE_DOM = ROOT / "tests" / "js" / "fake_dom.mjs"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")

PANEL_HARNESS = """
const {Element, install} = await import(FAKE_URL);
install({width: 1440, height: 800});
document.createElementNS = (ns, tag) => {
  assert.equal(ns, "http://www.w3.org/2000/svg");
  return new Element(tag);
};
globalThis.ResizeObserver = class {observe() {} disconnect() {}};
const {createScopePanel} = await import(PANEL_URL);
const S = (id, worktrees) => ({id, number: Number(id.slice(-5)), kind: "issue", state: "doing", title: `t${id}`,
  path: `/r/x/scopes/${id}`, children: [], parent_id: null, reason: {code: "in_progress", text: "作業中"}, worktrees});
const one = S("iss-00001", [{path: "/w/iss 1", branch: "iss-00001"}]);
const two = S("iss-00002", [{path: "/w/two/", branch: "iss-00002"}]);
const none = S("iss-00003", []);
const list = [one, two, none];
const data = {worktrees: {status: "ok", paths: ["/w/iss 1", "/w/two"]}, scopes: list};
const LOCAL = {enabled: true, client: "local", authority: "host.example.ts.net", problem: null};
const REMOTE = {enabled: true, client: "remote", authority: "host.example.ts.net", problem: null};
const stateOf = (scope, extra = {}) => ({ctx: {href: (p) => p, data, embed: false, orca: null, vscode: LOCAL,
  route: {path: "/r/x/graph", params: new URLSearchParams()}, ...extra}, scope, byId: new Map(list.map((s) => [s.id, s])),
  docState: "loading", doc: null});
const aside = new Element("aside");
const pn = createScopePanel(aside, {onSelect() {}, onClose() {}});
const q = (sel) => aside.querySelector(sel);
const links = () => aside.querySelectorAll(".pn-vscode a").map((a) => ({
  href: a.getAttribute("href"), title: a.getAttribute("title"), label: a.getAttribute("aria-label"),
  cls: a.getAttribute("class"), target: a.getAttribute("target"), text: a.textContent,
  svg: a.querySelectorAll("svg").map((s) => s.getAttribute("aria-hidden")),
}));
"""


def run_node(script: str, tmp_path: Path) -> dict:
    runner = tmp_path / "check.mjs"
    runner.write_text(
        'import assert from "node:assert/strict";\n'
        f"const FAKE_URL = {json.dumps(FAKE_DOM.as_uri())};\n"
        f"const PANEL_URL = {json.dumps((SHARED / 'panel.js').as_uri())};\n"
        "const out = {};\n" + textwrap.dedent(script) + "\nconsole.log(JSON.stringify(out));\n"
    )
    done = subprocess.run([NODE, str(runner)], capture_output=True, text=True, timeout=60)  # type: ignore[list-item]
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


# --- T-08: the panel's button ---------------------------------------------------------------------------------


@needs_node
def test_the_button_follows_the_orca_slot_and_the_shown_scope(tmp_path: Path) -> None:
    out = run_node(
        PANEL_HARNESS
        + """
        pn.show(stateOf(one));
        out.order = q(".pn-head").elements.map((el) => el.className);
        out.local = links();
        const first = q(".pn-vscode a");
        pn.show(stateOf(one));
        out.same = q(".pn-vscode a") === first;
        pn.show(stateOf(two));
        out.two = links();
        pn.show(stateOf(none));
        out.none = links();
        out.noneEmpty = q(".pn-vscode").children.length;
        pn.show(stateOf(one, {embed: true}));
        out.embed = links();
        pn.show(stateOf(one, {vscode: REMOTE}));
        out.remote = links();
        pn.show(stateOf(one, {vscode: {...REMOTE, authority: null, problem: "x"}}));
        out.noAuthority = links();
        pn.show(stateOf(one, {vscode: {...LOCAL, enabled: false}}));
        out.disabled = links();
        pn.show(stateOf(one, {vscode: null}));
        out.missing = links();
        pn.show(stateOf(one, {orca: {status: () => "off", subscribe: () => () => {}, forScope: () => [], marks: () => null}}));
        out.orcaOff = links();
        pn.hide();
        out.hidden = links();
        """,
        tmp_path,
    )
    assert out["order"] == ["pn-crumb", "pn-hl", "pn-orca", "pn-vscode", "iconbtn pn-close"]
    local = {
        "href": "vscode://file/w/iss%201/",
        "title": "VS Code で開く",
        "label": "Open（VS Code で開く）",
        "cls": "pn-vscode-open",
        "target": None,
        "text": "Open",
        "svg": ["true"],
    }
    assert out["local"] == [local]
    assert out["same"] is True
    assert out["two"] == [{**local, "href": "vscode://file/w/two/"}]
    assert out["none"] == [] and out["noneEmpty"] == 0
    assert out["embed"] == []
    assert out["remote"] == [
        {
            **local,
            "href": "vscode://vscode-remote/ssh-remote+host.example.ts.net/w/iss%201/",
            "title": "VS Code（SSH: host.example.ts.net）で開く",
        }
    ]
    assert out["noAuthority"] == [] and out["disabled"] == [] and out["missing"] == []
    assert out["orcaOff"] == [local]
    assert out["hidden"] == []


@needs_node
def test_the_button_is_built_with_the_element_api(tmp_path: Path) -> None:
    out = run_node(
        f"const BUTTON_URL = {json.dumps((SHARED / 'vscode_button.js').as_uri())};\n"
        + """
        const {createVsCodeButton} = await import(BUTTON_URL);
        const made = [];
        const node = (tag) => ({tag, attrs: {}, kids: [], setAttribute(n, v) {this.attrs[n] = String(v);},
          append(...k) {this.kids.push(...k);}, set textContent(v) {this.text = v;},
          set innerHTML(v) {throw new Error("no HTML strings");}});
        const doc = {createElement(tag) {const n = node(tag); made.push(n); return n;},
          createElementNS(ns, tag) {const n = node(tag); n.ns = ns; made.push(n); return n;}};
        const slot = {kids: [], replacements: 0, replaceChildren(...k) {this.kids = k; this.replacements++;},
          set innerHTML(v) {throw new Error("no HTML strings");}};
        const button = createVsCodeButton(slot, {doc});
        const structure = {worktrees: {status: "ok", paths: ["/w/a\\"b<c>"]},
          scopes: [{id: "iss-00001", worktrees: [{path: "/w/a\\"b<c>"}]}]};
        const input = {vscode: {enabled: true, client: "local"}, structure, scopeId: "iss-00001", embed: false};
        button.update(input);
        out.href = slot.kids[0].attrs.href;
        out.tag = slot.kids[0].tag;
        out.ns = made.filter((n) => n.ns).map((n) => n.tag);
        button.update({...input});
        out.replacements = slot.replacements;
        button.update({...input, embed: true});
        out.after = [slot.kids.length, slot.replacements];
        button.update({...input, embed: true});
        out.again = slot.replacements;
        button.reset();
        out.reset = slot.kids.length;
        """,
        tmp_path,
    )
    assert out["href"] == "vscode://file/w/a%22b%3Cc%3E/"
    assert out["tag"] == "a"
    assert out["ns"][0] == "svg" and set(out["ns"][1:]) == {"path"}
    assert out["replacements"] == 1
    assert out["after"] == [0, 2]
    assert out["again"] == 2
    assert out["reset"] == 0


def test_the_shell_gives_the_panel_the_server_answer() -> None:
    app = (DASHBOARD / "app.js").read_text(encoding="utf-8")
    assert "vscode: state.server?.vscode ?? null," in app
    panel = (SHARED / "panel.js").read_text(encoding="utf-8")
    refresh = panel[panel.index("  function refreshOrca() {") : panel.index("  function draw() {")]
    assert refresh.index("openButton.update(") < refresh.index("vscodeButton.update(") < refresh.index("fitHead();")


def _rules(css: str, selector: str) -> list[str]:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [m.group(2).strip() for m in re.finditer(r"([^{};]+)\{([^{}]*)\}", css) if m.group(1).strip() == selector]


def test_the_heading_css_places_the_button_after_orca_and_hides_it_when_narrow() -> None:
    css = (SHARED / "panel.css").read_text(encoding="utf-8")
    # the first is the row's own rule; the second hides it inside the 390px query
    assert _rules(css, ".sd-pn .pn-vscode") == [
        "display: inline-flex; align-items: center; height: 24px; flex: none;",
        "display: none;",
    ]
    assert _rules(css, ".sd-pn .pn-vscode:empty") == ["display: none;"]
    assert _rules(css, ".sd-pn .pn-vscode:not(:empty)") == ["margin-left: auto;"]
    assert _rules(css, ".sd-pn .pn-orca:not(:empty) + .pn-vscode") == ["margin-left: 0;"]
    assert _rules(css, ".sd-pn .pn-orca:not(:empty) ~ .pn-close, .sd-pn .pn-vscode:not(:empty) + .pn-close") == [
        "margin-left: 0;"
    ]
    button = _rules(css, ".sd-pn .pn-vscode-open")[0]
    for part in (
        "height: 24px",
        "border: 1px solid var(--ds-border)",
        "border-radius: var(--ds-radius-s)",
        "font-weight: 700",
        "background: transparent",
    ):
        assert part in button, part
    full = css[css.index("@container app (max-width: 640px)") :]
    assert '.sd-pn[data-snap="full"] .pn-vscode { order: 3; }' in full
    narrow = css[css.index("@container app (max-width: 390px)") :]
    narrow = narrow[: narrow.index("\n}\n")]
    assert ".sd-pn .pn-vscode { display: none; }" in narrow
    assert ".sd-pn .pn-orca:empty ~ .pn-vscode + .pn-close { margin-left: auto; }" in narrow


# --- T-09: the shell's link interception -----------------------------------------------------------------------


@needs_node
def test_intercept_links_leaves_external_protocols_to_the_browser(tmp_path: Path) -> None:
    app = (DASHBOARD / "app.js").read_text(encoding="utf-8")
    body = app[app.index("function interceptLinks(event) {") :]
    body = body[: body.index("\n}\n") + 2]
    screen = next(line for line in app.splitlines() if line.startswith("const isScreen = "))
    out = run_node(
        f"const SOURCE = {json.dumps(screen + chr(10) + body)};\n"
        + """
        const calls = [];
        globalThis.location = {origin: "http://127.0.0.1:8790", href: "http://127.0.0.1:8790/r/x/graph",
          assign: (u) => calls.push(["assign", u])};
        globalThis.window = {open: (...a) => calls.push(["open", ...a])};
        const navigate = (p) => calls.push(["navigate", p]);
        const parseRoute = () => ({repository: "x"});
        const href = (p) => p;
        const state = {route: {repository: "x"}};
        const interceptLinks = new Function("navigate", "parseRoute", "href", "state", "TABS", `${SOURCE}; return interceptLinks;`)(
          navigate, parseRoute, href, state, [["board", "/board"]]);
        const press = (url) => {
          let prevented = false;
          const anchor = {href: url, target: "", hasAttribute: () => false};
          interceptLinks({defaultPrevented: false, button: 0, target: {closest: () => anchor},
            preventDefault() {prevented = true;}});
          return prevented;
        };
        out.cases = {};
        for (const url of ["vscode://file/w/a/", "vscode://vscode-remote/ssh-remote+h/w/a/", "mailto:x@example.com"]) {
          calls.length = 0;
          out.cases[url] = {prevented: press(url), calls: [...calls]};
        }
        calls.length = 0;
        out.external = {prevented: press("https://example.com/x"), calls: [...calls]};
        calls.length = 0;
        out.inside = {prevented: press("http://127.0.0.1:8790/r/x/board"), calls: [...calls]};
        calls.length = 0;
        out.tab = {prevented: press("http://127.0.0.1:8790/board"), calls: [...calls]};
        """,
        tmp_path,
    )
    for url, case in out["cases"].items():
        assert case == {"prevented": False, "calls": []}, url
    assert out["external"] == {"prevented": True, "calls": [["open", "https://example.com/x", "_blank", "noopener"]]}
    assert out["inside"] == {"prevented": True, "calls": [["navigate", "/r/x/board"]]}
    assert out["tab"] == {"prevented": True, "calls": [["navigate", "/board"]]}
