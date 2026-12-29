"""One shared observation cycle for single PR and repository-wide checks."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from spec_dock.runtime.application.canonical_scope_change import require_known_children
from spec_dock.runtime.application.pr_documents import check_remote_documents
from spec_dock.runtime.domain.canonical_readiness import evaluate_readiness
from spec_dock.runtime.domain.pr_gate import assess
from spec_dock.runtime.infra.pr_catalog import Catalog, InvalidDocuments
from spec_dock.runtime.infra.pr_gate import READ_ERRORS, read_pulls, read_structure

if TYPE_CHECKING:
    from collections.abc import Callable

    from spec_dock.runtime.domain.canonical_structure import StructureSnapshot
    from spec_dock.runtime.domain.pr_gate import Pull
    from spec_dock.runtime.infra.github_structure import GithubStructureClient
    from spec_dock.runtime.infra.pr_gate import Observation


@dataclass(frozen=True)
class Verdict:
    pull: Pull | None
    target: str | None
    reason: str | None
    unknown: bool = False
    canonical_sha: str | None = None
    blockers: tuple[int, ...] = ()
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class Batch:
    observation: Observation | None
    results: dict[int, Verdict]
    complete: bool
    structure: StructureSnapshot | None = None


def evaluate_batch(client: GithubStructureClient, *, on_read: Callable[[Observation], None] | None = None) -> Batch:
    previous = None
    results: dict[int, Verdict] = {}
    for attempt in range(4):
        if attempt:
            client.api.clock.sleep(2)
        try:
            current = read_pulls(client)
        except READ_ERRORS:
            return Batch(
                previous,
                {
                    n: v if v.reason and not v.unknown else Verdict(v.pull, v.target, "READ_FAILED", True)
                    for n, v in results.items()
                },
                False,
            )
        if on_read:
            on_read(current)
        links = assess(current.pulls, client.repository.slug, current.default)
        consistent = all(link.consistent and not link.ambiguous for link in links.values())
        stable = consistent and current == previous
        results = {}
        for pull in current.pulls:
            link = links[pull.number]
            if link.reason:
                verdict = Verdict(pull, link.target, link.reason)
            elif not stable:
                verdict = Verdict(pull, link.target, "UNSTABLE", True)
            else:
                verdict = Verdict(pull, link.target, None)
            results[pull.number] = verdict
        if current.incomplete:
            for number in current.incomplete:
                if number not in results or results[number].unknown:
                    results[number] = Verdict(None, None, "READ_FAILED", True)
            results.update({n: Verdict(None, None, reason) for n, reason in current.violations})
            return Batch(current, results, False)
        if stable or not current.pulls:
            return _scopes(client, current, results)
        previous = current
    return Batch(previous, results, False)


def _scopes(client: GithubStructureClient, current: Observation, results: dict[int, Verdict]) -> Batch:
    candidates = [v for v in results.values() if v.target and not v.reason]
    if not candidates:
        return Batch(current, results, True)
    try:
        snapshot = read_structure(client, current.repo_id)
    except READ_ERRORS:
        for v in candidates:
            assert v.pull
            results[v.pull.number] = replace(v, reason="STRUCTURE_UNAVAILABLE", unknown=True)
        return Batch(current, results, False)
    catalog = None
    for v in candidates:
        assert v.pull and v.target
        n = v.pull.number
        try:
            ready = evaluate_readiness(snapshot, v.target)
        except LookupError:
            results[n] = replace(v, reason="SCOPE_MISMATCH", unknown=True)
            continue
        if not ready.ready:
            results[n] = replace(
                v,
                reason="READINESS_UNKNOWN" if ready.unknown else "BLOCKED",
                unknown=bool(ready.unknown),
                blockers=tuple(b.number for b in ready.blockers) + tuple(u.number for u in ready.unknown),
            )
        elif not v.pull.no_close:
            try:
                require_known_children(snapshot, ready.number)
                if snapshot.issues[ready.number].sub_issues or any(
                    node.parent == ready.number for node in snapshot.issues.values()
                ):
                    # No Scope kind may be parented by an Issue.
                    raise ValueError
            except ValueError:
                results[n] = replace(v, reason="DESCENDANT_UNKNOWN", unknown=True)
                continue
            try:
                if catalog is None:
                    catalog = Catalog(client, current.default_sha)
                target = v.target
                v = replace(v, canonical_sha=catalog.canonical_sha)
                docs, definitions = catalog.documents(target)
                results[n] = replace(v, warnings=check_remote_documents(docs, definitions))
            except InvalidDocuments:
                results[n] = replace(v, reason="INVALID_DOCUMENTS")
            except READ_ERRORS:
                results[n] = replace(v, reason="CATALOG_UNAVAILABLE", unknown=True)
    return Batch(current, results, True, snapshot)
