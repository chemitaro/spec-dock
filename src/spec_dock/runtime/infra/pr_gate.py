"""Complete, version-checked PR reads. No checkout or event payload is trusted."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import TYPE_CHECKING, Any

from spec_dock.runtime.domain.pr_gate import Pull

if TYPE_CHECKING:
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
    pulls: dict[int, Pull] = {}
    for node in listing.nodes:
        number = positive(node["number"])
        require(number not in pulls and node["state"] == "OPEN")
        string(node["updatedAt"])
        base, head = sha(node["baseRefOid"]), sha(node["headRefOid"])
        require(node["baseRefName"] != default or base == default_sha)
        refs: dict[str, frozenset[int]] = {}
        foreign = False
        labels: frozenset[str] = frozenset()
        for name in _CONNECTIONS:
            pages = Pages()
            after = pages.add(node[name])
            while after is not None:
                document = (
                    _ROOT + "pullRequest(number:$number) { " + _FIELDS + _connection(name, continuation=True) + " } } }"
                )
                version = query(document, number=number, after=after)["pullRequest"]
                require(all(version[k] == v for k, v in node.items() if k not in _CONNECTIONS))
                after = pages.add(version[name])
            if name == "labels":
                labels = frozenset(string(n["name"]) for n in pages.nodes)
                require(len(labels) == pages.total)
            else:
                pairs = {(string(n["repository"]["id"]), positive(n["number"])) for n in pages.nodes}
                foreign |= any(key != repo_id for key, _ in pairs)
                refs[name] = frozenset(i for key, i in pairs if key == repo_id)
        pulls[number] = Pull(
            number,
            string(node["headRefName"]),
            string(node["baseRefName"]),
            base,
            head,
            string(node["title"]),
            string(node["body"], empty=True),
            labels,
            refs["closing"],
            refs["manual"],
            _commits(client, base, head, positive(node["commits"]["totalCount"])),
            string(node["headRepository"]["id"]) != repo_id,
            foreign,
        )
    return Observation(repo_id, default, default_sha, tuple(pulls[n] for n in sorted(pulls)))
