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
