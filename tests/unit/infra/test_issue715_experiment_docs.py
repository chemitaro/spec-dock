from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src/spec_dock/assets"
CANONICAL = ASSETS / "spec_dock/docs/canonical.md"
SKILL = ASSETS / "install_root/.agents/skills/spec-dock/SKILL.md"
CODES = ("`CANONICAL_EXPERIMENT_CHECKOUT`", "`CANONICAL_EXPERIMENT_PROTECTED`")


def _section(text: str, heading: str) -> str:
    start = text.index(heading + "\n")
    end = text.find("\n## ", start + len(heading))
    return text[start:] if end == -1 else text[start:end]


def test_canonical_md_explains_the_experiment_worktree() -> None:
    section = _section(CANONICAL.read_text(encoding="utf-8"), "## 実験のworktree")
    for phrase in (
        *CODES,
        "`spec-dock/.agent/experiment.json`",
        "`experiment_id`",
        "`base`",
        "`sidecar`",
        "統括に返す",
        "`help`",
        "`spec-dock canonical link`",
        "`worktree remove`",
        "`canonical status`",
        "`workspace doctor`",
        "`worktree list`",
        "`worktree show`",
    ):
        assert phrase in section, phrase


def test_skill_says_the_experiment_errors_are_not_link_anomalies() -> None:
    rules = _section(SKILL.read_text(encoding="utf-8"), "## 仕様の扱い")
    for phrase in (*CODES, "`spec-dock/.agent/experiment.json`", "統括に返す", "`help`"):
        assert phrase in rules, phrase
