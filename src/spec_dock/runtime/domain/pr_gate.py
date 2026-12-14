"""Pure PR association rules. Raw observations stay internal."""

from __future__ import annotations

from dataclasses import dataclass, replace

from spec_dock.runtime.domain.canonical_structure import parse_scope_id
from spec_dock.runtime.domain.pr_link import NO_CLOSE, branch_target, directives


@dataclass(frozen=True)
class Pull:
    number: int
    branch: str
    base: str
    base_sha: str
    head: str
    title: str
    body: str
    labels: frozenset[str]
    closing: frozenset[int]
    manual: frozenset[int]
    commits: tuple[tuple[str, str], ...]
    fork: bool = False
    foreign: bool = False
    missing: frozenset[str] = frozenset()

    @property
    def no_close(self) -> bool:
        return NO_CLOSE in self.labels


@dataclass(frozen=True)
class Association:
    target: str | None
    claims: frozenset[int]
    consistent: bool
    reason: str | None
    ambiguous: bool


def observed_violation(repo: str, *, fork: bool, title: object, body: object, labels: list[object]) -> str | None:
    """Only enforce facts that do not depend on a missing connection or comparison."""
    if fork:
        return "FORK"
    if isinstance(title, str):
        found = directives(title, repo)
        if found.spans:
            return "INDEPENDENT_DIRECTIVE"
        if found.ambiguous:
            return "AMBIGUOUS_DIRECTIVE"
    if isinstance(body, str):
        found = directives(body, repo)
        if found.foreign:
            return "FOREIGN_REFERENCE"
        if found.ambiguous:
            return "AMBIGUOUS_DIRECTIVE"
        if NO_CLOSE in labels and found.numbers:
            return "NO_CLOSE_LINK"
    return None


def _association(pr: Pull, repo: str, default: str) -> Association:
    body = directives(pr.body, repo)
    claims = body.numbers | pr.manual | pr.closing
    ambiguous = body.ambiguous
    independent = False
    messages = [message for _, message in pr.commits]
    # Merge and squash can copy a title, a description or the complete commit list.
    # Inspect raw joins too, before GitHub adds bullets, attribution and PR numbers.
    subjects = [message.partition("\n")[0] for message in messages]
    descriptions = [message.partition("\n")[2] for message in messages]
    merge_title = f"Merge pull request #{pr.number} from {repo.split('/')[0]}/{pr.branch}"
    titles = {pr.title, pr.branch, merge_title, *subjects[:1], f"{pr.title} (#{pr.number})"}
    materials = {pr.title, pr.branch, "\n".join(messages), "\n".join(subjects), "\n".join(descriptions)}
    for source in [*messages, *titles, *(f"{title}\n\n{part}" for title in titles for part in materials)]:
        found = directives(source, repo)
        claims |= found.numbers
        independent |= bool(found.spans)
        ambiguous |= found.ambiguous
    for title in titles:
        prefix = title + "\n\n"
        joined = directives(prefix + pr.body, repo)
        claims |= joined.numbers
        independent |= any(start < len(prefix) for start, _ in joined.spans)
        ambiguous |= joined.ambiguous
    reason = None
    try:
        target = branch_target(pr.branch, pr.no_close)
    except ValueError:
        target = None
        reason = "INVALID_BRANCH"
    consistent = not pr.missing and body.numbers | pr.manual == pr.closing
    if "labels" in pr.missing and not pr.no_close:
        # The exception label may still be present. Only unconditional rules apply.
        reason = None
        target = None
    if pr.fork:
        reason = "FORK"
    elif independent:
        reason = "INDEPENDENT_DIRECTIVE"
    elif ambiguous:
        reason = "AMBIGUOUS_DIRECTIVE"
    elif pr.foreign or body.foreign:
        reason = "FOREIGN_REFERENCE"
    elif pr.no_close:
        if body.numbers or pr.manual or (consistent and pr.closing):
            reason = "NO_CLOSE_LINK"
    elif "labels" not in pr.missing and pr.base != default:
        reason = "NON_DEFAULT_BASE"
    elif target:
        expected = {parse_scope_id(target)[1]}
        if not (body.numbers | pr.manual) <= expected or (consistent and pr.closing != expected):
            reason = "WRONG_LINK"
    return Association(target, claims, consistent, reason, ambiguous)


def assess(pulls: tuple[Pull, ...], repo: str, default: str) -> dict[int, Association]:
    results = {pr.number: _association(pr, repo, default) for pr in pulls}
    for number, result in results.items():
        if not result.reason and any(result.claims & other.claims for key, other in results.items() if key != number):
            results[number] = replace(result, reason="CONFLICT")
    return results
