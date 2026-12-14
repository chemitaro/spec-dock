from copy import deepcopy
import json

import pytest

from spec_dock.cli import main
from spec_dock.runtime.infra.github_structure import GithubApi, GithubResponse

BASE = "a" * 40
HEAD = "b" * 40


def page(*nodes):
    return {"totalCount": len(nodes), "nodes": list(nodes), "pageInfo": {"hasNextPage": False, "endCursor": None}}


@pytest.fixture
def github(monkeypatch):
    pr = {
        "number": 11,
        "headRefName": "dependabot/update",
        "headRefOid": HEAD,
        "baseRefName": "develop",
        "baseRefOid": BASE,
        "headRepository": {"id": "R"},
        "title": "private title",
        "body": "Refs #1",
        "updatedAt": "v1",
        "state": "OPEN",
        "labels": page({"name": "spec-dock:no-close"}),
        "closing": page(),
        "manual": page(),
        "commits": {"totalCount": 1},
    }
    repo = {
        "id": "R",
        "nameWithOwner": "Org/Repo",
        "defaultBranchRef": {"name": "develop", "target": {"oid": BASE}},
        "pullRequests": page(pr),
    }
    compare = {
        "base_commit": {"sha": BASE},
        "total_commits": 1,
        "ahead_by": 1,
        "commits": [{"sha": HEAD, "commit": {"message": "ok"}}],
    }
    waits: list[float] = []

    def request(self, method, endpoint, *, payload=None, **kwargs):
        if endpoint == "graphql":
            assert method == "POST" and "mutation" not in payload["query"]
            body: object = {"data": {"repository": repo}}
        else:
            assert method == "GET" and endpoint.startswith(f"repos/org/repo/compare/{BASE}...{HEAD}?")
            body = compare
        return GithubResponse(200, {}, deepcopy(body))

    monkeypatch.setattr(GithubApi, "request", request)
    monkeypatch.setattr("time.sleep", waits.append)
    return pr, repo, compare, waits


def gate(capsys):
    code = main(["pr", "gate", "--repo", "org/repo", "--pr", "11", "--json"])
    out = capsys.readouterr()
    assert not out.err and "private title" not in out.out
    reply = json.loads(out.out)
    assert reply["effects"] == []
    return code, reply


def test_pr_gate_two_observations(github, capsys):
    code, reply = gate(capsys)
    assert code == 0 and github[3] == [2]
    assert reply["data"]["result"]["head"] == HEAD


@pytest.mark.parametrize(
    "bad", ["null", "total", "cursor", "message", "count", "sha", "label", "repo", "head", "overflow"]
)
def test_pr_gate_incomplete(github, capsys, bad):
    pr, repo, compare, waits = github
    if bad == "null":
        pr["closing"] = None
    if bad == "total":
        pr["closing"]["totalCount"] = 1
    if bad == "cursor":
        pr["manual"]["pageInfo"]["hasNextPage"] = True
    if bad == "message":
        del compare["commits"][0]["commit"]["message"]
    if bad == "count":
        compare["total_commits"] = 2
    if bad == "sha":
        compare["commits"][0]["sha"] = "d" * 40
    if bad == "label":
        pr["labels"]["nodes"] = []
    if bad == "repo":
        repo["id"] = None
    if bad == "head":
        pr["headRefOid"] = None
    if bad == "overflow":
        pr["commits"]["totalCount"] = 10001
    code, reply = gate(capsys)
    assert code == 5 and reply["error"]["code"] == "PR_GATE_UNKNOWN" and not waits


@pytest.mark.parametrize(
    ("states", "expected"), [([1, 6, 0, 0], 0), ([1, 6, 1, 0], 5), ([1, 1, 1, 1], 5), ([0, 1, 0, 0], 0)]
)
def test_pr_gate_delayed_removal(github, capsys, monkeypatch, states, expected):
    pr, _, _, waits = github

    def change(i):
        pr["closing"] = page({"number": i, "repository": {"id": "R"}}) if i else page()

    def advance(seconds):
        waits.append(seconds)
        change(states[len(waits)])

    change(states[0])
    monkeypatch.setattr("time.sleep", advance)
    code, _ = gate(capsys)
    assert code == expected and waits == [2, 2, 2]


@pytest.mark.parametrize("field", ["title", "body", "commit", "manual", "fork", "boundary"])
def test_pr_gate_exception_red(github, capsys, field):
    pr, _, compare, _ = github
    if field in ("title", "body"):
        pr[field] = "Fixes #5"
    if field == "commit":
        compare["commits"][0]["commit"]["message"] = "ok\nFixes #5"
    if field == "manual":
        pr["manual"] = pr["closing"] = page({"number": 1, "repository": {"id": "R"}})
    if field == "fork":
        pr["headRepository"]["id"] = "other"
    if field == "boundary":
        pr.update(title="Fixes", body="#5")
    code, reply = gate(capsys)
    assert code == 3 and reply["error"]["code"] == "PR_GATE_REJECTED"


@pytest.mark.parametrize("changed", [False, True])
def test_pr_gate_paginated_links(github, capsys, changed):
    pr, repo, _, _ = github
    first = {"number": 2, "repository": {"id": "R"}}
    pr["closing"] = page(first)
    pr["closing"].update(totalCount=2, pageInfo={"hasNextPage": True, "endCursor": "more"})
    follow = deepcopy(pr)
    follow["closing"] = page({"number": 3, "repository": {"id": "R"}})
    follow["closing"]["totalCount"] = 2
    if changed:
        follow["updatedAt"] = "v2"
    repo["pullRequest"] = follow
    pr["manual"] = page(first, {"number": 3, "repository": {"id": "R"}})
    code, _ = gate(capsys)
    assert code == (5 if changed else 3)


def test_pr_gate_middle_commit_page(github, capsys, monkeypatch):
    pr, _, compare, _ = github
    pr["commits"]["totalCount"] = 101
    compare.update(total_commits=101, ahead_by=101)
    original = GithubApi.request

    def request(self, method, endpoint, **kwargs):
        response = original(self, method, endpoint, **kwargs)
        if endpoint.endswith("page=1"):
            assert isinstance(response.body, dict)
            response.body["commits"] = [
                {"sha": f"{i:040x}", "commit": {"message": "Fixes #1" if i == 75 else "ok"}} for i in range(100)
            ]
        return response

    monkeypatch.setattr(GithubApi, "request", request)
    assert gate(capsys)[0] == 3
