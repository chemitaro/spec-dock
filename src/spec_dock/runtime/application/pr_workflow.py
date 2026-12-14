"""Entry point for the pinned reusable workflow. No checkout or PR payload is needed."""

from __future__ import annotations

import os
import re
import sys
from typing import TYPE_CHECKING, Any

from spec_dock.runtime.domain.canonical_structure import IN_PROGRESS_LABEL, LABEL_DEFINITIONS, kind_from_labels
from spec_dock.runtime.domain.lifecycle import observe_github_state
from spec_dock.runtime.domain.pr_link import NO_CLOSE
from spec_dock.runtime.infra.github_structure import GithubApi, GithubRepository, GithubStructureClient
from spec_dock.runtime.infra.pr_gate import READ_ERRORS, require, string
from spec_dock.runtime.infra.pr_workflow import heads, listing

_EVENTS = {
    "issues": {"closed", "reopened", "labeled", "unlabeled"},
    "pull_request_target": {
        "opened",
        "reopened",
        "synchronize",
        "edited",
        "labeled",
        "unlabeled",
        "ready_for_review",
        "converted_to_draft",
        "closed",
    },
}

if TYPE_CHECKING:
    from collections.abc import Mapping

_REPOSITORY = """query($owner:String!, $name:String!) {
  repository(owner:$owner,name:$name) { nameWithOwner defaultBranchRef { name } }
}"""


def cleanup(client: GithubStructureClient) -> None:
    for node in listing(client, work=True):
        issue = client.get_issue(node["number"])
        kind, anomaly = kind_from_labels(issue.labels)
        require(not anomaly)
        if not kind or IN_PROGRESS_LABEL not in issue.labels:
            continue
        state = observe_github_state(issue.state, issue.state_reason)
        require(state != "unknown")
        if state != "completed":
            continue
        client.remove_label(issue.number, IN_PROGRESS_LABEL)
        after = client.get_issue(issue.number)
        require(
            after.database_id == issue.database_id
            and kind_from_labels(after.labels) == (kind, None)
            and IN_PROGRESS_LABEL not in after.labels
            and observe_github_state(after.state, after.state_reason) == "completed"
        )


def main(env: Mapping[str, str]) -> int:
    try:
        repo = GithubRepository.parse(env["GITHUB_REPOSITORY"])
        client = GithubStructureClient(repo, GithubApi(timeout=10), wait_for_pages=False)
        data: Any = client.graphql(_REPOSITORY, {"owner": repo.owner, "name": repo.name}, wait_rate_limit=False)[
            "repository"
        ]
        require(string(data["nameWithOwner"]).lower() == repo.slug)
        branch = "refs/heads/" + string(data["defaultBranchRef"]["name"])
        require(
            env["GITHUB_WORKFLOW_REF"]
            == env["GITHUB_REPOSITORY"] + "/.github/workflows/spec-dock-pr-gate.yml@" + branch
        )
        require(bool(re.fullmatch(r"[1-9][0-9]*", env["GITHUB_RUN_ID"])))
        event = env["GITHUB_EVENT_NAME"]
        if event != "pull_request_target":
            require(env["GITHUB_REF"] == branch)
        if event == "schedule":
            require(env["PATROL_SCHEDULE"] == "17 3 * * *")
        elif event != "workflow_dispatch":
            require(env["PATROL_ACTION"] in _EVENTS[event])
        if not client.label_exists(NO_CLOSE):
            client.create_label(next(label for label in LABEL_DEFINITIONS if label.name == NO_CLOSE))
            require(client.label_exists(NO_CLOSE))
        cleanup(client)
        return 1 if heads(client) else 0
    except READ_ERRORS:
        print("SpecDock PR patrol failed. Hold merge and rerun on the default branch.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(os.environ))
