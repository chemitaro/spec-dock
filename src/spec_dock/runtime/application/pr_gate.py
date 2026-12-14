"""One shared observation cycle for single PR and repository-wide checks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from spec_dock.runtime.domain.pr_gate import assess
from spec_dock.runtime.infra.github_structure import GithubStructureError
from spec_dock.runtime.infra.pr_gate import read_pulls

if TYPE_CHECKING:
    from spec_dock.runtime.domain.pr_gate import Pull
    from spec_dock.runtime.infra.github_structure import GithubStructureClient
    from spec_dock.runtime.infra.pr_gate import Observation

READ_ERRORS = (GithubStructureError, ValueError, TypeError, KeyError, AttributeError, IndexError, OSError, RuntimeError)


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


def evaluate_batch(client: GithubStructureClient) -> Batch:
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
            elif link.target:
                verdict = Verdict(pull, link.target, "SCOPE_UNVERIFIED", True)
            else:
                verdict = Verdict(pull, None, None)
            results[pull.number] = verdict
        if stable or not current.pulls:
            return Batch(current, results, True)
        previous = current
    return Batch(previous, results, False)
