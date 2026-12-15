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
