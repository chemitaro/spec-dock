"""Run as python -m tests.browser.gantt in an isolated wheel installation. See README."""

import base64
from dataclasses import replace
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import import_module
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import threading

import pytest
from tests.cli_runtime.test_issue529_dashboard_server import Probe
from tests.integration.test_dashboard_gantt import crossing
from tests.support.canonical_repo import isolate_user_state
from tests.support.dashboard import NOW, closed, node, snapshot
from tests.support.dashboard_gantt import large_observation, progress_observation
from tests.support.dashboard_site import register, write_snapshot
from tests.unit.application.test_dashboard_http import _cycle_structure

import spec_dock
from spec_dock.runtime.application import dashboard_http
from spec_dock.runtime.application.dashboard_scope_details import StructureFacts
from spec_dock.runtime.domain.orca_web import OrcaWebSettings
from spec_dock.runtime.infra.dashboard_server import DashboardServer

HERE = Path(__file__).resolve().parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SLOTS = {4: "epic", 22: "epic", 58: "iss", 59: "iss", 218: "iss", 219: "iss"}


SLOTS.update({1: "init", 51: "epic", 50: "epic", **dict.fromkeys((221, 303, 507, 512, 513), "iss")})


def staff():
    return snapshot(
        node(1, "initiative"),
        node(4, "epic", parent=1),
        node(58, "issue", parent=4, title="長い題名" * 50),
        node(22, "epic", parent=1),
        node(221, "issue", parent=22),
        node(303, "issue", parent=22),
        node(50, "epic", parent=1),
        node(507, "issue", parent=22),
        node(512, "issue", parent=50, blocked_by=(507,)),
        node(513, "issue", parent=50, blocked_by=(507,)),
        node(51, "epic", parent=1),
        node(514, "issue", parent=51, blocked_by=(507,)),
    )


def worktree(n):
    return {"path": f"/example/{n}", "branch": f"branch-{n}"}


def facts(site, ids, cache):
    readings: dict[str, dict[str, object]] = {}
    for n, kind in SLOTS.items():
        key = f"{kind}-{n:05}"
        if key in ids:
            readings[key] = {"worktrees": [worktree(n)]}
    return StructureFacts(readings, "ok", tuple(worktree(n)["path"] for n in SLOTS), tuple(map(worktree, SLOTS)))


class Marks(BaseHTTPRequestHandler):
    def do_GET(self):
        css = self.path.endswith(".css")
        body = (HERE / ("marks.css" if css else "marks.mjs")).read_bytes()
        if self.path.startswith("/embed/open-button.js"):
            body = b"// isolated open button"
        self.send_response(200)
        self.send_header("Content-Type", "text/css" if css else "text/javascript")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def colors():
    return snapshot(
        node(1, "initiative"),
        node(4, "epic", parent=1),
        node(22, "epic", parent=1),
        node(58, "issue", parent=4, in_progress=True),
        closed(59, "issue", parent=4),
        node(218, "issue", parent=22, blocked_by=(58, 59)),
        node(219, "issue", parent=22, blocked_by=(999,)),
        node(220, "issue", parent=22),
    )


def chain(name):
    return snapshot(
        node(1, "initiative"),
        node(2, "epic", parent=1),
        node(3, "issue", parent=2, title="A"),
        node(4, "issue", parent=2, title=f"B-{name}", blocked_by=(3,)),
        node(5, "issue", parent=2, title="C", blocked_by=(4,)),
        node(6, "issue", parent=2, title="D"),
    )


def congestion():
    return snapshot(
        node(1, "initiative"),
        node(2, "epic", parent=1),
        *(node(n, "issue", parent=2, blocked_by=(n - 1,) if n > 10 else ()) for n in range(10, 17)),
        node(3, "epic", parent=1),
        *((closed if n % 2 else node)(n, "issue", parent=3) for n in range(30, 34)),
        node(34, "issue", parent=3, blocked_by=(30, 31, 32, 33)),
        *(node(n, "issue", parent=3, blocked_by=(34,)) for n in range(35, 39)),
        node(5, "epic", parent=1),
        *(node(n, "issue", parent=5) for n in range(70, 77)),
        node(77, "issue", parent=5, blocked_by=tuple(range(70, 77))),
        node(80, "epic", parent=1),
        node(81, "issue", parent=80),
        node(82, "issue", parent=80, blocked_by=(81,)),
        node(83, "issue", parent=80, blocked_by=(82,)),
        node(84, "epic", parent=1),
        node(85, "issue", parent=84, blocked_by=(81,)),
        node(87, "epic", parent=1),
        node(86, "issue", parent=87, blocked_by=(82,)),
    )


def closed_cycle():
    from spec_dock.runtime.domain.canonical_structure import AddBlockedBy, apply_changes

    data = snapshot(closed(6, "initiative"), closed(7, "initiative"))
    return apply_changes(data, [AddBlockedBy(6, 7), AddBlockedBy(7, 6)], at=data.fetched_at, command="fixture")


def use_alternating_widths(page):
    page.locator("a.tab:visible").first.click()
    page.wait_for_selector(".gx-box")
    page.evaluate("""async () => {
        const view = (await import("/assets/views/gantt.js")).default;
        const render = view.render;
        view.render = (root, ctx) => render(root, {...ctx, stageWidth: i => i % 2 ? 48 : 72});
    }""")
    page.locator('a.tab:visible[href$="/gantt"]').click()
    page.wait_for_selector(".gt-world")


def check_parent_band(browser, base, output, width, theme):
    touch = width == 390
    page = browser.new_page(viewport={"width": width, "height": 844 if touch else 900}, has_touch=touch)
    page.emulate_media(color_scheme=theme)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(5000)
    page.add_init_script(path=HERE / "gantt.mjs")
    page.goto(f"{base}/r/github.com/o/colors/gantt")
    page.wait_for_selector(".gt-world")
    page.evaluate("window.checkRange('all')")
    row = page.locator('[data-number="1"]')
    band = row.locator(".gt-band")
    shade = page.locator(".gt-col-shade")
    for col in (1, 3, 2):
        if col == 3:
            # Move the dedicated agent button onto its child rows before tapping the last column.
            row.locator("[data-toggle]").click()
            page.wait_for_selector('[data-number="4"]')
            assert not band.locator("[data-agents]").count()
        activate = band.tap if touch else band.click
        page.locator(".gt-scroll").evaluate("el=>el.scrollTo(0,0)")
        assert band.bounding_box()["y"] >= page.locator(".gt-axis").bounding_box()["y"] + 22
        activate(position={"x": 48 * (col - 1) + 19, "y": 8})
        page.wait_for_selector(f'.gt-col-shade[data-col-key="{col}"]')
        assert row.get_attribute("data-highlight") == "selected"
        assert page.evaluate(
            """col=>{
            const rect=s=>document.querySelector(s).getBoundingClientRect();
            const tick=rect(`[data-column="${col}"]`), shade=rect(".gt-col-shade");
            return tick.x===shade.x && tick.width===shade.width &&
                rect(".gt-row-shade").y===rect('[data-number="1"]').y;
        }""",
            col,
        )
        if col == 2:
            page.screenshot(path=output / f"band-{width}-{theme}.png")
            row.locator(".gt-name").click()
            page.wait_for_selector(".sd-pn.is-open")
            assert shade.get_attribute("data-col-key") == "2"
            page.locator(".sd-pn.is-open .pn-close").focus()
            page.keyboard.press("Escape")
            page.wait_for_selector(".sd-pn.is-open", state="detached")
            assert band.evaluate("el=>el===document.activeElement")
        page.keyboard.press("Escape")
        page.wait_for_selector(".gt-col-shade", state="detached")
    for key in ("Enter", "Space"):
        band.press(key)
        page.wait_for_selector('.gt-col-shade[data-col-key="3"]')
        page.keyboard.press("Escape")
        page.wait_for_selector(".gt-col-shade", state="detached")
    assert not errors
    page.close()


def check_selection(page, output, capture):
    row = page.locator('[data-number="34"]')
    row.scroll_into_view_if_needed()
    for mode in ("row", "column", "cell", "bar"):
        if mode == "row":
            row.locator(".gt-name").click()
        if mode == "column":
            page.locator('[data-column="3"]').click()
        if mode == "cell":
            row.locator(".gt-track").click(position={"x": 120, "y": 10})
        if mode == "bar":
            row.locator(".gt-box").click()
        page.evaluate("async()=>{for(let i=0;i<3;i++)await new Promise(requestAnimationFrame)}")
        if mode == "cell":
            row.locator(".gt-track").click(position={"x": 120, "y": 10})
        result = page.evaluate("mode=>window.selectionAudit(mode)", mode)
        png = capture(output / f"selection-{mode}.png")
        if mode == "cell":
            result["pixels"] = page.evaluate("window.pixelAudit", base64.b64encode(png).decode())
        (output / f"selection-{mode}.json").write_text(json.dumps(result))
    row.locator(".gt-name").click()
    page.wait_for_selector(".pn-body:not(:has(.pn-loading))")
    capture(output / "selection-detail.png")
    page.locator(".pn-close").click()
    assert row.locator(".gt-box").evaluate("el=>el===document.activeElement")
    assert row.get_attribute("data-highlight") == "selected"
    page.keyboard.press("Enter")
    page.wait_for_selector(".sd-pn.is-open")
    page.keyboard.press("Escape")
    assert row.get_attribute("data-highlight") == "selected"
    page.keyboard.press("Escape")
    page.wait_for_selector(".gt-link", state="detached")
    row.locator(".gt-name").press("Enter")
    page.wait_for_selector(".gt-link")
    page.locator("[data-help]").click()
    page.keyboard.press("Escape")
    assert row.get_attribute("data-highlight") == "selected"
    page.keyboard.press("Escape")
    page.wait_for_selector(".gt-link", state="detached")
    row.locator(".gt-track").click(position={"x": 120, "y": 10})
    page.wait_for_selector(".gt-col-shade")
    page.keyboard.press("Escape")
    page.wait_for_selector(".gt-col-shade", state="detached")


def check_bundle_focus(page):
    buttons = page.locator("[data-bundle]")
    first, other = buttons.nth(0), buttons.nth(1)
    page.mouse.move(0, 0)
    first.focus()
    traced = page.locator(".gt-link.gt-traced:last-child")
    # A stationary pointer can enter another button when focus scrolls the list.
    other.dispatch_event("pointerover")
    assert traced.get_attribute("data-route") == first.get_attribute("data-bundle"), "focus lost on scroll"
    other.hover()
    assert traced.get_attribute("data-route") == other.get_attribute("data-bundle")
    page.mouse.move(0, 0)
    assert traced.get_attribute("data-route") == first.get_attribute("data-bundle")


def check_progress(page, base, output, capture, width, theme):
    name = f"progress-{width}-{theme}"
    url = f"{base}/r/github.com/o/progress/"
    page.goto(url)
    page.wait_for_selector(".gx-fh")
    page.mouse.move(0, 0)
    page.evaluate("""()=>document.querySelector('.tools-pc [data-range="all"]').click()""")
    page.wait_for_selector('.gx-fh[data-id="epic-00021"]')
    reference = page.evaluate("window.graphMarks()")
    capture(output / f"{name}-graph.png")
    page.locator('.gx-fh[data-id="epic-00021"]').press("Space")
    page.wait_for_selector('.gx-frame.is-sel[data-id="epic-00021"]')
    capture(output / f"{name}-graph-selected.png")
    page.goto(url + "gantt")
    page.wait_for_selector(".gt-world")
    with page.expect_response("**/progress/gantt?range=all") as response:
        page.evaluate("window.checkRange('all')")
    children = [n for n in response.value.json()["gantt"]["nodes"] if n["parent"] == 41]
    assert [n["state"] for n in children] == ["doing", "done", "done", "done"]
    page.locator("[data-expand]").click()
    page.wait_for_selector('[data-number="22"]')
    page.evaluate("window.progressReady()")
    assert page.locator(".gt-axis .gt-label").bounding_box()["width"] == (440 if width == 1440 else 216)
    results = page.evaluate("window.progressAudit", reference)
    assert len(results) == 14
    assert page.locator('[data-number="40"] .gt-fraction').text_content() == "3/4"
    for kind in ("init-", "epic-"):
        assert {entry["st"] for key, entry in results.items() if key.startswith(kind)} == {
            "ready",
            "doing",
            "blocked",
            "unknown",
            "done",
        }
    (output / f"{name}.json").write_text(json.dumps(results, ensure_ascii=False))
    capture(output / f"{name}.png")
    page.evaluate("window.progressInteractions", reference)
    capture(output / f"{name}-selected.png")
    page.keyboard.press("Escape")
    page.keyboard.press("Escape")
    page.wait_for_selector('[data-highlight="selected"]', state="detached")
    page.wait_for_function(
        """()=>getComputedStyle(document.querySelector('[data-number="21"] .gt-box')).opacity==="0.45" """
    )
    page.evaluate("window.progressAudit", reference)
    with page.expect_response("**/progress/gantt?range=next") as response:
        page.evaluate("window.checkRange('next')")
    assert [n["number"] for n in response.value.json()["gantt"]["nodes"] if n["parent"] == 41] == [42]
    page.locator("[data-expand]").click()
    page.wait_for_selector('[data-number="41"]')
    assert page.locator('[data-number="41"] .gt-area path').get_attribute("data-st") == "doing"
    assert page.locator('[data-number="41"] .gt-fraction').inner_text() == "3/4"
    page.evaluate("window.progressAudit", reference)
    page.evaluate("window.checkRange('all')")
    page.locator("[data-expand]").click()
    page.evaluate("window.progressReady()")
    page.evaluate("window.progressAudit", reference)
    capture(output / f"{name}-restored.png")


def check_inputs(browser, base, output, width, view, state):
    touch = width == 390
    page = browser.new_page(viewport={"width": width, "height": 844 if touch else 850}, has_touch=touch)
    page.set_default_timeout(5000)
    page.add_init_script(path=HERE / "gantt.mjs")
    gantt = view == "gantt"
    cross = view == "allgraph"
    if cross:
        listing = page.request.get(f"{base}/api/v1/repositories").json()
        listing["repositories"] = [
            r for r in listing["repositories"] if r["repository"] in ("github.com/o/alpha", "github.com/o/beta")
        ]
        page.route("**/api/v1/repositories", lambda route: route.fulfill(json=listing))
    url = f"{base}/graph" if cross else f"{base}/r/github.com/o/alpha/" + ("gantt" if gantt else "")
    page.goto(url)
    area = page.locator('[data-repo="github.com/o/alpha"].ax-repo') if cross else page
    if gantt:
        page.locator("[data-expand]").click()
        box = page.locator('[data-number="4"] .gt-box')
        other = page.locator('[data-number="6"] .gt-box')
        selected = page.locator('[data-highlight="selected"]')
    else:
        box = area.locator('.gx-box[data-id="iss-00004"]')
        other = area.locator('.gx-box[data-id="iss-00006"]')
        selected = page.locator(".gx-world .is-sel")
        if cross:
            page.wait_for_selector('.ax-repo[data-repo="github.com/o/beta"] .gx-box')
    panel = page.locator(".sd-pn.is-open")
    key = page.keyboard.press
    activate = box.tap if touch else box.click
    prefix = f"{view}-{width}"

    def observe(label, opened):
        page.evaluate("()=>new Promise(requestAnimationFrame)")
        assert page.url == url
        assert selected.count() == 1
        if gantt:
            assert selected.get_attribute("data-number") == "4"
        else:
            assert box.evaluate("el=>el.classList.contains('is-sel')")
            assert page.locator(".gx[data-panel=open]").count() == int(opened)
        assert panel.count() == int(opened)
        if opened:
            assert panel.is_visible() and "B-alpha" in panel.inner_text()
            assert "iss-00004" in panel.locator("a[data-nav].is-primary").get_attribute("href")
        else:
            page.wait_for_function("""()=>[...document.querySelectorAll(".sd-pn")].every(el=>{
                const r=el.getBoundingClientRect(), view=document.querySelector("#view").getBoundingClientRect();
                return !r.width || r.left>=view.right || r.top>=view.bottom;
            })""")
        data = page.evaluate("window.inputState")
        (output / f"{prefix}-{label}.json").write_text(json.dumps(data, ensure_ascii=False))

    box.focus()
    assert not selected.count()
    pending = []
    page.route("**/scopes/iss-00004*", lambda route: pending.append(route))
    with page.expect_request("**/scopes/iss-00004*"):
        activate()
    if gantt:
        page.wait_for_selector(".gt-link")
        assert page.locator(".gt-link").count() == 2
        assert page.locator('[data-number="6"].is-poff').count() == 1
    observe("pending", False)
    activate()
    observe("loading", True)
    assert panel.locator(".pn-loading").count() and len(pending) == 1
    page.locator(".pn-close").click()
    assert box.evaluate("el=>el===document.activeElement")
    with page.expect_response("**/scopes/iss-00004*"):
        pending.pop().continue_()
    page.evaluate("async()=>{await new Promise(requestAnimationFrame);await new Promise(requestAnimationFrame)}")
    if not gantt:
        area.locator(".gx-edges .is-p1").first.wait_for(state="attached")
        assert area.locator(".gx-edges .is-p1").count() == 2
        assert other.evaluate("el=>el.classList.contains('is-poff')")
    observe("closed", False)
    page.screenshot(path=output / f"{prefix}-selected.png")
    if not cross and not touch:
        search = page.locator(".sd-search input")
        search.fill("B-alpha")
        page.wait_for_selector(".sd-search__list:not([hidden])")
        key("Escape")
        assert search.get_attribute("aria-expanded") == "false"
        observe("search-closed", False)
        box.focus()
    if touch:
        menu = page.locator('[data-act="view"]')
        menu.click()
        key("Escape")
        assert menu.get_attribute("aria-expanded") == "false"
        observe("menu", False)
        box.focus()
    if not gantt:
        legend = page.locator('[data-act="legend"]')
        legend.click()
        key("Escape")
        assert legend.get_attribute("aria-expanded") == "false"
        observe("legend", False)
        box.focus()
    key("Enter")
    page.wait_for_selector(".pn-body:not(:has(.pn-loading))")
    observe("detail", True)
    assert not pending
    page.screenshot(path=output / f"{prefix}-detail.png")
    box.press("Space")
    observe("third", True)
    panel.locator(".pn-close").evaluate("el=>el.focus({preventScroll:true})")
    if touch:
        panel.evaluate("async el=>Promise.all(el.getAnimations().map(a=>a.finished))")
        grab = panel.locator(".pn-grab").bounding_box()
        x, y = grab["x"] + grab["width"] / 2, grab["y"] + grab["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x, 900, steps=8)
        page.mouse.up()
    else:
        key("Escape")
    page.wait_for_selector(".sd-pn.is-open", state="detached")
    assert box.evaluate("el=>el===document.activeElement")
    key("Enter")
    observe("reopened", True)
    page.unroute("**/scopes/iss-00004*")
    if cross:
        beta = page.locator('.ax-repo[data-repo="github.com/o/beta"]')
        twin = beta.locator('.gx-box[data-id="iss-00004"]')
        twin.press("Enter")
        beta.locator(".gx-edges .is-p1").first.wait_for(state="attached")
        assert not panel.count() and not area.locator(".gx-edges .is-p1").count()
        assert twin.evaluate("el=>el.classList.contains('is-sel')")
        twin.press("Space")
        assert "B-beta" in panel.inner_text() and "B-alpha" not in panel.inner_text()
        assert "/o/beta/scopes/iss-00004" in panel.locator("a[data-nav].is-primary").get_attribute("href")
        page.screenshot(path=output / f"{prefix}-beta.png")
    other.press("Space")
    if gantt:
        page.wait_for_selector('[data-number="6"][data-highlight="selected"]')
        page.wait_for_selector(".gt-link", state="detached")
    else:
        assert other.evaluate("el=>el.classList.contains('is-sel')")
    assert not panel.count()
    key("Escape")
    for button in ("Enter", "Space"):
        box.focus()
        page.keyboard.down(button)
        page.keyboard.down(button)
        page.keyboard.up(button)
        observe(button, False)
        key(button)
        observe(button + "-open", True)
        key("Escape")
        key("Escape")
        selected.wait_for(state="detached")
    if not touch:
        box.scroll_into_view_if_needed()
        rect = box.bounding_box()
        x, y = rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] / 2
        page.mouse.click(x, y)
        page.evaluate("async()=>{await new Promise(requestAnimationFrame);await new Promise(requestAnimationFrame)}")
        page.mouse.click(x, y, click_count=2)
        observe("rapid", True)
        key("Escape")
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + 15, y, steps=4)
        page.mouse.up()
        observe("drag", False)
        page.locator(".gt-scroll" if gantt else ".gx-view").click(position={"x": 5, "y": 420})
        selected.wait_for(state="detached")
    if touch:
        box.press("Enter")
        rect = box.bounding_box()
        x, y = rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] / 2
        cdp = page.context.new_cdp_session(page)
        for kind, points in [
            ("touchStart", [(x, y)]),
            ("touchCancel", []),
            ("touchStart", [(x, y), (x + 24, y)]),
            ("touchMove", [(x - 10, y), (x + 34, y)]),
            ("touchEnd", []),
            ("touchStart", [(x, y)]),
            ("touchMove", [(x, y + 60)]),
            ("touchEnd", []),
        ]:
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": a, "y": b} for a, b in points]})
        observe("gestures", False)
        key("Escape")
        selected.wait_for(state="detached")
    page.route("**/scopes/iss-00004*", lambda route: route.fulfill(status=503, body="{}"))
    with page.expect_response("**/scopes/iss-00004*"):
        box.press("Enter")
    observe("failure", False)
    box.press("Space")
    page.wait_for_selector('[data-code="panel-doc-failed"]')
    page.unroute("**/scopes/iss-00004*")
    if gantt:
        page.locator("[data-detail-retry]").press("Enter")
        page.wait_for_selector(".pn-body:not(:has(.pn-loading))")
        assert not page.locator("[data-detail-retry]").count()
        key("Escape")
        observe("retry-closed", False)
        assert box.evaluate("el=>el===document.activeElement")
        key("Enter")
        observe("retry-reopened", True)
        page.locator("[data-collapse]").click()
    else:
        heading = area.locator('.gx-fh[data-id="epic-00002"]')
        heading.press("Space")
        assert not panel.count()
        heading.press("Enter")
        panel.locator(".pn-close").click()
        assert heading.evaluate("el=>el===document.activeElement")
        key("Escape")
    assert not selected.count() and not panel.count()

    if gantt:
        page.locator("[data-expand]").click()
    # The old answer may arrive after another selection, release or disposal.
    pattern = "**/scopes/iss-00004*"
    page.route(pattern, lambda route: pending.append(route))
    for action in ("replace", "clear"):
        with page.expect_request(pattern):
            box.press("Enter")
        box.press("Space")
        if action == "replace":
            other.press("Enter")
        else:
            key("Escape")
            key("Escape")
        with page.expect_response(pattern):
            pending.pop().continue_()
        page.evaluate("async()=>{await new Promise(requestAnimationFrame);await new Promise(requestAnimationFrame)}")
        assert not panel.count()
        if action == "replace":
            assert selected.get_attribute("data-number" if gantt else "data-id") == ("6" if gantt else "iss-00006")
            key("Escape")
        else:
            assert not selected.count()
    page.unroute(pattern)

    def refresh(data):
        write_snapshot(state, replace(data, repository="github.com/o/alpha"))
        page.evaluate('document.dispatchEvent(new Event("visibilitychange"))')

    with page.expect_response(pattern):
        box.press("Enter")
    with page.expect_response(pattern):
        refresh(chain("new"))
    assert not panel.count()
    box.press("Space")
    panel.get_by_text("B-new", exact=True).first.wait_for()
    with page.expect_response(pattern):
        refresh(chain("newer"))
    panel.get_by_text("B-newer", exact=True).first.wait_for()
    if gantt:
        key("Escape")
        assert not panel.count() and selected.count() == 1
        key("Escape")
        selected.wait_for(state="detached")
        with page.expect_response(pattern):
            box.press("Enter")
        box.press("Enter")
        panel.wait_for()
    refresh(snapshot(node(1, "initiative"), node(2, "epic", parent=1), node(6, "issue", parent=2)))
    box.wait_for(state="detached")
    panel.wait_for(state="detached")
    refresh(chain("alpha"))
    box.wait_for()
    assert not selected.count() and not panel.count()
    page.route(pattern, lambda route: pending.append(route))
    with page.expect_request(pattern):
        box.press("Enter")
    box.press("Space")
    path = "/" if cross else "/r/github.com/o/alpha/board"
    page.evaluate("""path=>{history.pushState(null,"",path);dispatchEvent(new PopStateEvent("popstate"))}""", path)
    box.wait_for(state="detached")
    with page.expect_response(pattern):
        pending.pop().continue_()
    page.go_back()
    if gantt:
        page.locator("[data-expand]").click()
    box.wait_for()
    assert not selected.count() and not panel.count()
    page.unroute(pattern)
    box.press("Space")
    box.press("Enter")
    if cross:
        page.unroute("**/api/v1/repositories")
    panel.locator("a[data-nav].is-primary").click()
    page.wait_for_url("**/r/github.com/o/alpha/scopes/iss-00004*")
    page.close()


def check_commands(browser, base, output, width):
    touch = width == 390
    page = browser.new_page(viewport={"width": width, "height": 844 if touch else 850}, has_touch=touch)
    page.set_default_timeout(5000)
    page.add_init_script(path=HERE / "gantt.mjs")
    page.route(
        "**/embed/agent-marks.js",
        lambda route: route.fulfill(
            headers={"Access-Control-Allow-Origin": "*"},
            content_type="text/javascript",
            body="""export * from "./agent-marks.js?base";
                export function watchWorktreeSummary(origin, hooks) {
                  window.publish = hooks.onDocument;
                  window.offline = hooks.onError;
                  return {stop(){}};
                }""",
        ),
    )
    # Observe the real model input separately from lines it can route in a folded row.
    page.route(
        "**/views/graph/command.js",
        lambda route: route.fulfill(
            content_type="text/javascript",
            body="""export * from "./command.js?base";
                import {commandModel as build} from "./command.js?base";
                export function commandModel(input) {
                  window.teamInput = input.pairs.map(({parent,child})=>parent.id+">"+child.id).sort();
                  return build(input);
                }""",
        ),
    )

    def staff_metadata(route):
        response = route.fetch()
        data = response.json()
        issue = next(s for s in data["scopes"] if s["number"] == 58)
        issue.update(
            pr={"number": 808, "state": "open", "checks": "pending", "mergeable": "mergeable", "is_draft": False},
            assurance="strict",
        )
        issue["todos"]["blocking"] = 2
        route.fulfill(response=response, json=data)

    page.route("**/staff/structure*", staff_metadata)
    page.goto(f"{base}/r/github.com/o/staff/gantt")
    page.wait_for_function("()=>!!window.publish")
    page.wait_for_selector(".gt-world")
    page.evaluate("window.checkRange('all')")
    page.evaluate("window.checkStaff()")
    page.screenshot(path=output / f"staff-{width}.png")
    for theme in ("light", "dark"):
        page.emulate_media(color_scheme=theme)
        result = page.evaluate("window.checkPalette()")
        (output / f"palette-{width}-{theme}.json").write_text(json.dumps(result))
        page.screenshot(path=output / f"palette-{width}-{theme}.png")
    page.evaluate("window.checkVertical()")
    page.screenshot(path=output / f"vertical-{width}.png")
    page.evaluate("window.checkCeiling()")
    page.goto(f"{base}/r/github.com/o/colors/gantt")
    page.wait_for_function("()=>!!window.publish")
    page.wait_for_selector(".gt-world")
    page.evaluate("window.checkRange('all')")
    page.locator("[data-expand]").click()
    page.evaluate("window.publishTeam()")
    page.wait_for_selector('[data-agents="58"]')
    page.wait_for_function("()=>document.querySelectorAll('.gt-marks .orca-mark').length===6")
    evidence = []

    def verify(ids, arrows, *, inputs=None):
        sample = page.evaluate("window.teamAudit", [ids, arrows])
        assert sample["inputs"] == (ids if inputs is None else inputs), sample
        evidence.append(sample)

    verify([], 0)
    box = page.locator('[data-number="58"] .gt-name')
    activate = box.tap if touch else box.click
    pending = []
    page.route("**/scopes/iss-00058*", lambda route: pending.append(route))
    with page.expect_request("**/scopes/iss-00058*"):
        activate()
    verify(["p>a", "p>b"], 1)
    activate()
    page.wait_for_selector(".sd-pn.is-open")
    verify(["p>a", "p>b"], 1)
    page.keyboard.press("Escape")
    verify(["p>a", "p>b"], 1)
    page.locator('[data-number="4"] .gt-name').press("Enter")
    with page.expect_response("**/scopes/iss-00058*"):
        pending.pop().continue_()
    page.unroute("**/scopes/iss-00058*")
    verify(["p>a", "p>b", "p>c"], 0)
    page.locator('[data-toggle="4"]').click()
    verify(["p>a", "p>b", "p>c"], 0)
    page.locator('[data-agents="4"] button').first.click()
    assert page.locator(".gt-person").count() == 4
    verify(["p>a", "p>b", "p>c"], 0)
    page.keyboard.press("Escape")
    verify(["p>a", "p>b", "p>c"], 0)
    page.screenshot(path=output / f"commands-{width}.png")
    page.locator('[data-agents="4"] button').first.click()
    page.evaluate("window.offline()")
    page.wait_for_selector(".gt-history")
    verify(["p>c"], 0, inputs=["p>a", "p>b", "p>c"])
    page.evaluate("window.reassign()")
    verify(["p>a", "p>new"], 0)
    assert sorted(page.locator(".gt-person").evaluate_all("els=>els.map(e=>e.dataset.member)")) == ["new", "p"]
    assert not page.locator('[data-person="b"],.gt-dot[data-agent-id="b"],[data-member="b"]').count()
    assert page.locator('[data-number="218"] .gt-dot[data-agent-id="a"]').count() == 1
    assert page.locator('[data-agents="218"] [data-person="a"]').count() == 1
    page.keyboard.press("Escape")
    page.locator('[data-toggle="4"]').click()
    box.press("Enter")
    verify(["p>new"], 1)
    page.locator('[data-agents="58"] [data-person="new"]').click()
    assert page.locator('[data-member="new"]:focus').count() == 1
    page.keyboard.press("Escape")
    page.locator('[data-number="4"] .gt-name').press("Enter")
    page.locator('[data-toggle="4"]').click()
    page.evaluate("window.publishTeam()")
    verify(["p>a", "p>b", "p>c"], 0)
    page.locator('[data-number="220"] .gt-name').press("Enter")
    verify([], 0)
    page.locator('[data-toggle="4"]').click()
    box.press("Enter")
    verify(["p>a", "p>b"], 1)
    page.locator('[data-toggle="4"]').click()
    verify([], 0)
    page.locator('[data-toggle="4"]').click()
    for action in ("column", "cell", "background", "escape", "range"):
        box.press("Enter")
        verify(["p>a", "p>b"], 1)
        if action == "column":
            page.locator('[data-column="1"]').click()
        elif action == "cell":
            page.locator('[data-number="58"] .gt-track').click(position={"x": 72, "y": 10})
        elif action == "background":
            page.locator(".gt-scroll").click(position={"x": 5, "y": 420})
        elif action == "escape":
            page.keyboard.press("Escape")
        else:
            page.evaluate("window.checkRange('next')")
        verify([], 0)
    (output / f"commands-{width}.json").write_text(json.dumps(evidence))
    page.close()


def exercise(browser, base, output, state):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors: list[str] = []

    def capture(path):
        png = page.screenshot(path=path)
        state = page.evaluate("""()=>({
          route:location.pathname,range:document.querySelector('[data-range][aria-pressed="true"]')?.dataset.range,
          theme:matchMedia("(prefers-color-scheme:dark)").matches?"dark":"light",scale:devicePixelRatio,
          width:innerWidth,height:innerHeight,scroll:[document.querySelector(".gt-scroll")?.scrollLeft,
            document.querySelector(".gt-scroll")?.scrollTop],
          open:[...document.querySelectorAll('[data-toggle][aria-expanded="true"]')].map(el=>el.dataset.toggle),
          marks:document.querySelectorAll(".gt-marks .orca-mark").length,
          selected:document.querySelector('[data-highlight="selected"]')?.dataset.number,
          row:document.querySelector(".gt-row-shade")?.dataset.rowKey,
          col:document.querySelector(".gt-col-shade")?.dataset.colKey,
          arrows:document.querySelectorAll(".gt-link").length,
          commands:new Set([...document.querySelectorAll(".gx-cmd [data-id]")].map(el=>el.dataset.id)).size
        })""")
        state.update(json.loads((output / "run.json").read_text()), chrome=browser.version, errors=list(errors))
        path.with_suffix(".state.json").write_text(json.dumps(state))
        return png

    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    page.set_default_timeout(10000)
    page.add_init_script(path=HERE / "gantt.mjs")
    cdp = page.context.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
    print(
        platform.platform(),
        platform.machine(),
        subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip(),
        browser.version,
        flush=True,
    )
    for width, theme in [(w, t) for w in (1440, 390) for t in ("light", "dark")]:
        page.set_viewport_size({"width": width, "height": 900})
        page.emulate_media(color_scheme=theme)
        for repo in ("cross", "twin"):
            page.goto(f"{base}/r/github.com/o/{repo}/gantt")
            page.wait_for_selector(".gt-world")
            for span in ("all", "now", "next"):
                edges = page.request.get(f"{base}/api/v1/r/github.com/o/{repo}/gantt?range={span}").json()["gantt"][
                    "edges"
                ]
                result = page.evaluate("window.crossingAudit", [span, edges, repo == "cross"])
                name = f"{repo}-{span}-{width}-{theme}"
                (output / f"{name}.json").write_text(json.dumps(result))
                capture(output / f"{name}.png")
        check_progress(page, base, output, capture, width, theme)
        check_parent_band(browser, base, output, width, theme)
        page.goto(f"{base}/r/github.com/o/colors/gantt")
        page.wait_for_selector(".gt-world")
        help_button = page.get_by_role("button", name="凡例", exact=True)
        assert help_button.count() == 1 and help_button.inner_text() == "?"
        for step in ("closed", "open", "escape"):
            if step == "open":
                help_button.click()
            if step == "escape":
                page.keyboard.press("Escape")
                assert help_button.evaluate("el=>el===document.activeElement")
            assert help_button.get_attribute("aria-expanded") == str(step == "open").lower()
            assert page.locator(".gt-help:visible .gt-sample").count() == (4 if step == "open" else 0)
            capture(output / f"legend-{step}-{width}-{theme}.png")
            (output / f"legend-{step}-{width}-{theme}.html").write_text(page.content())
        if width == 390:
            page.locator('[data-act="view"]').click()
            page.locator('[role="menuitemradio"][data-range="all"]').click()
            page.wait_for_selector('[data-range="all"][aria-checked="true"]', state="attached")
            page.wait_for_selector(".gt-world")
        page.evaluate("window.checkColors()")
        for phase in ("expanded", "folded", "reopened"):
            page.evaluate("window.checkFold", phase)
            capture(output / f"endpoints-{phase}-{width}-{theme}.png")
        page.evaluate("window.restoreColors()")
        page.evaluate("window.gridAudit()")
        for number in (4, 219):
            target = page.locator(f'[data-number="{number}"] .gt-box')
            target.press("Enter")
            page.wait_for_selector(".gt-col-shade")
            target.evaluate("window.checkBar")
            page.keyboard.press("Escape")
            page.wait_for_selector(".gt-col-shade", state="detached")
        capture(output / f"colors-{width}-{theme}.png")
        page.locator("a.tab:visible").first.click()
        page.wait_for_selector(".gx-box")
        (output / f"reference-{width}-{theme}.html").write_text(page.content())
        capture(output / f"reference-{width}-{theme}.png")
        for repo, count in [("pair", 2), ("cycle", 5), ("hidden", 2), ("empty", 0)]:
            for embed in ("", "?embed=1"):
                page.goto(f"{base}/r/github.com/o/{repo}/gantt{embed}")
                page.wait_for_selector("[data-range]", state="attached")
                for span in ("now", "next", "all"):
                    page.evaluate("span=>window.checkRange(span)", span)
                    notices = page.locator('#notices [data-code="DEPENDENCY_CYCLE"]')
                    assert notices.count() == int(bool(count))
                    if count:
                        text = notices.inner_text()
                        assert f"対象 {count} 件" in text and "workspace validate" in text and "workspace sync" in text
                        if repo == "hidden" and span == "next":
                            assert "対象なし" in page.locator("#view").inner_text()
                        if repo in ("pair", "cycle"):
                            page.locator("[data-expand]").click()
                            page.locator('[data-number="8"] .gt-name').click()
                            page.wait_for_selector('[data-number="8"][data-highlight="selected"]')
                            assert notices.count() == 1 and notices.inner_text() == text
                            page.locator("[data-collapse]").click()
                            assert notices.count() == 1
                    else:
                        assert "対象なし" in page.locator("#view").inner_text()
                if repo == "cycle" and not embed:
                    page.evaluate("window.expandCycle()")
                    capture(output / f"cycle-{width}-{theme}.png")
                    page.locator("a.tab:visible").first.click()
                    page.wait_for_selector('[data-view="graph"]')
                    capture(output / f"graph-{width}-{theme}.png")
                    page.go_back()
                    page.wait_for_selector(".gt-world")
                    page.go_forward()
                    page.wait_for_selector('[data-view="graph"]')
    page.goto(f"{base}/r/github.com/o/r/gantt")
    page.wait_for_selector(".gt-world")
    page.evaluate("window.checkViewport()")
    page.goto(f"{base}/r/github.com/o/colors/gantt")
    uniform = page.evaluate("window.checkScale(false)")
    use_alternating_widths(page)
    assert page.evaluate("window.checkScale(true)") == uniform
    page.goto(f"{base}/r/github.com/o/cycle/gantt")
    page.wait_for_selector('[data-code="DEPENDENCY_CYCLE"]')
    write_snapshot(state, replace(colors(), repository="github.com/o/cycle"))
    page.evaluate('document.dispatchEvent(new Event("visibilitychange"))')
    page.wait_for_selector('[data-code="DEPENDENCY_CYCLE"]', state="detached")
    page.wait_for_selector(".gt-world")
    print("ranges, embed, cycles, recovery, empty, history", errors, flush=True)
    assert not errors
    page.set_viewport_size({"width": 1440, "height": 900})
    page.emulate_media(color_scheme="light")
    page.goto(f"{base}/r/github.com/o/r/gantt")
    density = page.evaluate("window.density()")
    print("density", density, flush=True)
    capture(output / "density.png")
    (output / "density.json").write_text(json.dumps(density))
    marks = page.evaluate("openMarks()")
    print("with marks", marks, flush=True)
    capture(output / "individual.png")
    (output / "individual.json").write_text(json.dumps(marks))
    page.goto(f"{base}/r/github.com/o/crowd/gantt")
    page.wait_for_selector(".gt-world")
    page.evaluate("window.checkRange('all')")
    page.locator("[data-expand]").click()
    check_selection(page, output, capture)
    page.emulate_media(color_scheme="dark")
    row = page.locator('[data-number="34"]')
    row.locator(".gt-track").click(position={"x": 120, "y": 10})
    page.wait_for_selector(".gt-col-shade")
    png = capture(output / "selection-dark.png")
    dark = page.evaluate("window.pixelAudit", base64.b64encode(png).decode())
    (output / "selection-dark.json").write_text(json.dumps(dark))
    page.keyboard.press("Escape")
    page.emulate_media(color_scheme="light")
    for number, pairs in [
        (85, ["81→85"]),
        (13, [f"{n}→{n + 1}" for n in range(10, 17 - 1)]),
        (34, [f"{n}→34" for n in range(30, 34)] + [f"34→{n}" for n in range(35, 39)]),
        (77, [f"{n}→77" for n in range(70, 77)]),
    ]:
        page.locator(f'[data-number="{number}"] .gt-name').click()
        page.wait_for_selector(f'[data-number="{number}"][data-highlight="selected"]')
        assert not page.locator(".sd-pn.is-open").count()
        page.locator(f'[data-number="{number}"] .gt-name').click()
        page.wait_for_selector(".pn-body:not(:has(.pn-loading))")
        assert not page.locator("[data-detail-retry]").count()
        page.evaluate("async()=>{for(let i=0;i<2;i++)await new Promise(requestAnimationFrame)}")
        routes = page.evaluate("pairs=>window.auditArrows(pairs)", pairs)
        if number == 85:
            assert routes["bottom"] == 1
        print("crowd", number, routes, flush=True)
        if number == 34:
            assert page.evaluate("window.negativeControls()") == 5
        page.locator(f'[data-number="{number}"]').evaluate('el=>el.scrollIntoView({block:"center"})')
        capture(output / f"crowd-{number}.png")
        (output / f"crowd-{number}.json").write_text(json.dumps(routes))
        if number == 85:
            page.locator('[data-toggle="80"]').click()
            page.wait_for_selector('[data-number="80"] .gt-anchor [data-proxy="1"]')
            assert page.locator(".gt-pair").count() == 0
            page.evaluate("window.auditArrows", pairs)
            capture(output / "crowd-proxy.png")
            page.locator('[data-toggle="80"]').click()
            page.wait_for_selector('[data-number="81"]')
        if number in (34, 77):
            page.locator(".gt-relations summary").click()
            check_bundle_focus(page)
            for index, button in enumerate(page.locator("[data-bundle]").all()):
                button.focus()
                assert page.locator(".gt-link.gt-traced").count() == 1
                assert page.locator(".gt-link:last-child").get_attribute("data-route") == button.get_attribute(
                    "data-bundle"
                )
                capture(output / f"focus-{number}-{index}.png")
            page.locator(".gt-relations summary").click()
    page.evaluate("window.checkProxyColumn(48)")
    use_alternating_widths(page)
    page.evaluate("window.checkProxyColumn(72)")
    response = page.request.get(f"{base}/api/v1/r/github.com/o/r/gantt?range=all")
    assert response.ok
    edges = response.json()["gantt"]["edges"]
    assert len(edges) == 985
    values: dict[str, list[float]] = {}
    for run in range(3):
        page.goto(f"{base}/r/github.com/o/r/gantt")
        result = page.evaluate("window.measureGantt", edges)
        print(json.dumps(result), flush=True)
        for key, value in result.items():
            values.setdefault(key, []).append(value)
        routes = page.evaluate("window.auditArrows()")
        print("large routes", {k: v for k, v in routes.items() if k != "geometry"}, flush=True)
        (output / f"large-{run}.json").write_text(json.dumps(routes))
        capture(output / f"large-{run}.png")
    print("median/max", json.dumps({k: [statistics.median(v), max(v)] for k, v in values.items()}), flush=True)
    assert not errors, errors


def main():
    assert Path(spec_dock.__file__).is_relative_to(Path(sys.prefix)) and "site-packages" in spec_dock.__file__
    output = Path(sys.argv[1]).resolve()
    source = HERE.parents[1] / "src/spec_dock/assets/dashboard"
    installed = Path(spec_dock.__file__).parent / "assets/dashboard"
    for file in source.rglob("*"):
        if file.is_file() and file.suffix in (".js", ".css"):
            assert file.read_bytes() == (installed / file.relative_to(source)).read_bytes(), file
    wheel = next((output / "dist").glob("*.whl"))
    meta = {
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "wheel": hashlib.sha256(wheel.read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "os": platform.platform(),
    }
    (output / "run.json").write_text(json.dumps(meta))
    with tempfile.TemporaryDirectory() as folder, pytest.MonkeyPatch.context() as patch:
        root = Path(folder)
        isolate_user_state(patch, root)
        patch.chdir(root)
        patch.setattr(dashboard_http, "read_structure_facts", facts)
        state = root / "state"
        for name, data in [
            ("alpha", chain("alpha")),
            ("beta", chain("beta")),
            ("r", large_observation()),
            ("cross", crossing()),
            ("twin", crossing(False)),
            ("colors", colors()),
            ("staff", staff()),
            ("progress", progress_observation()),
            ("crowd", congestion()),
            ("cycle", _cycle_structure()),
            ("pair", _cycle_structure(inherited=False)),
            ("empty", snapshot()),
            ("hidden", closed_cycle()),
        ]:
            key = f"github.com/o/{name}"
            register(state, key, root / name / "catalog")
            write_snapshot(state, replace(data, repository=key))
        with ThreadingHTTPServer(("127.0.0.1", 0), Marks) as marks:
            thread = threading.Thread(target=marks.serve_forever, daemon=True)
            thread.start()
            server = DashboardServer(state, port=0, probe=Probe(None))
            server.site.now = lambda: NOW
            patch.setattr(server.site, "orca_web", lambda: OrcaWebSettings(port=marks.server_port))
            server.start()
            try:
                assert server.app
                server.app.now = lambda: NOW
                with import_module("playwright.sync_api").sync_playwright() as pw:
                    browser = pw.chromium.launch(
                        executable_path=CHROME,
                        headless=True,
                        args=[
                            "--disable-features=MacAppCodeSignClone",
                            "--disable-background-networking",
                            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                        ],
                    )
                    cdp = browser.new_browser_cdp_session()
                    try:
                        for width in (1440, 390):
                            check_commands(browser, f"http://127.0.0.1:{server.port}", output, width)
                        for view in ("graph", "allgraph", "gantt"):
                            for width in (1440, 390):
                                check_inputs(browser, f"http://127.0.0.1:{server.port}", output, width, view, state)
                        exercise(browser, f"http://127.0.0.1:{server.port}", output, state)
                    finally:
                        cdp.send("Browser.close")
            finally:
                server.stop()
                marks.shutdown()
                thread.join()


if __name__ == "__main__":
    main()
