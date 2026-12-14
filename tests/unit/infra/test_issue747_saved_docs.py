"""iss-00747 S-06 (D-06): the shipped guide shows the saved_ref locator, the plan-then-yes order and old-output recovery."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src/spec_dock/assets"
DOCS = ASSETS / "spec_dock/docs"
# The versions iss-00716 shipped (inventory before S-06): kept in known_old_sha256 so installation update passes.
BEFORE_ISS_00747 = {
    "spec-dock/docs/canonical.md": "8badb6edd8b1d5e14eb1eb77dd300a5406cf0e948ea735efa960faad2e82bd13",
    "spec-dock/docs/reference_cli.md": "ba58a0907f4a01bb78a79c6612d780856bc7666011d9fceb79dddd587a606276",
}


def _section(text: str, heading: str) -> str:
    start = text.index(heading + "\n")
    end = text.find("\n## ", start + len(heading))
    return text[start:] if end == -1 else text[start:end]


def test_issue747_saved_docs_canonical_guides_plan_yes_and_old_output_recovery() -> None:
    section = _section((DOCS / "canonical.md").read_text(encoding="utf-8"), "## 実験のworktree")
    for phrase in (
        "`spec-dock experiment remove ID --path W --save` を `--yes` なしで計画",
        "同じ指定に `--yes` を加えた `--save --yes`（`spec-dock experiment remove ID --path W --save --yes`）",
        "`EXPERIMENT_BLOCKED`（3）で止まります",
        "`saved_ref`",
        "`git_common_dir`",
        "`spec-dock-experiments/v1/saved/<ID>`",
        "`disposition`",
        "`null` を cwd や「保全なし」と読みません",
        "`git rev-parse --path-format=absolute --git-common-dir`",
        "`spec-dock-experiments/v1/records/<ID>.json`",
        "`record.json`",
        "`manifest.json`",
        "`patch.json`",
        "#### 旧表示からの回収",
        "表示された絶対パスをそのまま使いません",
        "`stage`",
        "`removing` のまま",
        "自動で当てたり消し直したりせず",
    ):
        assert phrase in section, phrase


def test_issue747_saved_docs_reference_shows_the_locator_contract() -> None:
    row = next(
        line
        for line in (DOCS / "reference_cli.md").read_text(encoding="utf-8").splitlines()
        if line.startswith("| C79 |")
    )
    for phrase in ("`saved_ref`", "`git_common_dir`", "`disposition`", "`null`", "`--yes`", "旧表示からの回収"):
        assert phrase in row, phrase


def test_issue747_saved_docs_inventory_and_dogfood_follow_the_documents() -> None:
    entries = {e["path"]: e for e in json.loads((ASSETS / "static-inventory.json").read_text())["files"]}
    for path, before in BEFORE_ISS_00747.items():
        data = (ASSETS / "spec_dock" / path.removeprefix("spec-dock/")).read_bytes()
        entry = entries[path]
        assert entry["sha256"] == hashlib.sha256(data).hexdigest(), path
        assert entry["sha256"] != before, path
        assert before in entry["known_old_sha256"], path
        assert len(entry["known_old_sha256"]) == len(set(entry["known_old_sha256"])), path
        assert (ROOT / path).read_bytes() == data, path
