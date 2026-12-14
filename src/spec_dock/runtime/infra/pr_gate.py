"""Complete, version-checked PR reads. No checkout or event payload is trusted."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import re
from typing import TYPE_CHECKING, Any

from spec_dock.runtime.domain.canonical_structure import KIND_LABELS
from spec_dock.runtime.domain.pr_gate import Pull, observed_violation
from spec_dock.runtime.infra.github_structure import GithubStructureError

READ_ERRORS = (GithubStructureError, ValueError, TypeError, KeyError, AttributeError, IndexError, OSError, RuntimeError)

if TYPE_CHECKING:
    from spec_dock.runtime.domain.canonical_structure import StructureSnapshot
    from spec_dock.runtime.infra.github_structure import GithubStructureClient

_FIELDS = """number state updatedAt headRefName headRefOid baseRefName baseRefOid
    title body headRepository { id } commits { totalCount }"""
_PAGE = "totalCount pageInfo { hasNextPage endCursor }"
_CONNECTIONS = {
    "closing": "closingIssuesReferences(excludeUserLinked:false, first:100",
    "manual": "closingIssuesReferences(userLinkedOnly:true, first:100",
    "labels": "labels(first:100",
}
_ROOT = """query($owner:String!, $name:String!, $after:String, $number:Int!) {
  repository(owner:$owner,name:$name) { id nameWithOwner defaultBranchRef { name target { oid } } """
_LIMIT = 10000


def _connection(name: str, *, continuation: bool = False) -> str:
    args = _CONNECTIONS[name] + (",after:$after" if continuation else "")
    fields = "name" if name == "labels" else "number repository { id }"
    return f"{name}: {args}) {{ {_PAGE} nodes {{ {fields} }} }}"


_OPEN = (
    _ROOT.replace(", $number:Int!", "")
    + "pullRequests(first:100, states:[OPEN], after:$after) { "
    + _PAGE
    + " nodes { "
    + _FIELDS
    + " ".join(_connection(k) for k in _CONNECTIONS)
    + " } } } }"
)


def require(condition: bool) -> None:
    if not condition:
        raise ValueError("incomplete GitHub observation")


def string(value: Any, *, empty: bool = False) -> str:
    require(isinstance(value, str) and (empty or bool(value)))
    return value


def sha(value: Any) -> str:
    require(bool(re.fullmatch(r"[0-9a-f]{40}", string(value))))
    return value


def positive(value: Any) -> int:
    require(type(value) is int and value > 0)
    return value


@dataclass(frozen=True)
class Observation:
    repo_id: str
    default: str
    default_sha: str
    pulls: tuple[Pull, ...]
    incomplete: frozenset[int] = frozenset()
    violations: tuple[tuple[int, str], ...] = ()


class StalePull(Exception):
    """Pagination crossed a PR version boundary."""


class Pages:
    def __init__(self) -> None:
        self.total: int | None = None
        self.seen: set[str] = set()
        self.nodes: list[dict[str, Any]] = []

    def add(self, page: dict[str, Any]) -> str | None:
        total = page["totalCount"]
        require(type(total) is int and 0 <= total <= _LIMIT and self.total in (None, total))
        self.total = total
        nodes = page["nodes"]
        require(isinstance(nodes, list) and len(nodes) <= 100 and all(isinstance(n, dict) for n in nodes))
        self.nodes.extend(nodes)
        info = page["pageInfo"]
        more = info["hasNextPage"]
        require(type(more) is bool and len(self.nodes) <= total and more == (len(self.nodes) < total))
        if not more:
            return None
        cursor = string(info["endCursor"])
        require(bool(nodes) and cursor not in self.seen)
        self.seen.add(cursor)
        return cursor


def _commits(client: GithubStructureClient, base: str, head: str, total: int) -> tuple[tuple[str, str], ...]:
    require(total <= _LIMIT)
    commits: dict[str, str] = {}
    for page in range(1, (total + 99) // 100 + 1):
        endpoint = f"repos/{client.repository.slug}/compare/{base}...{head}?per_page=100&page={page}"
        data: Any = client.api.request("GET", endpoint, wait_rate_limit=False).body
        require(
            data["base_commit"]["sha"] == base
            and positive(data["total_commits"]) == positive(data["ahead_by"]) == total
        )
        items = data["commits"]
        require(isinstance(items, list) and len(items) == min(100, total - len(commits)))
        for item in items:
            oid = sha(item["sha"])
            require(oid != base and oid not in commits)
            commits[oid] = string(item["commit"]["message"], empty=True)
    require(len(commits) == total and next(reversed(commits)) == head)
    return tuple(commits.items())


def read_pulls(client: GithubStructureClient) -> Observation:
    repo = client.repository
    identity: tuple[str, str, str] | None = None

    def query(document: str, **variables: object) -> Any:
        nonlocal identity
        data: Any = client.graphql(
            document, {"owner": repo.owner, "name": repo.name, **variables}, wait_rate_limit=False
        )["repository"]
        require(string(data["nameWithOwner"]).lower() == repo.slug)
        default = data["defaultBranchRef"]
        current = (string(data["id"]), string(default["name"]), sha(default["target"]["oid"]))
        require(identity is None or identity == current)
        if identity is None:
            identity = current
        return data

    listing = Pages()
    after = None
    while True:
        after = listing.add(query(_OPEN, after=after)["pullRequests"])
        if after is None:
            break
    assert identity is not None
    repo_id, default, default_sha = identity

    def read_one(node: dict[str, Any], number: int) -> Pull:
        string(node["updatedAt"])
        base, head = sha(node["baseRefOid"]), sha(node["headRefOid"])
        refs: dict[str, frozenset[int]] = {}
        foreign = False
        labels: set[str] = set()
        missing: set[str] = set()
        for name in _CONNECTIONS:
            pages = Pages()
            try:
                after = pages.add(node[name])
                while after is not None:
                    document = (
                        _ROOT
                        + "pullRequest(number:$number) { "
                        + _FIELDS
                        + _connection(name, continuation=True)
                        + " } } }"
                    )
                    version = query(document, number=number, after=after)["pullRequest"]
                    if not all(version[k] == v for k, v in node.items() if k not in _CONNECTIONS):
                        # Never combine observations from different PR versions.
                        raise StalePull
                    after = pages.add(version[name])
            except READ_ERRORS:
                missing.add(name)
            pairs: set[tuple[str, int]] = set()
            for entry in pages.nodes:
                try:
                    if name == "labels":
                        labels.add(string(entry["name"]))
                    else:
                        pairs.add((string(entry["repository"]["id"]), positive(entry["number"])))
                except READ_ERRORS:
                    missing.add(name)
            if name != "labels":
                foreign |= any(key != repo_id for key, _ in pairs)
                refs[name] = frozenset(i for key, i in pairs if key == repo_id)
            if len(labels if name == "labels" else pairs) != pages.total:
                missing.add(name)
        try:
            commits = _commits(client, base, head, positive(node["commits"]["totalCount"]))
        except READ_ERRORS:
            # Keep the verified metadata for rejection only. No commits can never be a complete read.
            commits = ()
        return Pull(
            number,
            string(node["headRefName"]),
            string(node["baseRefName"]),
            base,
            head,
            string(node["title"]),
            string(node["body"], empty=True),
            frozenset(labels),
            refs["closing"],
            refs["manual"],
            commits,
            string(node["headRepository"]["id"]) != repo_id,
            foreign,
            frozenset(missing),
        )

    pulls: dict[int, Pull] = {}
    incomplete: set[int] = set()
    nodes = {positive(node["number"]): node for node in listing.nodes}
    require(len(nodes) == len(listing.nodes) and all(node["state"] == "OPEN" for node in listing.nodes))
    # Bound the number of simultaneous read-only gh calls. All PRs share the same retry clock.
    with ThreadPoolExecutor(max_workers=4) as pool:
        pending = {n: pool.submit(read_one, node, n) for n, node in nodes.items()}
        for n, future in pending.items():
            try:
                pulls[n] = future.result()
                if pulls[n].missing or not pulls[n].commits:
                    incomplete.add(n)
            except (*READ_ERRORS, StalePull):
                incomplete.add(n)
    violations = []
    for n in sorted(incomplete - pulls.keys()):
        raw = nodes[n]
        head_repo = raw.get("headRepository")
        labels = raw.get("labels")
        label_nodes = labels.get("nodes") if isinstance(labels, dict) else None
        reason = observed_violation(
            repo.slug,
            fork=isinstance(head_repo, dict) and bool(head_repo.get("id")) and head_repo["id"] != repo_id,
            title=raw.get("title"),
            body=raw.get("body"),
            labels=[x.get("name") for x in label_nodes if isinstance(x, dict)] if isinstance(label_nodes, list) else [],
        )
        if reason:
            violations.append((n, reason))
    return Observation(
        repo_id, default, default_sha, tuple(pulls[n] for n in sorted(pulls)), frozenset(incomplete), tuple(violations)
    )


def read_structure(client: GithubStructureClient, repo_id: str) -> StructureSnapshot:
    """Use the canonical reader's overflow handling, additionally requiring exact counts for CI."""
    from spec_dock.runtime.domain.canonical_structure import build_snapshot, format_timestamp
    from spec_dock.runtime.infra.github_structure import FULL_READ_QUERY, GithubStructureClient

    start = format_timestamp(client.api.clock.now())
    pages = Pages()
    repo = client.repository
    after = None
    while True:
        data: Any = client.graphql(
            FULL_READ_QUERY, {"owner": repo.owner, "name": repo.name, "after": after}, wait_rate_limit=False
        )["repository"]
        require(data["id"] == repo_id)
        after = pages.add(data["issues"])
        if after is None:
            break
    decoder = GithubStructureClient(repo, client.api, wait_for_pages=False)
    issues = []
    for node in pages.nodes:
        require("parent" in node and "stateReason" in node)
        item = decoder.decode_structure_issue(node, verify_blockers=True)
        for key, values in (
            ("labels", item.facts.labels),
            ("subIssues", item.sub_issues),
            ("blockedBy", item.blocked_by),
        ):
            total = node[key]["totalCount"]
            require(type(total) is int and total == len(values) and len(node[key]["nodes"]) <= total)
        for related_items in (item.sub_issues, item.blocked_by):
            require(len({(r.repository, r.number) for r in related_items}) == len(related_items))
        require(all(r.state is not None for r in item.blocked_by))
        require(any(label in KIND_LABELS.values() for label in item.facts.labels))
        issues.append(item)
    states = {(repo.slug, issue.facts.number): issue.facts.state for issue in issues}
    require(len(states) == len(issues))
    for issue in issues:
        for blocker in issue.blocked_by:
            assert blocker.state is not None
            identity = (blocker.repository, blocker.number)
            require(states.setdefault(identity, blocker.state) == blocker.state)
    return build_snapshot(repo.key, issues, fetched_at=format_timestamp(client.api.clock.now()), fetch_started_at=start)
