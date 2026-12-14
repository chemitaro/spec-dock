from copy import deepcopy

import pytest

from spec_dock.runtime.infra.github_structure import GithubApi, GithubResponse
from tests.cli_runtime import test_pr_gate as fixtures
from tests.cli_runtime.test_pr_gate import BASE, page

github = fixtures.github


@pytest.fixture
def patrol(github, monkeypatch, tmp_path):
    from zipfile import ZipFile

    from spec_dock.runtime.application.pr_workflow import main

    _, repo, _, _ = github
    repo["work"] = page()
    with ZipFile(tmp_path / "gate.zip", "w") as bundle:
        bundle.writestr("cue", b"fixture")
    env = {
        "GITHUB_REPOSITORY": "Org/Repo",
        "GITHUB_WORKFLOW_REF": "Org/Repo/.github/workflows/spec-dock-pr-gate.yml@refs/heads/develop",
        "GITHUB_EVENT_NAME": "workflow_dispatch",
        "GITHUB_REF": "refs/heads/develop",
        "GITHUB_RUN_ID": "123",
        "GITHUB_SHA": BASE,
        "PATROL_ROOT": str(tmp_path),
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


scopes = fixtures.scopes
normal = fixtures.normal


@pytest.fixture
def posts(patrol, monkeypatch):
    previous = GithubApi.request
    records = []

    def request(self, method, endpoint, *, payload=None, **kwargs):
        if "/statuses/" in endpoint:
            assert method == "POST" and endpoint.startswith("repos/org/repo/statuses/")
            assert payload["context"] == "spec-dock/pr-gate"
            assert payload["target_url"] == "https://github.com/org/repo/actions/runs/123"
            records.append((endpoint.split("/")[-1], payload["state"]))
            return GithubResponse(201, {}, payload)
        return previous(self, method, endpoint, payload=payload, **kwargs)

    monkeypatch.setattr(GithubApi, "request", request)
    return records


def test_pr_workflow_other_head(patrol, github, normal, scopes, posts, capsys):
    run, env, _, _ = patrol
    github[0]["number"] = 19
    env.update(GITHUB_EVENT_NAME="issues", PATROL_ACTION="closed")
    for state, expected in [("OPEN", "failure"), ("CLOSED", "success"), ("OPEN", "failure")]:
        scopes[2]["blockedBy"] = page(fixtures.related(7, state))
        assert run(env) == 0
        assert posts[-2:] == [(fixtures.HEAD, "pending"), (fixtures.HEAD, expected)]
    assert len(posts) == 6 and capsys.readouterr().out == ""


@pytest.mark.parametrize("change", ["title", "body", "manual", "head", "twice", "commit"])
def test_pr_workflow_pre_post_change(patrol, github, posts, monkeypatch, change):
    run, env, _, _ = patrol
    pr, _, compare, _ = github
    env.update(GITHUB_EVENT_NAME="pull_request_target", PATROL_ACTION="edited")
    old = GithubApi.request
    count = 0
    new = "c" * 40

    def request(self, method, endpoint, *, payload=None, **kwargs):
        nonlocal count
        if endpoint == "graphql" and "closingIssuesReferences" in payload["query"]:
            count += 1
            if count == 3:
                if change == "head":
                    pr["headRefOid"] = new
                    compare["commits"][0]["sha"] = new
                elif change == "manual":
                    pr["manual"] = pr["closing"] = page({"repository": {"id": "R"}, "number": 9})
                elif change == "commit":
                    compare["commits"][0]["commit"]["message"] = "Fixes #6"
                elif change == "twice":
                    pr["title"] = "another"
                else:
                    pr[change] = "Fixes #6"
            if count == 6 and change == "twice":
                pr["title"] = "changed yet again"
        if new in endpoint and "/compare/" in endpoint:
            endpoint = endpoint.replace(new, fixtures.HEAD)
        return old(self, method, endpoint, payload=payload, **kwargs)

    monkeypatch.setattr(GithubApi, "request", request)
    assert run(env) == int(change in ("twice", "body"))
    assert count == (8 if change == "body" else 6)
    if change == "head":
        assert posts == [(fixtures.HEAD, "pending"), (new, "pending"), (new, "success")]
    else:
        assert posts == [(fixtures.HEAD, "pending"), (fixtures.HEAD, "error" if change == "twice" else "failure")]


def test_pr_workflow_shared(patrol, github, posts):
    pr, repo, _, _ = github
    other = deepcopy(pr)
    other.update(number=12, headRepository={"id": "fork"})
    repo["pullRequests"] = page(pr, other)
    run, env, _, _ = patrol
    assert run(env) == 0
    assert posts == [(fixtures.HEAD, "pending"), (fixtures.HEAD, "failure")]
    repo["pullRequests"] = page(pr)
    assert run(env) == 0
    assert posts[-1] == (fixtures.HEAD, "success")


@pytest.mark.parametrize("fault", ["pending", "success", "read", "limit", "deadline"])
def test_pr_workflow_faults(patrol, github, posts, monkeypatch, fault, capsys):
    from spec_dock.runtime.infra.github_structure import SYSTEM_CLOCK

    run, env, _, _ = patrol
    previous = GithubApi.request
    now = [0.0]
    monkeypatch.setattr(SYSTEM_CLOCK, "monotonic", lambda: now[0])

    def request(self, method, endpoint, *, payload=None, **kwargs):
        if "/statuses/" in endpoint and payload["state"] == fault:
            raise RuntimeError("secret")
        if endpoint == "graphql" and "closingIssuesReferences" in payload["query"]:
            if fault == "read":
                raise RuntimeError("secret")
            if fault == "deadline":
                now[0] = 122
            if fault == "limit":
                github[0]["closing"] = page({"number": 6, "repository": {"id": "R"}})
        return previous(self, method, endpoint, payload=payload, **kwargs)

    monkeypatch.setattr(GithubApi, "request", request)
    assert run(env) == 1
    assert "secret" not in capsys.readouterr().err
    assert posts[-1] == (fixtures.HEAD, "error") and (fixtures.HEAD, "success") not in posts
    if fault == "limit":
        assert github[3] == [2, 2, 2]


def test_pr_workflow_tools_only_for_open_pulls(patrol, github, posts, tmp_path):
    from zipfile import ZipFile

    run, env, _, _ = patrol
    env.update(PATROL_ROOT=str(tmp_path), GITHUB_EVENT_NAME="schedule", PATROL_SCHEDULE="17 3 * * *")
    with ZipFile(tmp_path / "gate.zip", "w") as bundle:
        bundle.writestr("cue", b"verified fixture")
    pr, repo, _, _ = github
    repo["pullRequests"] = page()
    assert run(env) == 0 and not (tmp_path / "cue").exists()
    repo["pullRequests"] = page(pr)
    assert run(env) == 0
    assert (tmp_path / "cue").read_bytes() == b"verified fixture"


def test_pr_workflow_revisit_posted_head(patrol, github, posts, monkeypatch):
    run, env, _, _ = patrol
    pr, repo, _, _ = github
    other = deepcopy(pr)
    new = "c" * 40
    other.update(number=22, headRefOid=new)
    repo["pullRequests"] = page(pr, other)
    previous = GithubApi.request

    def request(self, method, endpoint, *, payload=None, **kwargs):
        if "/compare/" in endpoint and new in endpoint:
            result = previous(self, method, endpoint.replace(new, fixtures.HEAD), payload=payload, **kwargs)
            assert isinstance(result.body, dict)
            result.body["commits"][0]["sha"] = new
            return result
        result = previous(self, method, endpoint, payload=payload, **kwargs)
        if posts and posts[-1] == (fixtures.HEAD, "success"):
            pr["title"] = "Fixes #4"
        return result

    monkeypatch.setattr(GithubApi, "request", request)
    assert run(env) == 0
    assert posts == [
        (fixtures.HEAD, "pending"),
        (new, "pending"),
        (fixtures.HEAD, "success"),
        (fixtures.HEAD, "pending"),
        (fixtures.HEAD, "failure"),
        (new, "success"),
    ]


@pytest.mark.parametrize(
    "action",
    [
        "opened",
        "reopened",
        "synchronize",
        "edited",
        "labeled",
        "unlabeled",
        "ready_for_review",
        "converted_to_draft",
        "closed",
    ],
)
def test_pr_workflow_target_events(action, patrol, github, posts):
    run, env, _, _ = patrol
    env.update(GITHUB_EVENT_NAME="pull_request_target", PATROL_ACTION=action)
    github[0].update(baseRefName="staging", body="$(echo secret)", title="private title")
    assert run(env) == 0
    assert posts == [(fixtures.HEAD, "pending"), (fixtures.HEAD, "success")]


def test_pr_workflow_conflict_resolved(patrol, github, normal, posts):
    pr, repo, _, _ = github
    other = deepcopy(pr)
    other["number"] = 33
    repo["pullRequests"] = page(pr, other)
    run, env, _, _ = patrol
    assert run(env) == 0
    assert posts[-1] == (fixtures.HEAD, "failure")
    repo["pullRequests"] = page(pr)
    assert run(env) == 0
    assert posts[-1] == (fixtures.HEAD, "success")


def test_pr_workflow_partial_keeps_failure(patrol, github, posts):
    pr, repo, _, _ = github
    other = deepcopy(pr)
    other.update(number=33, title="Fixes #3")
    pr["manual"] = None
    repo["pullRequests"] = page(pr, other)
    run, env, _, _ = patrol
    assert run(env) == 1
    assert posts == [(fixtures.HEAD, "pending"), (fixtures.HEAD, "failure")]


@pytest.mark.parametrize("changed", ["structure", "catalog"])
def test_pr_workflow_rechecks_inputs(patrol, github, normal, scopes, posts, monkeypatch, changed):
    run, env, _, _ = patrol
    previous = GithubApi.request
    reads = 0

    def request(self, method, endpoint, *, payload=None, **kwargs):
        nonlocal reads
        if endpoint == "graphql" and "blockedBy" in payload["query"]:
            reads += 1
            if reads == 2 and changed == "structure":
                scopes[2]["blockedBy"] = page(fixtures.related(7))
        result = previous(self, method, endpoint, payload=payload, **kwargs)
        if changed == "catalog" and endpoint.endswith("/git/ref/heads/spec-dock/canonical") and reads >= 2:
            assert isinstance(result.body, dict)
            result.body["object"]["sha"] = "9" * 40
        return result

    monkeypatch.setattr(GithubApi, "request", request)
    assert run(env) == int(changed == "catalog")
    assert posts == [(fixtures.HEAD, "pending"), (fixtures.HEAD, "failure" if changed == "structure" else "error")]


def test_pr_workflow_failed_observation_cannot_recover_to_green(patrol, github, posts, monkeypatch):
    run, env, _, _ = patrol
    previous = GithubApi.request
    reads = 0

    def request(self, method, endpoint, *, payload=None, **kwargs):
        nonlocal reads
        if endpoint == "graphql" and "closingIssuesReferences" in payload["query"]:
            reads += 1
            if reads == 2:
                github[0]["title"] = "new title"
                raise RuntimeError
        return previous(self, method, endpoint, payload=payload, **kwargs)

    monkeypatch.setattr(GithubApi, "request", request)
    assert run(env) == 1
    assert posts == [(fixtures.HEAD, "pending"), (fixtures.HEAD, "error")]
