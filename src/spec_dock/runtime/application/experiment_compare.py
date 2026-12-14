"""Freeze a local, read-only three-way observation for comparison and adoption."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from spec_dock.runtime.application.canonical_catalog import require_linked
from spec_dock.runtime.application.experiments import NotFound, hidden_destination
from spec_dock.runtime.domain.canonical_layout import scope_relative
from spec_dock.runtime.domain.experiment_comparison import compare_rows, describe, digest
from spec_dock.runtime.domain.experiment_patch import make_patch
from spec_dock.runtime.infra import experiment_store as store
from spec_dock.runtime.infra.catalog_lock import CatalogLock
from spec_dock.runtime.infra.experiment_current import require_ancestor, saved_files
from spec_dock.runtime.infra.experiment_files import list_of_strings, observe
from spec_dock.runtime.infra.experiment_git import Files, blobs, git_timeout, head, tree
from spec_dock.runtime.infra.github_snapshot import SnapshotStore
from spec_dock.runtime.infra.github_structure import repository_for_checkout
from spec_dock.runtime.infra.state_root import resolve_state_root
from spec_dock.runtime.presentation.envelope import redact_text

if TYPE_CHECKING:
    from pathlib import Path

    from spec_dock.runtime.application.project_context import ProjectContext


@dataclass(frozen=True)
class Comparison:
    catalog: Path
    identity: tuple[int, int]
    record: store.Record
    base: Files
    current: Files
    final: Files
    rows: list[dict[str, object]]
    result: dict[str, object]


def identity(path: Path) -> tuple[int, int]:
    info = path.lstat()
    return info.st_dev, info.st_ino


def structure(context: ProjectContext, record: store.Record, timeout: float) -> tuple[str, str, list[str]]:
    repo = repository_for_checkout(context.root, timeout=timeout)
    snapshot, _ = SnapshotStore(resolve_state_root(), repo).load()
    if snapshot is None or snapshot.repository != repo.key:
        raise ValueError("Missing snapshot")
    scopes = [str(record["issue"]), *list_of_strings(record["ancestors"])]
    node = snapshot.find(scopes[0])
    for scope, kind in zip(scopes, ("issue", "epic", "initiative"), strict=True):
        if (
            node is None
            or node.id != scope
            or node.kind != kind
            or snapshot.anomalies_for(node.number)
            or (kind == "initiative" and node.parent is not None)
        ):
            raise ValueError("Changed hierarchy")
        node = snapshot.issues.get(node.parent) if node.parent is not None else None
    return repo.key, snapshot.fetched_at, [str(scope_relative(s)) for s in scopes]


def observe_locked(
    context: ProjectContext, experiment_id: str, timeout: float, catalog: Path, expected: tuple[int, int]
) -> Comparison:
    common = context.common_dir
    record = store.records(common).get(experiment_id)
    if record is None or record["phase"] == "removed":
        raise NotFound("Unknown experiment")
    if record["phase"] != "ready" or hidden_destination(record) or redact_text(str(catalog)) != str(catalog):
        raise ValueError("Unsafe experiment")
    if require_linked(context, timeout=timeout).catalog != catalog or identity(catalog) != expected:
        raise ValueError("Changed catalog")
    repository, fetched, prefixes = structure(context, record, timeout)
    current = head(catalog)
    original = str(record["base"])
    require_ancestor(catalog, original, current)
    base = blobs(catalog, tree(catalog, original, *prefixes))
    links = sorted(k for k, v in base.items() if v[0] == "120000")
    saved = saved_files(catalog, current, prefixes)
    store.verify(common, record)
    observation = observe(record)
    if links != record["omitted_links"] or observation.initial != {k: v for k, v in base.items() if v[0] != "120000"}:
        raise ValueError("Initial tree differs")
    final = observation.final
    patch = make_patch(observation.initial, final)
    if any(redact_text(v) != v for op in patch for v in op.values()) or any(
        redact_text(k) != k for k in base.keys() | saved.keys() | final.keys()
    ):
        raise ValueError("Redaction would alter input")
    rows = compare_rows(str(record["issue"]), base, saved, final)
    experiment = digest([{"path": path, **(describe(value) or {})} for path, value in sorted(final.items())])
    key = digest({
        "version": 1,
        "record_sha256": digest(record),
        "repository": repository,
        "current": current,
        "experiment_sha256": experiment,
        "rows": rows,
    })
    result = {k: record[k] for k in ("version", "experiment_id", "issue", "ancestors", "base", "initial")}
    result.update(current=current, fetched_at=fetched, experiment_sha256=experiment, comparison_sha256=key, rows=rows)
    store.verify(common, record)
    if (
        observe(record) != observation
        or store.records(common).get(experiment_id) != record
        or structure(context, record, timeout) != (repository, fetched, prefixes)
        or saved_files(catalog, current, prefixes) != saved
        or identity(catalog) != expected
    ):
        raise ValueError("Observation changed")
    return Comparison(catalog, expected, record, base, saved, final, rows, result)


def compare(context: ProjectContext, experiment_id: str, timeout: float) -> Comparison:
    with git_timeout(timeout), store.locked(context.common_dir):
        catalog = require_linked(context, timeout=timeout).catalog
        expected = identity(catalog)
        with CatalogLock(catalog):
            return observe_locked(context, experiment_id, timeout, catalog, expected)
