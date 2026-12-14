"""iss-00744: unregister one retired checkout without touching its remaining files."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

import pytest

from spec_dock.cli import main
from spec_dock.runtime.domain.canonical_sync_state import CatalogSyncState, RegistryEntry, SyncRegistry
from spec_dock.runtime.infra.canonical_registry import registry_path, write_registry_locked
from spec_dock.runtime.infra.canonical_state import catalog_state_dir


@dataclass
class World:
    base: Path
    root: Path
    entry: RegistryEntry
    capture: pytest.CaptureFixture[str]

    @property
    def catalog(self) -> Path:
        return Path(self.entry.catalog)

    @property
    def state(self) -> Path:
        return catalog_state_dir(self.root, self.entry.catalog)

    def run(self, *args: str, expected: int = 0) -> dict[str, Any]:
        code = main(["canonical", "unregister", "--catalog", self.entry.catalog, *args, "--json"])
        output = self.capture.readouterr()
        assert code == expected, output
        assert not output.err
        return json.loads(output.out)


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> World:
    base = tmp_path.resolve()
    monkeypatch.chdir(base)
    monkeypatch.setenv("HOME", str(base))
    monkeypatch.setenv("XDG_STATE_HOME", str(base / "xdg"))
    checkout = base / "retired clone"
    entry = RegistryEntry(str(checkout / "spec-dock/.canonical"), str(checkout), "example/repo", "/usr/bin/git", "now")
    created = World(base, base / "xdg/spec-dock", entry, capsys)
    write_registry_locked(created.root, SyncRegistry("launchd", (entry,)))
    return created


def _snapshot(base: Path) -> dict[Path, bytes | Path | None]:
    return {p: p.readlink() if p.is_symlink() else p.read_bytes() if p.is_file() else None for p in base.rglob("*")}


MISSING = [
    ["declaration"],
    ["catalog"],
    ["declaration", "catalog"],
    ["main_checkout", "declaration", "catalog"],
]


def _prepare(world: World, missing: list[str], state: str) -> None:
    if "main_checkout" not in missing:
        world.catalog.parent.mkdir(parents=True)
        (world.catalog.parent / "initiatives").symlink_to(".canonical")
    if "catalog" not in missing:
        world.catalog.mkdir()
        (world.catalog / "draft.md").write_text("unsaved")
    if "declaration" not in missing:
        (world.catalog.parent / "workspace.json").write_text("invalid")
    if state != "absent":
        world.state.mkdir(parents=True)
    if state == "full":
        (world.state / "state.json").write_text(json.dumps(CatalogSyncState(world.entry.catalog, "now").to_json()))
    if state == "lock":
        (world.state / "cycle.lock").touch()


@pytest.mark.parametrize("missing", MISSING)
@pytest.mark.parametrize("state", ["full", "absent"])
@pytest.mark.parametrize("args", [[], ["--dry-run"], ["--yes", "--dry-run"]])
def test_plan_is_read_only(world: World, missing: list[str], state: str, args: list[str]) -> None:
    _prepare(world, missing, state)
    before = _snapshot(world.base)
    result = world.run(*args)
    assert result["schema_version"] == "specdock.cli/v2" and result["status"] == "planned"
    assert result["data"]["kind"] == "canonical-unregister"
    data = result["data"]["result"]
    assert data["entry"] == world.entry.to_json()
    assert data["missing"] == missing
    assert data["registry_path"] == str(registry_path(world.root))
    assert data["state_path"] == str(world.state) and data["state_present"] is (state == "full")
    assert all(term in data["notice"] for term in ("mount", "baseline", "holds", "errors", "backup", "canonical link"))
    planned = [("canonical.registry", data["registry_path"])]
    if state == "full":
        planned.append(("canonical.state", data["state_path"]))
    assert result["effects"] == [{"kind": kind, "target": path, "status": "planned"} for kind, path in planned]
    assert main(["canonical", "unregister", "--catalog", world.entry.catalog, *args]) == 0
    text = world.capture.readouterr().out
    assert all(
        value in text
        for value in (
            *missing,
            data["notice"],
            data["state_path"],
            data["registry_path"],
            *world.entry.to_json().keys(),
        )
    )
    assert all(f"effect {kind} status=planned" in text for kind, _ in planned)
    assert _snapshot(world.base) == before


@pytest.mark.parametrize("value", ["", "relative", "/a/.", "/a/../b", "/a//b", "//a", "/a/", "/bad\npath", "/bad\x7f"])
@pytest.mark.parametrize("name", ["--catalog", "--state-root"])
def test_reject_ambiguous_paths(world: World, name: str, value: str) -> None:
    args = [] if name == "--catalog" else ["--catalog", world.entry.catalog]
    assert main(["canonical", "unregister", *args, name, value, "--json"]) == 2
    assert json.loads(world.capture.readouterr().out)["error"]["code"] == "USAGE_ERROR"


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["--catalog", "/x", "--catalog=/x"],
        ["--catalog=/x", "--state-root=/a", "--state-root", "/a"],
        ["--catalog=/x", "--project=/a"],
        ["--catalog=/x", "--expect-current=iss-1"],
        ["--catalog=/x", "--expect-backend=github"],
    ],
)
def test_reject_missing_repeated_or_project_options(world: World, args: list[str]) -> None:
    assert main(["canonical", "unregister", *args, "--json"]) == 2
    assert json.loads(world.capture.readouterr().out)["error"]["code"] == "USAGE_ERROR"


@pytest.mark.parametrize(
    ("problem", "error"),
    [
        ("active", "REGISTRATION_ACTIVE"),
        ("experiment", "EXPERIMENT_PROTECTED"),
        ("missing", "NOT_REGISTERED"),
        ("different", "NOT_REGISTERED"),
        ("duplicate", "UNREGISTER_UNSAFE"),
        ("main", "UNREGISTER_UNSAFE"),
        ("collision", "UNREGISTER_UNSAFE"),
        ("denied", "UNREGISTER_UNSAFE"),
        ("unknown", "REGISTRY_UNREADABLE"),
        ("duplicate_key", "REGISTRY_UNREADABLE"),
        ("broken", "REGISTRY_UNREADABLE"),
        ("null", "REGISTRY_UNREADABLE"),
        ("state_null", "STATE_UNREADABLE"),
        ("state_broken", "STATE_UNREADABLE"),
        ("ambiguous_owner", "STATE_UNREADABLE"),
        ("owner", "UNREGISTER_UNSAFE"),
        ("unexpected", "UNREGISTER_UNSAFE"),
        ("file", "UNREGISTER_UNSAFE"),
        ("dangling", "UNREGISTER_UNSAFE"),
        ("parent", "UNREGISTER_UNSAFE"),
        ("checkout", "UNREGISTER_UNSAFE"),
        ("catalogs", "UNREGISTER_UNSAFE"),
        ("key", "UNREGISTER_UNSAFE"),
        ("state_link", "UNREGISTER_UNSAFE"),
        ("lock_link", "UNREGISTER_UNSAFE"),
        ("registry_link", "UNREGISTER_UNSAFE"),
    ],
)
def test_refuse_without_changes(world: World, problem: str, error: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from dataclasses import replace

    from spec_dock.runtime.infra import canonical_state

    _prepare(world, [] if problem == "active" else ["catalog"], "full")
    registry = registry_path(world.root)
    entry = world.entry
    state = world.state / "state.json"
    checkout = Path(entry.main_checkout)
    if problem == "experiment":
        marker = world.catalog.parent / ".agent/experiment.json"
        marker.parent.mkdir()
        marker.touch()
    elif problem == "missing":
        registry.unlink()
    elif problem == "different":
        write_registry_locked(world.root, SyncRegistry(None, (replace(entry, catalog=entry.catalog.upper()),)))
    elif problem == "duplicate":
        write_registry_locked(world.root, SyncRegistry(None, (entry, entry)))
    elif problem == "main":
        write_registry_locked(world.root, SyncRegistry(None, (replace(entry, main_checkout=str(world.base)),)))
    elif problem == "collision":
        other = replace(entry, catalog=str(world.base / "other/spec-dock/.canonical"))
        write_registry_locked(world.root, SyncRegistry(None, (entry, other)))
        key = world.state.name
        monkeypatch.setattr(canonical_state, "state_key", lambda _: key)
    elif problem == "denied":
        original = Path.lstat

        def denied(path: Path) -> Any:
            if path == world.catalog:
                raise PermissionError("denied")
            return original(path)

        monkeypatch.setattr(Path, "lstat", denied)
    elif problem in {"unknown", "duplicate_key"}:
        field = '"extra": 1,' if problem == "unknown" else '"version": 1,'
        registry.write_text("{" + field + registry.read_text()[1:])
    elif problem in {"broken", "null"}:
        registry.write_text("{" if problem == "broken" else "null")
    elif problem in {"state_null", "state_broken"}:
        state.write_text("null" if problem == "state_null" else "{")
    elif problem == "ambiguous_owner":
        state.write_text('{"catalog":"/another",' + state.read_text()[1:])
    elif problem == "owner":
        state.write_text(json.dumps(CatalogSyncState("/another", "now").to_json()))
    elif problem == "unexpected":
        (world.state / "notes").touch()
    elif problem == "file":
        world.catalog.touch()
    elif problem == "dangling":
        world.catalog.symlink_to("gone")
    elif problem in {"parent", "checkout", "catalogs", "key", "state_link", "lock_link", "registry_link"}:
        path = {
            "parent": world.catalog.parent,
            "checkout": checkout,
            "catalogs": world.state.parent,
            "key": world.state,
            "state_link": state,
            "lock_link": world.state / "cycle.lock",
            "registry_link": registry,
        }[problem]
        if problem == "lock_link":
            path.touch()
        path.symlink_to(path.rename(world.base / "destination"))
    before = _snapshot(world.base)
    for args in ([], ["--yes"]):
        result = world.run(*args, expected=3)
        assert result["error"]["code"] == "CANONICAL_" + error
        assert result["recovery"]["instructions"] and result["effects"] == []
        assert _snapshot(world.base) == before


def test_state_root_is_explicit_and_cwd_experiment_is_protected(world: World) -> None:
    other = world.base / "other"
    assert world.run("--state-root", str(other), expected=3)["error"]["code"] == "CANONICAL_NOT_REGISTERED"
    assert not other.exists()
    world.root.rename(other)
    assert world.run("--state-root", str(other))["data"]["result"]["registry_path"] == str(registry_path(other))
    marker = world.base / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(parents=True)
    marker.touch()
    assert (
        world.run("--state-root", str(other), "--yes", expected=3)["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
    )


@pytest.mark.parametrize("missing", MISSING)
@pytest.mark.parametrize("state", ["full", "absent", "empty", "lock"])
def test_only_target_registration_and_state_disappear(
    world: World, missing: list[str], state: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.application.canonical_sync import SyncContext, sync_catalog
    from spec_dock.runtime.infra import canonical_scheduling
    from spec_dock.runtime.infra.canonical_registry import read_registry
    from tests.support.canonical_sync import FakeScheduler

    _prepare(world, missing, state)
    scheduler = FakeScheduler(installed=True)
    monkeypatch.setattr(canonical_scheduling, "scheduler_for", lambda *args, **kwargs: scheduler)
    checkout = Path(world.entry.main_checkout)
    if checkout.is_dir():
        (checkout / ".git/info").mkdir(parents=True)
        (checkout / ".git/info/exclude").write_text("keep")
        (checkout / ".git/HEAD").write_text("ref: refs/heads/main")
    (world.root / "snapshot").write_text("keep")
    before = _snapshot(checkout)
    result = world.run("--yes")
    assert result["status"] == "succeeded"
    assert result["data"]["result"]["state_present"] is (state != "absent")
    assert [(e["kind"], e["status"]) for e in result["effects"]] == [
        ("canonical.registry", "succeeded"),
        ("canonical.state", "unchanged" if state == "absent" else "succeeded"),
    ]
    assert not world.state.exists() and _snapshot(checkout) == before
    assert (world.root / "snapshot").read_text() == "keep"
    assert read_registry(world.root) == SyncRegistry("launchd", ())
    assert scheduler.installed and scheduler.calls == []
    assert world.run("--yes", expected=3)["error"]["code"] == "CANONICAL_NOT_REGISTERED"
    stale = sync_catalog(world.entry, SyncContext(world.root), registered=True)
    assert (stale.result, stale.skipped_reason) == ("skipped", "unregistered")
    assert not (world.state / "state.json").exists()


@pytest.mark.parametrize("lock", ["registry", "cycle"])
def test_busy_does_not_modify_state(world: World, lock: str) -> None:
    import subprocess
    import sys

    _prepare(world, ["catalog"], "lock")
    path = world.root if lock == "registry" else world.state / "cycle.lock"
    script = """
import fcntl, os, sys
fd = os.open(sys.argv[1], os.O_RDONLY)
fcntl.flock(fd, fcntl.LOCK_EX)
print("ready", flush=True)
sys.stdin.read()
"""
    with subprocess.Popen(
        [sys.executable, "-c", script, str(path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as child:
        assert child.stdout and child.stdout.readline() == b"ready\n"
        before = _snapshot(world.base)
        try:
            result = world.run("--yes", expected=3)
            assert result["error"]["code"] == "CANONICAL_LOCK_BUSY" and result["effects"] == []
            assert before == _snapshot(world.base)
        finally:
            child.communicate()
    assert world.run("--yes")["status"] == "succeeded"


@pytest.mark.parametrize("change", ["replace", "gone", "recovered", "partly_recovered", "append"])
@pytest.mark.parametrize("boundary", ["registry", "cycle"])
def test_recheck_at_both_locks(world: World, monkeypatch: pytest.MonkeyPatch, change: str, boundary: str) -> None:
    from contextlib import contextmanager
    from dataclasses import replace

    from spec_dock.runtime.application import canonical_unregister
    from spec_dock.runtime.infra.canonical_registry import read_registry

    _prepare(world, ["catalog", "declaration"], "full")
    clone = replace(world.entry, main_checkout="/other", catalog="/other/spec-dock/.canonical")
    other = replace(clone, main_checkout="/third", catalog="/third/spec-dock/.canonical", repository="o/s")
    other_state = catalog_state_dir(world.root, clone.catalog)
    other_state.mkdir()
    (other_state / "state.json").write_text("keep")
    write_registry_locked(world.root, SyncRegistry("loop", (clone, world.entry)))
    name = "directory_lock" if boundary == "registry" else "cycle_lock"
    original = getattr(canonical_unregister, name)

    @contextmanager
    def at_lock(*args: Any, **kwargs: Any) -> Any:
        with original(*args, **kwargs):
            if change == "gone":
                write_registry_locked(world.root, SyncRegistry("loop", (clone,)))
            elif change == "replace":
                write_registry_locked(
                    world.root, SyncRegistry("loop", (clone, replace(world.entry, registered_at="later")))
                )
            elif change == "append":
                write_registry_locked(world.root, SyncRegistry("systemd", (clone, world.entry, other)))
            else:
                world.catalog.mkdir()
                if change == "recovered":
                    (world.catalog.parent / "workspace.json").touch()
            yield

    monkeypatch.setattr(canonical_unregister, name, at_lock)
    if change == "append":
        world.run("--yes")
        assert read_registry(world.root) == SyncRegistry("systemd", (clone, other))
    else:
        before = (world.state / "state.json").read_bytes()
        result = world.run("--yes", expected=3)
        assert result["error"]["code"] == "CANONICAL_UNREGISTER_UNSAFE" and result["effects"] == []
        assert (world.state / "state.json").read_bytes() == before
        entries = read_registry(world.root).catalogs
        assert len(entries) == (1 if change == "gone" else 2)
        if change == "replace":
            assert entries[1].registered_at == "later"
    assert (other_state / "state.json").read_text() == "keep"


@pytest.mark.parametrize(
    ("fault", "code", "statuses"),
    [
        ("before", 5, ["failed", "not_attempted"]),
        ("fsync", 6, ["unknown", "not_attempted"]),
        ("unreadable", 6, ["unknown", "not_attempted"]),
        ("cleanup", 6, ["succeeded", "unknown"]),
    ],
)
def test_write_failures_report_uncertainty(
    world: World, monkeypatch: pytest.MonkeyPatch, fault: str, code: int, statuses: list[str]
) -> None:
    import os
    import stat

    from spec_dock.runtime.application import canonical_unregister
    from spec_dock.runtime.infra.canonical_registry import read_registry

    _prepare(world, ["catalog"], "full")
    registry = registry_path(world.root)
    original = os.fsync

    def fsync(fd: int) -> None:
        if fault == "before" or (fault in ("fsync", "unreadable") and stat.S_ISDIR(os.fstat(fd).st_mode)):
            if fault == "unreadable":
                registry.write_text("{")
            raise OSError("injected failure")
        original(fd)

    def cleanup(root: Path, catalog: str) -> bool:
        (world.state / "state.json").unlink()
        raise OSError("partial deletion")

    monkeypatch.setattr(os, "fsync", fsync)
    monkeypatch.setattr(canonical_unregister, "remove_catalog_state", cleanup)
    result = world.run("--yes", expected=code)
    assert result["status"] == ("failed" if code == 5 else "partial")
    assert result["error"]["code"] == "CANONICAL_UNREGISTER_FAILED"
    assert [e["status"] for e in result["effects"]] == statuses
    assert [e["target"] for e in result["effects"]] == [str(registry), str(world.state)]
    assert "inspect" in str(result["recovery"]["instructions"]).lower()
    assert (world.state / "state.json").exists() == (fault != "cleanup")
    if fault == "unreadable":
        assert registry.read_text() == "{"
    else:
        assert bool(read_registry(world.root).catalogs) == (fault == "before")


def test_both_locks_span_publication_and_cleanup(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    import fcntl
    import os

    from spec_dock.runtime.application import canonical_unregister

    _prepare(world, ["catalog"], "lock")
    descriptors = [os.open(path, os.O_RDONLY) for path in (world.root, world.state / "cycle.lock")]
    checked = []

    def check_locks() -> None:
        for fd in descriptors:
            with pytest.raises(BlockingIOError):
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    original = canonical_unregister.remove_catalog_state

    def write(root: Path, registry: SyncRegistry) -> None:
        check_locks()
        checked.append("write")
        write_registry_locked(root, registry)

    def remove(root: Path, catalog: str) -> bool:
        check_locks()
        checked.append("remove")
        return original(root, catalog)

    monkeypatch.setattr(canonical_unregister, "write_registry_locked", write)
    monkeypatch.setattr(canonical_unregister, "remove_catalog_state", remove)
    try:
        world.run("--yes")
        assert checked == ["write", "remove"]
        for fd in descriptors:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    finally:
        for fd in descriptors:
            os.close(fd)


def test_recovery_commands_select_the_right_registration_and_clear_both_failures(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from dataclasses import replace
    import shlex

    from spec_dock.runtime.infra.canonical_registry import read_registry
    from tests.support.canonical_sync import SyncPair

    pair = SyncPair.create(tmp_path, monkeypatch, capsys, link=False)
    assert pair.run(pair.a, "canonical", "link")[0] == 0
    monkeypatch.chdir(tmp_path)
    root = tmp_path / "my 'state"
    pair.state_root.rename(root)
    healthy = replace(read_registry(root).catalogs[0], repository="github.com/o/healthy")
    checkout = tmp_path / "retired 'clone"
    gone = replace(
        healthy,
        repository="github.com/o/gone",
        main_checkout=str(checkout),
        catalog=str(checkout / "spec-dock/.canonical"),
    )
    write_registry_locked(root, SyncRegistry("launchd", (healthy, gone)))
    sync = ["canonical", "sync", "--registered", "--state-root", str(root)]

    def run(args: list[str], expected: int) -> Any:
        code = main([*args, "--json"])
        result = json.loads(capsys.readouterr().out)
        assert code == expected, result
        return result

    def check_preview(text: str, state_root: Path) -> None:
        assert "--yes" not in text
        command = text[text.index("spec-dock canonical unregister") :].split("--dry-run")[0] + "--dry-run"
        words = shlex.split(command)
        assert words == [
            "spec-dock",
            "canonical",
            "unregister",
            "--catalog",
            gone.catalog,
            "--state-root",
            str(state_root),
            "--dry-run",
        ]
        assert run(words[1:], 0)["data"]["result"]["entry"] == gone.to_json()

    pair.write(pair.a, "pending.md", "save locally")
    pair.advance(31)
    result = run(sync, 6)
    assert result["error"]["code"] == "CANONICAL_NOT_LINKED"
    assert result["data"]["catalogs"][0]["pushed"]
    step = result["data"]["catalogs"][1]["error"]["next_step"]
    assert step.startswith("spec-dock canonical link")
    check_preview(step, root)
    check_preview(" ".join(result["recovery"]["instructions"]), root)
    assert main(sync) == 3
    check_preview(capsys.readouterr().err, root)
    root.rename(pair.state_root)
    root = pair.state_root
    listing = ["todo", "list", "--all-repositories"]
    for args in (listing, ["todo", "list", "--repository", "o/gone"]):
        result = run(args, 0)
        row = next(row for row in result["data"]["result"]["repositories"] if row["catalog"] == gone.catalog)
        assert row["problem"]["code"] == "TODO_REPOSITORY_UNREADABLE"
        check_preview(row["problem"]["next_step"], root)
        warning = next(w for w in result["warnings"] if w["code"] == "TODO_REPOSITORY_UNREADABLE")
        check_preview(warning["details"]["next_step"], root)
        assert main(args) == 0
        check_preview(capsys.readouterr().out, root)
    show = ["todo", "show", "o/gone/t-1234"]
    result = run(show, 3)
    check_preview(result["error"]["details"]["next_step"], root)
    check_preview(" ".join(result["recovery"]["instructions"]), root)
    assert main(show) == 3
    check_preview(capsys.readouterr().err, root)
    run(["canonical", "unregister", "--catalog", gone.catalog, "--yes"], 0)
    assert [row["catalog"] for row in run(sync[:3], 0)["data"]["catalogs"]] == [healthy.catalog]
    assert [row["catalog"] for row in run(listing, 0)["data"]["result"]["repositories"]] == [healthy.catalog]


def test_multiple_sync_failures_keep_per_catalog_instructions(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    from dataclasses import replace
    from datetime import datetime, timezone

    from spec_dock.runtime.application import canonical_sync
    from spec_dock.runtime.application.todo_aggregate import summary_todos

    first = replace(world.entry, repository=None)
    others = tuple(
        replace(first, main_checkout=str(world.base / name), catalog=str(world.base / name / "spec-dock/.canonical"))
        for name in ("second", "third")
    )
    write_registry_locked(world.root, SyncRegistry(None, (first, *others)))
    original = Path.iterdir

    def denied(path: Path) -> Any:
        if path == world.catalog:
            raise PermissionError("denied")
        return original(path)

    monkeypatch.setattr(Path, "iterdir", denied)
    monkeypatch.setattr(canonical_sync, "initial_baseline", lambda *args, **kwargs: None)
    assert main(["canonical", "sync", "--registered", "--json"]) == 3
    result = json.loads(world.capture.readouterr().out)
    assert result["error"]["code"] == "OS_ACCESS_DENIED"
    rows = result["data"]["catalogs"]
    assert "unregister" not in rows[0]["error"]["next_step"]
    instructions = result["recovery"]["instructions"]
    assert instructions[0] == "spec-dock canonical status"
    for index, entry in enumerate(others, 1):
        step = rows[index]["error"]["next_step"]
        assert entry.catalog in step and others[2 - index].catalog not in step
        assert instructions[index] == step and "--yes" not in step
    summary = summary_todos(world.catalog, first.main_checkout, now=datetime.now(timezone.utc))
    assert "unregister" not in str(summary)


def test_single_sync_with_and_without_registration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.support.canonical_sync import SyncPair

    pair = SyncPair.create(tmp_path, monkeypatch, capsys, link=False)
    for registered in (False, True):
        if registered:
            assert pair.run(pair.a, "canonical", "link")[0] == 0
            pair.catalog(pair.a).rename(tmp_path / "moved")
        code, result = pair.sync(pair.a)
        assert code == 3 and result["error"]["code"] == "CANONICAL_NOT_LINKED"
        instructions = result["recovery"]["instructions"]
        assert instructions[0] == "spec-dock canonical link"
        target = str(pair.catalog(pair.a)) if registered else "PATH"
        assert f"canonical unregister --catalog {target} " in instructions[1]
        assert instructions[1] in result["error"]["details"]["next_step"]
        assert "--yes" not in str(instructions)


@pytest.mark.parametrize("unsafe", ["relative", "/path\nnext", "/ghp_sanitizeme/catalog"])
def test_unsafe_catalog_is_not_in_a_copyable_preview(world: World, unsafe: str) -> None:
    from dataclasses import replace

    entry = replace(world.entry, catalog=unsafe)
    write_registry_locked(world.root, SyncRegistry("launchd", (entry,)))
    assert main(["todo", "list", "--all-repositories", "--json"]) == 0
    result = json.loads(world.capture.readouterr().out)
    step = result["warnings"][0]["details"]["next_step"]
    assert "canonical unregister --catalog PATH --state-root ROOT --dry-run" in step
    assert unsafe not in step and "--yes" not in step
