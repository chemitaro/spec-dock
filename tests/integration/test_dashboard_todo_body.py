"""Read disposable tasks through the real Dashboard (iss-00783)."""

from __future__ import annotations

from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading
from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.application import todo_common
from spec_dock.runtime.domain.orca_web import OrcaWebSettings
from spec_dock.runtime.domain.todo_record import transition
from spec_dock.runtime.infra.dashboard_server import DashboardServer
from spec_dock.runtime.infra.todo_store import encode
from tests.cli_runtime.test_issue529_dashboard_server import Probe
from tests.cli_runtime.test_issue549_todo import Clock, added, todo
from tests.support import chrome
from tests.support.canonical_writes import WriteWorld
from tests.support.dashboard import NOW
from tests.support.dashboard_site import register, sample, write_snapshot
from tests.unit.application.test_dashboard_todos import put

if TYPE_CHECKING:
    from collections.abc import Iterator

    from spec_dock.runtime.application.dashboard_http import Request, Response

BROWSER = Path(__file__).resolve().parents[1] / "browser" / "todo-body.mjs"
_browser_homes: dict[DashboardServer, str] = {}


def browser_dashboard(state: Path, home: str, monkeypatch: pytest.MonkeyPatch) -> DashboardServer:
    dashboard = DashboardServer(state, port=0, probe=Probe(None))
    # Keep the original HOME out of the environment used by WriteWorld and its CLI subprocesses.
    monkeypatch.setitem(_browser_homes, dashboard, home)
    return dashboard


def files(catalog: Path) -> dict[Path, bytes | None]:
    return {p: p.read_bytes() if p.is_file() else None for p in (catalog / "todos").rglob("*")}


@pytest.fixture
def server(
    request: pytest.FixtureRequest, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Iterator[tuple[WriteWorld, DashboardServer]]:
    home = os.environ["HOME"]
    world = WriteWorld.create(tmp_path, monkeypatch, capsys)
    monkeypatch.setattr(todo_common, "utc_now", Clock())
    state = tmp_path / "dashboard"
    repository = getattr(request, "param", "github.com/example/repo")
    register(state, repository, world.catalog)
    write_snapshot(state, sample(repository))
    dashboard = browser_dashboard(state, home, monkeypatch)
    dashboard.site.now = lambda: NOW
    monkeypatch.setattr(dashboard.site, "orca_web", lambda: OrcaWebSettings(enabled=False))
    dashboard.start()
    try:
        assert dashboard.app
        dashboard.app.now = lambda: NOW
        handle = dashboard.app.handle
        requests: list[Request] = []

        def observe(request: Request) -> Response:
            requests.append(request)
            return handle(request)

        monkeypatch.setattr(dashboard.app, "handle", observe)
        yield world, dashboard
        assert all(r.method == "GET" or r.path.endswith("/seen") for r in requests)
        assert all(not r.query for r in requests if r.path.startswith(("/vendor/", "/ds/", "/assets/", "/todo-body")))
        assert not any(r.header("referer") for r in requests if "material" in r.query)
    finally:
        dashboard.stop()


def browser(dashboard: DashboardServer, scenario: str, data: object) -> None:
    node = shutil.which("node")
    executable = chrome.executable()
    if not node or not Path(executable).is_file() or chrome.node_version(node) < 22:
        pytest.skip("iss-00783 requires Node >=22 and Chrome. Verify on the same SHA before release.")
    subprocess.run(
        [node, str(BROWSER), executable, f"http://127.0.0.1:{dashboard.port}", scenario],
        input=json.dumps(data),
        env=chrome.node_env(_browser_homes[dashboard], os.environ),
        text=True,
        check=True,
        timeout=150,
    )


def test_round_trip(server: tuple[WriteWorld, DashboardServer], tmp_path: Path) -> None:
    world, dashboard = server
    path = tmp_path / "body.txt"
    path.write_bytes("日本語\r\n二行目\r\n\r\n空行 <b> &\r\n".encode())
    inputs = [("--body", "直書き\n記号！\n\n末尾\n"), ("--body-file", str(path))]
    for order in (inputs, inputs[::-1]):
        result = added(world, "--title", "問い", *order[0])
        key = result["todo"]["id"]
        for index, (flag, value) in enumerate(order):
            if index:
                assert todo(world, "update", key, flag, value)[0] == 0
            expected = value if flag == "--body" else path.read_text()
            before = files(world.catalog)
            code, shown = todo(world, "show", key)
            assert code == 0 and shown["data"]["result"]["todo"]["body"] == expected
            assert json.loads((world.catalog / result["path"]).read_bytes())["body"] == expected
            conn = HTTPConnection("127.0.0.1", dashboard.port)
            conn.request("GET", f"/api/v1/r/github.com/example/repo/todos/{key}")
            assert json.loads(conn.getresponse().read())["todo"]["body"] == expected
            conn.close()
            browser(dashboard, "plain", [key, expected, bool(index)])
            assert files(world.catalog) == before


def test_old_todo(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    put(world.catalog, "t-0001", title="<b>題だけ")
    put(world.catalog, "t-0002", action="done")
    before = files(world.catalog)
    browser(dashboard, "old", None)
    assert files(world.catalog) == before


def decision(world: WriteWorld, key: str, body: str, links: list[str] | None = None) -> None:
    put(
        world.catalog,
        key,
        body=body,
        options=[{"key": "b", "text": "案乙"}, {"key": "a", "text": "案甲"}],
        recommendation={"key": "a", "reason": "<b>安全"},
        links=links or [],
    )


def test_decision(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    topics = ["問い", "背景と根拠", "費用と影響", "分析と推奨", "止まる仕事", "期限と担当"]
    for numbered in (False, True):
        parts = [f"{str(i) + '.' if numbered else '##'} {topic}" for i, topic in enumerate(topics, 1)]
        parts[2] += "\n\n   - 甲\n   - 乙"
        decision(world, "t-0002" if numbered else "t-0001", "\n\n".join(parts))
    options = [{"key": "b", "text": "案乙"}, {"key": "a", "text": "案甲"}]
    path = put(world.catalog, "t-0003", options=options, recommendation={"key": "a", "reason": "理由"})
    record = transition(
        json.loads(path.read_bytes()), "done", now="2026-11-04T10:00:00Z", by="human", role=None, choice="b"
    )
    path.write_bytes(encode(record))
    put(world.catalog, "t-0004", options=options)
    before = files(world.catalog)
    browser(dashboard, "decision", topics)
    assert files(world.catalog) == before


def test_components(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    blocks = [f":::{tone} 題{tone}\n文{tone}\n:::" for tone in ("note", "tip", "warning", "danger", "success")]
    blocks.insert(0, "---\ntitle: 前付け\n---\n\n1. 最初\n\n:::summary 番号\n間\n:::\n\n2. 続き")
    blocks.extend([
        ":::summary 要点\n- 一\n- 二\n:::",
        "::::details open 詳細\n:::tip 内側\n~~~\n:::\n~~~\n:::\n::::",
        ":::compare 推奨=乙\n|案|甲|乙|\n|---|---|---|\n|額|1|2|\n:::",
        ":::proscons\n## 良\n速い\n## 悪\n高い\n:::",
        ":::decision 決めたこと 状態=採用 日付=今日\n導入\n## 理由\n安い\n:::",
        ":::steps horizontal\n1. **準備** — 着手\n2. **終了** — 報告\n:::",
        ":::flow\n- **今** — ここ\n- **次** — あと\n:::",
        ":::cards cols=2\n## 甲 {badge=要承認、重要 tone=warning}\n本文\n## 乙\n次\n:::",
        ":::sources\n- 資料\n:::",
        "> **強調** と *斜体* と `コード`",
        ":::unknown\n**変えない**\n:::",
        ":::danger 未閉鎖\n末尾",
    ])
    decision(world, "t-0001", "\n\n".join(blocks))
    browser(dashboard, "components", None)


def test_code_blocks(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    commands = [("Shell", 'cd app\necho "<b>&amp;</b>"'), ("Python", "print(1)"), ("テキスト", "そのまま")]
    fences = [f"```{info}\n{text}\n```" for info, (_, text) in zip(("sh", "python", ""), commands, strict=True)]
    decision(world, "t-0001", "\n\n次を実行します。\n\n".join(fences))
    browser(dashboard, "code", commands)


def test_materials(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    visits: list[tuple[str, str | None]] = []

    class Material(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            visits.append((self.path, self.headers.get("Referer")))
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b'<title>Test material</title><link rel="icon" href="data:,">')

    material = ThreadingHTTPServer(("127.0.0.1", 0), Material)
    good = f"http://127.0.0.1:{material.server_port}/document"
    tailscale = "https://host.example.ts.net/doc"
    bad = [
        "javascript:alert(1)",
        "//example.org",
        "/local",
        "https://a@host.test",
        "https://@host.test",
        "https:///path",
        "https://host.test/&#9;x",
        "https://host.test/\\x",
        "https://host.test/a b",
        "https://host.test/&#x0a;x",
    ]
    body = [
        rf"[費用 \*概算\*]({good})",
        f"[開く]({good})",
        r"[不許可](https://host.test/\(x\))",
        tailscale,
        "www.example.invalid",
        f":::sources\n- [資料 \\*詳細\\*]({good})\n:::",
        f":::cards\n## 例 {{link={good}}}\n文\n:::",
    ]
    body.extend(f'[不許可]({url})\n\n:::cards\n## 例 {{href="{url}"}}\n内容\n:::' for url in bad)
    decision(world, "t-0001", "\n\n".join(body), links=[good, tailscale, *bad])
    with material:
        thread = threading.Thread(target=material.serve_forever)
        thread.start()
        try:
            browser(dashboard, "materials", [good, tailscale])
            assert visits == [("/document", None)]
        finally:
            material.shutdown()
            thread.join()


def test_reference_links(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    # Both spellings resolve to the same href after Markdown unescaping.
    good = "https://host.example.ts.net/(x)"
    bad = r"https://host.example.ts.net/\(x\)"
    blocks = []
    expected: list[list[str | None]] = []
    for form in ("inline", "full", "collapsed", "shortcut"):
        for dest, allowed, angled in [(good, True, False), (bad, False, False), (good, True, True), (bad, False, True)]:
            name = f"{form} {len(expected)}"
            label = rf"{name} \*概算\*" if allowed else f"{name} 禁止"
            tag = f"ref-{len(expected)}" if form == "full" else label
            target = rf'<{dest}> "題 \*注\*"' if angled else dest
            suffix = {"inline": f"({target})", "full": f"[{tag}]", "collapsed": "[]", "shortcut": ""}[form]
            link = f"[{label}]{suffix}"
            blocks.append(link)
            if form != "inline":
                blocks.append(f"[{tag}]: {target}")
            expected.append([label.replace("\\", "") if allowed else link, good if allowed else None])

    blocks.extend([
        f"> [引用][first]\n>\n> [first]: {good}\n> [first]: {bad}",
        f"[先に禁止][blocked]\n\n[blocked]: {bad}\n[blocked]: {good}",
        f":::sources\n- [資料][blocked]\n- [禁止][first]\n\n[blocked]: {good}\n[first]: {bad}\n:::",
    ])
    expected.extend([["引用", good], ["[先に禁止][blocked]", None], ["資料", good], ["[禁止][first]", None]])
    decision(world, "t-0001", "\n\n".join(blocks))
    browser(dashboard, "references", expected)


def diagram(source: str, lang: str = "plantuml id=seq") -> str:
    return f"```{lang}\n@startuml\n{source}\n@enduml\n```"


def test_only_prohibited_diagrams(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    blocks = [diagram("A -> B: metadata: data:x"), diagram("A -> B: <<include>>\n!include x", "puml")]
    decision(world, "t-0001", "\n\n".join(blocks))
    before = files(world.catalog)
    browser(dashboard, "denied", blocks)
    assert files(world.catalog) == before


def test_diagrams(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    labels = [*LABELS, " ".join(LABELS)]
    examples = [
        diagram("Alice -> Bob: " + labels[0]),
        diagram("Alice -> Bob: metadata: data:x"),
        diagram("not a valid diagram here"),
        *(diagram("Alice -> Bob: " + label, "puml") for label in labels[1:]),
    ]
    blocks = [
        "前の文",
        diagram("Alice -> Bob: Hello! 50% 完了"),
        diagram("Alice -> Bob: 50% off (today only)"),
        diagram("Alice -> Bob: % date()"),
        diagram("Alice -> Bob: %date()"),
        diagram('Alice -> Bob: %load_json("x")'),
        diagram("not a valid diagram here"),
        diagram("!include local.puml"),
        diagram("Alice -> Bob: <img:https://example.invalid/x>"),
        diagram("Alice -> Bob: [[https://example.invalid/x]]"),
        diagram("[Client] --> [Server]", "puml"),
        *examples,
        "後の文",
        "```plantuml id=open\nAlice -> Bob: 未閉鎖",
    ]
    decision(world, "t-0001", "\n\n".join(blocks))
    before = files(world.catalog)
    browser(dashboard, "diagrams", [examples, [labels[0], None, None, *labels[1:]]])
    assert files(world.catalog) == before


LABELS = ["<<include>>", "metadata: ok", "x@endnote", "語 ! 語", "word ! word"]


def test_diagram_filter(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    allowed = [
        *(
            "Alice -> Bob: " + label
            for label in [
                *LABELS,
                " ".join(LABELS),
                "metadata: ok 語 ! メール",
                "確認 ! データ <<include>>",
                "50% off (today only)",
                "75% savings (US)",
                "% date()",
                "Hello! 50% 完了",
            ]
        ),
        "\tOrder_2-->Auth9:\tmetadata: metadata: A@startnote x@endnote 語 ! word ! 次",
        "Alice -> Bob: Done! Exit now",
        "Alice -> Bob: Warning! If it fails, retry",
        "note right of Alice: Saved! Return to menu",
        "title Hello! Log in",
        "(Login) ..> (Auth) : <<include>>",
        "A -> B: <<include>> <<include>>\nB --> A: word ! reply",
    ]
    blocked = [
        *(
            "Alice -> Bob:" + command
            for command in [
                "!include_once x",
                "!InClUdEuRl x",
                "!define X",
                "! if x",
                "!foreach x",
                "!function f",
                "ok:!pragma x",
                "x!includeurl y",
                "x!define X",
                "Done ! Exit now",
            ]
        ),
        *(
            "Alice -> Bob: metadata: " + label
            for label in [
                "!include x",
                "!InClUdEuRl x",
                "!include_once x",
                "!import x",
                "!define X",
                "語 ! include x",
                "word ! DEFINE x",
                "word ! pragma x",
                "word ! theme x",
                "%date ()",
                "%load_json(x)",
                "%load_yaml (x)",
                "<<include>>include",
                "import",
                "url",
                "sprite",
                "load_json",
                "load_yaml",
                "[[x]]",
                "<img:x>",
                "<image x>",
                "<svg>",
                "<a href=x>",
                "http:x",
                "HTTPS:x",
                "ftp:x",
                "file:x",
                "data:x",
                "javascript:x",
                "jar:x",
                "custom://x",
                r"\\host",
                "x@endnote @startgantt",
                "x@endnote @endnote",
                "x@endnote-data:x",
                "word ! word_name",
                "word ! $x",
                "x'comment",
                "x\\",
                '"x"',
                "x\x01",
                "x\u2028y",
                "x\u2029y",
            ]
        ),
        "A -> B: <<include>>\r\n\t!DeFiNe X",
        "\t! anything",
        "@startmindmap",
        "@endgantt",
        "A -> B: metadata: ok\ninclude",
        "A -> B: word !\nword",
        "A -> (B): metadata:",
        "A <- B: metadata:",
        "include -> B: metadata:",
        "A -> B: <<include>>\n!include_once local",
    ]
    cases = [(source, denied) for denied, rows in [(False, allowed), (True, blocked)] for source in rows]
    blocks = [diagram(source, lang) for lang in ("plantuml", "puml") for source, _ in cases]
    decision(world, "t-0001", "\n\n".join(blocks))
    before = files(world.catalog)
    browser(dashboard, "filter", cases * 2)
    assert files(world.catalog) == before


LONG_REPO = "github.com/example/" + "w" * 80


@pytest.mark.parametrize("server", [LONG_REPO], indirect=True)
def test_narrow_detail(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    long = "a" * 180
    body = "\n\n".join([
        "https://example.test/" + long,
        "|甲|乙|\n|---|---|\n|" + long + "|2|",
        "~~~\n" + long + "\n~~~",
        f":::cards\n## 甲 {{badge={long}}}\n本文\n:::",
        f":::decision 決めたこと 状態={long}\n導入\n## 理由\n詳細\n:::",
        diagram("Alice -> Bob: " + long),
        "末尾",
    ])
    put(
        world.catalog,
        "t-0001",
        body=body,
        status="done",
        options=[{"key": long, "text": long}],
        recommendation={"key": long, "reason": long},
        resolution={
            "at": "2026-11-04T11:00:00Z",
            "by": "human",
            "role": None,
            "choice": long,
            "note": None,
            "record": None,
        },
        links=["https://example.test/" + long],
    )
    browser(dashboard, "narrow", [LONG_REPO, long])


def test_wide_layout(server: tuple[WriteWorld, DashboardServer]) -> None:
    """iss-00842 T-01 and T-02: wide parts use the reading column; text keeps its measure."""
    world, dashboard = server
    long = "x" * 400
    paragraph = "長い段落の文です。" * 80
    body = "\n\n".join([
        paragraph,
        ":::cards cols=3\n## 甲\n本文\n## 乙\n本文\n## 丙\n本文\n:::",
        ":::compare 推奨=乙\n|観点|甲|乙|\n|---|---|---|\n|費用|高い|安い|\n:::",
        "|列|内容|\n|---|---|\n|長い|" + long + "|",
        "~~~\n" + long + "\n~~~",
        diagram("Alice -> Bob: " + "y" * 300),
        "- 項目一\n- 項目二",
        paragraph + "末尾",
    ])
    decision(world, "t-0001", body)
    before = files(world.catalog)
    browser(dashboard, "layout", None)
    assert files(world.catalog) == before


def test_shipped_component_examples(server: tuple[WriteWorld, DashboardServer]) -> None:
    """iss-00842 T-03: every minimal example copied from the shipped todo.md renders as its component."""
    from tests.unit.infra.test_issue842_todo_components_doc import examples

    world, dashboard = server
    block = examples((Path(__file__).resolve().parents[2] / "src/spec_dock/assets/spec_dock/docs/todo.md").read_text())
    decision(world, "t-0001", block + "\n:::callout 使えない\n原文\n:::\n\n末尾")
    before = files(world.catalog)
    browser(dashboard, "shipped", None)
    assert files(world.catalog) == before


def test_diagram_recovery(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    cases = [
        "ok",
        "broken",
        "diagnostic",
        "timeout",
        "callback",
        "throw",
        "invisible",
        "onload",
        "onerror",
        "script",
        "href",
        "ok",
    ]
    decision(world, "t-0001", "\n\n".join(diagram(case) for case in cases))
    before = files(world.catalog)
    browser(dashboard, "recovery", cases)
    assert files(world.catalog) == before


def test_untrusted_body(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    body = """<script>window.ran=true</script>

<img src="https://example.invalid/auto" onerror="window.ran=true">

:::note "題" onclick="window.ran=true"
<iframe src="/api/v1/todos"></iframe>
:::

:::cards cols="4 onclick=bad"
## 安全 {href="javascript:alert(1)"}
![画像](https://example.invalid/bad)
:::
"""
    decision(world, "t-0001", body)
    before = files(world.catalog)
    for embedded in (False, True):
        browser(dashboard, "untrusted", embedded)
    assert files(world.catalog) == before


def test_missing_parts(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    source = "残る文\n\n" + diagram("A -> B") + "\n\n" + diagram("B -> C")
    decision(world, "t-0001", source)
    before = files(world.catalog)
    browser(dashboard, "missing", source)
    assert files(world.catalog) == before


def test_legacy_records(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    directory = world.catalog / "todos" / "2026-11"
    directory.mkdir(parents=True, exist_ok=True)
    for name in ["human-minimal", "agent-checklist", "done-with-choice"]:
        raw = (BROWSER.parents[1] / "fixtures" / "todo" / "valid" / f"{name}.json").read_bytes()
        key = json.loads(raw)["id"]
        (directory / f"{key}.json").write_bytes(raw)
    before = files(world.catalog)
    browser(dashboard, "legacy", None)
    assert files(world.catalog) == before


def test_turn_list(server: tuple[WriteWorld, DashboardServer]) -> None:
    world, dashboard = server
    for i in range(1, 12):
        due = {1: "2026-11-03T20:00:00Z", 2: "2026-11-04T11:00:00Z", 3: "2026-11-04T18:00:00Z"}
        blocks = [f"iss-{i:05d}"] if i <= 4 else []
        if i == 2:
            blocks.append("iss-00005")
        path = put(
            world.catalog,
            f"t-{i:04d}",
            title="方針を決める" if i != 6 else "長い題" + "x" * 197,
            due=due.get(i, "2026-11-04T11:00:00Z" if i > 6 else "2026-11-20T00:00:00Z"),
            scopes={"blocks": blocks, "related": []},
            tags=["demo"] if i == 1 else [],
            options=[{"key": "a", "text": "案甲"}, {"key": "b", "text": "案乙"}] if i == 1 else [],
            recommendation={"key": "b", "reason": "理由非表示"} if i == 1 else None,
        )
        if i > 6:
            record = json.loads(path.read_bytes())
            for index, action in enumerate(["answer", "collect" if i >= 9 else "answer"]):
                record = transition(
                    record, action, now=f"2026-11-04T10:0{index}:00Z", by="human", role=None, note="回答非表示"
                )
            if i >= 10:
                record = transition(
                    record,
                    "done" if i == 10 else "cancel",
                    now="2026-11-04T10:03:00Z",
                    by="agent",
                    role=None,
                    note="確認済み",
                    expect_collection=record["history"][-1]["collection_id"],
                )
            path.write_bytes(encode(record))
    before = files(world.catalog)
    browser(dashboard, "turns", None)
    assert files(world.catalog) == before


def test_next_unanswered(server: tuple[WriteWorld, DashboardServer], tmp_path: Path) -> None:
    world, dashboard = server
    other = tmp_path / "other" / "spec-dock" / ".canonical"
    register(dashboard.state_root, "github.com/example/second", other)
    write_snapshot(dashboard.state_root, sample("github.com/example/second"))
    put(world.catalog, "t-0001", title="最初", tags=["nav"], due="2026-11-03T10:00:00Z")
    put(world.catalog, "t-0002", title="別タグ", tags=["single"])
    put(other, "t-0001", title="次の同じID", tags=["nav"])
    before = files(world.catalog), files(other)
    browser(dashboard, "next", None)
    assert before == (files(world.catalog), files(other))


def test_partial_todo_list(server: tuple[WriteWorld, DashboardServer], tmp_path: Path) -> None:
    world, dashboard = server
    other = tmp_path / "other" / "spec-dock" / ".canonical"
    register(dashboard.state_root, "github.com/example/second", other)
    write_snapshot(dashboard.state_root, sample("github.com/example/second"))
    (other / "todos").write_text("not a directory")
    put(world.catalog, "t-0001", due="2026-11-03T10:00:00Z")
    put(world.catalog, "t-0002")
    put(world.catalog, "t-0003").write_text("[]")
    before = files(world.catalog), files(other)
    browser(dashboard, "partial", None)
    assert before == (files(world.catalog), files(other))
