"""SpecDock 0.9.12 release and upgrade coverage (iss-00700)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import TYPE_CHECKING, Any

from spec_dock.cli import main
from tests.integration.test_issue413_assets import uninitialized_worktree

if TYPE_CHECKING:
    import pytest

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "src/spec_dock/assets"
SCAFFOLD = ASSETS / "spec_dock"
FIXTURES = ROOT / "tests/fixtures/issue700"
MIGRATION = SCAFFOLD / "docs/migration.md"
PREVIOUS_MIGRATION = FIXTURES / "migration.md.0.9.11.txt"
CHANGED = {
    "spec-dock/docs/migration.md": (MIGRATION, PREVIOUS_MIGRATION),
    "spec-dock/docs/reference_cli.md": (
        SCAFFOLD / "docs/reference_cli.md",
        FIXTURES / "reference_cli.md.0.9.11.txt",
    ),
    "spec-dock/system/spec-dock-version": (
        SCAFFOLD / "system/spec-dock-version",
        FIXTURES / "spec-dock-version.0.9.11.txt",
    ),
}


def test_the_version_is_0_9_12_in_every_place() -> None:
    project = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text("utf-8"), re.M)
    assert project is not None and project.group(1) == "0.9.12"
    locked = re.search(
        r'\[\[package\]\]\nname = "spec-dock"\nversion = "([^"]+)"', (ROOT / "uv.lock").read_text("utf-8")
    )
    assert locked is not None and locked.group(1) == "0.9.12"
    assert (SCAFFOLD / "system/spec-dock-version").read_bytes() == b"0.9.12\n"
    assert (ROOT / "spec-dock/system/spec-dock-version").read_bytes() == b"0.9.12\n"


def test_the_migration_notes_describe_0_9_12_and_the_dogfood_copy_matches() -> None:
    current = MIGRATION.read_bytes()
    assert (ROOT / "spec-dock/docs/migration.md").read_bytes() == current
    text = current.decode("utf-8")
    headings = re.findall(r"^## (.+)$", text, re.M)
    start = headings.index("0.9.11 への更新")
    assert headings[start : start + 3] == ["0.9.11 への更新", "0.9.12 への更新", "新規導入"]
    [section] = re.findall(r"^## 0\.9\.12 への更新\n(.*?)(?=^## )", text, re.M | re.S)
    for token in (
        "#694",
        "#695",
        "#697",
        "#698",
        "#699",
        "15秒",
        "5秒",
        "終了コード75",
        "別の Python",
        "0.9.12 を動かしているサーバーから",
        "kickstart",
        "systemctl",
        "transition",
        "高さだけ",
        "今の幅と倍率に合わせて並べ直す",
        "title",
        "aria-label",
        "Web Worker",
        "先回り",
        "捨てず",
        "触れて操作する端末",
        "契約",
        "`server.installed_version`",
        "`null`",
        "reference_cli.md",
        "installation update",
        "必須ではありません",
        "0.9.11 に戻",
    ):
        assert token in section, token


def test_the_migration_notes_preserve_the_0_9_11_prefix() -> None:
    current_prefix, current_heading, _ = MIGRATION.read_bytes().partition("\n## 0.9.12 への更新\n".encode())
    previous_prefix, previous_heading, _ = PREVIOUS_MIGRATION.read_bytes().partition("\n## 新規導入\n".encode())
    assert current_heading and previous_heading
    assert current_prefix == previous_prefix


def test_the_inventory_accepts_the_0_9_11_bytes_once() -> None:
    entries = {
        item["path"]: item for item in json.loads((ASSETS / "static-inventory.json").read_text("utf-8"))["files"]
    }
    for relative, (source, previous) in CHANGED.items():
        entry = entries[relative]
        current_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        previous_hash = hashlib.sha256(previous.read_bytes()).hexdigest()
        assert entry["sha256"] == current_hash, relative
        assert current_hash != previous_hash, relative
        assert entry["known_old_sha256"].count(previous_hash) == 1, relative


def _run(capsys: pytest.CaptureFixture[str], *arguments: str) -> tuple[int, dict[str, Any]]:
    code = main([*arguments, "--json"])
    return code, json.loads(capsys.readouterr().out)


def test_installation_update_upgrades_a_0_9_11_consumer(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    target = uninitialized_worktree(tmp_path / "consumer")
    code, initialized = _run(capsys, "installation", "init", str(target), "--yes")
    assert (code, initialized["status"]) == (0, "succeeded"), initialized["error"]
    for relative, (_, previous) in CHANGED.items():
        (target / relative).write_bytes(previous.read_bytes())

    backup = tmp_path / "backup"
    code, applied = _run(
        capsys, "installation", "update", "--target", str(target), "--backup-dir", str(backup), "--yes"
    )

    assert (code, applied["status"]) == (0, "succeeded"), applied["error"]
    result = applied["data"]["result"]
    assert sorted(result["changed_paths"]) == sorted(CHANGED)
    assert result["created_paths"] == []
    assert result["retired_paths"] == []
    for relative, (source, previous) in CHANGED.items():
        assert (target / relative).read_bytes() == source.read_bytes(), relative
        assert (backup / "static" / relative).read_bytes() == previous.read_bytes(), relative
