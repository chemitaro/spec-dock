"""Bind a decision and review to the evaluated candidate, without publishing."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

from spec_dock.runtime.application import canonical_work
from spec_dock.runtime.application.canonical_catalog import require_writable_format, resolve_layout
from spec_dock.runtime.application.scope_check import REPOSITORY_TYPES, check_scope_documents
from spec_dock.runtime.domain.assurance import ASSURANCE_LEVELS
from spec_dock.runtime.domain.canonical_changeset import Changeset
from spec_dock.runtime.domain.canonical_layout import scope_relative
from spec_dock.runtime.domain.canonical_sync_rules import MAX_FILE_BYTES, is_secret
from spec_dock.runtime.domain.experiment_comparison import DOCUMENTS, digest
from spec_dock.runtime.domain.experiment_decision import acceptance_changes, check_review, decision_for
from spec_dock.runtime.infra.canonical_registry import RegistryUnreadable, read_registry
from spec_dock.runtime.infra.catalog_runtime import CHANGESETS_RELATIVE
from spec_dock.runtime.infra.cue_schemas import schema_directory, shipped_schemas
from spec_dock.runtime.infra.cue_tool import LOCAL_ONLY
from spec_dock.runtime.infra.experiment_evidence import read_evidence
from spec_dock.runtime.infra.experiment_store import records, regular
from spec_dock.runtime.infra.github_structure import repository_for_checkout
from spec_dock.runtime.infra.state_root import resolve_state_root

if TYPE_CHECKING:
    import argparse

    from spec_dock.runtime.application.experiment_compare import Comparison
    from spec_dock.runtime.application.project_context import ProjectContext
    from spec_dock.runtime.infra.experiment_git import Files


@dataclass(frozen=True)
class Plan:
    comparison: Comparison
    place: str
    selected: list[str]
    candidate: Files
    result: dict[str, object]


def sync_ready(context: ProjectContext, catalog: Path, place: str, timeout: float) -> None:
    require_writable_format(catalog)
    root = resolve_state_root()
    try:
        entry = read_registry(root, lossless=True).entry_for(str(catalog))
    except RegistryUnreadable as error:
        raise ValueError("Unreadable registry") from error
    if (
        entry is None
        or entry.main_checkout != str(resolve_layout(context).main_checkout)
        or entry.repository != repository_for_checkout(context.root, timeout=timeout).key
    ):
        raise ValueError("Registration differs")
    state = canonical_work._read_sync_state(root, catalog)
    canonical_work._require_saveable(state, (place,))
    if (
        state is None
        or state.catalog != str(catalog)
        or state.schedule == "none"
        or state.last_cycle is None
        or state.last_cycle.result != "ok"
        or state.blocking
        or state.adopt_remote_pending
    ):
        raise ValueError("Unconfirmed sync")
    directory = catalog / CHANGESETS_RELATIVE
    if directory.resolve() != directory:
        raise ValueError("Unsafe changeset directory")
    if directory.exists():
        for path in directory.iterdir():
            if path.name.startswith(".") or path.suffix != ".json" or path.name in state.consumed_changesets:
                continue
            change = Changeset.from_json(json.loads(regular(path)))
            if any(
                p == place or p.startswith(place + "/") or place.startswith(p + "/")
                for p in (*change.paths, *change.deletions)
            ):
                raise ValueError("Overlapping changeset")


def read_types(root: Path) -> dict[str, bytes]:
    sources = {"repository": root / REPOSITORY_TYPES}
    for schema in shipped_schemas():
        directory = schema_directory(schema)
        if directory is not None:
            sources["shipped/" + schema] = directory
    result = {}
    for prefix, directory in sources.items():
        if directory.resolve() != directory:
            raise ValueError("Unsafe type directory")
        if directory.is_dir():
            for path in directory.iterdir():
                if path.suffix == ".cue":
                    result[f"{prefix}/{path.name}"] = regular(path)
    return result


def evaluate(
    root: Path, place: str, trees: list[Files], timeout: float
) -> tuple[str, str, list[dict[str, str]], list[str]]:
    types = read_types(root)
    evaluations = []
    levels = []
    warnings: set[str] = set()
    schemas = set()
    versions = set()
    with TemporaryDirectory() as tmp:
        isolated = Path(tmp).resolve()
        if isolated.is_relative_to(root):
            raise ValueError("Expected external temporary directory")
        directory = isolated / REPOSITORY_TYPES
        directory.mkdir(parents=True)
        for name, raw in types.items():
            if name.startswith("repository/"):
                (directory / Path(name).name).write_bytes(raw)
        for i, files in enumerate(trees):
            scope = isolated / str(i)
            scope.mkdir()
            if any(f"{place}/{name[:-4]}.md" in files for name in DOCUMENTS):
                raise ValueError("Mixed formats")
            for name in (*DOCUMENTS, "explanation.html"):
                path = f"{place}/{name}"
                if name == "explanation.html" and path not in files:
                    continue
                mode, raw = files.get(path, ("", b""))
                if mode not in ("100644", "100755"):
                    raise ValueError("Not a regular file")
                if name in DOCUMENTS and re.search(r"(?m)(?:^|,)\s*import\b|@embed\b", raw.decode().lstrip("\ufeff")):
                    raise ValueError("External input")
                (scope / name).write_bytes(raw)
            token = LOCAL_ONLY.set(True)
            try:
                report = check_scope_documents(
                    scope, kind="issue", shown=place, repository_root=isolated, timeout=timeout
                )
            finally:
                LOCAL_ONLY.reset(token)
            if (
                not report.checked
                or report.errors
                or report.evaluation is None
                or not report.schema
                or not report.cue_version
                or not report.assurance.level
            ):
                raise ValueError("Invalid specification")
            versions.add(report.cue_version)
            schemas.add(report.schema)
            levels.append(ASSURANCE_LEVELS.index(report.assurance.level))
            warnings.update(w.code for w in report.warnings)
            evaluations.append(report.evaluation)
    if len(schemas) != 1 or len(versions) != 1 or levels[-1] < levels[1] or read_types(root) != types:
        raise ValueError("Type, tool or assurance changed")
    schema = schemas.pop()
    type_hash = digest([
        {"path": name, "sha256": hashlib.sha256(raw).hexdigest()}
        for name, raw in sorted(types.items())
        if name.startswith(("repository/", f"shipped/{schema}/"))
    ])
    return type_hash, versions.pop(), acceptance_changes(evaluations), sorted(warnings)


def build_plan(args: argparse.Namespace, context: ProjectContext, comparison: Comparison) -> Plan:
    place = str(scope_relative(str(comparison.record["issue"])))
    sync_ready(context, comparison.catalog, place, args.timeout)
    excluded = (
        context.common_dir,
        comparison.catalog,
        *(Path(str(r["worktree"])) for r in records(context.common_dir).values() if r["phase"] != "removed"),
    )
    raw = read_evidence(args.decision, excluded)
    decision, selected = decision_for(raw, comparison.result, comparison.rows)
    combined = {**comparison.current, **{p: comparison.final[p] for p in selected}}
    candidate = {f"{place}/{name}": combined[f"{place}/{name}"] for name in DOCUMENTS if f"{place}/{name}" in combined}
    if len(candidate) != 3 or any(len(data) > MAX_FILE_BYTES or is_secret(data) for _, data in candidate.values()):
        raise ValueError("Unsafe candidate")
    types, version, changes, warnings = evaluate(
        context.root, place, [comparison.base, comparison.current, combined], args.timeout
    )
    binding = {
        "comparison_sha256": comparison.result["comparison_sha256"],
        "decision_sha256": hashlib.sha256(raw).hexdigest(),
        "candidate": [
            {"path": path, "sha256": hashlib.sha256(data).hexdigest()} for path, (_, data) in sorted(candidate.items())
        ],
        "acceptance_changes": changes,
        "types_sha256": types,
        "cue_version": version,
    }
    key = digest(binding)
    review_hash = None
    if args.review is not None:
        review = read_evidence(args.review, excluded)
        check_review(review, decision, key, changes)
        review_hash = hashlib.sha256(review).hexdigest()
    result = {
        **comparison.result,
        **binding,
        "selected": selected,
        "review_key": key,
        "review_state": "passed" if review_hash else "required",
        "review_sha256": review_hash,
        "changeset": None,
        "saved_head": None,
        "warning_codes": warnings,
        "can_apply": bool(review_hash),
    }
    return Plan(comparison, place, selected, candidate, result)
