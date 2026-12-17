"""External backup admission through the installed CLI contract."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from spec_dock.cli import main
from spec_dock.runtime.application import direct_static_update as update
from spec_dock.runtime.infra import migration_backup
from spec_dock.runtime.infra.git_cli import worktree_list
from spec_dock.runtime.infra.git_process import run_git
from spec_dock.runtime.infra.tree_backup import tree_digest
from tests.integration.test_issue413_assets import uninitialized_worktree

SHIM = "spec-dock/scripts/spec-dock"
NEW = "spec-dock/docs/README.md"
OLD = "spec-dock/scripts/spec_dock_runtime/infra/control_store.py"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/issue413"


@pytest.fixture
def target(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    root = uninitialized_worktree(tmp_path / "consumer")
    assert main(["installation", "init", str(root), "--yes", "--json"]) == 0
    capsys.readouterr()
    (root / OLD).parent.mkdir(parents=True)
    (root / OLD).write_bytes((FIXTURES / "legacy-control-store.txt").read_bytes())
    (root / SHIM).write_bytes((FIXTURES / "legacy-shim.txt").read_bytes())
    (root / SHIM).chmod(0o751)
    (root / NEW).unlink()
    return root


def invoke(target: Path, capsys: pytest.CaptureFixture[str], code: int, *args: str) -> dict[str, Any]:
    status = main(["installation", "update", "--target", str(target), *args, "--json"])
    output = capsys.readouterr()
    assert status == code, output
    result: dict[str, Any] = json.loads(output.out)
    if code == 3:
        assert result["status"] == "failed" and result["effects"] == []
        assert result["error"]["code"] == "PRECONDITION_FAILED"
    return result


@pytest.mark.parametrize("route", ["direct", "tmp", "chain"])
def test_external_parent(target: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], route: str) -> None:
    parent = tmp_path / "private/tmp"
    parent.mkdir(parents=True)
    (tmp_path / "tmp").symlink_to(parent)
    (tmp_path / "chain").symlink_to("tmp")
    args = ["--backup-dir", str((parent if route == "direct" else tmp_path / route) / "saved")]
    backup = parent / "saved"
    before = tree_digest(tmp_path)
    originals = {name: ((target / name).read_bytes(), (target / name).stat().st_mode) for name in (SHIM, OLD)}
    for flag, status in [("--dry-run", "planned"), ("--yes", "succeeded")]:
        result = invoke(target, capsys, 0, *args, flag)
        data = result["data"]["result"]
        assert result["status"] == status and data["backup_path"] == str(backup)
        assert [e["target"] for e in result["effects"] if e["kind"] == "backup"] == [str(backup)]
        if flag == "--dry-run":
            assert tree_digest(tmp_path) == before
        else:
            assert data["backup_verified"] is data["restore_verified"] is True
            assert data["changed_paths"] == [SHIM] and data["created_paths"] == [NEW] and data["retired_paths"] == [OLD]
    for name, expected in originals.items():
        saved = backup / "static" / name
        assert (saved.read_bytes(), saved.stat().st_mode) == expected
    assert not (backup / "static" / NEW).exists() and not (target / OLD).exists()
    assert (target / NEW).is_file() and (target / SHIM).read_bytes() != originals[SHIM][0]


@pytest.mark.parametrize("race", ["alias", "directory", "link", "taken", "denied", "restore", "publish"])
def test_creation_boundary(
    target: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, race: str
) -> None:
    parent = tmp_path / "parent"
    parent.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(parent)
    backup = parent / "saved"
    before = tree_digest(target)
    create = migration_backup.create_verified_backup
    mkdir = os.mkdir
    digest = migration_backup.tree_digest
    publish = update.publish_file

    def intervene(*args: Any, **kwargs: Any) -> Any:
        if race == "alias":
            alias.unlink()
            alias.symlink_to(target)
        if race in ("directory", "link"):
            parent.rename(tmp_path / "moved")
            if race == "link":
                parent.symlink_to(target)
            else:
                parent.mkdir()
        return create(*args, **kwargs)

    def compete(path: Any, mode: int = 0o777, *, dir_fd: int | None = None) -> None:
        if path == "saved" and dir_fd is not None:
            if race == "taken":
                backup.write_bytes(b"other")
            if race == "denied":
                raise PermissionError
        mkdir(path, mode, dir_fd=dir_fd)

    def compare(path: Path) -> str:
        if race == "restore" and path.parent.name.startswith(".specdock-restore-"):
            return "different"
        return digest(path)

    def fail_second(path: Path, *args: Any, **kwargs: Any) -> Any:
        if race == "publish" and path == target / SHIM:
            raise OSError("publication failed")
        return publish(path, *args, **kwargs)

    monkeypatch.setattr(update, "create_verified_backup", intervene)
    monkeypatch.setattr(os, "mkdir", compete)
    monkeypatch.setattr(migration_backup, "tree_digest", compare)
    monkeypatch.setattr(update, "publish_file", fail_second)
    code = 0 if race == "alias" else 6 if race in ("restore", "publish") else 3
    result = invoke(
        target, capsys, code, "--backup-dir", str((alias if race == "alias" else parent) / "saved"), "--yes"
    )
    assert not (target / "saved").exists() and not (tmp_path / "moved/saved").exists()
    if race not in ("alias", "publish"):
        assert tree_digest(target) == before
    if code == 3:
        assert_guidance(result["error"]["message"])
        if race == "taken":
            assert backup.read_bytes() == b"other"
        else:
            assert not backup.exists()
        return
    data = result["data"]["result"]
    assert data["backup_path"] == str(backup) and (backup / "static" / OLD).is_file()
    if code == 6:
        assert result["status"] == "partial" and result["error"]["code"] == "INSTALLATION_INCOMPLETE"
        assert data["backup_verified"] is data["restore_verified"] is (race == "publish")
        effects = {e["target"]: e["status"] for e in result["effects"]}
        assert effects[str(backup)] == ("unknown" if race == "restore" else "succeeded")
        assert effects[OLD] == effects[SHIM] == "not_attempted"
        assert effects[NEW] == ("succeeded" if race == "publish" else "not_attempted")
        assert (target / NEW).exists() is (race == "publish")


def test_invalid_destinations(
    target: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    file = tmp_path / "file"
    file.write_text("dummy-secret")
    (tmp_path / "empty").mkdir()
    (tmp_path / "live").symlink_to(file)
    (tmp_path / "broken").symlink_to("missing")
    (tmp_path / "loop").symlink_to("loop")
    (tmp_path / "denied").mkdir()
    native = update.open_guarded_directory

    def guarded(path: Path) -> int:
        if path == tmp_path / "denied":
            raise PermissionError
        return native(path)

    monkeypatch.setattr(update, "open_guarded_directory", guarded)
    before = tree_digest(tmp_path)
    for path in [
        Path("relative"),
        Path("/"),
        tmp_path / "../saved",
        *(
            tmp_path / name
            for name in ("missing/new", "file/new", "loop/new", "denied/new", "file", "empty", "live", "broken")
        ),
    ]:
        for flag in ("--dry-run", "--yes"):
            invoke(target, capsys, 3, "--backup-dir", str(path), flag)
            assert tree_digest(tmp_path) == before


def assert_guidance(message: str) -> None:
    normalized = " ".join(message.split())
    for phrase in (
        "--backup-dir",
        "absolute path",
        "existing external parent",
        "unused",
        "/absolute/external/new-backup",
        "worktrees",
        "Git",
        "package",
    ):
        assert phrase in normalized
    assert "dummy-secret" not in normalized


def test_update_help(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["installation", "update", "--help"]) == 0
    assert_guidance(capsys.readouterr().out)


def rejection(target: Path, capsys: pytest.CaptureFixture[str], reason: str, *args: str) -> None:
    message = invoke(target, capsys, 3, *args)["error"]["message"]
    assert_guidance(message)
    assert reason in message
    if reason.endswith("/linked"):
        assert "Changing the backup path alone cannot fix this" in message
        assert "Restore access" in message and "git worktree list --porcelain" in message
    assert main(["installation", "update", "--target", str(target), *args]) == 3
    output = capsys.readouterr()
    assert_guidance(output.out + output.err)
    assert message in output.out + output.err


def test_confirmation_and_diagnostics(target: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    before = tree_digest(target)
    backup = tmp_path / "saved"
    args = ["--backup-dir", str(backup)]
    plan = invoke(target, capsys, 0, "--dry-run")
    data = plan["data"]["result"]
    assert plan["status"] == "planned" and data["backup_path"] is None
    assert data["required_apply_arguments"] == ["--backup-dir ABS", "--yes"]
    for flags in ([], ["--yes"], args):
        rejection(target, capsys, "--yes", *flags)
    assert not backup.exists()
    backup.write_text("dummy-secret")
    for path, reason in [
        (Path("relative"), "invalid"),
        (tmp_path / "missing/new", "unavailable"),
        (backup, "already exists"),
        (target / "saved", "overlaps"),
    ]:
        rejection(target, capsys, reason, "--backup-dir", str(path), "--yes")
    assert tree_digest(target) == before and backup.read_text() == "dummy-secret"


@pytest.mark.parametrize("locked", [False, True])
def test_missing_worktree(target: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], locked: bool) -> None:
    linked = tmp_path / "linked"
    moved = tmp_path / "offline"
    run_git(
        target,
        "-c",
        "user.name=fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "--allow-empty",
        "-qm",
        "fixture",
        mutation=True,
    )
    run_git(target, "worktree", "add", "-b", "linked", str(linked), mutation=True)
    if locked:
        run_git(target, "worktree", "lock", str(linked), mutation=True)
    parent = tmp_path / "outside"
    parent.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(parent)
    for changed in (True, False):
        linked.rename(moved)
        entry = next(item for item in worktree_list(target) if item.path == linked)
        assert entry.locked if locked else entry.prunable
        before = tree_digest(tmp_path)
        assert invoke(target, capsys, 0, "--dry-run")["status"] == "planned"
        for base in (parent, alias):
            for flag in ("--dry-run", "--yes"):
                rejection(target, capsys, str(linked), "--backup-dir", str(base / "new"), flag)
        assert tree_digest(tmp_path) == before
        moved.rename(linked)
        if changed:
            result = invoke(target, capsys, 0, "--backup-dir", str(alias / "saved"), "--yes")
            assert result["status"] == "succeeded"
    assert invoke(target, capsys, 0)["status"] == "unchanged"
    invoke(target, capsys, 3, "--backup-dir", str(parent / "saved"))
    assert not (parent / "new").exists()


def test_uninstall_keeps_physical_parent_rule(target: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    alias = tmp_path / "alias"
    alias.symlink_to(tmp_path)
    args = ["installation", "uninstall", "--target", str(target), "--yes", "--json", "--backup-dir"]
    before = tree_digest(target)
    assert main([*args, str(alias / "saved")]) == 3
    assert json.loads(capsys.readouterr().out)["effects"] == [] and tree_digest(target) == before
    assert main([*args, str(tmp_path / "saved")]) == 0
    assert (tmp_path / "saved/static" / SHIM).is_file()
