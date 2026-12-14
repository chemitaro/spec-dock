from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import shutil
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock.runtime.application import experiments
from spec_dock.runtime.infra import experiment_removal as removal, experiment_store as store
from tests.cli_runtime.experiments.test_issue716_diff import contents, restore
from tests.cli_runtime.experiments.test_issue716_remove import remove
from tests.support.canonical_repo import configure, git

if TYPE_CHECKING:
    from spec_dock.runtime.infra.experiment_files import Observation
    from tests.support.canonical_scopes import CanonicalWorld


def no_delete(*args: object) -> None:
    pytest.fail("unexpected worktree removal")


@pytest.mark.parametrize("apply", [False, True])
@pytest.mark.parametrize("change", ["bytes", "mode", "add", "delete", "ignored", "index"])
def test_snapshot_observe(
    world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch, change: str, apply: bool
) -> None:
    side = created / store.SIDECAR
    issue = side / world.relative("issue", 2003)
    file = issue / "plan.md"
    file.write_bytes(b"one")
    observe = experiments.observe

    def edit(record: store.Record) -> Observation:
        observed = observe(record)
        if change == "bytes":
            file.write_bytes(b"two")
        elif change == "mode":
            file.chmod(0o755)
        elif change == "add":
            (issue / "new").touch()
        elif change == "delete":
            file.unlink()
        elif change == "ignored":
            (issue / ".workbench").mkdir()
            (issue / ".workbench/note").touch()
        else:
            git(side, "add", "-A")
        return observed

    monkeypatch.setattr(experiments, "observe", edit)
    monkeypatch.setattr(removal, "remove_worktree", no_delete)
    code, data = remove(world, created, "--save", *(["--yes"] if apply else []))
    assert code == 3 and data["error"]["code"] == "EXPERIMENT_BLOCKED" and not data["effects"]
    private = world.main / ".git/spec-dock-experiments/v1"
    assert created.exists() and not (private / "saved").exists()
    assert json.loads((private / "records/exp-a.json").read_text())["phase"] == "ready"


@pytest.mark.parametrize(
    "fault",
    [
        "during",
        "before",
        "corrupt",
        "saved",
        "source",
        "removed-copy",
        "late",
        "late-copy",
        "late-loop",
        "late-source-loop",
        "late-notdir",
        "late-source-notdir",
        "stale",
    ],
)
def test_snapshot_preserve(world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    side = created / store.SIDECAR
    file = side / world.relative("issue", 2003) / "new"
    file.write_bytes(b"proposal")
    private = world.main / ".git/spec-dock-experiments/v1"
    saved = private / "saved/exp-a"
    copy = shutil.copytree
    preserve = removal.preserve
    write = store.write_record
    observe = experiments.observe

    def copying(src: Path, dst: Path, *args: Any, **kwargs: Any) -> Path:
        if src == side and fault == "during":
            file.write_bytes(b"modified")
        result = copy(src, dst, *args, **kwargs)
        if src == side and fault == "corrupt":
            (dst / "extra").touch()
        return result

    def saving(*args: Any, **kwargs: Any) -> None:
        if fault == "before":
            file.unlink()
        preserve(*args, **kwargs)
        if fault == "saved":
            (saved / "patch.json").write_text("[]")
        elif fault == "removed-copy":
            (saved / "patch.json").unlink()
        elif fault == "source":
            file.unlink()

    def publish(path: Path, value: store.Record) -> None:
        write(path, value)
        if fault == "late":
            file.unlink()
        if fault.endswith(("loop", "notdir")):
            directory = side if "source" in fault else saved / "sidecar"
            directory.rename(directory.with_name("original"))
            directory.symlink_to(directory.name if fault.endswith("loop") else saved / "record.json/child")
        if fault == "late-copy":
            (saved / "sidecar" / file.relative_to(side)).write_bytes(b"replaced")

    def stale(record: store.Record) -> Observation:
        observed = observe(record)
        return replace(observed, final=observed.initial)

    if fault == "stale":
        monkeypatch.setattr(experiments, "observe", stale)
    monkeypatch.setattr(shutil, "copytree", copying)
    monkeypatch.setattr(removal, "preserve", saving)
    monkeypatch.setattr(store, "write_record", publish)
    monkeypatch.setattr(removal, "remove_worktree", no_delete)
    code, data = remove(world, created, "--save", "--yes")
    assert code == 6 and created.exists() and saved.is_dir()
    assert data["error"]["code"] == ("EXPERIMENT_IO_FAILED" if fault in ("corrupt", "stale") else "EXPERIMENT_BLOCKED")
    if fault.endswith(("loop", "notdir")):
        details = data["error"]["details"]
        assert details["stage"] == "verify" and details["saved_ref"]["experiment_id"] == "exp-a"
    late = fault.startswith("late")
    assert json.loads((private / "records/exp-a.json").read_text())["phase"] == ("removing" if late else "ready")
    unknown = fault in ("before", "during", "corrupt", "stale")
    assert [e["status"] for e in data["effects"]] == ["succeeded", "unknown" if unknown else "succeeded"] + (
        ["succeeded"] if late else []
    )


def test_snapshot_replay(world: CanonicalWorld, created: Path) -> None:
    side = created / store.SIDECAR
    configure(side)
    issue = world.relative("issue", 2003)
    initial = contents(side)
    doc = side / issue / "requirement.md"
    doc.write_text("commit only")
    git(side, "commit", "-qam", "proposal")
    doc.write_text("index only")
    git(side, "add", "-A")
    doc.write_bytes(b"\x00\xff")
    (side / issue / "plan.md").unlink()
    (side / issue / "design.md").chmod(0o755)
    (side / issue / "new").write_text("added")
    excludes = world.tmp_path / "excludes"
    excludes.write_text("private-note\n")
    config = world.tmp_path / "source-config"
    git(side, "config", "--file", str(config), "core.excludesFile", str(excludes))
    git(
        side,
        "config",
        "--file",
        str(world.tmp_path / "home/.gitconfig"),
        f"includeIf.gitdir:{side}/.git.path",
        str(config),
    )
    note = issue / "private-note"
    (side / note).write_text("ignored")
    assert git(side, "check-ignore", str(note)) == str(note)
    code, data = remove(world, created, "--save", "--yes")
    assert code == 0 and not created.exists(), data
    saved = Path(data["data"]["result"]["saved"])
    copy = saved / "sidecar"
    assert not git(copy, "check-ignore", str(note), check=False)
    record = json.loads((saved / "record.json").read_text())
    assert git(copy, "rev-list", "--max-parents=0", "HEAD") == record["initial"]
    final = contents(copy)
    assert final.pop(str(note)) == ("100644", b"ignored")
    assert restore(initial, json.loads((saved / "patch.json").read_text())) == final
    assert git(copy, "show", f"HEAD:{issue}/requirement.md") == "commit only"
    assert git(copy, "show", f":{issue}/requirement.md") == "index only"


def test_snapshot_sync_scan_error(world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import os

    saved = world.main / ".git/spec-dock-experiments/v1/saved/exp-a"
    scan = os.scandir
    interrupted = False

    def scandir(path: Any) -> Any:
        nonlocal interrupted
        if path == str(saved) and not interrupted:
            interrupted = True
            raise OSError("scan unavailable")
        return scan(path)

    monkeypatch.setattr(os, "scandir", scandir)
    code, data = remove(world, created, "--save", "--yes")
    assert interrupted and code == 6 and created.exists()
    assert data["error"]["code"] == "EXPERIMENT_IO_FAILED"
    assert [e["status"] for e in data["effects"]] == ["succeeded", "unknown"]


@pytest.mark.parametrize("flags", [(), ("--yes",)])
def test_snapshot_destination_unreadable(
    world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch, flags: tuple[str, ...]
) -> None:
    import os

    saved = world.main / ".git/spec-dock-experiments/v1/saved/exp-a"
    saved.parent.mkdir(mode=0o700)
    lstat = os.lstat

    def denied(path: Any, *args: Any, **kwargs: Any) -> Any:
        if Path(path) == saved:
            raise PermissionError("private path")
        return lstat(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(os, "lstat", denied)
        code, data = remove(world, created, "--save", *flags)
    assert code == 5 and data["error"]["code"] == "EXPERIMENT_IO_FAILED"
    assert not data["effects"] and created.exists() and not saved.exists()
