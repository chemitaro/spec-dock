"""Canonical `dependency` command contracts kept from the legacy-mode tests (iss-00440).

Replaces the common-contract tests of tests/cli_runtime/test_issue413_dependency.py, which stored `depends_on`
in schema-3 `.meta.json` files. Canonical edges are GitHub blocked-by relations.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from spec_dock.cli import main
from spec_dock.runtime.infra.tree_backup import tree_digest
from tests.support.canonical_writes import WriteWorld

if TYPE_CHECKING:
    from pathlib import Path


def _world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> WriteWorld:
    world = WriteWorld.create(tmp_path, monkeypatch, capsys)
    world.scope("initiative", 1, "plan")
    world.scope("epic", 2, "core", parent=1)
    world.scope("issue", 3, "leaf", parent=2)
    world.scope("epic", 4, "spare", parent=1)
    return world


def _catalog(world: WriteWorld) -> str:
    return tree_digest(world.catalog)


def test_dependency_add_dry_run_plans_edges_without_writing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = _world(tmp_path, monkeypatch, capsys)
    before = _catalog(world)
    code, payload = world.run("dependency", "add", "--from", "epic-00002", "--to", "epic-00004", "--dry-run")
    assert (code, payload["status"]) == (0, "planned"), payload
    data = payload["data"]["result"]
    assert data["can_apply"] is True and data["blockers"] == [] and data["changed"] is False
    assert payload["effects"] == [{"kind": "dependency-edge", "status": "planned", "target": "epic-00002->epic-00004"}]
    assert world.writes() == [] and world.changesets() == [] and _catalog(world) == before
    assert world.fake().issue(2).blocked_by == []


def test_dependency_duplicate_add_is_unchanged_with_an_unchanged_effect(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = _world(tmp_path, monkeypatch, capsys)
    world.edit(lambda fake: fake.block(2, by=4))
    record_before = _catalog(world)
    code, payload = world.run("dependency", "add", "--from", "epic-00002", "--to", "epic-00004")
    assert (code, payload["status"]) == (0, "unchanged"), payload
    assert payload["data"]["result"]["changed"] is False
    assert payload["effects"] == [
        {"kind": "dependency-edge", "status": "unchanged", "target": "epic-00002->epic-00004"}
    ]
    assert world.writes() == [] and _catalog(world) == record_before


@pytest.mark.parametrize("guard", [("--expect-backend", "local"), ("--expect-current", "init-00001")])
def test_dependency_mutation_target_guards_refuse_before_any_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], guard: tuple[str, str]
) -> None:
    world = _world(tmp_path, monkeypatch, capsys)
    world.select("iss-00003", 3)
    record = next((world.main / "spec-dock/.agent/work-target").iterdir())
    selected, before = record.read_bytes(), _catalog(world)
    code, payload = world.run("dependency", "add", "--from", "@epic", "--to", "epic-00004", *guard)
    assert (code, payload["error"]["code"], payload["effects"]) == (3, "PRECONDITION_FAILED", []), payload
    assert world.writes() == [] and record.read_bytes() == selected and _catalog(world) == before
    code, payload = world.run("dependency", "add", "--from", "@epic", "--to", "epic-00004", "--expect-current", "@epic")
    assert (code, payload["error"]["code"]) == (3, "PRECONDITION_FAILED"), payload
    code, payload = world.run(
        "dependency", "add", "--from", "@epic", "--to", "epic-00004", "--expect-current", "iss-00003"
    )
    assert code == 0, payload
    assert payload["effects"] == [
        {"kind": "dependency-edge", "status": "succeeded", "target": "epic-00002->epic-00004"}
    ]
    assert record.read_bytes() == selected


@pytest.mark.parametrize(
    "edge",
    [("epic-00002", "epic-00002"), ("iss-00003", "epic-00002"), ("epic-00002", "iss-00003")],
)
def test_dependency_add_rejects_self_and_ancestry_edges_before_writes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], edge: tuple[str, str]
) -> None:
    world = _world(tmp_path, monkeypatch, capsys)
    before = _catalog(world)
    code, payload = world.run("dependency", "add", "--from", edge[0], "--to", edge[1])
    assert (code, payload["error"]["code"], payload["effects"]) == (3, "PRECONDITION_FAILED", []), payload
    assert world.writes() == [] and _catalog(world) == before


def test_dependency_add_rejects_an_inherited_wait_cycle_before_writes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = _world(tmp_path, monkeypatch, capsys)
    world.scope("issue", 5, "other leaf", parent=4)
    world.edit(lambda fake: fake.block(4, by=2))  # epic-00004 (and so iss-00005) waits for epic-00002
    code, payload = world.run("dependency", "add", "--from", "iss-00003", "--to", "iss-00005")
    assert (code, payload["error"]["code"], payload["effects"]) == (3, "PRECONDITION_FAILED", []), payload
    assert "CYCLE" in payload["error"]["message"].upper()
    assert world.writes() == []


def test_dependency_mutation_proceeds_while_start_exclusion_is_held(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from spec_dock.runtime.infra.start_lock import StartLock

    world = _world(tmp_path, monkeypatch, capsys)
    with StartLock(world.main / ".git", timeout=0):
        code, payload = world.run("dependency", "add", "--from", "epic-00002", "--to", "epic-00004")
    assert code == 0, payload
    assert payload["data"]["result"]["changed"] is True
    assert [item[1] for item in world.writes()] == ["repos/example/repo/issues/2/dependencies/blocked_by"]


@pytest.mark.parametrize("view", ["declared", "effective", None])
def test_dependency_text_view_distinguishes_declared_from_inherited_edges(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], view: str | None
) -> None:
    world = _world(tmp_path, monkeypatch, capsys)
    world.edit(lambda fake: fake.block(2, by=4))
    options = ["--view", view] if view else []
    assert main(["--project", str(world.main), "dependency", "list", "iss-00003", *options]) == 0
    output = capsys.readouterr()
    assert output.err == "" and "scope_id=iss-00003" in output.out
    if view == "declared":
        assert "declared=[]" in output.out and "effective=" not in output.out and "epic-00004" not in output.out
    elif view == "effective":
        assert 'effective=["epic-00004"]' in output.out and "declared=" not in output.out
    else:
        assert "declared=[]" in output.out and 'effective=["epic-00004"]' in output.out


@pytest.mark.parametrize(
    "command", [("scope", "list"), ("dependency", "list", "iss-00003"), ("dependency", "check", "iss-00003")]
)
def test_readonly_previews_preserve_readiness_and_leave_all_inputs_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], command: tuple[str, ...]
) -> None:
    world = _world(tmp_path, monkeypatch, capsys)
    world.edit(lambda fake: fake.block(2, by=4))
    before = tree_digest(world.main)
    code, payload = world.run(*command, "--dry-run")
    assert (code, payload["status"]) == (0, "planned"), payload
    assert payload["data"]["result"]["can_apply"] is True and payload["effects"] == []
    if command[1] == "check":
        assert payload["data"]["result"]["ready"] is False
    assert tree_digest(world.main) == before and world.writes() == [] and world.changesets() == []


@pytest.mark.parametrize(
    ("action", "present", "would_change", "notice"),
    [
        ("add", False, True, ""),
        ("add", True, False, "登録済み・変更なし"),
        ("remove", True, True, ""),
        ("remove", False, False, "未登録・変更なし"),
    ],
)
def test_preview_direct_dependency(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    action: str,
    present: bool,
    would_change: bool,
    notice: str,
) -> None:
    world = _world(tmp_path, monkeypatch, capsys)
    if present:
        world.edit(lambda fake: fake.block(2, by=4))
    before = _catalog(world)
    declared = ["epic-00004"] if present else []
    args = ["dependency", action, "--from", "epic-2", "--to", "epic-4", "--dry-run"]
    if action == "remove" and not present:
        args.append("--missing-ok")

    def check_state() -> None:
        assert world.fake().issue(2).blocked_by == ([["example/repo", 4]] if present else [])
        code, listing = world.run("dependency", "list", "epic-2", "--view", "declared")
        assert code == 0 and listing["data"]["result"]["declared"] == declared
        assert world.writes() == [] and _catalog(world) == before

    for _ in range(2):
        code, payload = world.run(*args)
        assert (code, payload["status"], payload["error"]) == (0, "planned", None), payload
        data = payload["data"]["result"]
        assert data["scope_id"] == "epic-00002" and data["declared"] == declared
        assert data["can_apply"] is True and data["changed"] is False
        assert data["would_change"] is would_change
        effect = {"kind": "dependency-edge", "status": "planned", "target": "epic-00002->epic-00004"}
        assert payload["effects"] == ([effect] if would_change else [])
        check_state()

    assert main(["--project", str(world.main), *args]) == 0
    output = capsys.readouterr().out.splitlines()
    assert output[0] == f"spec-dock: planned (dependency {action})"
    assert [line for line in output if "変更なし" in line] == ([notice] if notice else [])
    check_state()


@pytest.mark.parametrize(
    ("action", "present", "changed", "saved"),
    [
        ("add", False, True, True),
        ("add", True, False, True),
        ("remove", True, True, False),
        ("remove", False, False, False),
    ],
)
def test_execute_direct_dependency(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    action: str,
    present: bool,
    changed: bool,
    saved: bool,
) -> None:
    world = _world(tmp_path, monkeypatch, capsys)
    if present:
        world.edit(lambda fake: fake.block(2, by=4))
    options = ["--missing-ok"] if action == "remove" and not present else []
    code, payload = world.run("dependency", action, "--from", "epic-2", "--to", "epic-4", *options)
    status = "succeeded" if changed else "unchanged"
    assert (code, payload["status"], payload["error"]) == (0, status, None)
    data = payload["data"]["result"]
    assert data["changed"] is changed and "would_change" not in data
    assert payload["effects"] == [{"kind": "dependency-edge", "status": status, "target": "epic-00002->epic-00004"}]
    assert len(world.writes()) == int(changed)
    assert world.fake().issue(2).blocked_by == ([["example/repo", 4]] if saved else [])


@pytest.mark.parametrize(
    ("action", "exit_code", "error"), [("remove", 4, "SCOPE_NOT_FOUND"), ("add", 3, "PRECONDITION_FAILED")]
)
def test_rejected_dependency_has_no_change_forecast(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    action: str,
    exit_code: int,
    error: str,
) -> None:
    world = _world(tmp_path, monkeypatch, capsys)
    if action == "add":
        world.edit(lambda fake: fake.block(4, by=2))
    for options in (("--dry-run",), ()):
        code, payload = world.run("dependency", action, "--from", "epic-2", "--to", "epic-4", *options)
        assert (code, payload["status"], payload["error"]["code"], payload["effects"]) == (
            exit_code,
            "failed",
            error,
            [],
        )
        if action == "add":
            assert "DEPENDENCY_CYCLE" in payload["error"]["message"]
        assert "would_change" not in payload["data"].get("result", {})
        assert world.writes() == [] and world.fake().issue(2).blocked_by == []
        assert world.fake().issue(4).blocked_by == ([["example/repo", 2]] if action == "add" else [])


def test_inherited_dependency_can_still_be_declared_directly(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    world = _world(tmp_path, monkeypatch, capsys)
    world.edit(lambda fake: fake.block(2, by=4))
    code, payload = world.run("dependency", "add", "--from", "iss-3", "--to", "epic-4", "--dry-run")
    assert (code, payload["status"]) == (0, "planned")
    data = payload["data"]["result"]
    assert data["declared"] == [] and data["effective"] == ["epic-00004"]
    assert data["would_change"] is True and world.writes() == []
