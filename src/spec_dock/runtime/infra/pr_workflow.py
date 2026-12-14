"""Small initial listings, independent of commit comparisons and the catalog."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from spec_dock.runtime.infra.pr_gate import Pages, positive, require, sha, string

if TYPE_CHECKING:
    from spec_dock.runtime.infra.github_structure import GithubStructureClient


def listing(client: GithubStructureClient, *, work: bool) -> list[dict[str, Any]]:
    connection = (
        'work: issues(labels:["spec-dock:in-progress"],states:[CLOSED],first:100,after:$after)'
        if work
        else "pullRequests(states:[OPEN],first:100,after:$after)"
    )
    fields = "number" if work else "number headRefOid"
    query = (
        """query($owner:String!, $name:String!, $after:String) {
      repository(owner:$owner,name:$name) { nameWithOwner """
        + connection
        + """ {
        totalCount pageInfo { hasNextPage endCursor } nodes { """
        + fields
        + """ }
      } }
    }"""
    )
    repo = client.repository
    after = None
    pages = Pages()
    while True:
        data: Any = client.graphql(
            query, {"owner": repo.owner, "name": repo.name, "after": after}, wait_rate_limit=False
        )["repository"]
        require(string(data["nameWithOwner"]).lower() == repo.slug)
        after = pages.add(data["work" if work else "pullRequests"])
        if after is None:
            break
    require(len({positive(node["number"]) for node in pages.nodes}) == len(pages.nodes))
    return pages.nodes


def heads(client: GithubStructureClient) -> dict[int, str]:
    return {node["number"]: sha(node["headRefOid"]) for node in listing(client, work=False)}


def post(client: GithubStructureClient, run_id: str, head: str, state: str) -> None:
    slug = client.repository.slug
    client.api.request(
        "POST",
        f"repos/{slug}/statuses/{sha(head)}",
        payload={
            "context": "spec-dock/pr-gate",
            "target_url": f"https://github.com/{slug}/actions/runs/{run_id}",
            "state": state,
        },
        ok=frozenset({201}),
        wait_rate_limit=False,
    )
