"""Run with uv run --with playwright --with pytest python -m tests.browser.topbar."""

from importlib import import_module
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from tests.cli_runtime.test_issue529_dashboard_server import Probe
from tests.support.canonical_repo import isolate_user_state
from tests.support.dashboard import NOW
from tests.support.dashboard_site import register, sample, write_snapshot

from spec_dock.runtime.infra.dashboard_server import DashboardServer

WIDTHS = (1440, 901, 900, 641, 640, 390, 320, 280, 1440)
NAV = ".tabs:visible, .mtabs:visible"
REPO = "/r/github.com/o/r/"
OUTPUT = Path(".workbench/implement/iss-00810/results").resolve()

# Measure intrinsic widths separately from the flexible phone tabs.
MEASURE = """nav => {
    const css = getComputedStyle(nav);
    const px = v => parseFloat(v);
    const box = nav.getBoundingClientRect();
    const top = box.top + nav.clientTop;
    const bottom = top + nav.clientHeight;
    const tab = nav.querySelector('[aria-selected=true]');
    const line = getComputedStyle(tab, '::after');
    const end = tab.getBoundingClientRect().bottom - px(line.bottom);
    const labels = [...nav.querySelectorAll('span')].map(s => s.getBoundingClientRect());
    const clone = nav.cloneNode(true);
    clone.style.cssText = 'position:fixed;visibility:hidden;width:max-content;overflow:visible';
    for (const child of clone.children) child.style.flex = 'none';
    nav.after(clone);
    const natural = clone.offsetWidth;
    clone.remove();
    return {
        width: document.querySelector('#app').clientWidth, nav: nav.className,
        h: nav.scrollHeight, ch: nav.clientHeight, w: nav.scrollWidth, cw: nav.clientWidth, natural,
        right: nav.offsetWidth - nav.clientWidth - px(css.borderLeftWidth) - px(css.borderRightWidth),
        below: nav.offsetHeight - nav.clientHeight - px(css.borderTopWidth) - px(css.borderBottomWidth),
        text: labels.every(r => r.height > 0 && r.top >= top && r.bottom <= bottom),
        line: line.content !== 'none' && px(line.height) === 3 && end <= bottom && end - 3 >= top
    };
}"""


def measure(page, width, name):
    page.evaluate(
        "async () => { await document.fonts.ready; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }"
    )
    nav = page.locator(NAV)
    assert nav.count() == 1
    data = nav.evaluate(MEASURE)
    print(name, json.dumps(data), flush=True)
    page.screenshot(path=OUTPUT / f"{name}.png", clip={"x": 0, "y": 0, "width": width, "height": 125})
    assert data["width"] == width and data["nav"] == ("mtabs" if width <= 640 else "tabs")
    return data


def reveal(page, index):
    nav = page.locator(NAV)
    link = nav.locator("a").nth(index)
    # A real horizontal wheel, then a coordinate click with no implicit scroll.
    box = nav.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + 10)
    delta = link.evaluate("""a => {
        const box = a.parentElement.getBoundingClientRect(), r = a.getBoundingClientRect();
        return Math.min(0, Math.floor(r.left - box.left)) || Math.max(0, Math.ceil(r.right - box.right));
    }""")
    if delta:
        page.mouse.wheel(delta, 0)
    page.wait_for_function(
        """a => {
        const box = a.parentElement.getBoundingClientRect(), r = a.getBoundingClientRect();
        return r.left >= box.left - 0.5 && r.right <= box.right + 0.5;
    }""",
        arg=link.element_handle(),
        timeout=3000,
    )
    return link


def navigate(page, base, name, width, paths):
    nav = page.locator(NAV)
    assert nav.locator("a").count() == len(paths)
    if nav.evaluate("n => n.scrollWidth > n.clientWidth"):
        reveal(page, len(paths) - 1)
        assert nav.evaluate("n => n.scrollLeft > 0")
        reveal(page, 0)
        assert nav.evaluate("n => n.scrollLeft === 0")
    for index, (path, view) in enumerate(paths):
        link = reveal(page, index)
        box = link.bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.wait_for_url(base + path)
        page.wait_for_selector(f'#view[data-view="{view}"]')
        selected = reveal(page, index)
        assert selected.get_attribute("aria-selected") == "true"
        assert nav.locator('[aria-selected="true"]').count() == 1
        yield measure(page, width, f"{name}-{width}-{view}")


def exercise(browser, base, name):
    page = browser.new_page(service_workers="block")
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
    # Pause periodic polling so a refresh cannot replace the links between a wheel event and a click.
    page.add_init_script("""{
        const schedule = window.setInterval.bind(window);
        window.setInterval = (fn, ms, ...args) => ms === 5000 ? 0 : schedule(fn, ms, ...args);
    }""")
    page.goto(base + REPO + "gantt")
    page.wait_for_selector('#view[data-view="gantt"]')
    gutter = page.evaluate("""() => {
        const probe = document.createElement('div');
        probe.style.cssText = 'position:fixed;width:100px;height:100px;overflow:scroll';
        document.body.append(probe);
        const size = probe.offsetWidth - probe.clientWidth;
        probe.remove();
        return size;
    }""")
    print(name, browser.version, "gutter", gutter)
    if name == "chrome":
        assert gutter > 0
    rows = []
    for i, width in enumerate(WIDTHS):
        page.set_viewport_size({"width": width, "height": 800})
        rows.append(measure(page, width, f"{name}-{i}-{width}"))
    repo = [
        (REPO + ("" if view == "graph" else view), view) for view in ("graph", "gantt", "board", "timeline", "todos")
    ]
    cross = [("/", "overview"), ("/graph", "allgraph"), ("/todos", "todos")]
    for group, paths in (("repo", repo), ("cross", cross)):
        page.goto(base + paths[1][0])
        page.wait_for_selector(f'#view[data-view="{paths[1][1]}"]')
        widths = WIDTHS if group == "repo" else (*WIDTHS[:-1], 210, 1440)
        for i, width in enumerate(widths):
            page.set_viewport_size({"width": width, "height": 800})
            label = f"{name}-{group}"
            row = measure(page, width, f"{label}-{i}-{width}")
            rows.append(row)
            if width in (641, 280, 210):
                if group == "repo" or width == 210:
                    assert row["w"] > row["cw"]
                rows.extend(navigate(page, base, label, width, paths))
    return rows


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as directory, pytest.MonkeyPatch.context() as patch:
        root = Path(directory)
        isolate_user_state(patch, root)
        patch.chdir(root)
        state = root / "state"
        register(state, "github.com/o/r", root / "catalog")
        write_snapshot(state, sample())
        server = DashboardServer(state, port=0, probe=Probe(None))
        server.site.now = lambda: NOW
        server.start()
        try:
            assert server.app
            server.app.now = lambda: NOW
            base = f"http://127.0.0.1:{server.port}"
            with import_module("playwright.sync_api").sync_playwright() as pw:
                chrome = pw.chromium.launch(
                    channel="chrome",
                    ignore_default_args=["--hide-scrollbars"],
                    args=[
                        "--disable-features=MacAppCodeSignClone",
                        "--disable-background-networking",
                        "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                    ],
                )
                cdp = chrome.new_browser_cdp_session()
                try:
                    rows = exercise(chrome, base, "chrome")
                finally:
                    cdp.send("Browser.close")
                webkit = pw.webkit.launch()
                try:
                    rows.extend(exercise(webkit, base, "webkit"))
                finally:
                    webkit.close()
        finally:
            server.stop()
    for row in rows:
        assert row["h"] == row["ch"] and row["right"] == 0, row
        assert row["text"] and row["line"], row
        if row["natural"] <= row["cw"]:
            assert row["w"] == row["cw"] and row["below"] == 0, row


if __name__ == "__main__":
    main()
