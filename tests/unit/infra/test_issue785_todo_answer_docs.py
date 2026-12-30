"""Shipped answer and collection guidance for human tasks (iss-00785 D-01, D-02; T-01, T-02).

Each checker returns the problems it finds, so every rule is first shown to catch a broken copy
before it is applied to the shipped documents.
"""

from __future__ import annotations

from pathlib import Path
import re
import shlex

import pytest

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src/spec_dock/assets"
DOCS = ASSETS / "spec_dock/docs"
TODO = DOCS / "todo.md"
SKILL = ASSETS / "install_root/.agents/skills/spec-dock/SKILL.md"
REFERENCE = DOCS / "reference_cli.md"
GUIDE = DOCS / "cli-redesign-guide.html"
MIGRATION = DOCS / "migration.md"

EXAMPLE_HEADING = "### 判断の依頼の例（decide）"
SIX = (
    "## 1. 決めること",
    "## 2. 背景・事実・出典",
    "## 3. 各案の費用・危険・戻しやすさ・仕事への影響",
    "## 4. 分析と推奨の理由",
    "## 5. 止まる仕事・続ける仕事",
    "## 6. 期限と回答後の担当・行動",
)
VARIABLES = ("BODY_FILE", "DUE", "SCOPE")


def example(text: str) -> str:
    """The shared example: from its heading to the sentence after the command."""
    start = text.index(EXAMPLE_HEADING)
    end = text.index("親 ID で回収と完了をします。", start)
    return text[start : end + len("親 ID で回収と完了をします。")]


def body_of(block: str) -> str:
    [body] = re.findall(r"^~~~markdown\n(.*?)^~~~\n", block, re.M | re.S)
    return body


def command_of(block: str) -> tuple[dict[str, str], list[str]]:
    [script] = re.findall(r"^```sh\n(.*?)^```\n", block, re.M | re.S)
    assignments: dict[str, str] = {}
    lines: list[str] = []
    for line in script.replace("\\\n", " ").splitlines():
        words = shlex.split(line, comments=True)
        if len(words) == 1 and re.fullmatch(r"[A-Z_]+=.+", words[0]):
            name, _, value = words[0].partition("=")
            assignments[name] = value
        elif words:
            lines.append(line)
    [command] = lines
    return assignments, shlex.split(command, comments=True)


def options(argv: list[str]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for index, word in enumerate(argv):
        if word.startswith("--") and word != "--json":
            found.setdefault(word, []).append(argv[index + 1])
    return found


def example_problems(block: str) -> list[str]:
    problems: list[str] = []
    body = body_of(block)
    positions = [body.find(heading + "\n") for heading in SIX]
    if -1 in positions or positions != sorted(positions):
        problems.append("six headings out of order or missing")
    if not re.search(r"^\|.*\|\n\|(?:---\|)+\n(?:\|.*\|\n){2,}", body, re.M):
        problems.append("no table with two options")
    diagrams = re.findall(r"^```plantuml\n(.*?)^```\n", body, re.M | re.S)
    if len(diagrams) != 2 or not all(d.startswith("@startuml\n") and d.endswith("@enduml\n") for d in diagrams):
        problems.append("two PlantUML diagrams expected")
    elif not ("participant" in diagrams[0] and "->" in diagrams[0] and "component" in diagrams[1]):
        problems.append("a sequence and a component diagram expected")
    if not re.search(r"\]\(https://[^)\s]+\)", body):
        problems.append("no absolute HTTPS link to the long material")
    variables, argv = command_of(block)
    if argv[:3] != ["spec-dock", "todo", "add"] or argv[-1] != "--json":
        problems.append("not a todo add command")
    given = options(argv)
    for flag, value in (("--by", "agent"), ("--role", "coordinator"), ("--kind", "decide")):
        if given.get(flag) != [value]:
            problems.append(f"{flag} must be {value}")
    for flag in ("--title", "--body-file", "--recommend", "--reason", "--due", "--effort", "--blocks", "--reply-to"):
        if len(given.get(flag, [])) != 1:
            problems.append(f"{flag} once")
    keys = [value.partition("=")[0] for value in given.get("--option", [])]
    if len(keys) != 2 or len(set(keys)) != 2:
        problems.append("two options with distinct keys")
    if given.get("--recommend", [""])[0] not in keys:
        problems.append("recommendation is not an option")
    if set(variables) != set(VARIABLES):
        problems.append("only BODY_FILE, DUE and SCOPE are replaced")
    if (given.get("--body-file"), given.get("--due"), given.get("--blocks")) != (
        ["$BODY_FILE"],
        ["$DUE"],
        ["$SCOPE"],
    ):
        problems.append("variables are not used where the text says")
    recommended = given.get("--recommend", [""])[0]
    if f"{recommended} を勧める" not in body:
        problems.append("body recommends another option")
    if variables.get("SCOPE", "?") not in body:
        problems.append("stopped Scope differs from the body")
    for value in given.get("--option", []):
        key, _, text = value.partition("=")
        if not re.search(rf"^\| {re.escape(key)} ", body, re.M) or text not in block:
            problems.append(f"option {key} is not in the table")
    if given.get("--reply-to") != ["bot:Example Team"] or "Dashboard" not in body or "data.result.todo.id" not in block:
        problems.append("give one machine target and put Dashboard instructions in the body")
    return problems


def test_example_checker_catches_broken_examples() -> None:
    good = example(TODO.read_text(encoding="utf-8"))
    assert example_problems(good) == []
    broken = {
        "order": good.replace(SIX[3] + "\n", "## 4. 分析\n"),
        "table": good.replace("|---|---|---|---|---|\n", ""),
        "diagram": good.replace("component 監視\n", "", 1).replace(
            "```plantuml\n@startuml\ncomponent", "```text\n@startuml\ncomponent"
        ),
        "link": good.replace("(https://example.com/notify/comparison)", "(notify/comparison)"),
        "recommend": good.replace("--recommend a", "--recommend c"),
        "keys": good.replace("--option b=", "--option a="),
        "variable": good.replace('--blocks "$SCOPE"', "--blocks iss-00042"),
        "kind": good.replace("--kind decide", "--kind check"),
        "reply": good.replace('"bot:Example Team"', '"この画面で回答"'),
        "instructions": good.replace("Dashboard", "会話"),
    }
    for name, text in broken.items():
        assert example_problems(text), name


@pytest.mark.parametrize("path", [TODO, SKILL], ids=["todo.md", "SKILL.md"])
def test_both_shipped_documents_carry_the_same_valid_example(path: Path) -> None:
    block = example(path.read_text(encoding="utf-8"))
    assert example_problems(block) == []
    assert block == example(TODO.read_text(encoding="utf-8"))


def test_post_save_command_guidance(installed_static_consumer: Path) -> None:
    import json

    docs = installed_static_consumer / "spec-dock/docs"
    guide = (docs / "todo.md").read_text()
    reference = (docs / "reference_cli.md").read_text()
    config = next(
        line for line in guide.splitlines() if line.startswith('{"schema":"specdock.config/v1","todo_notification"')
    )
    assert json.loads(config)["todo_notification"] == {"command": "/absolute/path/to/notify"}
    for text in (guide, reference):
        for term in ("bot:Example Team", "TODO_REPLY_TARGET_INVALID", "todo_notification", "command_timeout"):
            assert term in text
    for term in (
        "specdock.todo-event/v1",
        "answer_appended",
        "history_index",
        "occurred_at",
        "reply_target_problem",
        "command_accepted",
        "command_failed",
    ):
        assert term in reference


COMMON_NOTES = (
    ("単独の詳細", "single detail page"),
    ("本人の認証はありません", "no personal authentication"),
    ("ACL", "reach only the person"),
    ("旧版の CLI では読めません", "old readers"),
    ("全部の端末の CLI と Dashboard", "update every machine"),
    ("起動し直します", "restart"),
    ("訂正前の文も同じリポジトリの公開範囲", "sync and visibility"),
    ("秘密の値を書きません", "no secrets"),
    ("選択肢の札は入力の補助", "choices assist input"),
    ("回収の後は追記", "append after collection"),
    ("種類（`decide` 以外も）と登録者（人もエージェントも）", "every kind and registrant"),
    ("束（`checklist`）は親で答え", "bundles answer at the parent"),
    ("埋め込み（`?embed=1` や枠の中）の画面は見るだけ", "embedded view is read only"),
)


def note_problems(text: str) -> list[str]:
    return [name for word, name in COMMON_NOTES if word not in text]


@pytest.mark.parametrize("path", [TODO, SKILL], ids=["todo.md", "SKILL.md"])
def test_answer_preconditions_and_human_rules_are_shipped(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert note_problems(text) == []
    assert note_problems(text.replace("ACL", "設定")) == ["reach only the person"]


STEPS = (
    "spec-dock todo list --status answered --all-repositories --json",
    "spec-dock todo list --status open --all-repositories --json",
    "`counts.answered` は絞り込み前",
    "空の一覧だけで判断しません",
    "spec-dock todo list --status answered --json",
    "spec-dock todo list --status open --json",
    "登録済みの作業先では",
    "spec-dock todo show REF --json",
    "spec-dock todo show ID --json",
    "登録簿にない作業先では `REF` を使わず",
    "spec-dock todo collect ID --expect-revision HEX --json",
    "`todo.history[derived.answer_index].note`",
    "`derived.collection_id`",
    "回収待ちを先にします",
    "回収 ID だけを差し替えず",
    "spec-dock todo done ID --by agent --expect-collection UUID --record PATH --json",
    "`--choice` を推し量りません",
    "spec-dock todo cancel ID --reason TEXT --expect-collection UUID",
    "`TODO_ANSWER_STALE`",
    "`TODO_ANSWER_STATE`",
    "再送しません",
    "`TODO_CONFLICT_COPY`",
    "検査が通るまで反映と完了を止めます",
)


def procedure(text: str) -> str:
    start = text.index("### 担当の回収と完了")
    following = re.compile(r"\n##+ ").search(text, start + 1)
    return text[start : following.start() if following else len(text)]


def step_problems(section: str) -> list[str]:
    positions = [section.find(step) for step in STEPS]
    missing = [step for step, at in zip(STEPS, positions, strict=True) if at < 0]
    if missing:
        return missing
    return [] if positions == sorted(positions) else ["out of order"]


def test_step_checker_catches_a_reordered_procedure() -> None:
    section = procedure(TODO.read_text(encoding="utf-8"))
    assert step_problems(section) == []
    lines = section.splitlines()
    first = next(i for i, line in enumerate(lines) if line.startswith("1. "))
    fifth = next(i for i, line in enumerate(lines) if line.startswith("5. "))
    lines[first], lines[fifth] = lines[fifth], lines[first]
    assert step_problems("\n".join(lines)) == ["out of order"]
    assert step_problems(section.replace("--expect-revision HEX ", "")) != []


@pytest.mark.parametrize("path", [TODO, SKILL], ids=["todo.md", "SKILL.md"])
def test_collection_procedure_is_ordered_and_separate_from_the_plain_close(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    section = procedure(text)
    assert step_problems(section) == []
    assert "画面の回答歴がない親" in section and "回収 ID を付けません" in section
    plain = "画面の回答歴がない親"
    assert text.index(plain) < text.index("### 担当の回収と完了")


def test_skill_and_todo_md_share_the_whole_answer_guidance() -> None:
    def guidance(text: str) -> str:
        start = text.index("### 答えてもらう前に")
        return text[start : text.index("### 担当の回収と完了", start)]

    assert guidance(SKILL.read_text(encoding="utf-8")) == guidance(TODO.read_text(encoding="utf-8"))
    todo_steps = procedure(TODO.read_text(encoding="utf-8"))
    skill_steps = procedure(SKILL.read_text(encoding="utf-8"))
    assert skill_steps == todo_steps.replace("上の使い方の", "上の「閉じる」の")

    def reask(text: str) -> str:
        return text.split("### 聞き直す", 1)[1].split("\n##", 1)[0].strip()

    instructions = reask(TODO.read_text(encoding="utf-8"))
    assert instructions == reask(SKILL.read_text(encoding="utf-8"))
    for term in (
        "todo reask",
        "--expect-collection UUID",
        "--question",
        "--expect-revision HEX",
        "reasked",
        "--dry-run",
        "旧版での書き込みは再開せず",
        "記録に異常",
    ):
        assert term in instructions
    reference = REFERENCE.read_text(encoding="utf-8")
    assert "`reasked: true`" in reference and "`TODO_REASK_CLOSED`" in reference
    assert (
        reference_rows()["todo reask"][0]
        == "`ID --expect-collection UUID --question TEXT [--title TEXT] [--body-file PATH] [--option KEY=TEXT] [--recommend KEY --reason TEXT] [--expect-revision HEX]`"
    )


def reference_rows() -> dict[str, tuple[str, str]]:
    rows: dict[str, tuple[str, str]] = {}
    for line in REFERENCE.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.split(" | ")]
        if len(cells) >= 5 and re.fullmatch(r"\| C\d+", cells[0]):
            rows[cells[1].strip("`")] = (cells[2], cells[3])
    return rows


@pytest.mark.parametrize("path", [TODO, SKILL], ids=["todo.md", "SKILL.md"])
def test_every_documented_todo_flag_exists_in_the_cli_reference(path: Path) -> None:
    rows = reference_rows()
    section = path.read_text(encoding="utf-8")
    section = section[section.index("### 答えてもらう前に") :]
    commands = re.findall(r"spec-dock (todo [a-z]+)((?: [^`\n]*)?)", section)
    assert len(commands) >= 8
    for leaf, rest in commands:
        signature = rows[leaf][0]
        for flag in re.findall(r"--[a-z-]+", rest):
            assert flag == "--json" or flag in signature, (leaf, flag)


def test_dashboard_is_no_longer_described_as_view_only() -> None:
    reference = REFERENCE.read_text(encoding="utf-8")
    serve = reference_rows()["dashboard serve"][1]
    assert "見るだけで配ります" not in serve and "送った回答" in serve
    assert "回答の口`POST /api/v1/r/<host>/<owner>/<name>/todos/<親ID>/answer`" in reference
    assert "`TODO_ANSWER_STALE`" in reference
    assert "`derived.answer_state`が`collected`" in reference_rows()["todo list"][1]
    assert "--expect-collection UUID" in reference_rows()["todo collect"][1]
    guide = GUIDE.read_text(encoding="utf-8")
    [row] = re.findall(r"<tr><td>C55</td>.*?</tr>", guide)
    assert "見るだけで配ります" not in row and "送った回答" in row
    migration = MIGRATION.read_text(encoding="utf-8")
    after = migration[migration.index("### 版を切り替える前に") :]
    assert "#529" in after and "#554" in after and "todo.md#本人に答えてもらう" in after
