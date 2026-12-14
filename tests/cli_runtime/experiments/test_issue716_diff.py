from __future__ import annotations

import base64
import os
from typing import TYPE_CHECKING

import pytest

from tests.cli_runtime.experiments.test_issue716_observe import fingerprint
from tests.support.canonical_repo import configure, git

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.canonical_scopes import CanonicalWorld


def contents(side: Path) -> dict[str, tuple[str, bytes]]:
    return {
        str(path.relative_to(side)): ("100755" if path.stat().st_mode & 0o100 else "100644", path.read_bytes())
        for path in side.glob("*-*/**/*")
        if path.is_file() and ".workbench" not in path.parts and path.parts[len(side.parts)] != "spec-dock"
    }


def restore(files: dict[str, tuple[str, bytes]], patch: list[dict[str, str]]) -> dict[str, tuple[str, bytes]]:
    keys = [(entry["op"], entry["path"]) for entry in patch]
    assert keys == sorted(set(keys))
    result = files.copy()
    for entry in patch:
        if entry["op"] == "delete":
            del result[entry["path"]]
        else:
            assert entry["op"] == "put"
            result[entry["path"]] = (entry["mode"], base64.b64decode(entry["content_base64"], validate=True))
    return result


def test_diff_final_disk_and_independent_replay(world: CanonicalWorld, created: Path) -> None:
    side = created / "spec-dock/.agent/experiment-spec"
    configure(side)
    initial = contents(side)
    issue = side / world.relative("issue", 2003)

    def diff() -> list[dict[str, str]]:
        before = fingerprint(created, world.main / ".git")
        code, payload = world.run("experiment", "diff", "exp-a")
        assert code == 0, payload
        assert not payload["effects"] and fingerprint(created, world.main / ".git") == before
        return payload["data"]["result"]["patch"]

    assert diff() == []
    (issue / "requirement.md").write_text("committed")
    git(side, "commit", "-qam", "edit")
    (issue / "design.md").rename(issue / "renamed")
    (issue / "report.md").unlink()
    (issue / "report.md").mkdir()
    (issue / "report.md/nested").write_bytes(b"\x00\xff")
    git(side, "add", "-A")
    (issue / "renamed").write_text("disk")
    (issue / "plan.md").chmod(0o755)
    (issue / "a\nb").write_bytes(b"\x80\x00")
    (issue / ".workbench").mkdir()
    (issue / ".workbench/memo").write_text("secret")
    (side / world.relative("initiative", 1) / "plan.md").write_text("ancestor")
    patch = diff()
    assert restore(initial, patch) == contents(side)
    (world.catalog / world.relative("issue", 2003) / "plan.md").write_text("canonical")
    git(world.catalog, "commit", "-qam", "advance")
    assert diff() == patch
    git(side, "add", "-A")
    git(side, "commit", "-qm", "second")
    git(side, "restore", "--source=HEAD~2", "--staged", "--worktree", ".")
    assert diff() == []
    flags = world.run("experiment", "show", "exp-a")[1]["data"]["result"]["changes"]
    assert flags["committed"] and flags["staged"] and flags["ignored"]


@pytest.mark.parametrize("bad", ["symlink", "hardlink", "fifo", "outside", "nested", "conflict"])
def test_diff_rejects_unsafe_content(world: CanonicalWorld, created: Path, bad: str) -> None:
    side = created / "spec-dock/.agent/experiment-spec"
    issue = side / world.relative("issue", 2003)
    if bad == "symlink":
        (issue / "file").symlink_to(world.catalog)
    elif bad == "hardlink":
        (issue / "file").hardlink_to(issue / "plan.md")
    elif bad == "fifo":
        os.mkfifo(issue / "file")
    elif bad == "outside":
        (side / "outside").touch()
    elif bad == "nested":
        (issue / ".git").mkdir()
    else:
        oid = git(side, "rev-parse", f"HEAD:{issue.relative_to(side)}/plan.md")
        git(
            side, "update-index", "--index-info", input=f"100644 {oid} 2\t{issue.relative_to(side)}/conflict\n".encode()
        )
    code, payload = world.run("experiment", "diff", "exp-a")
    assert code == 3 and not payload["effects"] and payload["error"]["code"] == "EXPERIMENT_BLOCKED"
