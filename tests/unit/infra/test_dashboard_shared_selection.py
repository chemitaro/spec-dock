"""What every Dashboard tab shares: the selection, the range, the folds, the reads and the links of earlier versions."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import textwrap

from tests.unit.infra.test_dashboard_todos_js import _node

CORE = Path(__file__).resolve().parents[3] / "src" / "spec_dock" / "assets" / "dashboard" / "core"


def _run(script: str, tmp_path: Path) -> dict:
    runner = tmp_path / "check.mjs"
    runner.write_text(
        "globalThis.location = new URL('http://127.0.0.1:47800/');\n"
        "const kept = new Map();\n"
        "globalThis.localStorage = {getItem: (k) => kept.get(k) ?? null, setItem: (k, v) => void kept.set(k, v)};\n"
        "const out = {};\n"
        f"const load = (name, fresh = '') => import({json.dumps(CORE.as_uri())} + `/${{name}}.js${{fresh}}`);\n"
        + textwrap.dedent(script)
        + "\nconsole.log(JSON.stringify(out));\n"
    )
    done = subprocess.run([_node(), str(runner)], capture_output=True, text=True, timeout=60, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_only_this_one_and_back_to_the_selection_before(tmp_path: Path) -> None:
    out = _run(
        """
        const { only, back, show, hide } = await load("repositories");
        const listing = ["a", "b", "c"].map((repository) => ({repository}));
        const start = {excluded: ["b", "gone"], order: null};
        const one = {...start, ...only(start, listing, "b")};
        const again = {...one, ...back(one)};
        out.one = one.excluded.toSorted();
        out.again = again.excluded;
        out.twice = back(again).excluded.toSorted();
        out.first = back(start);
        out.same = only(one, listing, "b");
        out.all = show(start, ["a", "b", "c"]).excluded;
        out.none = hide({excluded: []}, ["a", "b", "c"]).excluded;
        """,
        tmp_path,
    )
    assert out["one"] == ["a", "c", "gone"] and out["again"] == ["b", "gone"]
    assert out["twice"] == ["a", "c", "gone"]  # pressing it again returns to the single one
    assert out["first"] is None and out["same"] is None
    assert out["all"] == ["gone"] and out["none"] == ["a", "b", "c"]


def test_the_range_keeps_now_and_next_and_never_all(tmp_path: Path) -> None:
    out = _run(
        """
        let n = 0;
        const page = async () => (await load("range", `?${n++}`)).range; // a loaded page
        out.first = (await page()).value;
        kept.set("specdock.allgraph.v1", JSON.stringify({range: "all"}));
        out.storedAll = (await page()).value;
        kept.set("specdock.allgraph.v1", JSON.stringify({range: "next"}));
        out.storedNext = (await page()).value;
        let range = await page();
        range.set("next");
        range.leave();
        out.next = [range.value, (await page()).value];
        range.set("all");
        out.open = range.value;
        out.reload = (await page()).value;
        range.leave();
        out.left = range.value;
        range.set("bogus");
        out.bogus = range.value;
        kept.set("specdock.range.v1", "all");
        out.byHand = (await page()).value;
        """,
        tmp_path,
    )
    assert out == {
        "first": "now",
        "storedAll": "now",
        "storedNext": "next",
        "next": ["next", "next"],
        "open": "all",
        "reload": "now",
        "left": "now",
        "bogus": "now",
        "byHand": "now",
    }


def test_four_or_more_repositories_start_folded(tmp_path: Path) -> None:
    out = _run(
        """
        const { isOpen, setOpen } = await load("folds");
        out.three = isOpen("a", 3);
        out.four = isOpen("a", 4);
        setOpen("a", true);
        out.pressed = [isOpen("a", 15), isOpen("b", 15)];
        """,
        tmp_path,
    )
    assert out == {"three": True, "four": False, "pressed": [True, False]}


def test_links_of_earlier_versions_open_the_shared_screens(tmp_path: Path) -> None:
    out = _run(
        """
        const { parseRoute, oldLink } = await load("route");
        const old = (path) => { const x = oldLink(parseRoute("http://127.0.0.1:47800" + path)); return x && [x.repository, x.path]; };
        for (const path of ["/r/github.com/o/r/", "/r/github.com/o/r/graph?focus=epic-00001&embed=1", "/r/github.com/o/r/todos",
          "/r/github.com/o/r/todos?embed=1", "/r/github.com/o/r/todos/t-0001", "/r/github.com/o/r/scopes/iss-00001", "/", "/graph"]) out[path] = old(path);
        """,
        tmp_path,
    )
    repo = "github.com/o/r"
    at = "at=github.com%2Fo%2Fr"
    assert out["/r/github.com/o/r/"] == [repo, f"/graph?{at}"]
    assert out["/r/github.com/o/r/graph?focus=epic-00001&embed=1"] == [repo, f"/graph?focus=epic-00001&embed=1&{at}"]
    assert out["/r/github.com/o/r/todos"] == [repo, "/todos"]
    assert out["/r/github.com/o/r/todos?embed=1"] == [repo, "/todos?embed=1"]
    for path in ("/r/github.com/o/r/todos/t-0001", "/r/github.com/o/r/scopes/iss-00001", "/", "/graph"):
        assert out[path] is None


def test_reads_run_three_at_once_are_reused_by_revision_and_end_with_the_screen(tmp_path: Path) -> None:
    out = _run(
        """
        const calls = [];
        const revisions = {};
        let running = 0, most = 0;
        globalThis.fetch = async (url, {signal} = {}) => {
          calls.push(url.replace("/api/v1/r/", ""));
          most = Math.max(most, ++running);
          await new Promise((resolve) => setTimeout(resolve, 5));
          running--;
          signal?.throwIfAborted();
          const repository = url.split("/").slice(4, 7).join("/");
          return new Response(JSON.stringify({revision: revisions[repository] ?? "r1", scopes: []}), {headers: {"content-type": "application/json"}});
        };
        const store = await load("store");
        const names = [1, 2, 3, 4, 5, 6].map((n) => `h/o/${n}`);
        const first = await Promise.all(names.map((name) => store.readStructure(name)));
        out.most = most;
        calls.length = 0;
        revisions["h/o/2"] = "r2";
        const second = await Promise.all(names.map((name) => store.readStructure(name)));
        out.same = names.map((name, i) => first[i] === second[i]);
        out.calls = calls.filter((url) => url.includes("/structure"));
        calls.length = 0;
        const leaving = new AbortController();
        const rest = names.map((name) => store.readCard(name, leaving.signal));
        leaving.abort(new Error("left"));
        const ends = await Promise.allSettled(rest);
        out.left = [ends.every(({status}) => status === "rejected"), calls.length];
        """,
        tmp_path,
    )
    assert out["most"] == 3
    assert out["same"] == [True, False, True, True, True, True] and out["calls"] == ["h/o/2/structure"]
    assert out["left"] == [True, 3]  # the reads that had not started never start
