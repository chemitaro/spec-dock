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


def test_every_part_of_the_schedule_starts_open_and_a_press_is_kept(tmp_path: Path) -> None:
    out = _run(
        """
        const { isOpen, setOpen, resetFolds } = await load("folds");
        out.first = isOpen("a");
        setOpen("a", false);
        out.pressed = [isOpen("a"), isOpen("b")];
        resetFolds();
        out.reset = isOpen("a");
        """,
        tmp_path,
    )
    assert out == {"first": True, "pressed": [False, True], "reset": True}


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


def test_a_choice_goes_through_the_address_and_back(tmp_path: Path) -> None:
    out = _run(
        """
        const { choiceOf, withChoice, withoutChoice, project } = await load("repositories");
        const { parseRoute } = await load("route");
        const k = (name) => "github.com/" + name;
        const prefs = {excluded: [k("o/a"), k("o/b.c"), k("p/-x"), "not a repository"],
          order: [{parent: null, keys: [k("o/z"), k("o/a"), k("p/q")]}, {parent: k("o/a"), keys: [k("o/y"), k("p/x_1")]}]};
        const read = (path) => choiceOf(new URL(path, location.href).search);
        out.path = withChoice("/graph?at=github.com%2Fo%2Fr&repos=all-o/old#x", prefs);
        out.back = read(out.path);
        out.encoded = read("/?" + new URLSearchParams(new URL(out.path, location.href).search));
        out.all = withChoice("/", {excluded: [], order: null});
        out.none = [read(out.all), read("/"), read("/?repos="), read("/?repos=%E0"), read("/?repos_order=o/a")];
        out.broken = read("/?repos=all-,b,o/a,o/,/,x/y/z,<b>&repos_order=;:,;o/a:;o/a:o/a,c;:o/d");
        out.route = parseRoute("http://127.0.0.1:47800" + out.path).path;
        out.rest = withoutChoice("?a=%2F~&repos=all&repos_order=o/a&reposx=1");
        const now = ["o/a", "o/new", "o/z"].map((name) => ({repository: k(name), parent: null}));
        const seen = project(now, read(out.path));
        out.shown = [seen.selected.map((row) => row.repository), seen.all.map((row) => row.repository)];
        """,
        tmp_path,
    )
    a, b, x = "github.com/o/a", "github.com/o/b.c", "github.com/p/-x"
    order = [
        {"parent": None, "keys": ["github.com/o/z", a, "github.com/p/q"]},
        {"parent": a, "keys": ["github.com/o/y", "github.com/p/x_1"]},
    ]
    assert out["path"] == ("/graph?at=github.com%2Fo%2Fr&repos=all-o/a,b.c,p/-x&repos_order=o/z,a,p/q;o/a:y,p/x_1#x")
    assert out["back"] == out["encoded"] == {"excluded": [a, b, x], "order": order}
    assert out["all"] == "/?repos=all" and out["none"] == [{"excluded": [], "order": None}, None, None, None, None]
    assert out["broken"] == {"excluded": [a], "order": [{"parent": a, "keys": ["github.com/o/c"]}]}
    assert out["route"] == "/graph?at=github.com%2Fo%2Fr" and out["rest"] == "?a=%2F~&reposx=1"
    # a repository registered later is shown, at the end of its siblings; a missing one keeps its place
    assert out["shown"] == [["github.com/o/z", "github.com/o/new"], ["github.com/o/z", a, "github.com/o/new"]]


def test_where_a_page_starts_and_what_it_saves(tmp_path: Path) -> None:
    out = _run(
        """
        const { repositoryPreferences } = await load("repositories");
        const KEY = "specdock.repositories.v1", k = (name) => "github.com/o/" + name;
        const tab = new Map();
        globalThis.window = globalThis;
        globalThis.sessionStorage = {getItem: (key) => tab.get(key) ?? null, setItem: (key, v) => void tab.set(key, v)};
        let type = "navigate";
        performance.getEntriesByType = () => [{type}];
        const page = (search) => { location.search = search; return repositoryPreferences(); };
        const at = (search) => page(search).value.excluded;
        const has = (map) => JSON.parse(map.get(KEY)).excluded;
        out.nothing = at("");
        tab.clear();
        kept.set(KEY, JSON.stringify({order: [null, {parent: "", keys: ["bad"]}, {parent: null, keys: [null, ""]}]}));
        out.invalid = page("").value;
        kept.set(KEY, "{"); tab.clear();
        out.unreadable = at("");
        tab.clear(); kept.set(KEY, JSON.stringify({excluded: [k("l")]}));
        out.last = [at(""), has(tab)];
        tab.set(KEY, JSON.stringify({excluded: [k("s")], previous: []}));
        out.tab = [at(""), at("?repos=bad"), page("?repos=all-o/s").value.previous];
        type = "back_forward"; out.back = at("?repos=all-o/u");
        type = "navigate"; out.address = [at("?repos=all-o/u"), has(tab), has(kept)];
        const one = page(""), two = page("");
        let calls = 0; two.subscribe(() => calls++);
        one.update(() => ({excluded: [k("1")]}));
        out.apart = [two.value.excluded, calls, has(kept)];
        one.update(() => ({excluded: [k("2")]}), {own: true});
        out.own = [has(tab), has(kept)];
        two.resume(); out.resumed = two.value.excluded;
        for (const area of [localStorage, sessionStorage]) area.getItem = area.setItem = () => { throw new Error("denied"); };
        const denied = page("?repos=all-o/u");
        denied.update(() => ({excluded: [k("3")]}));
        out.denied = [denied.value.excluded, denied.unavailable];
        """,
        tmp_path,
    )
    of = lambda *names: [f"github.com/o/{name}" for name in names]  # noqa: E731
    assert out["nothing"] == out["unreadable"] == [] and out["invalid"] == {"excluded": [], "order": None}
    assert out["last"] == [of("l"), of("l")]
    assert out["tab"] == [of("s"), of("s"), []] and out["back"] == of("s")
    assert out["address"] == [of("u"), of("u"), of("l")]
    assert out["apart"] == [of("u"), 0, of("1")] and out["own"] == [of("2"), of("1")]
    assert out["resumed"] == of("2") and out["denied"] == [of("3"), True]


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


def test_unselected_repositories_release_their_slots_before_the_next_read(tmp_path: Path) -> None:
    out = _run(
        """
        const { watchStructures } = await load("store");
        const seen = [], started = [], ended = [];
        globalThis.document = {addEventListener() {}, removeEventListener() {}};
        globalThis.fetch = async (url, {signal}) => {
          const key = url.split("/").at(-2);
          started.push(key);
          if (key === "d") return Response.json({revision:"v1", scopes:[]});
          await new Promise((_, reject) => signal.addEventListener("abort", () => {
            ended.push(key);
            reject(signal.reason);
          }));
        };
        const reader = watchStructures(key => seen.push(key));
        reader.follow(["a","b","c","d","e"]);
        reader.follow(["a","d"]);
        await new Promise(resolve => setImmediate(resolve));
        out.kept = {started: [...started], ended: [...ended], seen: [...seen]};
        reader.stop();
        out.ended = ended;
        """,
        tmp_path,
    )
    assert out["kept"] == {"started": list("abcd"), "ended": ["b", "c"], "seen": ["d"]}
    assert out["ended"] == ["b", "c", "a"]
