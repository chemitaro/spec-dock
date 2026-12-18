"""Static update of the answer guidance from the pre-change bytes (iss-00785 D-05; T-03).

The base fixtures are the shipped bytes at e68ec9c0d, the start of iss-00785.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from spec_dock.cli import main
from tests.integration.test_issue413_assets import tree_digest, uninitialized_worktree

if TYPE_CHECKING:
    import pytest

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src/spec_dock/assets"
DOCS = ASSETS / "spec_dock/docs"
FIXTURES = ROOT / "tests/fixtures/issue785"
CHANGED = {
    ".agents/skills/spec-dock/SKILL.md": (
        ASSETS / "install_root/.agents/skills/spec-dock/SKILL.md",
        FIXTURES / "SKILL.md.base.txt",
    ),
    **{
        f"spec-dock/docs/{name}": (DOCS / name, FIXTURES / f"{name}.base.txt")
        for name in ("todo.md", "reference_cli.md", "cli-redesign-guide.html", "migration.md")
    },
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run(capsys: pytest.CaptureFixture[str], *arguments: str) -> tuple[int, dict[str, Any]]:
    code = main([*arguments, "--json"])
    return code, json.loads(capsys.readouterr().out)


def test_the_inventory_has_the_current_hash_and_keeps_the_base_once() -> None:
    entries = {
        item["path"]: item for item in json.loads((ASSETS / "static-inventory.json").read_text("utf-8"))["files"]
    }
    for relative, (source, base) in CHANGED.items():
        entry = entries[relative]
        assert entry["sha256"] == _sha(source), relative
        assert _sha(source) != _sha(base), relative
        assert entry["known_old_sha256"].count(_sha(base)) == 1, relative
        assert entry["sha256"] not in entry["known_old_sha256"], relative


def test_the_dogfood_copies_match_the_provider() -> None:
    for relative, (source, _) in CHANGED.items():
        assert (ROOT / relative).read_bytes() == source.read_bytes(), relative


def _consumer_with_base(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    target = uninitialized_worktree(tmp_path / "consumer")
    code, initialized = _run(capsys, "installation", "init", str(target), "--yes")
    assert (code, initialized["status"]) == (0, "succeeded"), initialized["error"]
    for relative, (source, base) in CHANGED.items():
        assert (target / relative).read_bytes() == source.read_bytes(), relative
        (target / relative).write_bytes(base.read_bytes())
    return target


def test_installation_update_brings_a_base_consumer_to_the_todo_guidance(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _consumer_with_base(tmp_path, capsys)
    backup = tmp_path / "backup"
    before = tree_digest(target)
    code, planned = _run(capsys, "installation", "update", "--target", str(target), "--dry-run")
    assert (code, planned["status"]) == (0, "planned"), planned["error"]
    assert sorted(planned["data"]["result"]["planned_paths"]) == sorted(CHANGED)
    assert planned["data"]["result"]["can_apply"] is True
    assert tree_digest(target) == before

    code, applied = _run(
        capsys, "installation", "update", "--target", str(target), "--backup-dir", str(backup), "--yes"
    )

    assert (code, applied["status"]) == (0, "succeeded"), applied["error"]
    result = applied["data"]["result"]
    assert sorted(result["changed_paths"]) == sorted(CHANGED)
    assert result["created_paths"] == [] and result["retired_paths"] == []
    assert tree_digest(target) != before
    for relative, (source, base) in CHANGED.items():
        assert (target / relative).read_bytes() == source.read_bytes(), relative
        assert (backup / "static" / relative).read_bytes() == base.read_bytes(), relative
    code, again = _run(capsys, "installation", "update", "--target", str(target), "--dry-run")
    assert (code, again["status"]) == (0, "planned")
    replanned = again["data"]["result"]
    assert replanned.get("planned_paths", []) == [] and replanned.get("planned_retired_paths", []) == []
    assert replanned["changed_paths"] == [] and replanned["blockers"] == []


def test_an_unknown_edit_of_the_todo_guidance_stops_before_any_change(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _consumer_with_base(tmp_path, capsys)
    edited = target / "spec-dock/docs/todo.md"
    edited.write_bytes(edited.read_bytes() + b"\nconsumer note\n")
    before = tree_digest(target)
    originals = {relative: (target / relative).read_bytes() for relative in CHANGED}
    backup = tmp_path / "backup"

    code, refused = _run(
        capsys, "installation", "update", "--target", str(target), "--backup-dir", str(backup), "--yes"
    )

    assert code == 3 and refused["effects"] == []
    assert "modified or unknown" in refused["error"]["message"]
    assert "spec-dock/docs/todo.md" in refused["error"]["message"]
    assert tree_digest(target) == before and not backup.exists()
    for relative, data in originals.items():
        assert (target / relative).read_bytes() == data, relative
