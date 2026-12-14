from copy import deepcopy

import pytest

from spec_dock.runtime.infra.github_structure import GithubApi, GithubResponse
from tests.cli_runtime import test_pr_gate as fixtures
from tests.cli_runtime.test_pr_gate import BASE, page

github = fixtures.github


@pytest.fixture
def patrol(github, monkeypatch):
    from spec_dock.runtime.application.pr_workflow import main

    _, repo, _, _ = github
    repo["work"] = page()
    env = {
        "GITHUB_REPOSITORY": "Org/Repo",
        "GITHUB_WORKFLOW_REF": "Org/Repo/.github/workflows/spec-dock-pr-gate.yml@refs/heads/develop",
        "GITHUB_EVENT_NAME": "workflow_dispatch",
        "GITHUB_REF": "refs/heads/develop",
        "GITHUB_RUN_ID": "123",
        "GITHUB_SHA": BASE,
    }
    calls = []
    labels: dict[str, str] = {}
    original = GithubApi.request

    def request(self, method, endpoint, *, payload=None, **kwargs):
        calls.append((method, endpoint, payload))
        if endpoint == "repos/org/repo/labels/spec-dock%3Ano-close":
            return GithubResponse(200 if labels else 404, {}, labels)
        if endpoint == "repos/org/repo/labels":
            assert method == "POST"
            labels.update(payload)
            return GithubResponse(201, {}, labels)
        return original(self, method, endpoint, payload=payload, **kwargs)

    monkeypatch.setattr(GithubApi, "request", request)
    return main, env, calls, labels


def test_pr_workflow_empty(patrol, github):
    run, env, calls, labels = patrol
    github[1]["pullRequests"] = page()
    assert run(env) == 0
    assert labels["name"] == "spec-dock:no-close"
    labels["color"] = "123456"
    assert run(env) == 0
    assert labels["color"] == "123456"
    assert [path for method, path, _ in calls if method != "GET" and path != "graphql"] == ["repos/org/repo/labels"]
    assert not any("/compare/" in path or "/git/" in path for _, path, _ in calls)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("GITHUB_REF", "refs/heads/feature"),
        ("GITHUB_WORKFLOW_REF", "Org/Repo/.github/workflows/other.yml@refs/heads/develop"),
        ("GITHUB_EVENT_NAME", "pull_request"),
        ("GITHUB_RUN_ID", "12/../34"),
        ("GITHUB_EVENT_NAME", "schedule"),
        ("GITHUB_EVENT_NAME", "issues"),
    ],
)
def test_pr_workflow_untrusted(patrol, key, value):
    run, env, calls, labels = patrol
    env[key] = value
    assert run(env) == 1
    assert not labels and all(path == "graphql" for _, path, _ in calls)


def test_pr_workflow_listing_unknown(patrol, github):
    run, env, _, _ = patrol
    github[1]["pullRequests"] = None
    assert run(env) == 1


@pytest.mark.parametrize("reason,removed", [("completed", True), ("not_planned", False), ("reopened", False)])
def test_pr_workflow_cleanup_without_pulls(patrol, github, monkeypatch, reason, removed):
    run, env, _, _ = patrol
    repo = github[1]
    repo.update(work=page({"number": 7}), pullRequests=page())
    item = {
        "number": 7,
        "id": 70,
        "title": "secret",
        "repository_url": "https://api.github.com/repos/org/repo",
        "state": "open" if reason == "reopened" else "closed",
        "state_reason": reason,
        "labels": [{"name": "spec-dock:issue"}, {"name": "spec-dock:in-progress"}],
        "assignees": [],
        "updated_at": "now",
        "created_at": "then",
        "closed_at": "yesterday",
        "html_url": "https://github.com/org/repo/issues/7",
    }
    previous = GithubApi.request

    def request(self, method, endpoint, **kwargs):
        if endpoint == "repos/org/repo/issues/7":
            return GithubResponse(200, {}, deepcopy(item))
        if endpoint == "repos/org/repo/issues/7/labels/spec-dock%3Ain-progress":
            assert method == "DELETE"
            item["labels"].pop()
            return GithubResponse(200, {}, [])
        return previous(self, method, endpoint, **kwargs)

    monkeypatch.setattr(GithubApi, "request", request)
    assert run(env) == 0
    assert len(item["labels"]) == (1 if removed else 2)
    assert run(env) == 0
