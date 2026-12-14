"""iss-00717 S-05: the shipped guide tells the coordinator how to compare, decide, review and adopt an experiment."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src/spec_dock/assets"
DOCS = ASSETS / "spec_dock/docs"
# iss-00716 マージ後（3a730c5b0）に配った版。既存の導入先の installation update が通るよう known_old_sha256 に残す。
BEFORE_ISS_00717 = {
    "spec-dock/docs/README.md": "58319a92bb42a56d36307992303b75c3488204a801a7a387e4569e621f87c88f",
    "spec-dock/docs/canonical.md": "8badb6edd8b1d5e14eb1eb77dd300a5406cf0e948ea735efa960faad2e82bd13",
    "spec-dock/docs/cli-redesign-guide.html": "e9e510f440ce41fa8e749adfef0d27cfd9734570dca9d85b3121603bb17c5351",
    "spec-dock/docs/reference_cli.md": "ba58a0907f4a01bb78a79c6612d780856bc7666011d9fceb79dddd587a606276",
}


def _section(text: str, heading: str) -> str:
    start = text.index(heading + "\n")
    level = heading.split(" ", 1)[0]
    ends = [i for i in (text.find(f"\n{h} ", start + len(heading)) for h in ("##", level)) if i != -1]
    return text[start : min(ends)] if ends else text[start:]


def test_canonical_md_walks_the_coordinator_through_comparison_review_and_adoption() -> None:
    text = (DOCS / "canonical.md").read_text(encoding="utf-8")
    section = _section(text, "### 正本と比べて採る")
    assert section in _section(text, "## 実験のworktree")
    ordered = (
        "`spec-dock experiment show",
        "`spec-dock experiment diff",
        "`spec-dock canonical status",
        "`spec-dock scope show",
        "`spec-dock experiment compare",
        '"comparison_sha256"',
        "`spec-dock experiment adopt ID --decision D`",
        "`review_key`",
        '"review_key"',
        "--review R",
        "--review R --yes",
        "`saved_head`",
        "`spec-dock scope check",
    )
    steps = section[section.index("#### 手順\n") : section.index("#### 残す記録\n")]
    positions = [steps.index(phrase) for phrase in ordered]
    assert positions == sorted(positions)
    for phrase in (
        "`conflict`",
        "`acceptance_changes`",
        "`review_state`",
        "`can_apply`",
        "`changeset`",
        "実効の権限",
        "独立",
        "やり直します",
        "次の判断者",
        "`partial`",
        "巻き戻し",
        "`spec-dock experiment remove ID --path W --save`",
        "別に `--yes`",
        "iss-00747",
        "`EXPERIMENT_BLOCKED`",
        "`CANONICAL_SAVE_UNCONFIRMED`",
        "`CANONICAL_SAVE_HELD`",
    ):
        assert phrase in section, phrase
    # 保全先の固定の表記に頼らない（表示と案内は iss-00747 に委ねる）。
    assert "spec-dock-experiments/v1/saved" not in section
    for block in re.findall(r"```json\n(.*?)```", section, re.DOTALL):
        json.loads(block)


def test_the_reference_and_guide_name_compare_and_adopt() -> None:
    reference = (DOCS / "reference_cli.md").read_text(encoding="utf-8")
    html = (DOCS / "cli-redesign-guide.html").read_text(encoding="utf-8")
    assert re.search(r"^\| C80 \| `experiment compare` \|", reference, re.MULTILINE)
    assert re.search(r"^\| C81 \| `experiment adopt` \|", reference, re.MULTILINE)
    assert "<td>C80</td><td><code>experiment compare</code>" in html
    assert "<td>C81</td><td><code>experiment adopt</code>" in html
    errors = reference[reference.index("実験（C80とC81）のエラー") :].split("\n", 1)[0]
    for code in ("EXPERIMENT_NOT_FOUND", "EXPERIMENT_BLOCKED", "EXPERIMENT_IO_FAILED", "CANONICAL_SAVE_UNCONFIRMED"):
        assert f"`{code}`" in errors, code


def test_the_inventory_and_dogfood_copies_follow_the_changed_documents() -> None:
    entries = {e["path"]: e for e in json.loads((ASSETS / "static-inventory.json").read_text())["files"]}
    for path, before in BEFORE_ISS_00717.items():
        data = (ASSETS / "spec_dock" / path.removeprefix("spec-dock/")).read_bytes()
        entry = entries[path]
        assert entry["sha256"] == hashlib.sha256(data).hexdigest(), path
        assert entry["sha256"] != before, path
        assert before in entry["known_old_sha256"], path
        assert len(entry["known_old_sha256"]) == len(set(entry["known_old_sha256"])), path
        assert (ROOT / path).read_bytes() == data, path
