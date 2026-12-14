"""iss-00716 S-08: the shipped guide and help tell the coordinator how to start, keep and recover experiments."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src/spec_dock/assets"
DOCS = ASSETS / "spec_dock/docs"
# 基点 cab7e8e1（0.9.16）で配った版。既存の導入先の installation update が通るよう known_old_sha256 に残す。
BEFORE_ISS_00716 = {
    "spec-dock/docs/canonical.md": "2e2cc3891d8ca48c617da6fccd74c6c077d039e2187a5e80bcd7276b5050cd83",
    "spec-dock/docs/cli-redesign-guide.html": "4fa2ee8d8471cc107134d0e43eb13e8ccc0eb0857e956fa3196ed2ccf431431d",
    "spec-dock/docs/reference_cli.md": "0318b08b974efba76fb6f72c8e9d028694e9db363e88af22f79b44cfb11e744e",
}
COMMANDS = ("experiment create", "experiment list", "experiment show", "experiment diff", "experiment remove")


def _section(text: str, heading: str) -> str:
    start = text.index(heading + "\n")
    end = text.find("\n## ", start + len(heading))
    return text[start:] if end == -1 else text[start:end]


def test_canonical_md_guides_the_coordinator_through_an_experiment() -> None:
    section = _section((DOCS / "canonical.md").read_text(encoding="utf-8"), "## 実験のworktree")
    for phrase in (
        *(f"`spec-dock {command}" for command in COMMANDS),
        "### 始める前",
        "### 消える条件",
        "### 止まったときの回収",
        "workspace-write",
        "Claude Code",
        "Antigravity",
        "実効の権限",
        "`--save --yes`",
        "`git clean -ffdx`",
        "`git worktree remove --force`",
        "spec-dock/.agent/experiment-spec",
        "iss-00717",
        "別のID",
        "push",
    ):
        assert phrase in section, phrase
    assert "印を書くコマンドは、まだありません" not in section


def test_the_reference_lists_the_experiment_commands_and_their_codes() -> None:
    reference = (DOCS / "reference_cli.md").read_text(encoding="utf-8")
    for command in COMMANDS:
        assert f"`{command}`" in reference, command
    for code in ("EXPERIMENT_NOT_FOUND", "EXPERIMENT_BLOCKED", "EXPERIMENT_IO_FAILED"):
        assert f"`{code}`" in reference, code


@pytest.mark.parametrize(
    ("leaf", "phrases"),
    [
        ("experiment create", ("workspace-write", "effective permissions", "Claude Code")),
        ("experiment remove", ("git clean -ffdx", "--save")),
        ("experiment diff", ("git clean -ffdx",)),
    ],
)
def test_help_names_the_start_conditions_and_loss(
    capsys: pytest.CaptureFixture[str], leaf: str, phrases: tuple[str, ...]
) -> None:
    from spec_dock.cli import main

    capsys.readouterr()
    assert main([*leaf.split(), "--help"]) == 0
    text = " ".join(capsys.readouterr().out.split())
    for phrase in phrases:
        assert phrase in text, phrase


def test_the_inventory_and_dogfood_copies_follow_the_changed_documents() -> None:
    entries = {e["path"]: e for e in json.loads((ASSETS / "static-inventory.json").read_text())["files"]}
    for path, before in BEFORE_ISS_00716.items():
        source = ASSETS / "spec_dock" / path.removeprefix("spec-dock/")
        data = source.read_bytes()
        entry = entries[path]
        assert entry["sha256"] == hashlib.sha256(data).hexdigest(), path
        assert entry["sha256"] != before, path
        assert before in entry["known_old_sha256"], path
        assert len(entry["known_old_sha256"]) == len(set(entry["known_old_sha256"])), path
        assert (ROOT / path).read_bytes() == data, path
