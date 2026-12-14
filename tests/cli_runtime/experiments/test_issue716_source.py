from __future__ import annotations

from typing import TYPE_CHECKING

from tests.support.canonical_repo import git

if TYPE_CHECKING:
    import pytest

    from tests.support.canonical_scopes import CanonicalWorld


def test_source_pins_committed_issue_and_ancestors(world: CanonicalWorld, base: str) -> None:
    path = world.tmp_path.resolve() / "exp-a"
    issue = world.catalog / world.relative("issue", 2003)
    (issue / "requirement.md").write_text("staged")
    git(world.catalog, "add", "-A")
    (issue / "requirement.md").write_text("dirty")
    (issue / "untracked").touch()
    code, payload = world.run("experiment", "create", "exp-a", "iss-2003", "--path", str(path), "--base", base)
    assert code == 0, payload
    result = payload["data"]["result"]
    assert result["ancestors"] == ["epic-01002", "init-00001"]
    assert result["base"] == base and result["initial"] is None
    assert result["code"] == git(world.main, "rev-parse", "HEAD")
    assert result["sidecar"] == str(path / "spec-dock/.agent/experiment-spec")
    assert not path.exists() and not (world.main / ".git/spec-dock-experiments").exists()


def test_source_reads_raw_tree_and_omits_links(world: CanonicalWorld) -> None:
    from spec_dock.runtime.application.experiment_source import prepare
    from spec_dock.runtime.application.project_context import resolve_context
    from spec_dock.runtime.cli.options import parse_vnext

    issue = world.relative("issue", 2003)
    root = world.catalog / issue
    (root / "exec").write_bytes(b"\x00$Format:%H$\r\n")
    (root / "exec").chmod(0o755)
    (root / "rules.md").symlink_to("/absent")
    (root / "outside").symlink_to(world.main / "spec-dock/workspace.json")
    git(world.catalog, "add", "-A")
    git(world.catalog, "commit", "-qm", "links")
    sha = git(world.catalog, "rev-parse", "HEAD")
    (root / "exec").write_text("dirty")
    args = parse_vnext([
        "experiment",
        "create",
        "exp-a",
        "iss-2003",
        "--path",
        str(world.tmp_path.resolve() / "new"),
        "--base",
        sha,
    ])
    source = prepare(args, resolve_context(str(world.main), world.main))
    assert source.record["omitted_links"] == [str(issue / "outside"), str(issue / "rules.md")]
    assert source.files[str(issue / "exec")] == ("100755", b"\x00$Format:%H$\r\n")
    assert len(source.files) == 13
    assert all("iss-02004" not in name for name in source.files)


def test_source_rejects_unsafe_destinations_and_configuration(world: CanonicalWorld, base: str) -> None:
    tmp = world.tmp_path.resolve()
    (tmp / "alias").symlink_to(tmp)
    (tmp / "dangling").symlink_to(tmp / "absent")
    git(world.main, "worktree", "add", "--detach", str(tmp / "registered"))
    (tmp / "registered").rename(tmp / "moved")

    def blocked(path: str, sha: str = base) -> None:
        code, payload = world.run("experiment", "create", "exp-a", "iss-2003", "--path", path, "--base", sha)
        assert code == 3 and payload["error"]["code"] == "EXPERIMENT_BLOCKED", (path, payload)
        assert not payload["effects"]
        assert not (world.main / ".git/spec-dock-experiments").exists()

    for path in (
        tmp / "alias/new",
        tmp / "dangling",
        tmp / "registered",
        world.main / "nested",
        world.catalog / "nested",
        world.main / ".git/new",
        tmp / "missing/new",
        tmp / "main/../new",
        world.state / "spec-dock",
    ):
        blocked(str(path))
    for sha in (base[:8], "0" * 40, git(world.main, "rev-parse", "HEAD")):
        blocked(str(tmp / "new"), sha)
    git(world.main, "config", "filter.external.clean", f"touch {tmp}/invoked")
    blocked(str(tmp / "new"))
    assert not (tmp / "invoked").exists()
    git(world.main, "config", "--unset", "filter.external.clean")
    git(world.main, "config", "core.sparseCheckout", "true")
    blocked(str(tmp / "new"))


def test_source_rejects_tracked_controls(world: CanonicalWorld, base: str) -> None:
    control = world.main / "spec-dock/.agent/file"
    control.parent.mkdir(exist_ok=True)
    control.touch()
    git(world.main, "add", "-f", str(control))
    git(world.main, "commit", "-qm", "control")
    code, payload = world.run(
        "experiment", "create", "exp-a", "iss-2003", "--path", str(world.tmp_path.resolve() / "new"), "--base", base
    )
    assert code == 3 and not payload["effects"], payload


def test_source_rejects_ambiguous_names_gitlinks_and_missing_requirement(world: CanonicalWorld) -> None:
    issue = world.relative("issue", 2003)
    root = world.catalog / issue

    def blocked() -> None:
        sha = git(world.catalog, "rev-parse", "HEAD")
        code, payload = world.run(
            "experiment", "create", "exp-a", "iss-2003", "--path", str(world.tmp_path.resolve() / "new"), "--base", sha
        )
        assert code == 3 and not payload["effects"], payload

    blob = git(world.catalog, "rev-parse", f"HEAD:{issue}/requirement.md")
    git(world.catalog, "update-index", "--add", "--cacheinfo", f"100644,{blob},{issue}/REQUIREMENT.md")
    git(world.catalog, "commit", "-qm", "alias")
    blocked()
    git(world.catalog, "update-index", "--force-remove", f"{issue}/REQUIREMENT.md")
    git(
        world.catalog,
        "update-index",
        "--add",
        "--cacheinfo",
        f"160000,{git(world.catalog, 'rev-parse', 'HEAD')},{issue}/sub",
    )
    git(world.catalog, "commit", "-qm", "gitlink")
    blocked()
    git(world.catalog, "update-index", "--force-remove", f"{issue}/sub")
    (root / "requirement.md").unlink()
    (root / "requirement.md").symlink_to("design.md")
    git(world.catalog, "add", "-A")
    git(world.catalog, "commit", "-qm", "no requirement")
    blocked()


def test_source_rejects_unusable_hierarchy(world: CanonicalWorld, base: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from dataclasses import replace

    from spec_dock.runtime.domain.canonical_structure import StructureAnomaly
    from spec_dock.runtime.infra.github_snapshot import SnapshotStore
    from spec_dock.runtime.infra.github_structure import repository_for_checkout
    from spec_dock.runtime.infra.state_root import resolve_state_root

    store = SnapshotStore(resolve_state_root(), repository_for_checkout(world.main, timeout=30))
    snapshot, _ = store.load()
    assert snapshot
    node = snapshot.issues[2003]
    for broken in (
        None,
        replace(snapshot, repository="github.com/other/repo"),
        replace(snapshot, issues={}),
        replace(snapshot, anomalies=(StructureAnomaly(2003, "BAD", "invalid"),)),
        *(
            replace(snapshot, issues={**snapshot.issues, 2003: replace(node, parent=parent)})
            for parent in (None, 1, 2003, 9999)
        ),
    ):
        monkeypatch.setattr(SnapshotStore, "load", lambda self, saved=broken: (saved, None))
        code, payload = world.run(
            "experiment", "create", "exp-a", "iss-2003", "--path", str(world.tmp_path.resolve() / "new"), "--base", base
        )
        assert code == 3 and not payload["effects"], payload


def test_source_canonical_advance_does_not_change_pinned_tree(
    world: CanonicalWorld, base: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.application.experiment_source import prepare
    from spec_dock.runtime.application.project_context import resolve_context
    from spec_dock.runtime.cli.options import parse_vnext
    from spec_dock.runtime.infra.github_snapshot import SnapshotStore

    load = SnapshotStore.load
    issue = world.relative("issue", 2003) / "requirement.md"

    def advance(store: SnapshotStore) -> object:
        (world.catalog / issue).write_text("next")
        git(world.catalog, "commit", "-qam", "advance")
        return load(store)

    monkeypatch.setattr(SnapshotStore, "load", advance)
    args = parse_vnext([
        "experiment",
        "create",
        "exp-a",
        "iss-2003",
        "--path",
        str(world.tmp_path.resolve() / "new"),
        "--base",
        base,
    ])
    source = prepare(args, resolve_context(str(world.main), world.main))
    assert source.files[str(issue)][1] == b"# requirement.md\n"
    assert source.record["base"] == base != git(world.catalog, "rev-parse", "HEAD")


def test_source_refuses_noninteger_schema_in_product_commit(world: CanonicalWorld, base: str) -> None:
    declaration = world.main / "spec-dock/workspace.json"
    original = declaration.read_bytes()
    declaration.write_bytes(original.replace(b'"schema_version": 4', b'"schema_version": 4.0'))
    git(world.main, "commit", "-qam", "bad schema")
    declaration.write_bytes(original)
    code, payload = world.run(
        "experiment", "create", "exp-a", "iss-2003", "--path", str(world.tmp_path.resolve() / "new"), "--base", base
    )
    assert code == 3 and not payload["effects"], payload
