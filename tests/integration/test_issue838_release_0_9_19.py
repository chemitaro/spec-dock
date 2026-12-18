"""SpecDock 0.9.19 release and upgrade coverage (iss-00838)."""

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
FIXTURES = ROOT / "tests/fixtures/issue838"
MIGRATION = SCAFFOLD / "docs/migration.md"
PREVIOUS_MIGRATION = FIXTURES / "migration.md.0.9.18.txt"
CHANGED = {
    **{
        f"spec-dock/docs/{name}": (SCAFFOLD / "docs" / name, FIXTURES / f"{name}.0.9.18.txt")
        for name in ("README.md", "cli-redesign-guide.html", "reference_cli.md", "todo.md")
    },
    "spec-dock/docs/canonical.md": (SCAFFOLD / "docs/canonical.md", FIXTURES / "canonical.md.0.9.18.txt"),
    ".agents/skills/spec-dock/SKILL.md": (
        ASSETS / "install_root/.agents/skills/spec-dock/SKILL.md",
        FIXTURES / "SKILL.md.0.9.18.txt",
    ),
    ".agents/skills/spec-dock-grill-with-docs/SKILL.md": (
        ASSETS / "install_root/.agents/skills/spec-dock-grill-with-docs/SKILL.md",
        FIXTURES / "grill.SKILL.md.0.9.18.txt",
    ),
    "spec-dock/docs/migration.md": (MIGRATION, PREVIOUS_MIGRATION),
    "spec-dock/system/spec-dock-version": (
        SCAFFOLD / "system/spec-dock-version",
        FIXTURES / "spec-dock-version.0.9.18.txt",
    ),
}


def test_the_version_is_0_9_19_in_every_place() -> None:
    project = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text("utf-8"), re.M)
    assert project is not None and project.group(1) == "0.9.19"
    locked = re.search(
        r'\[\[package\]\]\nname = "spec-dock"\nversion = "([^"]+)"', (ROOT / "uv.lock").read_text("utf-8")
    )
    assert locked is not None and locked.group(1) == "0.9.19"
    assert (SCAFFOLD / "system/spec-dock-version").read_bytes() == b"0.9.19\n"
    assert (ROOT / "spec-dock/system/spec-dock-version").read_bytes() == b"0.9.19\n"


def test_the_migration_notes_describe_0_9_19_and_the_dogfood_copy_matches() -> None:
    current = MIGRATION.read_bytes()
    assert (ROOT / "spec-dock/docs/migration.md").read_bytes() == current
    text = current.decode("utf-8")
    headings = re.findall(r"^## (.+)$", text, re.M)
    start = headings.index("0.9.18 への更新")
    assert headings[start : start + 3] == ["0.9.18 への更新", "0.9.19 への更新", "新規導入"]
    [section] = re.findall(r"^## 0\.9\.19 への更新\n(.*?)(?=^## )", text, re.M | re.S)
    for token in (
        *(f"#{issue}" for issue in (782, 783, 784, 785, 789, 792, 794, 807, 808, 810, 811, 812, 813, 814, 818)),
        "Dashboard",
        "訂正",
        "追記",
        "todo list --status answered",
        "todo collect",
        "todo done",
        "--expect-collection",
        "dashboard serve",
        "--clear-options",
        "--clear-recommendation",
        "PlantUML",
        "工程表",
        "名前不明",
        "再起動",
        "凍結",
        "installation show",
        "installation update",
        "--backup-dir",
        "0.9.18 に戻",
        *CHANGED,
    ):
        assert token in section, token


def test_the_migration_notes_preserve_the_0_9_18_prefix() -> None:
    current_prefix, current_heading, _ = MIGRATION.read_bytes().partition("\n## 0.9.19 への更新\n".encode())
    previous_prefix, previous_heading, _ = PREVIOUS_MIGRATION.read_bytes().partition("\n## 新規導入\n".encode())
    assert current_heading and previous_heading
    # #808 corrected the freeze policy in the 0.9.18 introduction.
    assert current_prefix == previous_prefix.replace(
        "作業を区切り、凍結先や台帳を確認できない先".encode(),
        (
            "作業を区切ってください。所管の共有先で台帳なし、または正常な台帳で対象行なしと確認できた先は"
            "未凍結として扱います。凍結・破損・矛盾・競合・確認不能の先"
        ).encode(),
    )


def test_the_inventory_accepts_the_0_9_18_bytes_once() -> None:
    entries = {
        item["path"]: item for item in json.loads((ASSETS / "static-inventory.json").read_text("utf-8"))["files"]
    }
    for relative, (source, previous) in CHANGED.items():
        entry = entries[relative]
        current_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        previous_hash = hashlib.sha256(previous.read_bytes()).hexdigest()
        assert entry["sha256"] == current_hash, relative
        assert current_hash != previous_hash, relative
        assert current_hash not in entry["known_old_sha256"], relative
        assert (ROOT / relative).read_bytes() == source.read_bytes(), relative
        assert entry["known_old_sha256"].count(previous_hash) == 1, relative


def _run(capsys: pytest.CaptureFixture[str], *arguments: str) -> tuple[int, dict[str, Any]]:
    code = main([*arguments, "--json"])
    return code, json.loads(capsys.readouterr().out)


def test_installation_update_upgrades_a_0_9_18_consumer(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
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
