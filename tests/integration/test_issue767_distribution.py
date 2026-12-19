"""iss-00767 T-02: consult the console and the guide installed from the same wheel."""

from __future__ import annotations

import hashlib
import json
import subprocess
from typing import TYPE_CHECKING

import pytest

from spec_dock import __version__
from tests.integration.test_issue413_assets import uninitialized_worktree
from tests.integration.test_issue748_distribution import Console, installed as installed
from tests.support.canonical_repo import isolate_user_state
from tests.unit.infra.test_issue767_docs import ASSETS_767, FIXTURES, FIXTURES_808

if TYPE_CHECKING:
    from pathlib import Path


def test_version_help(installed: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    isolate_user_state(monkeypatch, tmp_path)
    monkeypatch.delenv("PYTHONPATH", raising=False)
    console = installed / "bin/spec-dock"
    for command, terms in {
        "installation show": ("data.result", "package_version", "version_file", "relation", "reason", "classification"),
        "installation update": ("package_older", "missing", "--backup-dir", "freeze-ledger.json"),
        "installation uninstall": ("exit 3", "--dry-run", "freeze-ledger.json"),
        "active show": ("SPEC_DOCK_VERSION_MISMATCH", "SPEC_DOCK_VERSION_UNVERIFIED", "warnings"),
        "work finish": ("exit 3", "--dry-run", "next_step", "freeze-ledger.json"),
        "canonical sync": ("--registered", "exit 3", "single", "freeze-ledger.json"),
        "canonical check": ("--commit", "known-old", "STATIC_ASSET_INVALID", "exit 7"),
    }.items():
        for args in (["help", *command.split()], [*command.split(), "--help"]):
            output = subprocess.check_output([console, *args], cwd=tmp_path, text=True)
            for term in (*terms, "spec-dock/docs/migration.md"):
                assert term in output, (args, term)
            if command in {"installation update", "installation uninstall", "work finish", "canonical sync"}:
                text = " ".join(output.split())
                assert (
                    "If the ledger is confirmed absent or a valid ledger has no matching row, proceed as unfrozen."
                    in text
                )
                assert "Stop changes if frozen, corrupt, contradictory, conflicted or unverifiable." in text
                assert "If frozen or unconfirmed" not in text
                if command == "canonical sync":
                    assert "--registered saves independently" in text and "applies to single sync" in text


@pytest.mark.parametrize("fixtures", [FIXTURES, FIXTURES_808], ids=["pre-767", "pre-808"])
def test_same_version_refresh(installed: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fixtures: Path) -> None:
    isolate_user_state(monkeypatch, tmp_path)
    target = uninitialized_worktree(tmp_path / "consumer")
    cli = Console(installed, target)
    assert cli("installation", "init", str(target), "--yes")[0] == 0
    (assets,) = installed.glob("lib/python*/site-packages/spec_dock/assets")
    (metadata,) = assets.parents[1].glob("spec_dock-*.dist-info/METADATA")
    assert f"Version: {__version__}" in metadata.read_text().splitlines()
    marker = "spec-dock/system/spec-dock-version"
    assert (target / marker).read_bytes() == f"{__version__}\n".encode()
    entries = {row["path"]: row for row in json.loads((assets / "static-inventory.json").read_text())["files"]}
    for name, row in entries.items():
        content = (assets / row["source"]).read_bytes()
        assert hashlib.sha256(content).hexdigest() == row["sha256"]
        assert (target / name).read_bytes() == content
    for name, (source, previous, digest) in ASSETS_767.items():
        assert (target / name).read_bytes() == source.read_bytes()
        assert entries[name]["known_old_sha256"].count(digest) == 1
        (target / name).write_bytes((fixtures / previous.name).read_bytes())

    def classes() -> dict[str, str]:
        code, response = cli("installation", "show")
        assert code == 0 and not response["warnings"]
        result = response["data"]["result"]
        assert result["target"] == str(target)
        assert result["version_file"] == result["package_version"] == __version__
        assert result["relation"] == "match" and result["reason"] is None
        return {item["path"]: item["classification"] for item in result["assets"]}

    assert classes() == {name: "known-old" if name in ASSETS_767 else "current" for name in entries}
    update = ("installation", "update", "--yes", "--backup-dir")
    guide = target / "spec-dock/docs/migration.md"
    original = guide.read_bytes()
    guide.write_bytes(original + b"local edit")
    assert classes()["spec-dock/docs/migration.md"] == "unknown"
    before = {name: (target / name).read_bytes() for name in ASSETS_767}
    assert cli(*update, str(tmp_path / "blocked"))[0] == 3
    assert {name: (target / name).read_bytes() for name in ASSETS_767} == before
    assert guide.read_bytes() == original + b"local edit"
    guide.write_bytes(original)
    assert cli(*update, str(tmp_path / "backup"))[0] == 0
    assert classes() == dict.fromkeys(entries, "current")
    for name, (source, previous, _) in ASSETS_767.items():
        assert (target / name).read_bytes() == source.read_bytes()
        assert (tmp_path / "backup/static" / name).read_bytes() == (fixtures / previous.name).read_bytes()
    reference = (target / "spec-dock/docs/reference_cli.md").read_text()
    for term in ("canonical sync", "--registered", "canonical check", "next_step"):
        assert term in reference
    assert "STATIC_ASSET_INVALID" in (target / "spec-dock/docs/canonical.md").read_text()
    (target / marker).write_bytes(b"0.9.16\n")
    code, stopped = cli("canonical", "sync")
    assert code == 3 and not stopped["effects"]
    assert stopped["error"]["code"] == "SPEC_DOCK_VERSION_MISMATCH"
    assert "installation show" in stopped["error"]["details"]["next_step"]
    code, registered = cli("canonical", "sync", "--registered", "--state-root", str(tmp_path / "empty"))
    assert code == 0 and not registered["warnings"], registered
