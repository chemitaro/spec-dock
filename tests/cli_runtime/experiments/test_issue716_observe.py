from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING

import pytest

from tests.support.canonical_repo import configure, git

if TYPE_CHECKING:
    from pathlib import Path

    from tests.support.canonical_scopes import CanonicalWorld


def fingerprint(*roots: Path) -> dict[str, tuple[int, str]]:
    return {
        str(path): (path.lstat().st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest())
        for root in roots
        for path in root.rglob("*")
        if not path.is_symlink() and path.is_file()
    }


def test_observe_inventory(world: CanonicalWorld, base: str) -> None:
    assert world.run("experiment", "list")[1]["data"]["result"] == {"items": []}
    code, payload = world.run("experiment", "show", "exp-a")
    assert code == payload["exit_code"] == 4 and payload["status"] == "failed"
    assert payload["error"]["code"] == "EXPERIMENT_NOT_FOUND" and not payload["effects"]
    for name in ("exp-b", "exp-a"):
        target = world.tmp_path.resolve() / name
        assert (
            world.run("experiment", "create", name, "iss-2003", "--base", base, "--path", str(target), "--yes")[0] == 0
        )
    manual = world.worktree("manual")
    marker = manual / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(exist_ok=True)
    marker.write_text("{}")
    roots = (world.main / ".git", world.tmp_path / "exp-a", world.tmp_path / "exp-b")
    before = fingerprint(*roots)
    code, payload = world.run("experiment", "list")
    assert code == 0, payload
    items = payload["data"]["result"]["items"]
    assert [item["experiment_id"] for item in items] == ["exp-a", "exp-b"]
    assert all(item["editable"] and item["state"] == "ready" for item in items)
    assert world.run("experiment", "show", "exp-a")[1]["data"]["result"] == items[0]
    assert before == fingerprint(*roots)


def test_observe_all_edit_flags(world: CanonicalWorld, created: Path) -> None:
    side = created / "spec-dock/.agent/experiment-spec"
    configure(side)
    issue = side / world.relative("issue", 2003)
    (issue / "requirement.md").write_text("commit")
    git(side, "commit", "-qam", "edit")
    (issue / "design.md").write_text("stage")
    git(side, "add", "-A")
    (issue / "design.md").write_text("dirty")
    (issue / "new").touch()
    (issue / ".workbench").mkdir()
    (issue / ".workbench/note").touch()
    before = fingerprint(created)
    code, payload = world.run("experiment", "show", "exp-a")
    assert code == 0, payload
    assert payload["data"]["result"]["changes"] == dict.fromkeys(
        ["committed", "staged", "unstaged", "untracked", "ignored"], True
    )
    assert before == fingerprint(created)


@pytest.mark.parametrize(
    "damage",
    [
        "worktree",
        "sidecar",
        "marker",
        "link",
        "registration",
        "remote",
        "gitdir",
        "corrupt",
        "version",
        "creating",
        "removing",
        "removed",
    ],
)
def test_observe_damage(world: CanonicalWorld, created: Path, damage: str) -> None:
    side = created / "spec-dock/.agent/experiment-spec"
    path = world.main / ".git/spec-dock-experiments/v1/records/exp-a.json"
    record = json.loads(path.read_text())
    if damage in ("worktree", "sidecar"):
        (created if damage == "worktree" else side).rename(created.parent / "gone")
    elif damage == "marker":
        (side / "spec-dock/.agent/experiment.json").write_text("{}")
    elif damage == "link":
        link = created / "spec-dock/initiatives"
        link.unlink()
        link.symlink_to(world.catalog)
    elif damage == "registration":
        (created / ".git").write_text("gitdir: /invalid")
    elif damage == "remote":
        git(side, "remote", "add", "other", str(world.main))
    elif damage == "gitdir":
        (side / ".git").rename(side / "old")
        (side / ".git").symlink_to("old")
    elif damage == "corrupt":
        del record["base"]
    elif damage == "version":
        record["version"] = True
    else:
        record["phase"] = damage
        if damage in ("removing", "removed"):
            record["disposition"] = "clean"
        if damage == "creating":
            record.pop("digest")
            record.update(identity=None, initial=None)
    path.write_text(json.dumps(record))
    before = fingerprint(created, path.parent)
    code, payload = world.run("experiment", "list")
    if damage in ("corrupt", "version"):
        assert code != 0, payload
    else:
        assert code == 0, payload
        items = payload["data"]["result"]["items"]
        if damage == "removed":
            assert not items
        else:
            expected = (
                damage
                if damage in ("creating", "removing")
                else "missing"
                if damage in ("worktree", "sidecar")
                else "invalid"
            )
            assert items[0]["state"] == expected and not items[0]["editable"], items
    for args in (("diff", "exp-a"), ("remove", "exp-a", "--path", str(created), "--yes", "--discard")):
        assert world.run("experiment", *args)[0] != 0
    assert before == fingerprint(created, path.parent)


def test_observe_marker_refusals(world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application.canonical_errors import EXPERIMENT_PROTECTED_RECOVERY
    from spec_dock.runtime.application.canonical_link import link_after_command

    side = created / "spec-dock/.agent/experiment-spec"
    commands = (
        ("experiment", "list"),
        ("experiment", "show", "exp-a"),
        ("experiment", "diff", "exp-a"),
        ("experiment", "remove", "exp-a", "--path", str(created)),
        ("experiment", "create", "exp-b", "iss-1", "--path", "/new", "--base", "b" * 40),
        ("canonical", "link"),
        ("work", "start", "iss-1"),
        ("work", "finish", "iss-1"),
        ("scope", "close", "iss-1"),
        ("dependency", "add", "--from", "iss-1", "--to", "iss-2"),
    )
    for broken in (False, True):
        if broken:
            for root in (created, side):
                (root / "spec-dock/.agent/experiment.json").write_text("{")
        for root in (created, created / "spec-dock", side, side / world.relative("issue", 2003)):
            with monkeypatch.context() as patch:
                patch.chdir(root)
                for args in commands:
                    code, payload = world.run(*args)
                    assert (
                        code == 3
                        and payload["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
                        and not payload["effects"]
                    ), payload
        for root in (created, side):
            for args in commands:
                code, payload = world.run(*args, checkout=root)
                assert (
                    code == 3 and payload["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT" and not payload["effects"]
                ), payload
        code, status = world.run("canonical", "status", checkout=created)
        assert code == 0 and status["warnings"] and status["data"]["link"]["status"] == "problem"
        assert all(status["data"][item]["status"] == "skipped" for item in ("tools", "access"))
        assert link_after_command(created).link["state"] == "skipped"
    (created / "spec-dock/.agent/experiment.json").write_text('{"sidecar":"spec-dock canonical link"}')
    for action in ("remove", "bootstrap"):
        code, payload = world.run("worktree", action, str(created), "--yes")
        assert code == 3 and payload["error"]["code"] == "CANONICAL_EXPERIMENT_PROTECTED"
        assert EXPERIMENT_PROTECTED_RECOVERY in str(payload) and "spec-dock canonical link" not in str(payload)


def test_observe_normal_checkout_operations_leave_sidecar_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.support.legacy_contracts_g1 import chain_world

    world = chain_world(tmp_path, monkeypatch, capsys, write=True)
    git(world.catalog, "add", "-A")
    git(world.catalog, "commit", "-qm", "base")
    assert world.run("scope", "show", "iss-3")[0] == 0
    created = tmp_path.resolve() / "exp-a"
    code, payload = world.run(
        "experiment",
        "create",
        "exp-a",
        "iss-3",
        "--path",
        str(created),
        "--base",
        git(world.catalog, "rev-parse", "HEAD"),
        "--yes",
    )
    assert code == 0, payload
    before = fingerprint(created)
    other = world.worktree("other")
    for root, args in (
        (world.main, ("canonical", "link")),
        (other, ("work", "start", "iss-3", "--branch", "other")),
        (other, ("workspace", "sync")),
    ):
        code, payload = world.run(*args, checkout=root)
        assert code == 0, payload
        assert fingerprint(created) == before
