from __future__ import annotations

import json
import os
from pathlib import Path
import shlex

import pytest

from spec_dock import __version__
from spec_dock.cli import main
from spec_dock.runtime.infra.git_process import run_git
from spec_dock.runtime.infra.static_assets import package_static_assets
from spec_dock.runtime.infra.tree_backup import tree_digest

MARKER = "spec-dock/system/spec-dock-version"
OTHER = "spec-dock/docs/README.md"


def checkout(root: Path, *, installed: bool = True) -> Path:
    root.mkdir()
    run_git(root, "init", "-q", "--initial-branch=main", mutation=True)
    if installed:
        for asset in package_static_assets():
            path = root / asset.path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(asset.payload)
            path.chmod(asset.mode)
    return root


@pytest.mark.parametrize(
    ("mode", "version", "relation", "reason", "classification"),
    [
        ("empty", None, "undetermined", "missing", "missing"),
        ("old", "0.9.16", "checkout_older", None, "known-old"),
        ("unknown", "0.1.2", "checkout_older", None, "unknown"),
        ("future", "99.0.0", "package_older", None, "unknown"),
        ("modified", __version__, "match", None, "current"),
        ("missing", None, "undetermined", "missing", "missing"),
        ("invalid", None, "undetermined", "invalid", "unknown"),
        ("large", None, "undetermined", "invalid", "unknown"),
        ("unsafe", None, "undetermined", "unsafe", "unsafe"),
        ("package", __version__, "undetermined", "package_invalid", "current"),
        ("denied", None, "undetermined", "unreadable", "unsafe"),
        ("changed", None, "undetermined", "changed", "unsafe"),
    ],
)
def test_show(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    mode,
    version,
    relation,
    reason,
    classification,
) -> None:
    root = checkout(tmp_path / "target", installed=mode != "empty")
    path = root / MARKER
    if mode in ("old", "unknown", "future"):
        path.write_text(version + "\n")
    if mode == "modified":
        (root / OTHER).write_bytes(b"user edit")
    if mode in ("missing", "unsafe"):
        path.unlink()
    if mode == "unsafe":
        path.symlink_to("absent")
    if mode in ("large", "invalid"):
        path.write_bytes(b"private-input" * (100 if mode == "large" else 1))
    if mode == "package":
        monkeypatch.setattr("spec_dock.runtime.application.direct_installation.__version__", "0.0.0+unknown")
    before = tree_digest(root) if mode != "unsafe" else None
    original = os.open
    opens = 0

    def track(name, *args, **kwargs):
        nonlocal opens
        if name == path.name:
            opens += 1
            if mode == "denied":
                raise PermissionError
            if mode == "changed":
                raise FileNotFoundError
        return original(name, *args, **kwargs)

    monkeypatch.setattr(os, "open", track)
    for dry in (False, True):
        args = ["installation", "show", "--target", str(root), "--offline"] + (["--dry-run"] if dry else [])
        opens = 0
        assert main([*args, "--json"]) == 0
        output = capsys.readouterr()
        assert not output.err and "private-input" not in output.out
        result = json.loads(output.out)
        data = result["data"]["result"]
        assert (data["version_file"], data["relation"], data["reason"]) == (version, relation, reason)
        assert opens == (0 if mode in ("empty", "missing", "unsafe") else 1)
        assert data["target"] == str(root) and result["effects"] == []
        assert result["status"] == ("planned" if dry else "succeeded")
        if dry:
            assert data["can_apply"] is True and data["blockers"] == []
        expected = {asset.path: "missing" if mode == "empty" else "current" for asset in package_static_assets()}
        expected[MARKER] = classification
        if mode == "modified":
            expected[OTHER] = "unknown"
        assert data["assets"] == [{"path": k, "classification": v} for k, v in expected.items()]
        assert main(args) == 0
        text = capsys.readouterr()
        assert result["status"] in text.out
        if relation == "match":
            assert not result["warnings"] and not text.err
            continue
        (warning,) = result["warnings"]
        code = "SPEC_DOCK_VERSION_UNVERIFIED" if reason else "SPEC_DOCK_VERSION_MISMATCH"
        step = warning["details"]["next_step"]
        assert warning["code"] == code and warning["details"] == {
            "target": str(root),
            "path": MARKER,
            "expected": None if mode == "package" else __version__,
            "actual": version,
            "relation": relation,
            "reason": reason,
            "next_step": step,
        }
        assert len(text.err.splitlines()) == 1 and f"warning [{code}]" in text.err and text.err.count(step) == 1
        assert "private-input" not in text.err
        assert {"old": "installation update", "future": "$WHEEL", "package": "$WHEEL", "empty": "init --help"}.get(
            mode, "installation show"
        ) in step
    if before:
        assert tree_digest(root) == before


@pytest.mark.parametrize("name", ["Bearer", "repo-BEARER"])
def test_guidance_survives_redaction(tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str) -> None:
    root = checkout(tmp_path / name)
    (root / MARKER).write_bytes(b"0.9.16\n")
    args = ["installation", "show", "--target", str(root)]
    assert main(args) == 0
    message = capsys.readouterr().err
    assert f"package={__version__} checkout=0.9.16" in message
    assert main([*args, "--json"]) == 0
    step = json.loads(capsys.readouterr().out)["warnings"][0]["details"]["next_step"]
    assert step in message
    assert '--target "$ROOT" --dry-run' in step and "ROOT に別途設定" in step


@pytest.mark.parametrize(
    "name", ["a 'b\" \\ $(test);$HOME", "line\nbreak", "separator\u2028path", "ghp_fakecredential", "hidden\u200bpath"]
)
def test_safe_guidance(name: str) -> None:
    from spec_dock.runtime.application.version_guidance import version_diagnostic
    from spec_dock.runtime.domain.installation_version import compare_versions

    root = Path("/tmp") / name
    version = compare_versions("1.0.0", b"0.9.0\n")
    diagnostic = version_diagnostic(root, version, can_update=True)
    step = str(diagnostic.details["next_step"])
    assert len(diagnostic.message.splitlines()) == 1
    argument = step.split("--target ", 1)[1].split(" --dry-run", 1)[0]
    if name.startswith("a "):
        assert shlex.split(argument) == [str(root)]
    else:
        assert argument == '"$ROOT"' and name not in diagnostic.message


@pytest.mark.parametrize(
    "guard", ["schema", "experiment", "conflict", "nongit", "writer", "features", "modified", "invalid"]
)
def test_admission_and_manual_guidance(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, guard: str
) -> None:
    cwd = checkout(tmp_path / "cwd")
    root = checkout(tmp_path / "other")
    (cwd / MARKER).write_bytes(b"99.0.0\n")
    (root / MARKER).write_bytes(b"0.9.16\n")
    monkeypatch.chdir(cwd)
    declaration = root / "spec-dock/workspace.json"
    args = ["installation", "show", "--target", str(root), "--offline", "--json"]
    if guard == "schema":
        declaration.write_text('{"schema_version":3}')
    elif guard == "experiment":
        marker = root / "spec-dock/.agent/experiment.json"
        marker.parent.mkdir(exist_ok=True)
        marker.write_text("{}")
    elif guard == "conflict":
        args += ["--project", str(cwd)]
    elif guard == "nongit":
        args[3] = str(tmp_path)
    elif guard == "features":
        declaration.write_text(json.dumps({**json.loads(declaration.read_bytes()), "required_features": ["future"]}))
    elif guard == "writer":
        declaration.write_text('{"schema_version":4,"writer_protocol":"specdock.writer/v1"}')
    elif guard == "modified":
        (root / OTHER).write_bytes(b"modified")
    else:
        declaration.write_text("invalid")
    for flags in ([], ["--dry-run"]):
        code = main([*args, *flags])
        result = json.loads(capsys.readouterr().out)
        if guard in ("writer", "features", "modified", "invalid"):
            assert code == 0 and result["data"]["result"]["relation"] == "checkout_older"
            assert "installation show" in result["warnings"][0]["details"]["next_step"]
        else:
            assert code != 0 and result["status"] == "failed" and "SPEC_DOCK_VERSION" not in str(result)


def test_expectation_admission(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.support.canonical_scopes import CanonicalWorld

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    world.scope("initiative", 1, "Plan")
    world.scope("initiative", 2, "Other")
    world.select("init-00001", 1)
    path = world.main / MARKER
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"99.0.0\n")
    code, result = world.run("installation", "show", "--expect-current", "init-00001")
    assert code == 0 and result["data"]["result"]["relation"] == "package_older"
    code, result = world.run("installation", "show", "--dry-run", "--expect-current", "init-00002")
    assert code == 3 and result["error"]["code"] == "PRECONDITION_FAILED" and not result["warnings"]


@pytest.mark.parametrize("mode", ["future", "invalid", "missing", "denied"])
def test_update_version_refusal_precedes_asset_scan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], mode: str
) -> None:
    from spec_dock.runtime.application import direct_static_update as update

    root = checkout(tmp_path / "other")
    cwd = checkout(tmp_path / "cwd")
    monkeypatch.chdir(cwd)
    backup = tmp_path / "backup"
    path = root / MARKER
    (root / OTHER).write_bytes(b"manual change")
    if mode == "future":
        path.write_bytes(b"99.0.0\n")
    else:
        monkeypatch.setattr("spec_dock.runtime.application.direct_installation.__version__", "0.0.0+unknown")
        if mode == "invalid":
            path.write_bytes(b"private-value")
        if mode == "missing":
            path.unlink()
        if mode == "denied":
            native = os.open

            def deny(name, *args, **kwargs):
                if name == path.name:
                    raise PermissionError
                return native(name, *args, **kwargs)

            monkeypatch.setattr(os, "open", deny)
    before = tree_digest(root)

    def unexpected(*args, **kwargs):
        pytest.fail("target assets touched before refusal")

    for name in (
        "_read_static_file",
        "create_verified_backup",
        "publish_file",
        "retire_file",
        "package_retired_assets",
    ):
        monkeypatch.setattr(update, name, unexpected)
    for flags in (["--dry-run"], [], ["--yes", "--backup-dir", str(backup)]):
        args = ["installation", "update", "--project", str(root), "--offline", *flags]
        assert main([*args, "--json"]) == 3
        output = capsys.readouterr()
        assert not output.err and "private-value" not in output.out
        result = json.loads(output.out)
        assert result["status"] == "failed" and result["effects"] == []
        error = result["error"]
        details = error["details"]
        assert error["code"] == ("SPEC_DOCK_VERSION_MISMATCH" if mode == "future" else "SPEC_DOCK_VERSION_UNVERIFIED")
        assert details["reason"] == (None if mode == "future" else "package_invalid")
        assert details["relation"] == ("package_older" if mode == "future" else "undetermined")
        assert details["expected"] == (__version__ if mode == "future" else None)
        assert details["actual"] == ("99.0.0" if mode == "future" else None)
        assert details["target"] == str(root) and details["path"] == MARKER
        step = details["next_step"]
        assert result["recovery"] == {"instructions": [step], "can_resume": False, "can_rollback": False}
        assert main(args) == 3
        text = capsys.readouterr()
        assert len(text.err.splitlines()) == 1 and text.err.count(step) == 1 and "$WHEEL" in step
        assert not backup.exists() and tree_digest(root) == before


@pytest.mark.parametrize(
    "mode",
    [
        "swap",
        "grow",
        "appear",
        "old",
        "denied",
        "changed",
        "link",
        "invalid",
        "oversize",
        "unknown",
        "distribution",
        "absent",
        "init_only",
        "writer",
        "modified",
        "retired",
    ],
)
def test_update_preserves_inputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], mode: str
) -> None:
    from dataclasses import replace

    from spec_dock.runtime.application import direct_static_update as update

    root = checkout(tmp_path / "root")
    path = root / MARKER
    backup = tmp_path / "backup"
    if mode in ("old", "modified", "retired"):
        path.write_bytes(b"0.9.16\n")
    if mode == "modified":
        (root / OTHER).write_bytes(b"manual")
    if mode == "retired":
        (root / "spec-dock/spec-dock.version").write_bytes(b"manual")
    if mode == "writer":
        (root / "spec-dock/workspace.json").write_text('{"schema_version":4,"writer_protocol":"specdock.writer/v1"}')
        path.write_bytes(b"99.0.0\n")
    if mode in ("appear", "link"):
        path.unlink()
    if mode == "link":
        path.symlink_to("nonexistent")
    if mode in ("invalid", "oversize", "unknown"):
        path.write_bytes({"invalid": b"bad", "oversize": b"x" * 50000, "unknown": b"0.1.2\n"}[mode])
    if mode in ("distribution", "absent", "init_only"):
        assets = tuple(
            a
            if a.path != MARKER
            else replace(a, payload=b"0.1.2\n")
            if mode == "distribution"
            else replace(a, init_only=True)
            for a in package_static_assets()
            if a.path != MARKER or mode != "absent"
        )
        monkeypatch.setattr("spec_dock.runtime.application.direct_installation.package_static_assets", lambda: assets)
    observe = update.observe_marker
    injected = False

    def capture(root, **kwargs):
        nonlocal injected
        result = observe(root, **kwargs)
        if not injected:
            injected = True
            if mode in ("swap", "old"):
                other = tmp_path / "swap"
                other.write_bytes(path.read_bytes())
                other.replace(path)
            if mode == "grow":
                path.write_bytes(b"x" * 50000)
            if mode == "appear":
                path.write_bytes(b"0.9.16\n")
        return result

    monkeypatch.setattr(update, "observe_marker", capture)
    native = os.open

    def intercept(name, *args, **kwargs):
        if name == path.name:
            if mode == "denied":
                raise PermissionError("private-value")
            if mode == "changed":
                raise FileNotFoundError
        return native(name, *args, **kwargs)

    monkeypatch.setattr(os, "open", intercept)
    for flags in (["--dry-run"], ["--yes", "--backup-dir", str(backup)]):
        injected = False
        if mode == "appear" and path.exists():
            path.unlink()
        if mode == "grow":
            path.write_text(__version__ + "\n")
        code = main(["installation", "update", "--target", str(root), "--json", *flags])
        result = json.loads(capsys.readouterr().out)
        assert code == (5 if mode == "denied" else 3), result
        assert result["error"]["code"] == ("LOCAL_IO_FAILED" if mode == "denied" else "PRECONDITION_FAILED")
        assert result["effects"] == [] and not backup.exists() and "private-value" not in str(result)


@pytest.mark.parametrize("fault", ["before", "backup", "restore", "tamper", "swap", "oversize", "swap_missing_parent"])
def test_marker_backup_boundary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], fault: str
) -> None:
    from spec_dock.runtime.application import direct_static_update as update
    from spec_dock.runtime.infra import migration_backup

    root = checkout(tmp_path / "root")
    path = root / MARKER
    path.write_bytes(b"0.9.16\n")
    backup = tmp_path / "backup"
    missing = root / "spec-dock/templates/artifacts"
    if fault == "swap_missing_parent":
        missing.rename(tmp_path / "artifacts")
    copy = migration_backup.copy_tree_at
    create = update.create_verified_backup

    def interrupt(fd, relative, source):
        if fault == "backup" or (fault == "restore" and source == backup / "static"):
            raise OSError("injected")
        copy(fd, relative, source)

    def capture(*args, **kwargs):
        if fault == "before":
            raise OSError("injected")
        result = create(*args, **kwargs)
        if fault == "tamper":
            (backup / "static" / MARKER).write_bytes(b"changed")
        if fault in ("swap", "swap_missing_parent"):
            other = tmp_path / "swap"
            other.write_bytes(path.read_bytes())
            other.replace(path)
        if fault == "oversize":
            path.write_bytes(b"x" * 100000)
        return result

    monkeypatch.setattr(migration_backup, "copy_tree_at", interrupt)
    monkeypatch.setattr(update, "create_verified_backup", capture)
    code = main(["installation", "update", "--target", str(root), "--backup-dir", str(backup), "--yes", "--json"])
    result = json.loads(capsys.readouterr().out)
    assert path.read_bytes() == (b"x" * 100000 if fault == "oversize" else b"0.9.16\n")
    if fault == "before":
        assert code == 5 and result["status"] == "failed" and not result["effects"] and not backup.exists()
        return
    assert code == 6 and result["status"] == "partial" and backup.is_dir()
    verified = fault not in ("backup", "restore")
    data = result["data"]["result"]
    assert data["backup_verified"] is verified and data["restore_verified"] is verified
    if fault == "swap_missing_parent":
        assert not missing.exists()
        assert not data["created_paths"]
        assert all(effect["status"] == "not_attempted" for effect in result["effects"][1:])
        return
    assert result["effects"] == [
        {"kind": "backup", "status": "succeeded" if verified else "unknown", "target": str(backup)},
        {"kind": "installation.change", "status": "not_attempted", "target": MARKER},
    ]


@pytest.mark.parametrize("timing", ["during_verify", "after_mkdir"])
def test_moved_parent_stops_update(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], timing: str
) -> None:
    from spec_dock.runtime.application import direct_static_update as update

    root = checkout(tmp_path / "root")
    parent = root / ".agents"
    (parent / "skills").rename(tmp_path / "saved")
    outside = tmp_path / "outside"
    mkdir = os.mkdir
    create = update.create_missing_parents

    def move_parent():
        parent.rename(outside)
        (parent / "skills").mkdir(parents=True)

    def during_verify(base, path, *, on_created, verify):
        def move_once():
            if not outside.exists():
                move_parent()
            verify()

        create(base, path, on_created=on_created, verify=move_once if parent in path.parents else verify)

    def after_mkdir(path, mode=0o777, *, dir_fd=None):
        mkdir(path, mode, dir_fd=dir_fd)
        if path == "skills" and dir_fd is not None and (parent / "skills").is_dir() and not outside.exists():
            move_parent()

    if timing == "during_verify":
        monkeypatch.setattr(update, "create_missing_parents", during_verify)
    else:
        monkeypatch.setattr(os, "mkdir", after_mkdir)
    backup = tmp_path / "backup"
    code = main(["installation", "update", "--target", str(root), "--backup-dir", str(backup), "--yes", "--json"])
    result = json.loads(capsys.readouterr().out)
    assert outside.is_dir()
    assert code == 6 and result["status"] == "partial" and result["error"]["code"] == "INSTALLATION_INCOMPLETE"
    assert not result["data"]["result"]["created_paths"]
    assert result["effects"][0] == {"kind": "backup", "target": str(backup), "status": "succeeded"}
    effects = result["effects"][1:]
    if timing == "during_verify":
        assert not (outside / "skills").exists()
    else:
        assert (outside / "skills").is_dir()
        assert effects.pop(0) == {"kind": "installation.directory", "target": ".agents/skills", "status": "unknown"}
    assert effects and all(e["kind"] == "installation.create" and e["status"] == "not_attempted" for e in effects)
    assert not any((parent / "skills").iterdir())


@pytest.mark.parametrize("missing", [False, True])
def test_publication_uses_bounded_marker_reader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], missing: bool
) -> None:
    from spec_dock.runtime.application import direct_static_update as update
    from spec_dock.runtime.infra import file_publication

    root = checkout(tmp_path / "root")
    path = root / MARKER
    if missing:
        path.unlink()
    else:
        path.write_bytes(b"0.9.16\n")
    native = file_publication.read_regular_file

    def ordinary(candidate):
        assert candidate != path and not candidate.name.startswith(".install-")
        return native(candidate)

    monkeypatch.setattr(update, "read_regular_file", ordinary)
    monkeypatch.setattr(file_publication, "read_regular_file", ordinary)
    args = ["installation", "update", "--project", str(root), "--json"]
    assert main([*args, "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out)["data"]["result"]["planned_paths"] == [MARKER]
    assert main([*args, "--backup-dir", str(tmp_path / "backup")]) == 3
    assert json.loads(capsys.readouterr().out)["effects"] == []
    assert main([*args, "--backup-dir", str(root / "backup"), "--yes"]) == 3
    assert json.loads(capsys.readouterr().out)["effects"] == []
    assert main([*args, "--backup-dir", str(tmp_path / "backup"), "--yes"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert not result["warnings"] and path.read_bytes() == (__version__ + "\n").encode()


LATE = "spec-dock/templates/cue/issue/design.cue"
SKILL = ".claude/skills/spec-dock/SKILL.md"


def mixed_checkout(root: Path, marker: str) -> Path:
    from tests.integration.test_issue421_claude_skill_retirement import DISTRIBUTED
    from tests.integration.test_issue756_release_0_9_17 import CHANGED

    checkout(root)
    (root / SKILL).parent.mkdir(parents=True)
    (root / SKILL).write_bytes(DISTRIBUTED[SKILL])
    (root / OTHER).write_bytes(CHANGED[OTHER][1].read_bytes())
    (root / OTHER).chmod(0o600)
    (root / LATE).unlink()
    if marker == "old":
        (root / MARKER).write_bytes(b"0.9.16\n")
    if marker == "missing":
        (root / MARKER).unlink()
    return root


@pytest.mark.parametrize("marker", ["old", "missing", "current"])
def test_update_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], marker: str
) -> None:
    from spec_dock.runtime.application import direct_static_update as update

    root = mixed_checkout(tmp_path / "root", marker)
    backup = tmp_path / "backup"
    expected = [OTHER, LATE, SKILL] + ([] if marker == "current" else [MARKER])
    before = {name: (root / name).read_bytes() for name in expected if (root / name).exists()}
    calls = []
    publish = update.publish_file
    retire = update.retire_file

    def record(path, *args, **kwargs):
        calls.append(path.relative_to(root).as_posix())
        assert backup.is_dir()
        return (retire if path == root / SKILL else publish)(path, *args, **kwargs)

    monkeypatch.setattr(update, "publish_file", record)
    monkeypatch.setattr(update, "retire_file", record)
    for dry in (True, False):
        flags = ["--dry-run"] if dry else ["--yes", "--backup-dir", str(backup)]
        assert main(["installation", "update", "--target", str(root), "--json", *flags]) == 0
        result = json.loads(capsys.readouterr().out)
        data = result["data"]["result"]
        assert [e["target"] for e in result["effects"][1:]] == expected
        assert [w["code"] for w in result["warnings"]] == ["CLAUDE_SKILL_LINK_MISSING"]
        if dry:
            assert data["planned_paths"] == [name for name in expected if name != SKILL]
            assert data["planned_retired_paths"] == [SKILL] and not calls
        else:
            assert calls == expected and data["retired_paths"] == [SKILL]
            assert data["created_paths"] == [LATE] + ([MARKER] if marker == "missing" else [])
            assert data["changed_paths"] == [OTHER] + ([MARKER] if marker == "old" else [])
    assert (root / OTHER).stat().st_mode & 0o777 == 0o600
    assert (backup / "static" / OTHER).stat().st_mode & 0o777 == 0o600
    for name in expected:
        saved = backup / "static" / name
        assert saved.read_bytes() == before[name] if name in before else not saved.exists()


@pytest.mark.parametrize("marker", ["old", "missing"])
@pytest.mark.parametrize(
    ("fault", "states"),
    [
        ("ordinary", "sunn"),
        ("before_retire", "ssnn"),
        ("retire_unknown", "ssun"),
        ("retire_confirmed", "sssn"),
        ("before_marker", "sssn"),
        ("marker_unknown", "sssu"),
        ("marker_confirmed", "ssss"),
        ("final", "ssss"),
        ("swap_marker", "ssss"),
        ("swap_asset", "snnn"),
    ],
)
def test_interrupted_order(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    marker: str,
    fault: str,
    states: str,
) -> None:
    from spec_dock.runtime.application import direct_static_update as update
    from spec_dock.runtime.infra.file_publication import FilePublicationIncomplete, FileRetirementIncomplete

    root = mixed_checkout(tmp_path / "root", marker)
    backup = tmp_path / "backup"
    publish = update.publish_file
    retire = update.retire_file
    staged = []

    def interrupt_publish(path, payload, **kwargs):
        if path == root / LATE and fault == "ordinary":
            stage = path.parent / kwargs["stage_name"]
            stage.write_bytes(payload)
            staged.append(stage)
            raise FilePublicationIncomplete("injected")
        if path == root / MARKER and fault == "before_marker":
            raise ValueError("injected")
        published = publish(path, payload, **kwargs)
        if (fault == "swap_marker" and path == root / MARKER) or (fault == "swap_asset" and path == root / OTHER):
            replacement = tmp_path / "replacement"
            replacement.write_bytes(payload)
            replacement.chmod(path.stat().st_mode)
            replacement.replace(path)
        if path == root / MARKER:
            if fault in ("marker_unknown", "marker_confirmed"):
                raise FilePublicationIncomplete("injected", confirmed=fault == "marker_confirmed")
            if fault == "final":
                (backup / "static" / OTHER).write_bytes(b"tampered")

        return published

    def interrupt_retire(path, **kwargs):
        if fault == "before_retire":
            raise ValueError("injected")
        retire(path, **kwargs)
        if fault in ("retire_unknown", "retire_confirmed"):
            raise FileRetirementIncomplete("injected", confirmed=fault == "retire_confirmed")

    monkeypatch.setattr(update, "publish_file", interrupt_publish)
    monkeypatch.setattr(update, "retire_file", interrupt_retire)
    args = ["installation", "update", "--target", str(root), "--json"]
    assert main([*args, "--backup-dir", str(backup), "--yes"]) == 6
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "partial" and result["error"]["code"] == "INSTALLATION_INCOMPLETE"
    data = result["data"]["result"]
    assert data["backup_verified"] and data["restore_verified"] and data["backup_path"] == str(backup)
    assert result["effects"][0] == {"target": str(backup), "kind": "backup", "status": "succeeded"}
    effects = [e for e in result["effects"][1:] if e["kind"] != "installation.stage"]
    assert [e["target"] for e in effects] == [OTHER, LATE, SKILL, MARKER]
    assert [e["status"] for e in effects] == [
        {"s": "succeeded", "u": "unknown", "n": "not_attempted"}[s] for s in states
    ]
    assert data["retired_paths"] == ([SKILL] if states[2] == "s" else [])
    assert data["changed_paths"] == [OTHER] + ([MARKER] if marker == "old" and states[3] == "s" else [])
    assert data["created_paths"] == ([LATE] if states[1] == "s" else []) + (
        [MARKER] if marker == "missing" and states[3] == "s" else []
    )
    assert [w["code"] for w in result["warnings"]] == (["CLAUDE_SKILL_LINK_MISSING"] if states[2] == "s" else [])
    assert (root / SKILL).exists() == (states[2] == "n")
    assert (backup / "static" / SKILL).is_file()
    if staged:
        assert (
            staged[0].exists()
            and {"target": staged[0].relative_to(root).as_posix(), "kind": "installation.stage", "status": "unknown"}
            in result["effects"]
        )
    if states[3] == "n":
        assert (root / MARKER).read_bytes() == b"0.9.16\n" if marker == "old" else not (root / MARKER).exists()
    else:
        assert (root / MARKER).read_text() == __version__ + "\n"
    assert main([*args, "--dry-run"]) == 0
    residual = json.loads(capsys.readouterr().out)
    assert [e["target"] for e in residual["effects"][1:]] == ([LATE] if staged or fault == "swap_asset" else []) + (
        [SKILL] if states[2] == "n" else []
    ) + ([MARKER] if states[3] == "n" else [])


def test_external_wheel_roundtrip(tmp_path: Path) -> None:
    check_distribution(Path(__file__).resolve().parents[2], tmp_path)


def check_distribution(provider: Path, tmp_path: Path) -> None:
    import hashlib
    import shutil
    import subprocess
    import sys
    import zipfile

    from tests.integration.test_issue756_release_0_9_17 import CHANGED

    source = tmp_path / "source"
    shutil.copytree(provider / "src/spec_dock", source / "src/spec_dock", ignore=shutil.ignore_patterns("__pycache__"))
    for filename in ("pyproject.toml", "setup.py", "README.md", "LICENSE"):
        shutil.copyfile(provider / filename, source / filename)
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("PYTHONPATH", "VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "GH_TOKEN", "GITHUB_TOKEN")
    }

    def run(*argv, expected=0):
        command = subprocess.run(argv, cwd=tmp_path, env=env, capture_output=True, text=True, check=False)
        assert command.returncode == expected, (command.stdout, command.stderr)
        return command

    wheels = tmp_path / "wheels"
    run("uv", "build", "--wheel", "--out-dir", str(wheels), str(source))
    (wheel,) = wheels.glob("*.whl")
    venv = tmp_path / "installed"
    run(sys.executable, "-m", "venv", "--without-pip", str(venv))
    python = venv / "bin/python"
    run("uv", "pip", "install", "--python", str(python), str(wheel))
    cli = venv / "bin/spec-dock"

    def invoke(*args, expected=0):
        command = run(str(cli), *args, "--json", expected=expected)
        assert not command.stderr
        return json.loads(command.stdout)

    version = invoke("--version")["data"]["version"]
    assert (
        version
        == run(
            str(python), "-I", "-c", "from importlib.metadata import version; print(version('spec-dock'))"
        ).stdout.strip()
    )
    with zipfile.ZipFile(wheel) as archive:
        inventory = json.loads(archive.read("spec_dock/assets/static-inventory.json"))["files"]
        (item,) = [entry for entry in inventory if entry["path"] == MARKER]
        payload = archive.read("spec_dock/assets/" + item["source"])
        assert payload == (version + "\n").encode() and item["sha256"] == hashlib.sha256(payload).hexdigest()
    fresh = checkout(tmp_path / "fresh", installed=False)
    invoke("installation", "init", str(fresh), "--yes")

    def current(root):
        shown = invoke("installation", "show", "--target", str(root))
        data = shown["data"]["result"]
        assert not shown["warnings"] and data["relation"] == "match"
        assert data["version_file"] == data["package_version"] == version
        classes = {a["path"]: a["classification"] for a in data["assets"]}
        assert all(classes[a["path"]] == "current" for a in inventory if not a["init_only"])

    current(fresh)
    before = tree_digest(fresh)
    root = checkout(tmp_path / "old")
    for name, (_, fixture) in CHANGED.items():
        (root / name).write_bytes(fixture.read_bytes())
    declaration = root / "spec-dock/workspace.json"
    original = declaration.read_bytes()
    user = root / "user.txt"
    user.write_bytes(b"untouched")
    args = ["installation", "update", "--target", str(root)]
    backup = tmp_path / "backup"
    plan = invoke(*args, "--dry-run")
    assert plan["status"] == "planned" and plan["data"]["result"]["planned_paths"] == sorted(CHANGED)
    applied = invoke(*args, "--backup-dir", str(backup), "--yes")
    assert applied["status"] == "succeeded" and applied["data"]["result"]["restore_verified"]
    assert (backup / "static" / MARKER).read_bytes() == b"0.9.16\n"
    current(root)
    plan = invoke(*args, "--dry-run")
    assert plan["status"] == "planned" and not plan["effects"]
    for key in ("planned_paths", "planned_retired_paths"):
        assert not plan["data"]["result"].get(key)
    extra = tmp_path / "extra"
    repeated = invoke(*args, "--backup-dir", str(extra), "--yes")
    assert repeated["status"] == "unchanged" and not repeated["effects"] and not extra.exists()
    (root / MARKER).write_bytes(b"999.0.0\n")
    refused = invoke(*args, "--backup-dir", str(extra), "--yes", expected=3)
    assert refused["error"]["code"] == "SPEC_DOCK_VERSION_MISMATCH" and not refused["effects"]
    assert (root / MARKER).read_bytes() == b"999.0.0\n" and not extra.exists()
    assert declaration.read_bytes() == original and user.read_bytes() == b"untouched" and tree_digest(fresh) == before


@pytest.mark.parametrize("as_json", [True, False])
@pytest.mark.parametrize("fault", ["io", "timeout"])
def test_static_update_reports_failure_without_exception_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], as_json: bool, fault: str
) -> None:
    import errno
    import subprocess

    from spec_dock.runtime.application import direct_static_update as update
    from spec_dock.runtime.infra.git_process import GitProcessError

    root = checkout(tmp_path / "root")
    target = "spec-dock/docs/todo.md"
    (root / target).unlink()
    (root / MARKER).unlink()
    private = str(tmp_path / "private-source")

    def interrupt(path, *args, **kwargs):
        assert path == root / target
        if fault == "io":
            raise PermissionError(errno.EACCES, "denied", private)
        raise GitProcessError(("git",), b"", None, timed_out=True) from subprocess.TimeoutExpired([private], 1)

    monkeypatch.setattr(update, "publish_file", interrupt)
    args = ["installation", "update", "--target", str(root), "--backup-dir", str(tmp_path / "backup"), "--yes"]
    assert main(args + (["--json"] if as_json else [])) == 6
    output = capsys.readouterr()
    assert private not in output.out + output.err
    expected = {"target": target, "exception_type": "PermissionError" if fault == "io" else "TimeoutExpired"}
    if as_json:
        result = json.loads(output.out)
        details = result["error"]["details"]
        assert expected.items() <= details.items()
        assert [e["status"] for e in result["effects"][-2:]] == ["not_attempted", "not_attempted"]
        assert details.get("errno") == (errno.EACCES if fault == "io" else None)
    else:
        for key, value in expected.items():
            assert f"{key}={value}" in output.err
        assert (f"errno={errno.EACCES}" in output.err) == (fault == "io")


@pytest.mark.parametrize("change", ["sibling_commit", "target_commit", "sibling_lock", "uninstall_commit"])
def test_update_checks_target_head_but_allows_another_worktree_to_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], change: str
) -> None:
    from spec_dock.runtime.application import direct_static_update as update

    root = checkout(tmp_path / "root")
    sibling = tmp_path / "sibling"
    commit = (
        "-c",
        "user.name=fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "--allow-empty",
        "-qm",
        "step",
    )
    run_git(root, *commit, mutation=True)
    run_git(root, "worktree", "add", "-b", "sibling", str(sibling), mutation=True)
    if change == "uninstall_commit":
        backup = update.create_verified_backup

        def advance(*args, **kwargs):
            run_git(sibling, *commit, mutation=True)
            return backup(*args, **kwargs)

        monkeypatch.setattr(update, "create_verified_backup", advance)
        code = main([
            "installation",
            "uninstall",
            "--target",
            str(root),
            "--backup-dir",
            str(tmp_path / "backup"),
            "--yes",
            "--json",
        ])
        assert code == 0, capsys.readouterr().out
        assert not (root / MARKER).exists()
        return
    todo = "spec-dock/docs/todo.md"
    for name in (OTHER, todo, MARKER):
        (root / name).unlink()
    publish = update.publish_file

    def change_before_todo(path, *args, **kwargs):
        if path == root / todo:
            if change == "sibling_lock":
                run_git(root, "worktree", "lock", str(sibling), mutation=True)
            else:
                run_git(root if change == "target_commit" else sibling, *commit, mutation=True)
        return publish(path, *args, **kwargs)

    monkeypatch.setattr(update, "publish_file", change_before_todo)
    code = main([
        "installation",
        "update",
        "--target",
        str(root),
        "--backup-dir",
        str(tmp_path / "backup"),
        "--yes",
        "--json",
    ])
    result = json.loads(capsys.readouterr().out)
    if change != "sibling_commit":
        assert code == 6 and result["error"]["details"]["target"] == todo
        assert result["error"]["details"]["change"] == ("locked" if change == "sibling_lock" else "head")
        assert [e["status"] for e in result["effects"][-2:]] == ["not_attempted", "not_attempted"]
    else:
        assert code == 0, result
        assert result["data"]["result"]["created_paths"] == [OTHER, todo, MARKER]
