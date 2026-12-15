"""Canonical check looks at one commit, regardless of the checkout used to start it."""

from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING

import pytest

from spec_dock import __version__
from spec_dock.cli import main
from spec_dock.runtime.application import version_guidance
from spec_dock.runtime.infra.version_marker import VERSION_FILE
from tests.support.canonical_check import code_repository, commit, git, use_assets_with_ignore_rules

if TYPE_CHECKING:
    from pathlib import Path

OLD = b"0.9.16\n"
MISMATCH = "SPEC_DOCK_VERSION_MISMATCH"


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    assets = use_assets_with_ignore_rules(monkeypatch)
    (asset,) = (a for a in assets if a.path == VERSION_FILE)
    assert hashlib.sha256(OLD).hexdigest() in asset.known_old_sha256
    monkeypatch.setattr(version_guidance, "read_guidance", lambda *_: pytest.fail("checkout observation"))
    return code_repository(tmp_path / "consumer", assets)


def test_revision_overrides_checkout(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    current = git(repo, "rev-parse", "HEAD").strip()
    path = repo / VERSION_FILE
    original = path.read_bytes()
    path.write_bytes(OLD)

    def check(sha: str, version: str, *args: str) -> None:
        assert main(["--project", str(repo), "canonical", "check", "--json", *args]) == 0
        out, err = capsys.readouterr()
        payload = json.loads(out)
        data = payload["data"]["result"]
        assert not err and data["valid"] and not data["failures"]
        assert (data["commit"], data["version_file"], data["package_version"]) == (sha, version, __version__)
        assert [w["code"] for w in payload["warnings"]] == ([] if version == __version__ else [MISMATCH])

    check(current, __version__)
    old = commit(repo, "old marker")
    path.write_bytes(original)
    (repo / "spec-dock/workspace.json").write_text("broken")
    check(old, "0.9.16")
    path.write_bytes(OLD)
    check(current, __version__, "--commit", current)


@pytest.mark.parametrize(
    ("case", "expected", "classification", "warning"),
    [
        ("old", "0.9.16", None, True),
        ("other", "77.88.99", "unknown", True),
        ("space", __version__, "unknown", False),
        ("invalid", None, "unknown", True),
        ("missing", None, "missing", False),
        ("link", None, "unsafe", False),
        ("modified", "0.9.16", "unknown", True),
    ],
)
def test_warning_and_violation_are_independent(
    repo: Path,
    capsys: pytest.CaptureFixture[str],
    case: str,
    expected: str | None,
    classification: str | None,
    warning: bool,
) -> None:
    marker = repo / VERSION_FILE
    marker.unlink()
    other = "spec-dock/docs/README.md"
    if case == "link":
        marker.symlink_to("../docs/README.md")
    elif case != "missing":
        marker.write_bytes(
            {"other": b"77.88.99\n", "space": f"{__version__} \n".encode(), "invalid": b"\xff"}.get(case, OLD)
        )
    if case == "modified":
        (repo / other).write_text("local changes")
    sha = commit(repo, case)
    argv = ["--project", str(repo), "canonical", "check"]
    exit_code = 7 if classification else 0
    assert main([*argv, "--json"]) == exit_code
    out, err = capsys.readouterr()
    payload = json.loads(out)
    data = payload["data"]["result"]
    assert not err and payload["schema_version"] == "specdock.cli/v2" and payload["exit_code"] == exit_code
    assert data["commit"] == sha and data["version_file"] == expected
    assert data["valid"] is (classification is None)
    assert [w["code"] for w in payload["warnings"]] == ([MISMATCH] if warning else [])
    if warning:
        details = payload["warnings"][0]["details"]
        assert set(details) == {"path", "expected", "actual", "next_step"}
        assert (details["path"], details["expected"], details["actual"]) == (VERSION_FILE, __version__, expected)
    if classification:
        (failure,) = data["failures"]
        assert failure["code"] == "STATIC_ASSET_INVALID"
        assert failure["details"]["classification"] == classification
        assert failure["details"]["path"] == (other if case == "modified" else VERSION_FILE)
        assert payload["error"]["code"] == "CANONICAL_CHECK_FAILED"
        assert payload["recovery"]["instructions"] == [failure["details"]["next_step"]]
    else:
        assert data["failures"] == [] and payload["error"] is None and payload["recovery"] is None
    assert main(argv) == exit_code
    out, err = capsys.readouterr()
    assert f"commit={sha}" in out and out.count(f"warning [{MISMATCH}]") == int(warning)
    assert err.count(f"warning [{MISMATCH}]") == int(warning)
    assert "checkout=" not in err and ("CANONICAL_CHECK_FAILED" in err) == bool(classification)
