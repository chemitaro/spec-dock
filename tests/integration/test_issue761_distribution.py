"""iss-00761 T-14: follow the installed CLI's recovery instructions in a disposable clone."""

from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path
import subprocess
from typing import TYPE_CHECKING, Any

from spec_dock.runtime.infra.canonical_registry import update_registry
from tests.integration.test_issue413_assets import uninitialized_worktree
from tests.integration.test_issue748_distribution import Console, installed as installed
from tests.support.canonical_repo import git, isolate_user_state
from tests.support.canonical_writes import WriteWorld

if TYPE_CHECKING:
    import pytest

ROOT = Path(__file__).resolve().parents[2]
PREVIOUS = {
    "canonical.md": "362db6f2b63d8251d1d5218bbfe21db2ed35312a82e94323155266a9dadacfd4",
    "reference_cli.md": "eaeb10ec07fb4fa087c1a4b95b99e387ab2957b53591e630d7ec43670160dedd",
}


def test_installed_help_and_static_update(installed: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    isolate_user_state(monkeypatch, tmp_path)
    monkeypatch.delenv("PYTHONPATH", raising=False)
    for leaf in ("dependency add", "scope move", "workspace sync", "canonical sync"):
        help_text = subprocess.check_output(
            [str(installed / "bin/spec-dock"), "help", *leaf.split()], cwd=tmp_path, text=True
        )
        assert "DEPENDENCY_CYCLE" in help_text, leaf
        if leaf.endswith("sync"):
            assert "exit 7" in help_text and "declared_by" in help_text
        else:
            assert "exit 3" in help_text and "PRECONDITION_FAILED" in help_text and "refetch" in help_text

    target = uninitialized_worktree(tmp_path / "consumer")
    cli = Console(installed, target)
    assert cli("installation", "init", str(target), "--yes")[0] == 0
    (assets,) = installed.glob("lib/python*/site-packages/spec_dock/assets")
    entries = {row["path"]: row for row in json.loads((assets / "static-inventory.json").read_text())["files"]}
    old = {}
    for name, previous in PREVIOUS.items():
        path = f"spec-dock/docs/{name}"
        data = (ROOT / "src/spec_dock/assets/spec_dock/docs" / name).read_bytes()
        assert (
            (ROOT / path).read_bytes()
            == (target / path).read_bytes()
            == (assets / "spec_dock/docs" / name).read_bytes()
            == data
        )
        assert entries[path]["sha256"] == hashlib.sha256(data).hexdigest()
        assert previous in entries[path]["known_old_sha256"]
        assert all(
            word in data.decode()
            for word in ("DEPENDENCY_CYCLE", "declared_by", "workspace sync --source github", "dependency remove")
        )
        old[path] = (ROOT / f"tests/fixtures/issue756/{name}.0.9.16.txt").read_bytes()
        (target / path).write_bytes(old[path])

    update = ("installation", "update", "--target", str(target), "--yes", "--backup-dir")
    backup = tmp_path / "backup"
    code, response = cli(*update, str(backup))
    assert code == 0, response
    for path, contents in old.items():
        assert (target / path).read_bytes() == (ROOT / path).read_bytes()
        assert (backup / "static" / path).read_bytes() == contents
    changed = target / "spec-dock/docs/reference_cli.md"
    changed.write_bytes(changed.read_bytes() + b"local notes\n")
    previous_guide = target / "spec-dock/docs/canonical.md"
    previous_guide.write_bytes(old["spec-dock/docs/canonical.md"])
    assert cli(*update, str(tmp_path / "second"))[0] == 3
    assert changed.read_bytes().endswith(b"local notes\n")
    assert previous_guide.read_bytes() == old["spec-dock/docs/canonical.md"]


def _structure(installed: Path, state: Path) -> dict[str, Any]:
    script = """
from datetime import datetime, timezone
import json, sys
from pathlib import Path
from spec_dock.runtime.application.dashboard_site import DashboardSite
from spec_dock.runtime.presentation.dashboard_api import structure_document

now = datetime.now(timezone.utc)
site = DashboardSite(Path(sys.argv[1]), now=lambda: now)
repo, = site.repositories()
print(json.dumps(structure_document(site.view(repo), now=now, baseline=None, latest=None)))
"""
    return json.loads(subprocess.check_output([str(installed / "bin/python"), "-I", "-c", script, str(state)]))


def test_recover_a_web_cycle(
    installed: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = WriteWorld.create(tmp_path, monkeypatch, capsys)
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    cli = Console(installed, world.main)
    state = tmp_path / "state/spec-dock"
    # The clone was linked with a local bare origin. Supply the GitHub key for the fake probe.
    update_registry(state, lambda reg: reg.with_entry(replace(reg.catalogs[0], repository="github.com/example/repo")))
    world.scope("initiative", 1)
    world.scope("epic", 2, parent=1)
    world.scope("epic", 3, parent=1)
    for issue in (4, 6, 7, 8):
        world.scope("issue", issue, parent=2)
    world.scope("issue", 5, parent=3)
    world.edit(lambda fake: fake.block(4, by=6))
    world.edit(lambda fake: fake.block(6, by=3))
    for args in (
        ("dependency", "add", "--from", "iss-5", "--to", "iss-4"),
        ("scope", "move", "iss-4", "--parent", "epic-3"),
    ):
        code, result = cli(*args)
        assert (code, result["error"]["code"], result["effects"]) == (3, "PRECONDITION_FAILED", []), result
        assert "DEPENDENCY_CYCLE" in result["error"]["message"]
    assert not world.writes()

    world.edit(lambda fake: fake.block(7, by=8))
    world.edit(lambda fake: fake.block(8, by=7))
    for broken in (True, False):
        expected = (7, "partial") if broken else (0, "succeeded")
        code, workspace = cli("workspace", "sync", "--source", "github")
        assert (code, workspace["status"]) == expected, workspace
        git(world.main, "remote", "set-url", "origin", str(tmp_path / "remote.git"))
        code, canonical = cli("canonical", "sync")
        assert code == expected[0], canonical
        expected_save = "succeeded" if canonical["effects"] else "unchanged"
        assert canonical["status"] == ("partial" if broken else expected_save)
        assert canonical["data"]["catalogs"][0]["result"] == "ok"
        git(world.main, "remote", "set-url", "origin", "https://github.com/example/repo.git")
        view = _structure(installed, state)
        cycles = [row for row in view["notices"] if row["code"] == "DEPENDENCY_CYCLE"]
        workspace_findings = workspace["data"]["findings"]
        repository = canonical["data"]["repositories"][0]
        if broken:
            assert len(cycles) == 1 and cycles[0]["level"] == "error"
            assert "依存が循環しています" in cycles[0]["text"]
            for result in (workspace, canonical):
                assert result["error"]["code"] == "DEPENDENCY_CYCLE"
            for findings in (workspace_findings, repository["findings"]):
                assert findings[0]["details"]["members"] == [7, 8]
                edge = findings[0]["details"]["edges"][0]
                assert (edge["declared_by"], edge["to"]) == (7, 8)
            code, listed = cli("dependency", "list", "iss-7", "--view", "declared")
            assert code == 0 and listed["data"]["result"]["declared"] == ["iss-00008"]
            assert cli("dependency", "remove", "--from", "iss-7", "--to", "iss-8")[0] == 0
        else:
            assert not cycles and not workspace_findings and not repository.get("findings")
            assert cli("workspace", "validate")[0] == 0
    assert len(world.writes()) == 1
