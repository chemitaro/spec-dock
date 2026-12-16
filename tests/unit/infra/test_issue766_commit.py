from __future__ import annotations

import subprocess
from typing import TYPE_CHECKING

import pytest

import spec_dock
from spec_dock.runtime.application import version_guidance
from spec_dock.runtime.infra.version_marker import VERSION_FILE
from tests.support.canonical_repo import configure, git

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.parametrize("algorithm", ["sha1", "sha256"])
@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        (b"0.9.10\n", None),
        (b"0.9.9\n", "checkout_older"),
        (b"0.9.11\n", "package_older"),
        (b"1.0." + b"1" * 59 + b"\n", "package_older"),
        (b"1.0." + b"1" * 60 + b"\n", "invalid"),
        (b"bad", "invalid"),
        (None, "missing"),
        ("link", "unsafe"),
        ("parent", "unsafe"),
        ("gitlink", "unsafe"),
    ],
)
def test_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, algorithm: str, payload: bytes | str | None, reason: str | None
) -> None:
    subprocess.run(["git", "init", "-q", f"--object-format={algorithm}", str(tmp_path)], check=True)
    configure(tmp_path)
    marker = tmp_path / VERSION_FILE
    marker.parent.mkdir(parents=True)
    if isinstance(payload, bytes):
        marker.write_bytes(payload)
    elif payload == "link":
        marker.symlink_to("other")
    elif payload == "parent":
        marker.parent.rmdir()
        marker.parent.write_bytes(b"bad")
    elif payload == "gitlink":
        git(
            tmp_path,
            "update-index",
            "--add",
            "--cacheinfo",
            f"160000,{'1' * (40 if algorithm == 'sha1' else 64)},{VERSION_FILE}",
        )
    if payload != "gitlink":
        git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "--allow-empty", "-qm", "seed")
    tip = git(tmp_path, "rev-parse", "HEAD")
    if isinstance(payload, bytes):
        marker.write_bytes(b"9.9.9\n")
        git(tmp_path, "commit", "-qam", "new")
        git(tmp_path, "replace", tip, "HEAD")
    monkeypatch.setenv("GIT_DIR", "/missing")
    monkeypatch.setattr(spec_dock, "__version__", "0.9.10")
    error = version_guidance.commit_guidance(tmp_path, tip, timeout=5)
    if not reason:
        assert error is None
    else:
        assert error and error.details["commit"] == tip
        assert (error.details["reason"] or error.details["relation"]) == reason


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("old", "unreadable"),
        ("size", "invalid"),
        ("timeout", "unreadable"),
        ("duplicates", "unreadable"),
        ("length", "changed"),
        ("name", "unreadable"),
        ("mode", "unreadable"),
    ],
)
def test_responses(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str, expected: str) -> None:
    from spec_dock.runtime.infra.commit_marker import observe_commit

    calls = []

    def run(argv, **kwargs):
        env = kwargs["env"]
        assert env["GIT_NO_LAZY_FETCH"] == env["GIT_NO_REPLACE_OBJECTS"] == "1"
        assert "GIT_DIR" not in env and env["GIT_ALLOW_PROTOCOL"] == ""
        calls.append(argv)
        if "config" in argv:
            return subprocess.CompletedProcess(argv, 0, b"remote.test.promisor true\n", b"")
        if "--no-lazy-fetch" in argv:
            return subprocess.CompletedProcess(argv, 129 if case == "old" else 0, b"", b"")
        if case == "timeout":
            raise subprocess.TimeoutExpired(argv, 1)
        if "ls-tree" in argv:
            kind = b"100644 blob" if argv[-1] == "spec-dock-version" else b"040000 tree"
            if case == "mode":
                kind = b"012345 tree"
            data = kind + b" " + b"b" * 40 + b"\t" + (b"other" if case == "name" else argv[-1].encode()) + b"\0"
            if case == "duplicates":
                data *= 2
        else:
            assert argv[-1] == "b" * 40
            data = {"-t": b"blob\n", "-s": b"65\n" if case == "size" else b"7\n", "blob": b"x"}[argv[-2]]
        return subprocess.CompletedProcess(argv, 0, data, b"")

    monkeypatch.setattr(subprocess, "run", run)
    assert observe_commit(tmp_path, "a" * 40, timeout=1) == expected
    if case == "old":
        assert not any("ls-tree" in call for call in calls)
    if case == "size":
        assert not any("blob" in call for call in calls)


def test_missing_promisor_blob(tmp_path: Path) -> None:
    from spec_dock.runtime.infra.commit_marker import observe_commit

    git(tmp_path, "init", "-q")
    configure(tmp_path)
    marker = tmp_path / VERSION_FILE
    marker.parent.mkdir(parents=True)
    marker.write_bytes(b"0.9.10\n")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-qm", "seed")
    tip = git(tmp_path, "rev-parse", "HEAD")
    oid = git(tmp_path, "rev-parse", f"HEAD:{VERSION_FILE}")
    (tmp_path / ".git/objects" / oid[:2] / oid[2:]).unlink()
    git(tmp_path, "config", "remote.origin.promisor", "true")
    git(tmp_path, "config", "remote.origin.url", str(tmp_path / "absent"))
    git(tmp_path, "config", "remote.origin.uploadpack", f"touch '{tmp_path}/contacted'")
    assert observe_commit(tmp_path, tip, timeout=5) == "unreadable"
    assert not (tmp_path / "contacted").exists()
