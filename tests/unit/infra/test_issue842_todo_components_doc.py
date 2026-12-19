"""The shipped body components guide matches the Dashboard renderer (iss-00842 D-02; T-03).

The list and the copyable minimal examples live only in todo.md. The renderer's own names are read from
body.js so the guide cannot advertise a component the detail would show as raw text.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from tests.unit.infra.test_issue785_todo_answer_docs import ASSETS, EXAMPLE_HEADING, SKILL, TODO

if TYPE_CHECKING:
    from pathlib import Path

LIST_HEADING = "### 本文で使える部品"
BODY_JS = ASSETS / "dashboard/views/todos/body.js"


def renderer_names() -> list[str]:
    source = BODY_JS.read_text(encoding="utf-8")
    tones = re.search(r"const tones = new Map\(\s*Object\.entries\(\{(.*?)\}\)", source, re.S)
    assert tones
    names = re.findall(r"(\w+): \"", tones.group(1))
    names += ["details"]
    for group in re.findall(r"if \(!?\[((?:\"\w+\", )+\"\w+\")\]\.includes\(kind\)\)", source):
        names += re.findall(r"\"(\w+)\"", group)
    return names


def section(text: str) -> str:
    return text[text.index(LIST_HEADING) : text.index(EXAMPLE_HEADING)]


def examples(text: str) -> str:
    [block] = re.findall(r"^````markdown\n(.*?)^````\n", section(text), re.M | re.S)
    return block


def closed_top_level(block: str) -> list[str]:
    """Top-level components that close at their own depth, scanned like body.js (code fences skipped)."""
    names: list[str] = []
    stack: list[tuple[str, str]] = []
    fence = None
    for line in block.split("\n"):
        code = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if fence:
            if code and code.group(1)[0] == fence[0] and len(code.group(1)) >= len(fence):
                fence = None
            continue
        if code:
            fence = code.group(1)
        elif opened := re.fullmatch(r"(:{3,})([a-z][\w-]*)(?:\s+.*)?", line):
            stack.append((opened.group(1), opened.group(2)))
        elif (closed := re.fullmatch(r"(:{3,})\s*", line)) and stack and closed.group(1) == stack[-1][0]:
            _, name = stack.pop()
            if not stack:
                names.append(name)
    return names


def guide_problems(text: str) -> list[str]:
    if LIST_HEADING not in text:
        return ["no component list"]
    part, block = section(text), examples(text)
    rows = re.findall(r"^\| (`[^|]+`) \| [^|]+ \| [^|]+ \|$", part, re.M)
    listed = [name for cell in rows for name in re.findall(r"`(\w+)`", cell)]
    problems: list[str] = []
    expected = renderer_names()
    if sorted(listed) != sorted(expected):
        problems.append(f"table lists {listed}, renderer has {expected}")
    closed = closed_top_level(block)
    for name in expected:
        if closed.count(name) != 1:
            problems.append(f"no closed minimal example for {name}")
    if re.search(r"^:::callout", block, re.M):
        problems.append(":::callout presented as valid")
    if "`:::callout`" not in part or "原文のまま" not in part:
        problems.append("unsupported names are not described as raw text")
    if not re.search(r"^```plantuml\n@startuml\n.*?^@enduml\n```$", block, re.M | re.S):
        problems.append("no PlantUML fence example")
    for word in ("同じ数の `:` だけの行で閉じます", "外側の `:` を増やします", "秘密の値は書きません"):
        if word not in part:
            problems.append(f"missing rule: {word}")
    if "~~~markdown" in part:
        problems.append("the first ~~~markdown block is reserved for the decide example")
    return problems


def test_renderer_names_are_the_supported_components() -> None:
    assert sorted(renderer_names()) == sorted([
        "note",
        "tip",
        "warning",
        "danger",
        "success",
        "details",
        "decision",
        "cards",
        "proscons",
        "compare",
        "summary",
        "steps",
        "flow",
        "sources",
    ])


def test_guide_checker_catches_broken_guides() -> None:
    good = TODO.read_text(encoding="utf-8")
    assert guide_problems(good) == []
    broken = {
        "missing": good.replace(LIST_HEADING, "### 部品"),
        "row": good.replace("| `sources` | 出典 | 中にリスト1個 |\n", ""),
        "example": good.replace(":::flow\n", ":::flows\n", 1),
        "callout": good.replace(":::note 補足\n", ":::callout 補足\n", 1),
        "close": good.replace(":::tip ヒント\n読む順を書く。\n:::\n", ":::tip ヒント\n読む順を書く。\n::::\n", 1),
        "plantuml": good.replace("```plantuml\n@startuml\n監視", "```text\n@startuml\n監視", 1),
    }
    for name, text in broken.items():
        assert guide_problems(text), name


def test_todo_md_lists_every_renderer_component_with_a_minimal_example() -> None:
    text = TODO.read_text(encoding="utf-8")
    assert guide_problems(text) == []
    assert text.index(LIST_HEADING) < text.index(EXAMPLE_HEADING) < text.index("~~~markdown")


def test_the_list_lives_only_in_todo_md_and_the_skill_points_to_it() -> None:
    skill = SKILL.read_text(encoding="utf-8")
    assert LIST_HEADING not in skill and "````markdown" not in skill
    assert "`spec-dock/docs/todo.md` の「本文で使える部品」" in skill


@pytest.mark.parametrize("path", [TODO, SKILL], ids=["todo.md", "SKILL.md"])
def test_the_decide_example_uses_summary_and_compare(path: Path) -> None:
    from tests.unit.infra.test_issue785_todo_answer_docs import body_of, example

    body = body_of(example(path.read_text(encoding="utf-8")))
    first = body[body.index("## 1. ") : body.index("## 2. ")]
    third = body[body.index("## 3. ") : body.index("## 4. ")]
    assert re.search(r"^:::summary .+\n(?:- .+\n)+:::$", first, re.M)
    assert re.search(r"^:::compare\n\|.*\|\n\|(?:---\|)+\n(?:\|.*\|\n){2,}:::$", third, re.M)
    assert ":::decision" not in body


@pytest.mark.parametrize("leaf", ["add", "update"])
def test_todo_help_has_no_body_format_guide(leaf: str, capsys: pytest.CaptureFixture[str]) -> None:
    from spec_dock.cli import main

    assert main(["todo", leaf, "--help"]) == 0
    text = capsys.readouterr().out
    for word in (":::", "plantuml", "PlantUML", "Markdown", "callout"):
        assert word not in text, word
