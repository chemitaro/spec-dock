from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

from tests.cli_runtime.experiments.test_issue716_diff import contents, restore
from tests.support.canonical_repo import configure, git

if TYPE_CHECKING:
    from tests.support.canonical_scopes import CanonicalWorld


def remove(world: CanonicalWorld, created: Path, *flags: str) -> tuple[int, dict]:
    return world.run("experiment", "remove", "exp-a", "--path", str(created), *flags)


def test_remove_clean_and_retire_id(world: CanonicalWorld, created: Path, base: str) -> None:
    other = world.tmp_path.resolve() / "exp-b"
    assert world.run("experiment", "create", "exp-b", "iss-2003", "--base", base, "--path", str(other), "--yes")[0] == 0
    before = git(world.main, "show-ref")
    for args in ((), ("--yes", "--dry-run")):
        code, payload = remove(world, created, *args)
        assert code == 0 and payload["status"] == "planned" and created.exists(), payload
    code, payload = remove(world, created, "--yes")
    assert code == 0 and payload["status"] == "succeeded" and not created.exists(), payload
    assert git(world.main, "show-ref") == before and other.exists()
    assert world.run("experiment", "show", "exp-a")[0] == 4
    assert [item["experiment_id"] for item in world.run("experiment", "list")[1]["data"]["result"]["items"]] == [
        "exp-b"
    ]
    assert (
        world.run("experiment", "create", "exp-a", "iss-2003", "--base", base, "--path", str(created), "--yes")[0] == 3
    )


@pytest.mark.parametrize("change", ["committed", "staged", "unstaged", "untracked", "ignored", "reverted", "internal"])
def test_remove_requires_disposition(world: CanonicalWorld, created: Path, change: str) -> None:
    side = created / "spec-dock/.agent/experiment-spec"
    issue = side / world.relative("issue", 2003)
    file = issue / "design.md"
    original = file.read_bytes()
    if change == "untracked":
        (issue / "new").touch()
    elif change == "ignored":
        (issue / ".workbench").mkdir()
        (issue / ".workbench/memo").touch()
    elif change == "internal":
        (side / ".git/notes").touch()
    else:
        file.write_text("proposal")
        if change in ("committed", "reverted"):
            configure(side)
            git(side, "commit", "-qam", "proposal")
        if change == "reverted":
            file.write_bytes(original)
            git(side, "commit", "-qam", "undo")
        if change == "staged":
            git(side, "add", "-A")
            file.write_bytes(original)
    code, payload = remove(world, created, "--yes")
    assert code == 3 and not payload["effects"] and created.exists()
    assert world.run("experiment", "diff", "exp-a")[0] == 0
    assert remove(world, created, "--discard", "--yes")[0] == 0
    assert not created.exists()


@pytest.mark.parametrize(
    "change", ["wrong", "head", "stage", "untracked", "ignored", "skip", "locked", "ref", "selection", "stash", "lock"]
)
def test_remove_preserves_product_and_other_refs(world: CanonicalWorld, created: Path, change: str) -> None:
    side = created / "spec-dock/.agent/experiment-spec"
    file = created / "spec-dock/workspace.json"
    target = created
    if change == "wrong":
        target = world.main
    elif change == "head":
        git(created, "commit", "--allow-empty", "-qm", "product")
    elif change == "stage":
        old = file.read_bytes()
        file.write_text("edit")
        git(created, "add", "-A")
        file.write_bytes(old)
    elif change == "untracked":
        (created / "tmp").touch()
    elif change == "ignored":
        (created / "spec-dock/.agent/extra").touch()
    elif change == "skip":
        git(created, "update-index", "--skip-worktree", str(file))
        file.write_text("edit")
    elif change == "locked":
        git(world.main, "worktree", "lock", str(created))
    elif change == "ref":
        git(side, "branch", "other")
    elif change == "selection":
        world.select("iss-02003", 2003, checkout=created)
    elif change == "stash":
        configure(side)
        (side / world.relative("issue", 2003) / "design.md").write_text("edit")
        git(side, "stash")
    elif change == "lock":
        (side / ".git/index.lock").touch()
    code, payload = remove(world, target, "--yes", "--discard")
    assert code == 3 and not payload["effects"] and created.exists(), payload


def test_remove_save_independent_recovery(world: CanonicalWorld, created: Path) -> None:
    side = created / "spec-dock/.agent/experiment-spec"
    configure(side)
    initial = contents(side)
    issue = world.relative("issue", 2003)
    file = side / issue / "requirement.md"
    file.write_text("commit only")
    git(side, "commit", "-qam", "proposal")
    file.write_text("index only")
    git(side, "add", "-A")
    file.write_bytes(b"disk\x00")
    (side / issue / ".workbench").mkdir()
    (side / issue / ".workbench/memo").write_text("ignored")
    final = contents(side)
    normal = git(created, "clean", "-nd")
    forced = git(created, "clean", "-nffdx")
    assert ".agent" not in normal and ".agent" in forced, (normal, forced)
    code, preview = remove(world, created, "--save", "--dry-run", "--yes")
    assert code == 0, preview
    saved = Path(preview["data"]["result"]["saved"])
    assert not saved.exists() and created.exists()
    code, payload = remove(world, created, "--save", "--yes")
    assert code == 0 and not created.exists(), payload
    assert saved == world.main / ".git/spec-dock-experiments/v1/saved/exp-a"
    assert json.loads((saved / "record.json").read_text())["phase"] == "ready"
    patch = json.loads((saved / "patch.json").read_text())
    assert restore(initial, patch) == final
    copy = saved / "sidecar"
    assert contents(copy) == final and (copy / issue / ".workbench/memo").read_text() == "ignored"
    assert git(copy, "show", f"HEAD:{issue}/requirement.md") == "commit only"
    assert git(copy, "show", f":{issue}/requirement.md") == "index only"
    git(copy, "fsck", "--full")


@pytest.mark.parametrize("fault", ["occupied", "saving", "mismatch", "edited", "removing", "during", "after"])
def test_remove_failures(world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    import shutil

    from spec_dock.runtime.infra import experiment_removal as removal, experiment_store as store

    saved = world.main / ".git/spec-dock-experiments/v1/saved/exp-a"
    side = created / "spec-dock/.agent/experiment-spec"
    file = side / world.relative("issue", 2003) / "plan.md"
    file.write_text("proposal")
    write = store.write_record
    preserve = removal.preserve
    delete = removal.remove_worktree
    copy = shutil.copytree

    def fail(*args: Any, **kwargs: Any) -> None:
        raise OSError("injected IO")

    if fault == "occupied":
        saved.parent.mkdir(mode=0o700)
        saved.mkdir()
    if fault == "saving":
        monkeypatch.setattr(removal, "preserve", fail)
    if fault == "mismatch":

        def damaged(src: Path, dst: Path, *args: Any, **kwargs: Any) -> Path:
            result = copy(src, dst, *args, **kwargs)
            if dst == saved / "sidecar":
                (dst / "extra").touch()
            return result

        monkeypatch.setattr(shutil, "copytree", damaged)
    if fault == "edited":

        def edit(*args: Any, **kwargs: Any) -> None:
            preserve(*args, **kwargs)
            file.write_text("another edit")

        monkeypatch.setattr(removal, "preserve", edit)
    if fault in ("removing", "after"):

        def interrupt(path: Path, record: dict[str, object]) -> None:
            if record["phase"] == "removed":
                fail()
            write(path, record)
            if fault == "removing":
                fail()

        monkeypatch.setattr(store, "write_record", interrupt)
    if fault == "during":

        def interrupted(root: Path, target: Path) -> None:
            delete(root, target)
            fail()

        monkeypatch.setattr(removal, "remove_worktree", interrupted)
    code, payload = remove(world, created, "--save", "--yes")
    assert code == payload["exit_code"] == (3 if fault == "occupied" else 6), payload
    assert payload["error"]["code"] == (
        "EXPERIMENT_BLOCKED" if fault in ("occupied", "edited") else "EXPERIMENT_IO_FAILED"
    )
    effects = payload["effects"]
    if fault == "occupied":
        assert not effects and payload["status"] == "failed"
    else:
        assert payload["status"] == "partial"
        assert effects[0] == {"kind": "experiment.save.create", "target": str(saved), "status": "succeeded"}
    if fault in ("edited", "removing", "during", "after"):
        assert effects[1]["status"] == "succeeded"
        assert (saved / "sidecar" / file.relative_to(side)).read_text() == "proposal"
    if fault in ("during", "after"):
        assert not created.exists()
        assert {
            "kind": "git.worktree.remove",
            "status": "unknown" if fault == "during" else "succeeded",
            "target": str(created),
        } in effects
    else:
        assert created.exists()
    state = world.run("experiment", "show", "exp-a")[1]["data"]["result"]
    assert state["state"] == ("removing" if fault in ("removing", "during", "after") else "ready")


def test_remove_rejects_external_sidecar_storage(world: CanonicalWorld, created: Path) -> None:
    side = created / "spec-dock/.agent/experiment-spec"
    git(side, "config", "core.worktree", str(world.main))
    code, payload = remove(world, created, "--discard", "--yes")
    assert code == 3 and not payload["effects"] and created.exists(), payload


def test_remove_rechecks_saved_copy_before_deletion(
    world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.infra import experiment_removal as removal

    preserve = removal.preserve

    def replaced(*args: Any, **kwargs: Any) -> None:
        preserve(*args, **kwargs)
        (args[0] / "patch.json").write_text("[]")

    monkeypatch.setattr(removal, "preserve", replaced)
    (created / "spec-dock/.agent/experiment-spec" / world.relative("issue", 2003) / "plan.md").write_text("proposal")
    code, payload = remove(world, created, "--save", "--yes")
    assert code == 6 and payload["error"]["code"] == "EXPERIMENT_BLOCKED" and created.exists(), payload
