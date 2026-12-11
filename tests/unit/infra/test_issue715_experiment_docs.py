from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src/spec_dock/assets"
CANONICAL = ASSETS / "spec_dock/docs/canonical.md"
SKILL = ASSETS / "install_root/.agents/skills/spec-dock/SKILL.md"
# 基準 a7d90989（v0.9.14）で配った版。既存の導入先の installation update が通るよう known_old_sha256 に残す。
BEFORE_ISS_00715 = {
    "spec-dock/docs/canonical.md": "603ee725ddde137e2b5a4facf2a8670f7f7046cdda6a73161bf2e8ad7d9a08ef",
    ".agents/skills/spec-dock/SKILL.md": "c7e4fdb1f6bfd4d66a0586c19b35dce3abd46723b5742ba0401ae2c182bd3235",
}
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
    for phrase in (
        *CODES,
        "`spec-dock/.agent/experiment.json`",
        "`experiment_id`",
        "`base`",
        "`sidecar`",
        "統括に返す",
        "`help`",
    ):
        assert phrase in rules, phrase


def test_the_inventory_accepts_the_previously_shipped_versions() -> None:
    entries = {e["path"]: e for e in json.loads((ASSETS / "static-inventory.json").read_text())["files"]}
    for path, source in ((".agents/skills/spec-dock/SKILL.md", SKILL), ("spec-dock/docs/canonical.md", CANONICAL)):
        entry = entries[path]
        assert entry["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
        assert len(entry["known_old_sha256"]) == len(set(entry["known_old_sha256"]))
        assert entry["sha256"] not in entry["known_old_sha256"]
        assert BEFORE_ISS_00715[path] in entry["known_old_sha256"], path
