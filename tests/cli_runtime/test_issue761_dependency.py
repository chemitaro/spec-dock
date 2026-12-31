"""Before a dependency or parent write, check the final graph, including inherited waits."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.canonical_writes import WriteWorld

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> WriteWorld:
    world = WriteWorld.create(tmp_path, monkeypatch, capsys)
    world.scope("initiative", 1, "plan")
    world.scope("epic", 2, "P", parent=1)
    world.scope("epic", 3, "Q", parent=1)
    for n in range(4, 11):
        world.scope("issue", n, str(n), parent=2 if n != 5 else 3)
    return world


def _block(world: WriteWorld, *pairs: tuple[int, int]) -> None:
    def block(fake):
        for source, target in pairs:
            fake.block(source, by=target)

    world.edit(block)


def _reject(world: WriteWorld, *args: str, reason: str = "DEPENDENCY_CYCLE") -> None:
    from spec_dock.runtime.infra.tree_backup import tree_digest

    def observed():
        active = world.main / "spec-dock/active"
        selection = world.main / "spec-dock/.agent/work-target"
        return (
            tree_digest(world.catalog),
            {p.name: p.read_bytes() for p in selection.glob("target-*.json")},
            {p.name: p.readlink() for p in active.iterdir() if p.is_symlink()} if active.is_dir() else {},
        )

    before = observed()
    for extra in (("--dry-run",), ()):
        code, result = world.run(*args, *extra)
        assert (code, result["status"], result["effects"]) == (3, "failed", []), result
        assert result["error"]["code"] == "PRECONDITION_FAILED"
        message = result["error"]["message"]
        assert reason in message
        if reason == "DEPENDENCY_CYCLE":
            assert "declared_by" in message and "->" in message
        assert not world.writes()
        assert observed() == before


def test_adding_inside_an_existing_component_cannot_hide_behind_the_same_numbers(world: WriteWorld) -> None:
    _block(world, (4, 5), (5, 4), (5, 6), (6, 5))
    _reject(world, "dependency", "add", "--from", "iss-6", "--to", "iss-00004")


@pytest.mark.parametrize(("source", "target"), [(4, 8), (8, 4), (7, 8), (8, 10), (2, 3)])
def test_dependency_rejects_contact_in_either_direction(world: WriteWorld, source: int, target: int) -> None:
    _block(world, (4, 5), (5, 4), (4, 6), (6, 7), (10, 9), (9, 5))
    _reject(
        world,
        "dependency",
        "add",
        "--from",
        f"iss-{source}" if source != 2 else "epic-2",
        "--to",
        f"iss-{target}" if target != 3 else "epic-3",
    )


def test_move_creates_child_wait_and_checks_third_node_even_after_304(world: WriteWorld) -> None:
    world.select("iss-00004", 4)
    _block(world, (4, 6))
    assert world.run("scope", "show", "@current")[0] == 0
    _block(world, (6, 3))
    _reject(world, "scope", "move", "@current", "--parent", "epic-3")
    assert world.fake().issue(4).parent == ["example/repo", 2]


def test_add_refetches_a_third_nodes_blockers_before_the_decision(world: WriteWorld) -> None:
    _block(world, (5, 6))
    assert world.run("scope", "show", "iss-5")[0] == 0
    _block(world, (6, 4))
    _reject(world, "dependency", "add", "--from", "iss-4", "--to", "gh:example/repo#5")


def test_duplicate_preview_and_partial_repair_of_existing_cycles(world: WriteWorld) -> None:
    _block(world, (4, 5), (5, 4), (5, 6), (6, 5))
    args = ("--from", "iss-5", "--to", "iss-4")
    code, planned = world.run("dependency", "add", *args, "--dry-run")
    assert (code, planned["status"]) == (0, "planned")
    assert planned["data"]["result"]["would_change"] is False and planned["effects"] == []
    assert world.run("dependency", "add", *args)[1]["status"] == "unchanged"
    assert not world.writes()
    assert world.run("dependency", "remove", *args)[0] == 0
    assert world.run("dependency", "remove", *args, "--missing-ok")[1]["status"] == "unchanged"
    assert world.run("dependency", "remove", "--from", "iss-5", "--to", "iss-6")[0] == 0
    assert len(world.writes()) == 2


@pytest.mark.parametrize("move", [True, False])
@pytest.mark.parametrize("skipped", [True, False])
def test_missing_reread_stops_before_preview_or_mutation(
    world: WriteWorld, monkeypatch: pytest.MonkeyPatch, move: bool, skipped: bool
) -> None:
    from spec_dock.runtime.infra.github_snapshot import Reflection, StructureSnapshotService

    def missing(service, changes, **_kwargs):
        return Reflection(service.store.load()[0], tuple(changes)) if skipped else Reflection(None, ())

    monkeypatch.setattr(StructureSnapshotService, "reflect_writes", missing)
    args = (
        ("scope", "move", "iss-4", "--parent", "epic-3")
        if move
        else ("dependency", "add", "--from", "iss-4", "--to", "iss-5")
    )
    _reject(world, *args, reason="reread")


def test_move_cannot_mistake_a_foreign_parent_for_a_root(world: WriteWorld) -> None:
    world.scope("initiative", 11, "other root")
    world.edit(lambda fake: fake.add_foreign_issue("other/repo", 1))
    world.edit(lambda fake: fake.set_parent(11, 1, parent_repository="other/repo"))
    _reject(world, "scope", "move", "epic-2", "--parent", "init-11", reason="parent")


@pytest.mark.parametrize(
    ("pairs", "source", "target", "reason"),
    [
        ([(5, 4)], "@epic", "epic-3", "DEPENDENCY_CYCLE"),
        ([(2, 3)], "iss-5", "@current", "DEPENDENCY_CYCLE"),
        ([(4, 1)], "iss-4", "iss-4", "DEPENDENCY_INVALID"),
        ([(4, 1)], "iss-4", "epic-2", "DEPENDENCY_INVALID"),
        ([(2, 6)], "epic-2", "iss-4", "DEPENDENCY_INVALID"),
        ([(4, 5), (5, 4), (6, 7), (7, 6)], "iss-4", "iss-6", "DEPENDENCY_CYCLE"),
        ([(2, 3), (4, 6), (6, 4)], "iss-4", "epic-3", "DEPENDENCY_CYCLE"),
    ],
)
def test_dependency_new_declarations(
    world: WriteWorld, pairs: list[tuple[int, int]], source: str, target: str, reason: str
) -> None:
    world.select("iss-00004", 4)
    _block(world, *pairs)
    _reject(world, "dependency", "add", "--from", source, "--to", target, reason=reason)


def test_independent_siblings_can_still_add_even_with_a_shared_parent(world: WriteWorld) -> None:
    _block(world, (4, 6), (6, 4))
    args = ("dependency", "add", "--from", "iss-7", "--to", "iss-8")
    assert world.run(*args, "--dry-run")[0] == 0 and not world.writes()
    assert world.run(*args)[0] == 0 and len(world.writes()) == 1


def test_move_inherits_wait_and_reverse_move_repairs_it(world: WriteWorld) -> None:
    world.scope("epic", 11, "outside", parent=1)
    world.edit(lambda fake: fake.set_parent(4, 11))
    _block(world, (2, 3), (5, 4))
    _reject(world, "scope", "move", "iss-4", "--parent", "epic-2")
    world.edit(lambda fake: fake.set_parent(4, 2))
    args = ("scope", "move", "iss-4", "--parent", "epic-11")
    assert world.run(*args, "--dry-run")[0] == 0 and not world.writes()
    assert world.run(*args)[0] == 0 and len(world.writes()) == 1


def test_move_epic_inherits_at_grandchild(world: WriteWorld) -> None:
    world.scope("initiative", 11, "other root")
    _block(world, (5, 4), (11, 3))
    _reject(world, "scope", "move", "epic-2", "--parent", "init-11")


def test_dependency_add_across_initiatives(world: WriteWorld) -> None:
    world.scope("initiative", 11, "other root")
    world.edit(lambda fake: fake.set_parent(2, 11))
    _block(world, (5, 4))
    _reject(world, "dependency", "add", "--from", "init-11", "--to", "epic-3")


def test_move_creating_an_invalid_pair_is_rejected_but_missing_old_parent_can_be_repaired(world: WriteWorld) -> None:
    _block(world, (4, 3))
    _reject(world, "scope", "move", "iss-4", "--parent", "epic-3", reason="DEPENDENCY_INVALID")
    world.edit(lambda fake: fake.set_parent(4, None))
    assert world.run("scope", "move", "iss-4", "--parent", "epic-2")[0] == 0
    assert len(world.writes()) == 1


def test_move_introducing_an_internal_child_edge_in_an_existing_cycle(world: WriteWorld) -> None:
    _block(world, (3, 6), (6, 4), (4, 7), (7, 3))
    _reject(world, "scope", "move", "iss-4", "--parent", "epic-3")


@pytest.mark.parametrize(
    "args",
    [("scope", "move", "iss-4", "--parent", "epic-3"), ("dependency", "add", "--from", "iss-4", "--to", "iss-5")],
)
def test_failed_full_fetch_refuses_even_with_a_saved_snapshot(world: WriteWorld, args: tuple[str, ...]) -> None:
    assert world.run("scope", "show", "iss-4")[0] == 0
    world.edit(lambda fake: fake.inject(endpoint="graphql", status=502, times=20))
    for extra in (("--dry-run",), (), ("--offline",), ("--expect-current", "iss-9")):
        code, result = world.run(*args, *extra)
        assert code != 0 and result["effects"] == [] and not world.writes()


def test_missing_dependency_parent_chain(world: WriteWorld) -> None:
    world.edit(lambda fake: fake.set_parent(4, None))
    _reject(world, "dependency", "add", "--from", "iss-4", "--to", "iss-5", reason="parent")


@pytest.mark.parametrize("move", [False, True])
def test_ambiguous_concurrent_changes_refuse_the_write_without_refetching(
    world: WriteWorld, monkeypatch: pytest.MonkeyPatch, move: bool
) -> None:
    from spec_dock.runtime.application import canonical_writes
    from spec_dock.runtime.domain.canonical_structure import AddBlockedBy, RemoveBlockedBy

    assert world.run("scope", "show", "iss-4")[0] == 0
    factory = canonical_writes.writing_service
    fetches = []

    def concurrent_service(*args, **kwargs):
        service = factory(*args, **kwargs)
        fetch = service.client.fetch_structure

        def overlap():
            fetches.append(1)
            rows = fetch()
            service.reflect([AddBlockedBy(7, 8)], command="dependency add")
            service.reflect([RemoveBlockedBy(7, 8)], command="dependency remove")
            return rows

        monkeypatch.setattr(service.client, "fetch_structure", overlap)
        return service

    monkeypatch.setattr(canonical_writes, "writing_service", concurrent_service)
    args = (
        ("scope", "move", "iss-4", "--parent", "epic-3")
        if move
        else ("dependency", "add", "--from", "iss-4", "--to", "iss-5")
    )
    _reject(world, *args, reason="retry")
    assert len(fetches) == 2
