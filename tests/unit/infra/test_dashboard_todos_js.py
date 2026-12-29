"""The human-task screens and marks (iss-00554 T-09, T-10).

The static checks always run. The JavaScript checks run the pure helpers (`views/todos/logic.js`), the shell's
marks (`core/ui.js`), the routes (`core/route.js`) and the shared card under node; on CI node is required.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import textwrap

import pytest

ASSETS = Path(__file__).resolve().parents[3] / "src" / "spec_dock" / "assets" / "dashboard"
VIEWS = ASSETS / "views"
NODE = shutil.which("node")


# --- T-10: static checks -----------------------------------------------------------------------------------------


def test_the_screen_is_a_slot_and_the_shell_knows_its_routes() -> None:
    source = (VIEWS / "todos.js").read_text()
    assert "export default {" in source and 'id: "todos"' in source
    assert '"/assets/views/_shared/parts.css"' in source and '"/assets/views/todos.css"' in source
    assert "todos" in (VIEWS / "index.js").read_text()
    assert '"人のタスク"' in (ASSETS / "core" / "topbar.js").read_text()


def test_the_only_task_write_is_a_parent_answer() -> None:
    for path in (VIEWS / "todos.js", VIEWS / "todos" / "logic.js", ASSETS / "core" / "api.js"):
        text = path.read_text()
        assert not re.search(r"https?://(?!x\")", text.replace("^https?:\\/\\/", "")), path
        if path.name != "api.js":
            # The list has only its order switch, never a completion or snooze action.
            buttons = re.findall(r"<button[^>]*>", text)
            assert len(buttons) == (1 if path.name == "todos.js" else 0)
            assert all('type="button" data-order=' in tag for tag in buttons)
    api = (ASSETS / "core" / "api.js").read_text()
    tail = api[api.index("// The human tasks") :]
    assert tail.count("method:") == 1 and 'method: "POST"' in tail
    assert "/answer`" in tail and 'redirect: "error"' in tail and 'mode: "same-origin"' in tail
    screen = (VIEWS / "todos.js").read_text()
    for word in ("todo done", "todo snooze", "todo add", "navigator.clipboard", "<form", "method:"):
        assert word not in screen, word


def test_user_text_is_escaped_in_the_task_screen() -> None:
    raw = re.compile(r"\$\{(?:[a-z]+\.)+(title|text|note|body|key|reason|reply_to|message|role|by|tags?|id|record)\}")
    for name in ("todos.js",):
        for number, line in enumerate((VIEWS / name).read_text().splitlines(), 1):
            assert not raw.search(line), f"{name}:{number}: {line.strip()}"


def test_the_task_styles_stay_inside_the_screen() -> None:
    text = (VIEWS / "todos.css").read_text()
    selectors = [line for line in text.splitlines() if line and not line.startswith((" ", "}", "/*", "@"))]
    assert selectors and all(line.startswith('[data-view="todos"]') for line in selectors), selectors


# --- T-09: JavaScript checks under node --------------------------------------------------------------------------


def _node() -> str:
    if NODE is None:
        if os.environ.get("CI"):
            pytest.fail("node is required on CI for the human-task screen checks (iss-00554)")
        pytest.skip("node is not installed")
    return NODE


def _run(script: str, tmp_path: Path) -> dict:
    imports = {
        "logic": VIEWS / "todos" / "logic.js",
        "ui": ASSETS / "core" / "ui.js",
        "route": ASSETS / "core" / "route.js",
        "parts": VIEWS / "_shared" / "parts.js",
    }
    runner = tmp_path / "check.mjs"
    runner.write_text(
        "globalThis.location = new URL('http://127.0.0.1:47800/');\n"
        + "".join(f"const {name} = await import({json.dumps(path.as_uri())});\n" for name, path in imports.items())
        + "const out = {};\n"
        + textwrap.dedent(script)
        + "\nconsole.log(JSON.stringify(out));\n"
    )
    done = subprocess.run([_node(), str(runner)], capture_output=True, text=True, timeout=60, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


ITEMS = """
const TODAY = {list_group: "今日まで・仕事が止まっている", display_group: "作業"};
const item = (id, repository, derived, todo = {}) => ({repository, derived, todo: {id, status: "open", kind: "todo", tags: [], ...todo}});
const items = [
  item("t-0001", "github.com/o/r", {overdue: true, effective_status: "open", ...TODAY}, {tags: ["a"]}),
  item("t-0002", "github.com/o/s", {due_soon: true, effective_status: "open", list_group: "今週", display_group: "決める"}, {kind: "decide"}),
  item("t-0003", "github.com/o/s", {blocking: true, effective_status: "open", ...TODAY}),
  item("t-0004", "github.com/o/r", {effective_status: "open"}, {tags: ["a", "b"]}),
  item("t-0005", "github.com/o/r", {effective_status: "snoozed"}, {status: "snoozed"}),
  item("t-0006", "github.com/o/r", {effective_status: "done"}, {status: "done"}),
];
"""


def test_groups_filters_and_words(tmp_path: Path) -> None:
    out = _run(
        ITEMS
        + """
        out.groups = logic.groupItems(items).map((group) => [group.key, group.items.map((i) => i.todo.id)]);
        const params = new URLSearchParams("tag=a&kind=bogus&closed=1");
        out.options = logic.todoOptions(params);
        out.filtered = logic.applyFilters(items, out.options).map((i) => i.todo.id);
        out.kind = logic.applyFilters(items, {tag: "", kind: "decide"}).map((i) => i.todo.id);
        out.oldKind = logic.todoOptions(new URLSearchParams("kind=operate")).kind;
        out.tags = logic.tagsOf(items);
        out.kinds = logic.kindsOf(items);
        const now = Date.parse("2026-11-04T12:00:00Z");
        out.overdue = logic.dueWords("2026-11-04T09:00:00Z", {overdue: true}, now);
        out.skew = logic.dueWords("2026-11-04T09:00:00Z", {overdue: false}, now).text;
        out.soon = logic.dueWords("2026-11-04T14:30:00Z", {}, now).tone;
        out.later = logic.dueWords("2026-11-20T00:00:00Z", {}, now).tone;
        out.none = logic.dueWords(null).text;
        out.param = logic.withParam("/todos?embed=1&repo=x", "repo", null);
        out.param2 = logic.withParam("/todos?embed=1", "closed", true);
        out.name = [logic.repoName("github.com/o/r"), logic.repoName("example.com/o/r")];
        """,
        tmp_path,
    )
    assert out["groups"] == [
        ["today", ["t-0001", "t-0003"]],
        ["week", ["t-0002"]],
        ["later", ["t-0004"]],
        ["snoozed", ["t-0005"]],
        ["closed", ["t-0006"]],
    ]
    assert out["options"] == {"tag": "a", "kind": "", "closed": True}
    assert out["filtered"] == ["t-0001", "t-0004"] and out["kind"] == ["t-0002"]
    assert out["tags"] == ["a", "b"] and out["kinds"] == ["decide", "work"] and out["oldKind"] == "work"
    assert out["overdue"] == {"text": "期限切れ（3時間超過）", "tone": "danger"}
    assert out["skew"].startswith("期限 ")
    assert out["soon"] == "warning" and out["later"] == "" and out["none"] == "期限なし"
    assert out["param"] == "/todos?embed=1" and out["param2"] == "/todos?embed=1&closed=1"
    assert out["name"] == ["o/r", "example.com/o/r"]


def test_history_words_cover_every_record_action(tmp_path: Path) -> None:
    source = (ASSETS.parents[1] / "runtime" / "domain" / "todo_record.py").read_text()
    block = source[source.index("ACTIONS: Final = (") : source.index("UPDATABLE")]
    actions = re.findall(r'"([a-z_]+)"', block)
    out = _run("out.words = logic.ACTION_WORDS;", tmp_path)
    assert actions and sorted(out["words"]) == sorted(actions)


def test_routes_and_paths(tmp_path: Path) -> None:
    out = _run(
        """
        const r = (path) => { const x = route.parseRoute("http://127.0.0.1:47800" + path); return [x.view, x.repository, x.todo]; };
        out.all = r("/todos?repo=a");
        out.repo = r("/r/github.com/o/r/todos");
        out.one = r("/r/github.com/o/r/todos/t-0001");
        out.overview = r("/");
        out.graph = r("/r/github.com/o/r/");
        out.paths = [route.todosPath, route.todoPath("github.com/o/r", "t-0001")];
        """,
        tmp_path,
    )
    assert out["all"] == ["todos", None, None]
    assert out["repo"] == ["todos", "github.com/o/r", None]
    assert out["one"] == ["todos", "github.com/o/r", "t-0001"]
    assert out["overview"] == ["overview", None, None] and out["graph"] == ["graph", "github.com/o/r", None]
    assert out["paths"] == ["/todos", "/r/github.com/o/r/todos/t-0001"]


def test_human_marks_on_issues_parents_and_cards(tmp_path: Path) -> None:
    out = _run(
        """
        const issue = {id: "iss-00003", number: 3, kind: "issue", state: "blocked", path: "/r/github.com/o/r/scopes/iss-00003", title: "<b>x</b>", reason: {text: ""}, todos: {blocking: 2, blocking_with_descendants: 2, related: 1}};
        const epic = {...issue, id: "epic-00001", kind: "epic", children: [], todos: {blocking: 0, blocking_with_descendants: 3, related: 0}};
        const none = {...issue, id: "iss-00004", todos: {blocking: 0, blocking_with_descendants: 0, related: 4}};
        out.issue = ui.humanCount(issue);
        out.epic = ui.humanCount(epic);
        out.markIssue = ui.humanMark(2);
        out.markEpic = ui.humanMark(3, {descendants: true});
        out.markNone = ui.humanMark(0);
        const ctx = {href: (p) => p};
        out.card = parts.card(issue, ctx);
        out.cardEpic = parts.card(epic, ctx);
        out.cardNone = parts.card(none, ctx);
        out.missing = ui.humanCount({kind: "issue"});
        """,
        tmp_path,
    )
    assert out["issue"] == {"count": 2, "descendants": False}
    assert out["epic"] == {"count": 3, "descendants": True}
    assert "人 2" in out["markIssue"] and 'aria-label="人のタスク 2件が止めている"' in out["markIssue"]
    assert "<small>配下も</small>" in out["markEpic"] and "（配下を含む）" in out["markEpic"]
    assert out["markNone"] == ""
    assert 'class="sd-hm"' in out["card"] and "人 2" in out["card"] and "&lt;b&gt;" in out["card"]
    assert "人 3" in out["cardEpic"] and "配下も" in out["cardEpic"]
    assert "sd-hm" not in out["cardNone"]
    assert out["missing"] == {"count": 0, "descendants": False}


def test_isolated_body_has_no_html_sink_or_persistence_client() -> None:
    for name in ("frame.js", "body.js"):
        source = (VIEWS / "todos" / name).read_text()
        for forbidden in (
            "innerHTML",
            "outerHTML",
            "insertAdjacentHTML",
            "document.write(",
            "fetch(",
            "XMLHttpRequest",
            "sendBeacon",
            "localStorage",
            "sessionStorage",
            "indexedDB",
            "/api/",
        ):
            assert forbidden not in source
    assert not (ASSETS / "todo-body.html").exists()
    assert not (ASSETS.parent / "spec_dock" / "dashboard").exists()


def test_turns_keep_server_order_in_the_three_groups_and_count_flags(tmp_path: Path) -> None:
    out = _run(
        ITEMS
        + """
        items[0].todo.due = "2026-11-03T20:00:00Z";
        items.push(item("second", "github.com/o/r", {effective_status:"open", overdue:true, ...TODAY}),
          item("expired", "r", {effective_status:"open", answer_state:"none"}, {status:"snoozed"}),
          item("pending", "r", {effective_status:"answered", answer_state:"pending"}, {status:"answered"}),
          item("edited", "r", {effective_status:"answered", answer_state:"pending"}, {status:"answered"}),
          item("collected", "r", {effective_status:"open", answer_state:"collected", overdue:true}),
          item("bad", "r", {effective_status:"open", answer_state:"pending"}),
          item("missing", "r", {effective_status:"open"}, {history:[{action:"answered"}]}));
        for (const i of [0,1,2,6]) {
          items[i].derived.blocking = true;
          items[i].todo.scopes = {blocks:["same", String(i%3)]};
        }
        const doc = {items, generated_at:"2026-11-04T12:00:00Z"};
        const view = logic.turns(doc, {});
        out.groups = view.groups.map(g => [g.key,g.items.length]);
        out.queue = view.unanswered.map(i=>i.todo.id);
        out.counts = view.counts;
        out.extra = logic.turns(doc,{closed:true}).groups.map(g=>g.key);
        out.empty = logic.turns({items:[]},{}).unanswered;
        """,
        tmp_path,
    )
    assert out["queue"] == ["t-0001", "t-0003", "second", "t-0002", "t-0004", "expired"]
    assert out["groups"] == [
        ["today", 3],
        ["week", 1],
        ["later", 2],
        ["pending", 2],
        ["collected", 1],
        ["unknown", 2],
    ]
    assert out["counts"] == {"overdue": 2, "soon": 1, "blocking": 4, "scopes": 5, "longest": "16時間"}
    assert out["extra"][-3:] == ["snoozed", "closed", "unknown"]
    assert out["empty"] == []


def test_notification_words_cover_every_result_and_default_to_unknown(tmp_path: Path) -> None:
    # iss-00832 D-03, T-05: the saved answer and the notification are separate results.
    out = _run(
        """
        const statuses = ["sender_not_configured", "sender_invalid", "accepted", "no_target", "unsupported",
          "missing", "launch_error", "rejected", "timeout", "command_accepted", "command_failed", "command_timeout",
          "unknown", "constructor", "toString", "", 1];
        out.words = statuses.map((status) => logic.notificationWords({status, recorded: true}));
        out.missing = [undefined, null, {}, [], "accepted", {status: null}].map((n) => logic.notificationWords(n));
        """,
        tmp_path,
    )
    unknown = {"text": "通知結果不明", "accepted": False}
    assert out["words"] == [
        {"text": "未送信（送信元未設定）", "accepted": False},
        {"text": "未送信（送信元設定を確認）", "accepted": False},
        {"text": "Orca が通知を受け付けました", "accepted": True},
        {"text": "宛先なし", "accepted": False},
        {"text": "宛先が対象外", "accepted": False},
        {"text": "Orca なし", "accepted": False},
        {"text": "起動失敗", "accepted": False},
        {"text": "送信失敗", "accepted": False},
        {"text": "時間切れ・送達不明", "accepted": False},
        {"text": "通知コマンドが受け付けました（担当への到達は未確認）", "accepted": False},
        {"text": "通知コマンドが失敗しました", "accepted": False},
        {"text": "通知コマンドが時間切れ（結果不明）", "accepted": False},
        *[unknown] * 5,
    ]
    assert out["missing"] == [unknown] * 6


def test_the_list_groups_by_repository_in_the_shared_order_most_urgent_first(tmp_path: Path) -> None:
    out = _run(
        ITEMS
        + """
        const view = logic.turns({items, generated_at: "2026-11-04T12:00:00Z"}, {}, ["github.com/o/s", "github.com/o/none", "github.com/o/r"]);
        out.human = view.human.map((group) => [group.label, group.items.map((i) => i.todo.id)]);
        out.queue = view.unanswered.map((i) => i.todo.id);
        """,
        tmp_path,
    )
    assert out["human"] == [["o/s", ["t-0003", "t-0002"]], ["o/r", ["t-0001", "t-0004"]]]
    assert out["queue"] == ["t-0003", "t-0002", "t-0001", "t-0004"]


def test_summaries_follow_the_selection_and_a_child_stays_in_its_parent(tmp_path: Path) -> None:
    out = _run(
        """
        const entry = (repo, id, number = 1) => ({repo, id, number, status: "open"});
        const summaries = [
          {repo: "h/o/a", id: "s-aaaa", closed: false, entries: [entry("h/o/a", "t-1111"), entry("h/o/b", "s-bbbb", 2)]},
          {repo: "h/o/b", id: "s-bbbb", closed: false, entries: [entry("h/o/b", "t-2222", 3)]},
          {repo: "h/o/c", id: "s-cccc", closed: true, entries: [entry("h/o/a", "t-3333")]},
          {repo: "h/o/c", id: "s-dddd", closed: false, entries: [entry("h/o/c", "t-4444")]},
        ];
        const top = (keys, closed = false) => logic.blocks(summaries, new Set(keys), closed).top.map((s) => s.id);
        out.a = top(["h/o/a"]);
        out.b = top(["h/o/b"]);
        out.closed = top(["h/o/a"], true);
        out.none = top([]);
        out.member = logic.membership(summaries, "h/o/b", "t-2222").map(({summary, number}) => [summary.id, number]);
        out.absent = logic.membership(undefined, "h/o/b", "t-2222");
        """,
        tmp_path,
    )
    assert out["a"] == ["s-aaaa"] and out["b"] == ["s-aaaa"] and out["closed"] == ["s-aaaa", "s-cccc"]
    assert out["none"] == [] and out["member"] == [["s-bbbb", 3]] and out["absent"] == []
