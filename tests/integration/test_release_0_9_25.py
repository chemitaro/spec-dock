"""SpecDock 0.9.25 release and upgrade coverage."""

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
FIXTURES = ROOT / "tests/fixtures/release0925"
MIGRATION = SCAFFOLD / "docs/migration.md"
# Reconstruct the previous document without duplicating the migration history.
PREFIX, _, REST = MIGRATION.read_bytes().partition("\n## 0.9.25 への更新\n".encode())
INTRO = "\n## 新規導入\n".encode()
PREVIOUS_MIGRATION = PREFIX + INTRO + REST.partition(INTRO)[2]
CHANGED = {
    "spec-dock/docs/migration.md": (MIGRATION, PREVIOUS_MIGRATION),
    "spec-dock/system/spec-dock-version": (
        SCAFFOLD / "system/spec-dock-version",
        (FIXTURES / "spec-dock-version.0.9.24.txt").read_bytes(),
    ),
}


def test_the_version_is_0_9_25_in_every_place() -> None:
    project = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text("utf-8"), re.M)
    assert project is not None and project.group(1) == "0.9.25"
    locked = re.search(
        r'\[\[package\]\]\nname = "spec-dock"\nversion = "([^"]+)"', (ROOT / "uv.lock").read_text("utf-8")
    )
    assert locked is not None and locked.group(1) == "0.9.25"
    assert (SCAFFOLD / "system/spec-dock-version").read_bytes() == b"0.9.25\n"
    assert (ROOT / "spec-dock/system/spec-dock-version").read_bytes() == b"0.9.25\n"


def test_release_notes() -> None:
    section = MIGRATION.read_text().split("## 0.9.25 への更新\n")[1].split("\n## ")[0]
    for token in ("まとめ", "決める", "確認", "作業", "今週", "急がない", "複数", "転送", "構造", "コピー", "#867"):
        assert token in section


def test_the_migration_notes_preserve_the_0_9_24_prefix() -> None:
    assert hashlib.sha256(PREVIOUS_MIGRATION).hexdigest() == (
        "f17298ea1400c93fe242097ef9366e1132a80e11ee76111a97dd29d0afe7c274"
    )


def test_the_inventory_accepts_the_0_9_24_bytes_once() -> None:
    entries = {
        item["path"]: item for item in json.loads((ASSETS / "static-inventory.json").read_text("utf-8"))["files"]
    }
    for relative, (source, previous) in CHANGED.items():
        entry = entries[relative]
        current_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        previous_hash = hashlib.sha256(previous).hexdigest()
        assert entry["sha256"] == current_hash, relative
        assert current_hash != previous_hash, relative
        assert current_hash not in entry["known_old_sha256"], relative
        assert (ROOT / relative).read_bytes() == source.read_bytes(), relative
        assert entry["known_old_sha256"].count(previous_hash) == 1, relative


def _run(capsys: pytest.CaptureFixture[str], *arguments: str) -> tuple[int, dict[str, Any]]:
    code = main([*arguments, "--json"])
    return code, json.loads(capsys.readouterr().out)


def test_installation_update_upgrades_a_0_9_24_consumer(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    target = uninitialized_worktree(tmp_path / "consumer")
    code, initialized = _run(capsys, "installation", "init", str(target), "--yes")
    assert (code, initialized["status"]) == (0, "succeeded"), initialized["error"]
    for relative, (_, previous) in CHANGED.items():
        (target / relative).write_bytes(previous)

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
        assert (backup / "static" / relative).read_bytes() == previous, relative
