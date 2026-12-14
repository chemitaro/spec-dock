"""Freeze both commits and the saved Issue hierarchy before reserving an experiment."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from spec_dock.runtime.application.canonical_catalog import require_linked
from spec_dock.runtime.application.project_context import parse_declaration_object
from spec_dock.runtime.domain.canonical_layout import scope_relative
from spec_dock.runtime.infra.experiment_git import Files, Tree, blobs, check_configuration, destination, head, tree
from spec_dock.runtime.infra.github_snapshot import SnapshotStore
from spec_dock.runtime.infra.github_structure import repository_for_checkout
from spec_dock.runtime.infra.state_root import resolve_state_root

if TYPE_CHECKING:
    import argparse
    from pathlib import Path

    from spec_dock.runtime.application.project_context import ProjectContext


@dataclass(frozen=True)
class Source:
    record: dict[str, object]
    worktree: Path
    sidecar: Path
    files: Files
    product: Tree


def prepare(args: argparse.Namespace, context: ProjectContext) -> Source:
    check_configuration(context.root)
    worktree = destination(context.root, args.path, resolve_state_root())
    linked = require_linked(context, timeout=args.timeout)
    base = head(linked.catalog)
    if base != args.base:
        raise ValueError("Base must be the full current canonical HEAD")
    code = head(context.root)
    repository = repository_for_checkout(context.root, timeout=args.timeout)
    snapshot, _ = SnapshotStore(resolve_state_root(), repository).load()
    if snapshot is None or snapshot.repository != repository.key:
        raise ValueError("No matching saved structure snapshot")
    node = snapshot.find(args.issue)
    scopes = []
    for expected in ("issue", "epic", "initiative"):
        if node is None or node.kind != expected or node.id is None or snapshot.anomalies_for(node.number):
            raise ValueError(f"Invalid saved {expected} or parent relationship")
        scopes.append(node.id)
        if expected == "initiative" and node.parent is not None:
            raise ValueError("Unexpected Initiative parent")
        node = snapshot.issues.get(node.parent) if node.parent is not None else None
    prefixes = [str(scope_relative(scope)) for scope in scopes]
    entries = tree(linked.catalog, base, *prefixes)
    links = sorted(name for name, (mode, _) in entries.items() if mode == "120000")
    files = blobs(linked.catalog, {name: item for name, item in entries.items() if item[0] != "120000"})
    for prefix in prefixes:
        if not any(f"{prefix}/requirement.{suffix}" in files for suffix in ("cue", "md")):
            raise ValueError(f"Missing regular requirement at {prefix}")
    product = tree(context.root, code)
    declaration = "spec-dock/workspace.json"
    if declaration not in product or product[declaration][0] == "120000":
        raise ValueError("Missing regular product declaration")
    workspace = parse_declaration_object(blobs(context.root, {declaration: product[declaration]})[declaration][1])
    if (
        not isinstance(workspace, dict)
        or type(workspace.get("schema_version")) is not int
        or workspace.get("schema_version") != 4
        or workspace.get("writer_protocol") not in ("specdock.worktree-writer/v1", "specdock.writer/v1")
    ):
        raise ValueError("Expected a schema-4 product checkout")
    for name in product:
        parts = name.casefold().split("/")
        if parts[0] == "spec-dock" and (len(parts) == 1 or parts[1] in (".agent", "initiatives")):
            raise ValueError(f"Tracked experiment control path: {name}")
    sidecar = worktree / "spec-dock/.agent/experiment-spec"
    record: dict[str, object] = {
        "version": 1,
        "experiment_id": args.experiment_id,
        "issue": args.issue,
        "ancestors": scopes[1:],
        "fetched_at": snapshot.fetched_at,
        "worktree": str(worktree),
        "sidecar": str(sidecar),
        "base": base,
        "code": code,
        "initial": None,
        "phase": "creating",
        "identity": None,
        "omitted_links": links,
        "saved": None,
        "disposition": None,
    }
    return Source(record, worktree, sidecar, files, product)
