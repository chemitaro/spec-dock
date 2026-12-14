"""Entry point for the pinned reusable workflow. No checkout or PR payload is needed."""

from __future__ import annotations

from contextlib import suppress
from dataclasses import replace
import os
from pathlib import Path
import re
import sys
from typing import TYPE_CHECKING, Any
from zipfile import BadZipFile, ZipFile

from spec_dock.runtime.application.pr_gate import evaluate_batch
from spec_dock.runtime.domain.canonical_structure import IN_PROGRESS_LABEL, LABEL_DEFINITIONS, kind_from_labels
from spec_dock.runtime.domain.lifecycle import observe_github_state
from spec_dock.runtime.domain.pr_link import NO_CLOSE
from spec_dock.runtime.infra.github_structure import GithubApi, GithubRepository, GithubStructureClient
from spec_dock.runtime.infra.pr_catalog import Catalog
from spec_dock.runtime.infra.pr_gate import READ_ERRORS, read_pulls, read_structure, require, string
from spec_dock.runtime.infra.pr_workflow import heads, listing, post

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

    from spec_dock.runtime.application.pr_gate import Batch
    from spec_dock.runtime.infra.pr_gate import Observation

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


def unchanged(client: GithubStructureClient, batch: Batch, fresh: Observation) -> bool:
    if fresh != batch.observation:
        return False
    if batch.structure:
        snapshot = read_structure(client, fresh.repo_id)
        if (
            replace(snapshot, fetched_at=batch.structure.fetched_at, fetch_started_at=batch.structure.fetch_started_at)
            != batch.structure
        ):
            return False
    revisions = {v.canonical_sha for v in batch.results.values() if v.canonical_sha}
    return not revisions or revisions == {Catalog(client, fresh.default_sha).canonical_sha}


class Patrol:
    def __init__(self, client: GithubStructureClient, run_id: str):
        self.client = client
        self.run_id = run_id
        self.current: dict[int, str] = {}
        self.pending: set[str] = set()
        self.deadline = client.api.clock.monotonic() + 90
        self.rejected: set[str] = set()

    def update(self, current: dict[int, str]) -> None:
        self.current = current
        for head in sorted(set(current.values()) - self.pending):
            post(self.client, self.run_id, head, "pending")
            self.pending.add(head)
            self.rejected.discard(head)

    def observed(self, observation: Observation) -> None:
        current = {p.number: p.head for p in observation.pulls}
        if observation.incomplete:
            # Metadata decoding can fail even when the head is available.
            current = heads(self.client)
        self.update(current)

    def run(self, initial: dict[int, str], root: Path) -> int:
        try:
            self.update(initial)
            # The job has checked the digest of the whole bundle before installing the wheel.
            try:
                with ZipFile(root / "gate.zip") as bundle:
                    cue = root / "cue"
                    cue.write_bytes(bundle.read("cue"))
                    cue.chmod(0o755)
            except BadZipFile as error:
                raise ValueError from error
            return self.scan()
        except READ_ERRORS:
            for head in sorted(set(self.current.values()) - self.rejected):
                with suppress(*READ_ERRORS):
                    post(self.client, self.run_id, head, "error")
            raise

    def scan(self) -> int:
        for _ in range(2):
            batch = evaluate_batch(self.client, on_read=self.observed)
            require(batch.observation is not None)
            failed = not batch.complete or any(v.unknown for v in batch.results.values())
            states = dict.fromkeys(self.current.values(), "success" if batch.complete else "error")
            for n, v in batch.results.items():
                if n not in self.current:
                    continue
                head = self.current[n]
                if v.pull is not None and head != v.pull.head:
                    states[head] = "error"
                elif v.reason and not v.unknown:
                    states[head] = "failure"
                elif v.unknown and states[head] != "failure":
                    states[head] = "error"
            for head, state in sorted(states.items()):
                fresh = read_pulls(self.client)
                if not unchanged(self.client, batch, fresh):
                    self.observed(fresh)
                    require(not failed and not fresh.incomplete)
                    break
                require(self.client.api.clock.monotonic() < self.deadline)
                post(self.client, self.run_id, head, state)
                if state == "failure":
                    self.rejected.add(head)
                self.pending.discard(head)
            else:
                return int(failed)
        raise RuntimeError("unstable observation")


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
        current = heads(client)
        if not current:
            return 0
        return Patrol(client, env["GITHUB_RUN_ID"]).run(current, Path(env["PATROL_ROOT"]))
    except READ_ERRORS:
        print("SpecDock PR patrol failed. Hold merge and rerun on the default branch.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(os.environ))
