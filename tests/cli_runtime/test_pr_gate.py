from copy import deepcopy
import json

import pytest

from spec_dock.cli import main
from spec_dock.runtime.infra.github_structure import SYSTEM_CLOCK, GithubApi, GithubResponse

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
    monkeypatch.setattr(SYSTEM_CLOCK, "sleep", waits.append)
    return pr, repo, compare, waits


def gate(capsys, number=11):
    code = main(["pr", "gate", "--repo", "org/repo", "--pr", str(number), "--json"])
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
    monkeypatch.setattr(SYSTEM_CLOCK, "sleep", advance)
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


@pytest.mark.parametrize("missing_last_page", [False, True])
def test_pr_gate_middle_commit_page(github, capsys, monkeypatch, missing_last_page):
    pr, _, compare, _ = github
    pr["commits"]["totalCount"] = 101
    compare.update(total_commits=101, ahead_by=101)
    original = GithubApi.request

    def request(self, method, endpoint, **kwargs):
        response = original(self, method, endpoint, **kwargs)
        if endpoint.endswith("page=1"):
            assert isinstance(response.body, dict)
            response.body["commits"] = [
                {"sha": f"{i:040x}", "commit": {"message": "Fixes #1" if i == 75 and not missing_last_page else "ok"}}
                for i in range(100)
            ]
        if endpoint.endswith("page=2") and missing_last_page:
            assert isinstance(response.body, dict)
            response.body["commits"] = []
        return response

    monkeypatch.setattr(GithubApi, "request", request)
    assert gate(capsys)[0] == (5 if missing_last_page else 3)


def issue(number, kind, parent=None):
    return {
        "number": number,
        "databaseId": 100 + number,
        "title": "private issue",
        "state": "OPEN",
        "stateReason": None,
        "updatedAt": "2026-12-14T00:00:00Z",
        "createdAt": "2026-12-13T00:00:00Z",
        "closedAt": None,
        "url": f"https://github.com/org/repo/issues/{number}",
        "labels": page({"name": f"spec-dock:{kind}"}),
        "assignees": page(),
        "parent": related(parent) if parent else None,
        "subIssues": page(),
        "blockedBy": page(),
    }


def related(number, state="OPEN"):
    return {"number": number, "repository": {"nameWithOwner": "Org/Repo"}, "title": "blocker", "state": state}


@pytest.fixture
def scopes(github):
    pr, repo, _, _ = github
    nodes = [issue(1, "initiative"), issue(2, "epic", 1), issue(3, "issue", 2)]
    nodes[0]["subIssues"] = page(related(2))
    nodes[1]["subIssues"] = page(related(3))
    repo["issues"] = page(*nodes)
    pr["headRefName"] = "iss-00003"
    return nodes


@pytest.mark.parametrize("branch", ["iss-00003", "epic-00002", "init-00001"])
@pytest.mark.parametrize("suffix", ["", "-part"])
@pytest.mark.parametrize("base", ["develop", "staging"])
def test_pr_gate_scoped_exception(github, scopes, capsys, branch, suffix, base):
    github[0].update(headRefName="team/" + branch + suffix, baseRefName=base)
    code, reply = gate(capsys)
    assert code == 0 and reply["data"]["result"]["target"] == branch
    scopes[0]["blockedBy"] = page(related(8))
    scopes[2]["labels"] = page({"name": "spec-dock:issue"}, {"name": "spec-dock:in-progress"})
    code, reply = gate(capsys)
    assert code == 3 and reply["data"]["result"]["blockers"] == [8]


@pytest.mark.parametrize(
    "kind", ["closed", "not_planned", "external", "unknown", "mismatch", "partial", "missing_parent", "wrong_count"]
)
def test_pr_gate_readiness(github, scopes, capsys, kind):
    pr, repo, _, _ = github
    if kind == "mismatch":
        pr["headRefName"] = "epic-00003"
    if kind == "closed":
        scopes[0].update(state="CLOSED", stateReason="COMPLETED")
    if kind == "not_planned":
        scopes[2]["blockedBy"] = page(related(4, "CLOSED"))
        blocker = issue(4, "issue", 2)
        blocker.update(state="CLOSED", stateReason="NOT_PLANNED")
        repo["issues"] = page(*scopes, blocker)
    if kind == "external":
        scopes[2]["blockedBy"] = page(related(7, "CLOSED"))
    if kind == "unknown":
        scopes[2]["blockedBy"] = page({"number": 7, "repository": {"nameWithOwner": "x/y"}, "state": "OPEN"})
    if kind == "partial":
        repo["issues"]["totalCount"] = 4
    if kind == "missing_parent":
        del scopes[2]["parent"]
    if kind == "wrong_count":
        scopes[2]["blockedBy"]["totalCount"] = -1
    code, _ = gate(capsys)
    assert code == (0 if kind == "external" else 3 if kind in ("closed", "not_planned") else 5)


@pytest.fixture
def normal(github, scopes, monkeypatch):
    import base64
    import hashlib

    pr, _, _, _ = github
    pr.update(labels=page(), body="Closes #3", closing=page({"number": 3, "repository": {"id": "R"}}))
    files = {f"{name}.md": b"legacy" for name in ("requirement", "design", "plan")}
    original = GithubApi.request
    canonical = "c" * 40

    def request(self, method, endpoint, **kwargs):
        if "/git/" not in endpoint:
            return original(self, method, endpoint, **kwargs)
        assert method == "GET"
        blobs = {hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest(): data for data in files.values()}

        def entry(path, oid, mode="040000"):
            return {"path": path, "sha": oid, "mode": mode, "type": "tree" if mode == "040000" else "blob"}

        trees = {
            canonical: [entry("00000-00999", "d" * 40)],
            "d" * 40: [entry("iss-00003", "e" * 40)],
            "e" * 40: [
                entry(name, next(oid for oid, data in blobs.items() if data == content), "100644")
                for name, content in files.items()
            ],
            BASE: [entry("spec-dock", "f" * 40)],
            "f" * 40: [],
        }
        key = endpoint.rsplit("/", 1)[-1]
        result: object
        if endpoint.endswith("/git/ref/heads/spec-dock/canonical"):
            result = {"ref": "refs/heads/spec-dock/canonical", "object": {"type": "commit", "sha": canonical}}
        elif "/trees/" in endpoint:
            result = {"sha": key, "truncated": False, "tree": trees[key]}
        elif "/commits/" in endpoint:
            result = {"sha": key, "tree": {"sha": key}}
        else:
            result = {
                "sha": key,
                "encoding": "base64",
                "size": len(blobs[key]),
                "content": base64.b64encode(blobs[key]).decode(),
            }
        return GithubResponse(200, {}, result)

    monkeypatch.setattr(GithubApi, "request", request)
    return files


@pytest.mark.parametrize("source", ["body", "manual", "both"])
def test_pr_gate_legacy(normal, github, capsys, source):
    pr = github[0]
    if source != "body":
        pr["manual"] = pr["closing"]
    if source == "manual":
        pr["body"] = ""
    code, reply = gate(capsys)
    assert code == 0 and reply["data"]["result"]["canonical_sha"] == "c" * 40


@pytest.mark.parametrize("problem", ["missing", "mixed", "conflict", "child", "invalid", "import", "warning", "clean"])
def test_pr_gate_documents(normal, scopes, capsys, problem, tmp_path):
    from tests.support.cue_scopes import place_sample

    if problem == "missing":
        del normal["design.md"]
    elif problem == "mixed":
        normal["plan.cue"] = b"package spec"
    elif problem == "conflict":
        normal["requirement.md.conflict-machine"] = b"conflict"
    elif problem == "child":
        scopes[2]["subIssues"] = page(related(99))
    else:
        sample = place_sample(tmp_path / "sample", "issue-strict-complete")
        normal.clear()
        normal.update({p.name: p.read_bytes() for p in sample.iterdir() if p.is_file()})
        if problem == "warning":
            del normal["explanation.html"]
        if problem == "invalid":
            normal["design.cue"] = b"package spec\nprivate: ["
        if problem == "import":
            normal["design.cue"] = b'package spec\nimport "example.invalid/remote"\n'
    code, reply = gate(capsys)
    if problem == "warning":
        assert "EXPLANATION_MISSING" in reply["data"]["result"]["warnings"]
    assert code == (0 if problem in ("clean", "warning") else 5 if problem == "child" else 3)


def test_pr_gate_partial_competitor_keeps_confirmed_rejection(github, capsys):
    pr, repo, _, waits = github
    pr["title"] = "Fixes #7"
    other = deepcopy(pr)
    other.update(number=12, title="ok", closing=None)
    repo["pullRequests"] = page(pr, other)
    code, reply = gate(capsys)
    assert code == 3 and reply["data"]["result"]["reason"] == "INDEPENDENT_DIRECTIVE"
    assert not waits
    pr["title"] = "ok"
    assert gate(capsys)[0] == 5


def test_pr_gate_foreign_reference_in_same_number(normal, github, capsys):
    github[0]["closing"]["nodes"][0]["repository"]["id"] = "other"
    assert gate(capsys)[0] == 3


def test_pr_gate_read_all_blockers(scopes, monkeypatch, capsys):
    original = GithubApi.request
    scopes[2]["blockedBy"] = page(*[related(i, "CLOSED") for i in range(4, 104)])
    scopes[2]["blockedBy"]["totalCount"] = 101

    def request(self, method, endpoint, **kwargs):
        if "dependencies/blocked_by" not in endpoint:
            return original(self, method, endpoint, **kwargs)
        assert kwargs.get("wait_rate_limit", True) is False
        assert method == "GET" and "/issues/3/" in endpoint
        numbers = range(4, 104) if endpoint.endswith("page=1") else [104]
        return GithubResponse(
            200,
            {},
            [
                {
                    "number": i,
                    "repository_url": "https://api.github.com/repos/org/repo",
                    "title": "upstream",
                    "state": "closed" if i < 104 else "open",
                }
                for i in numbers
            ],
        )

    monkeypatch.setattr(GithubApi, "request", request)
    code, reply = gate(capsys)
    assert code == 3 and reply["data"]["result"]["blockers"] == [104]


def test_pr_gate_cue_environment(normal, tmp_path, monkeypatch, capsys):
    import os
    import shutil
    import sys

    from tests.support.cue_scopes import place_sample

    sample = place_sample(tmp_path / "sample", "issue-strict-complete")
    normal.clear()
    normal.update({p.name: p.read_bytes() for p in sample.iterdir() if p.is_file()})
    original = shutil.which("cue")
    probe = tmp_path / "cue"
    probe.write_text(f"""#!{sys.executable}
import os,sys
assert 'GH_TOKEN' not in os.environ and 'GITHUB_TOKEN' not in os.environ
assert os.environ['CUE_REGISTRY']=='none'
os.execv({original!r},[{original!r},*sys.argv[1:]])
""")
    probe.chmod(0o755)
    monkeypatch.setenv("GH_TOKEN", "secret")
    monkeypatch.setenv("GITHUB_TOKEN", "secret")
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    assert gate(capsys)[0] == 0


def test_pr_gate_batch_shared_round(normal, github, monkeypatch, capsys):
    from threading import Barrier

    from spec_dock.runtime.application.pr_gate import evaluate_batch
    from spec_dock.runtime.infra.github_structure import GithubRepository, GithubStructureClient

    pr, repo, _, waits = github
    other = deepcopy(pr)
    other.update(number=15, headRefName="topic", labels=page({"name": "spec-dock:no-close"}), closing=page(), body="")
    repo["pullRequests"] = page(pr, other)
    barrier = Barrier(2, timeout=2)
    original = GithubApi.request

    def request(self, method, endpoint, **kwargs):
        if "/compare/" in endpoint:
            barrier.wait()
        return original(self, method, endpoint, **kwargs)

    monkeypatch.setattr(GithubApi, "request", request)
    batch = evaluate_batch(GithubStructureClient(GithubRepository.parse("org/repo"), GithubApi()))
    assert batch.complete and waits == [2]
    assert batch.results[11].reason is None and batch.results[15].reason is None
    assert gate(capsys)[0] == 0 and waits == [2, 2]


@pytest.mark.parametrize("state", ["truncated", "link", "digest", "ref", "configuration"])
def test_pr_gate_catalog_integrity(normal, monkeypatch, capsys, state):
    original = GithubApi.request

    def request(self, method, endpoint, **kwargs):
        response = original(self, method, endpoint, **kwargs)
        body = response.body
        assert isinstance(body, dict)
        if endpoint.endswith("/trees/" + "e" * 40):
            if state == "truncated":
                body["truncated"] = True
            if state == "link":
                body["tree"][0]["mode"] = "120000"
            if state == "configuration":
                body["tree"].append({"path": "cue.mod", "mode": "040000", "type": "tree", "sha": "e" * 40})
        if "/blobs/" in endpoint and state == "digest":
            body["content"] = "AA=="
        if "/git/ref/" in endpoint and state == "ref":
            body["ref"] = "refs/heads/other"
        return response

    monkeypatch.setattr(GithubApi, "request", request)
    assert gate(capsys)[0] != 0


@pytest.mark.parametrize(("mode", "expected"), [("late", 0), ("last", 5), ("reversal", 0), ("stale", 5), ("manual", 0)])
def test_pr_gate_convergence_after_body_edit(normal, github, capsys, monkeypatch, mode, expected):
    pr, _, _, waits = github
    good = deepcopy(pr["closing"])
    old = page({"number": 6, "repository": {"id": "R"}})
    if mode == "manual":
        pr.update(body="", manual=good)
    elif mode != "reversal":
        pr["closing"] = old

    def change(seconds):
        waits.append(seconds)
        i = len(waits)
        if mode == "reversal":
            pr["title"] = "edited"
        if (mode == "late" and i == 2) or (mode == "last" and i == 3):
            pr["closing"] = good

    monkeypatch.setattr(SYSTEM_CLOCK, "sleep", change)
    code, _ = gate(capsys)
    assert code == expected
    assert waits == [2] * ({"manual": 1, "reversal": 2}.get(mode, 3))


@pytest.mark.parametrize(
    "case",
    [
        "non_default",
        "wrong",
        "several",
        "none",
        "epic",
        "init",
        "ambiguous",
        "title",
        "foreign",
        "unscoped",
        "same_commit",
    ],
)
def test_pr_gate_normal_rejections(normal, github, capsys, case):
    pr, _, compare, _ = github
    if case == "non_default":
        pr["baseRefName"] = "main"
    if case in ("wrong", "several", "none"):
        numbers = {"wrong": [4], "several": [3, 4], "none": []}[case]
        pr["body"] = "\n".join(f"Closes #{n}" for n in numbers)
        pr["closing"] = page(*[{"number": n, "repository": {"id": "R"}} for n in numbers])
    if case in ("epic", "init", "ambiguous", "unscoped"):
        pr["headRefName"] = {
            "epic": "epic-00002",
            "init": "init-00001",
            "ambiguous": "iss-00003-iss-00004",
            "unscoped": "topic",
        }[case]
    if case == "title":
        pr["title"] = "Fixes #3"
    if case == "foreign":
        pr["body"] = "Resolves other/repo#3"
    if case == "same_commit":
        compare["commits"][0]["commit"]["message"] = "Closes #3"
    assert gate(capsys)[0] == 3


def test_pr_gate_separate_base(github, capsys):
    github[1]["defaultBranchRef"]["target"]["oid"] = "d" * 40
    code, reply = gate(capsys)
    assert code == 0 and reply["data"]["result"]["base"] == BASE


@pytest.mark.parametrize("heading", ["# Summary", "## 概要", "###### Tests"])
def test_pr_gate_heading(normal, github, capsys, heading):
    github[0]["body"] += "\n\n" + heading
    assert gate(capsys)[0] == 0


@pytest.mark.parametrize("message", ["> Fixes\n> #5", "> > Closes:\n> > org/repo#8"])
def test_pr_gate_quote(github, capsys, message):
    github[2]["commits"][0]["commit"]["message"] = message
    assert gate(capsys)[0] == 3


@pytest.mark.parametrize("connection", ["closing", "manual"])
def test_pr_gate_duplicate_issue(normal, github, capsys, connection):
    pr = github[0]
    ref = pr["closing"]["nodes"][0]
    pr[connection] = page(ref, ref)
    assert gate(capsys)[0] == 5


@pytest.mark.parametrize("old", ["epic-00003", "init-00003"])
def test_pr_gate_kind_change(normal, monkeypatch, capsys, old):
    original = GithubApi.request

    def request(self, method, endpoint, **kwargs):
        response = original(self, method, endpoint, **kwargs)
        if endpoint.endswith("/trees/" + "d" * 40):
            assert isinstance(response.body, dict)
            response.body["tree"].append(dict(response.body["tree"][0], path=old))
        return response

    monkeypatch.setattr(GithubApi, "request", request)
    assert gate(capsys)[0] == 3


@pytest.mark.parametrize("scope", [True, False])
def test_pr_gate_contradictory_blocker(github, scopes, capsys, scope):
    scopes[2]["blockedBy"] = page(related(4, "OPEN"))
    if scope:
        blocker = issue(4, "issue", 2)
        blocker.update(state="CLOSED", stateReason="COMPLETED")
        github[1]["issues"] = page(*scopes, blocker)
    else:
        scopes[0]["blockedBy"] = page(related(4, "CLOSED"))
    assert gate(capsys)[0] == 5


@pytest.mark.parametrize("violation", ["title", "fork", "body"])
@pytest.mark.parametrize("missing", ["compare", "manual"])
def test_pr_gate_partial_failure(github, capsys, violation, missing):
    pr, _, compare, _ = github
    if violation == "fork":
        pr["headRepository"]["id"] = "other"
    else:
        pr[violation] = "Fixes #7"
    if missing == "compare":
        compare["commits"] = []
    else:
        pr["manual"] = None
    assert gate(capsys)[0] == 3


def test_pr_gate_literal_cue(normal, tmp_path, capsys):
    from tests.support.cue_scopes import place_sample

    sample = place_sample(tmp_path / "sample", "issue-strict-complete")
    normal.clear()
    normal.update({p.name: p.read_bytes() for p in sample.iterdir() if p.is_file()})
    normal["design.cue"] += b'\n// @embed is prohibited\n_note: "@if and @extern"\n'
    normal["design.cue"] += b'_raw: ###"@embed and @extern"###\n'
    assert gate(capsys)[0] == 0
    normal["design.cue"] += b"\n@extern(foo)\n"
    assert gate(capsys)[0] == 3


def test_pr_gate_extra_type(normal, tmp_path, monkeypatch, capsys):
    import base64
    import hashlib

    from tests.support.cue_scopes import place_sample

    sample = place_sample(tmp_path / "sample", "issue-strict-complete")
    normal.clear()
    normal.update({p.name: p.read_bytes() for p in sample.iterdir() if p.is_file()})
    original = GithubApi.request
    content = b'package spec\nassurance: level: "light"\n'
    oid = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()

    def request(self, method, endpoint, **kwargs):
        if endpoint.endswith("/trees/" + "1" * 40):
            entry = {"path": "extra.cue", "sha": oid, "type": "blob", "mode": "100644"}
            return GithubResponse(200, {}, {"sha": "1" * 40, "truncated": False, "tree": [entry]})
        if endpoint.endswith("/blobs/" + oid):
            blob = {
                "sha": oid,
                "encoding": "base64",
                "content": base64.b64encode(content).decode(),
                "size": len(content),
            }
            return GithubResponse(200, {}, blob)
        response = original(self, method, endpoint, **kwargs)
        if endpoint.endswith("/trees/" + "f" * 40):
            assert isinstance(response.body, dict)
            response.body["tree"].append({"path": "cue", "sha": "1" * 40, "type": "tree", "mode": "040000"})
        return response

    assert gate(capsys)[0] == 0
    monkeypatch.setattr(GithubApi, "request", request)
    code, reply = gate(capsys)
    assert code == 3 and reply["data"]["result"]["reason"] == "INVALID_DOCUMENTS"


@pytest.mark.parametrize("violation", ["manual", "foreign", "boundary"])
def test_pr_gate_partial_known(github, capsys, violation):
    pr, _, compare, _ = github
    compare["commits"] = []
    if violation == "manual":
        pr["manual"] = pr["closing"] = page({"number": 3, "repository": {"id": "R"}})
    if violation == "foreign":
        pr["closing"] = page({"number": 3, "repository": {"id": "foreign"}})
    if violation == "boundary":
        pr.update(title="Fixes", body="#7")
    assert gate(capsys)[0] == 3


@pytest.mark.parametrize("source", ["body", "title", "branch", "reference"])
def test_verb_before_heading(github, capsys, source):
    pr = github[0]
    pr["body"] = "## Summary"
    if source == "body":
        pr["body"] = "Typo fix\n\n# Summary"
    elif source == "branch":
        pr["headRefName"] = "topic/fix"
    else:
        pr["title"] = "Typo fix"
        if source == "reference":
            pr["body"] = "#7"
    assert gate(capsys)[0] == (3 if source == "reference" else 0)


@pytest.mark.parametrize("change", ["state", "number", "repository", "none"])
def test_overflow_blocker_prefix(scopes, monkeypatch, capsys, change):
    from spec_dock.runtime.domain.canonical_structure import RelatedIssue
    from spec_dock.runtime.infra.github_structure import GithubStructureClient

    prefix = [related(n, "CLOSED") for n in range(4, 104)]
    if change == "state":
        prefix[0]["state"] = "OPEN"
    elif change == "number":
        prefix[0]["number"] = 500
    elif change == "repository":
        prefix[0]["repository"]["nameWithOwner"] = "else/repo"
    scopes[2]["blockedBy"] = dict(page(*prefix), totalCount=101)
    rest = tuple(RelatedIssue(n, "org/repo", "blocker", "closed") for n in range(4, 105))
    monkeypatch.setattr(GithubStructureClient, "list_blocked_by", lambda self, number: rest)
    assert gate(capsys)[0] == (0 if change == "none" else 5)


@pytest.mark.parametrize("case", ["foreign", "manual", "title", "body", "closing", "unknown"])
def test_partial_connection_facts(github, capsys, case):
    pr, repo, _, _ = github
    ref = {"number": 3, "repository": {"id": "R"}}
    if case in ("title", "body", "closing"):
        other = dict(pr, number=12, manual=None)
        if case == "closing":
            other["closing"] = page(ref)
        else:
            other[case] = "Fixes #3"
        pr.update(headRefName="iss-00003", labels=page(), body="Fixes #3", closing=page(ref))
        repo["pullRequests"] = page(pr, other)
    elif case == "manual":
        pr.update(closing=None, manual=page(ref))
    else:
        pr["manual"] = None
        if case == "foreign":
            pr["closing"] = page({"number": 3, "repository": {"id": "other"}})
    code, reply = gate(capsys)
    assert code == (5 if case == "unknown" else 3)
    if case in ("title", "body", "closing"):
        assert reply["data"]["result"]["reason"] == "CONFLICT"


def test_long_hash_run_before_prohibited_attribute(monkeypatch):
    from time import process_time

    from spec_dock.runtime.application.pr_documents import check_remote_documents
    from spec_dock.runtime.infra.pr_catalog import InvalidDocuments

    monkeypatch.setattr("shutil.which", lambda _: "/unused/cue")
    start = process_time()
    with pytest.raises(InvalidDocuments):
        check_remote_documents({"design.cue": b"#" * 24000 + b" @embed(foo)"}, {})
    assert process_time() - start < 1


def references(*numbers):
    return page(*({"number": n, "repository": {"id": "R"}} for n in numbers))


def check_label_results(github, capsys, expected, *, complete=False):
    from spec_dock.runtime.application.pr_gate import evaluate_batch
    from spec_dock.runtime.infra.github_structure import GithubRepository, GithubStructureClient

    _, repo, _, waits = github
    batch = evaluate_batch(GithubStructureClient(GithubRepository.parse("org/repo"), GithubApi()))
    assert batch.complete is complete and batch.results.keys() == expected.keys()
    for number, (reason, mode, target) in expected.items():
        verdict = batch.results[number]
        code, reply = gate(capsys, number)
        result = reply["data"]["result"]
        unknown = reason == "READ_FAILED"
        assert (verdict.reason, verdict.unknown, verdict.target) == (reason, unknown, target)
        assert (verdict.pull.number if verdict.pull else None) == (None if unknown else number)
        if verdict.pull:
            assert (verdict.pull.head, verdict.pull.base_sha) == (HEAD, BASE)
        assert (code, result["verdict"]) == ((5, "unknown") if unknown else (3, "fail") if reason else (0, "pass"))
        if reason:
            assert reply["error"]["code"] == ("PR_GATE_UNKNOWN" if unknown else "PR_GATE_REJECTED")
        assert (result["pr"], result["reason"], result["mode"], result["target"]) == (number, reason, mode, target)
        assert (result["head"], result["base"]) == ((None, None) if unknown else (HEAD, BASE))
        for node in repo["pullRequests"]["nodes"]:
            for raw in (node["title"], node["body"]):
                assert not raw or raw not in json.dumps(reply)
    assert waits == ([2, 2] if complete else [])


@pytest.mark.parametrize(
    ("labels", "reason", "mode", "target"),
    [
        (page(), "WRONG_LINK", "close", "iss-00003"),
        (page({"name": "spec-dock:no-close"}), "NO_CLOSE_LINK", "no-close", "iss-00003"),
        (None, "WRONG_LINK", None, None),
    ],
)
def test_pr_gate_label_modes(github, capsys, labels, reason, mode, target):
    github[0].update(
        headRefName="iss-00003", labels=labels, body="Fixes #7", manual=references(7), closing=references(7)
    )
    check_label_results(github, capsys, {11: (reason, mode, target)}, complete=labels is not None)


@pytest.mark.parametrize(
    ("body", "manual", "closing", "reason"),
    [
        ("Fixes #7", page(), references(7), "WRONG_LINK"),
        ("", references(7), references(7), "WRONG_LINK"),
        ("Fixes #3", references(7), references(3, 7), "WRONG_LINK"),
        ("Fixes #7", None, references(7), "WRONG_LINK"),
        ("", references(7), None, "WRONG_LINK"),
        ("Fixes #3", page(), references(3), "READ_FAILED"),
        ("", references(3), references(3), "READ_FAILED"),
        ("", page(), references(7), "READ_FAILED"),
        ("", page(), page(), "READ_FAILED"),
    ],
)
def test_pr_gate_label_links(github, capsys, body, manual, closing, reason):
    github[0].update(headRefName="iss-00003", labels=None, body=body, manual=manual, closing=closing)
    check_label_results(github, capsys, {11: (reason, None, None)})


@pytest.mark.parametrize(
    ("branch", "base", "without_link", "with_link"),
    [
        ("iss-00003-iss-00007", "develop", "INVALID_BRANCH", "INVALID_BRANCH"),
        ("iss-3", "develop", "INVALID_BRANCH", "INVALID_BRANCH"),
        ("topic", "develop", "READ_FAILED", "INVALID_BRANCH"),
        ("epic-00003", "develop", "READ_FAILED", "INVALID_BRANCH"),
        ("init-00003", "develop", "READ_FAILED", "INVALID_BRANCH"),
        ("topic", "other", "READ_FAILED", "INVALID_BRANCH"),
        ("iss-00003", "other", "READ_FAILED", "NON_DEFAULT_BASE"),
    ],
)
@pytest.mark.parametrize("link", [None, 3, 7])
def test_pr_gate_label_branch(github, capsys, branch, base, without_link, with_link, link):
    pr = github[0]
    pr.update(headRefName=branch, baseRefName=base, labels=None, body="")
    if link:
        pr.update(body=f"Fixes #{link}", closing=references(link))
    check_label_results(github, capsys, {11: (with_link if link else without_link, None, None)})


@pytest.mark.parametrize("failure", ["missing", "null", "count", "next"])
@pytest.mark.parametrize(("link", "reason"), [(3, "READ_FAILED"), (7, "WRONG_LINK")])
def test_pr_gate_label_pages(github, capsys, failure, link, reason):
    pr = github[0]
    pr.update(headRefName="iss-00003", body=f"Fixes #{link}", closing=references(link), labels=None)
    if failure == "missing":
        del pr["labels"]
    elif failure in ("count", "next"):
        pr["labels"] = dict(page({"name": "other"}), totalCount=2)
        if failure == "next":
            pr["labels"]["pageInfo"] = {"hasNextPage": True, "endCursor": "more"}
    check_label_results(github, capsys, {11: (reason, None, None)})


@pytest.mark.parametrize("partial", [False, True])
@pytest.mark.parametrize("linked", [False, True])
def test_pr_gate_label_exception(normal, github, capsys, partial, linked):
    pr = github[0]
    pr["labels"] = page({"name": "spec-dock:no-close"})
    if not linked:
        pr.update(body="", closing=page())
    if partial:
        pr["labels"].update(totalCount=2, pageInfo={"hasNextPage": True, "endCursor": "more"})
    expected = (
        ("READ_FAILED", None, None)
        if partial and not linked
        else ("NO_CLOSE_LINK" if linked else None, "no-close", "iss-00003")
    )
    check_label_results(github, capsys, {11: expected}, complete=not partial)


def test_pr_gate_label_normal(normal, github, capsys):
    check_label_results(github, capsys, {11: (None, "close", "iss-00003")}, complete=True)


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"headRepository": {"id": "other"}}, "FORK"),
        ({"title": "Fixes #4"}, "INDEPENDENT_DIRECTIVE"),
        ({"body": "Fixes #7 and Fixes #oops"}, "AMBIGUOUS_DIRECTIVE"),
        ({"body": "Fixes #7 and Fixes org/other#4"}, "FOREIGN_REFERENCE"),
    ],
)
def test_pr_gate_label_priority(github, capsys, change, reason):
    pr = github[0]
    pr.update(headRefName="iss-00003", labels=None, body="Fixes #7", manual=references(7), closing=references(7))
    pr.update(change)
    check_label_results(github, capsys, {11: (reason, None, None)})


@pytest.mark.parametrize(("body", "reason"), [("", "CONFLICT"), ("Fixes #7", "WRONG_LINK")])
def test_pr_gate_label_conflict(github, capsys, body, reason):
    pr, repo, _, _ = github
    pr.update(headRefName="iss-00003", labels=None, body=body, closing=references(3))
    other = dict(pr, number=12, labels=page(), body="Fixes #3")
    unrelated = dict(pr, number=13, body="", closing=page())
    repo["pullRequests"] = page(pr, other, unrelated)
    check_label_results(
        github,
        capsys,
        {
            11: (reason, None, None),
            12: ("CONFLICT", "close", "iss-00003"),
            13: ("READ_FAILED", None, None),
        },
    )
