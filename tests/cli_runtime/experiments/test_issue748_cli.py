import io
import json
import sys

import pytest

from tests.cli_runtime.experiments.test_issue748_store import location, registered
from tests.unit.domain.test_issue748_rows import decision, stop
from tests.unit.domain.test_issue748_terms import proposal


def send(world, monkeypatch, obj, *flags, kind="request", name="exp-a"):
    raw = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(raw)))
    return world.run("experiment", kind, name, "--stdin", *flags)


def test_cli_round_trip(world, monkeypatch):
    for flags in ((), ("--yes", "--dry-run"), ("--offline", "--dry-run")):
        code, data = send(world, monkeypatch, proposal(), *flags)
        assert code == 0 and data["status"] == "planned" and not location(world).parent.exists()
        assert all(e["status"] == "planned" for e in data["effects"])
    code, data = send(world, monkeypatch, proposal(), "--yes")
    assert code == 0 and data["status"] == "succeeded"
    first = data["data"]["result"]["entries"][0]
    assert first["payload"] == proposal()
    assert send(world, monkeypatch, decision(first), "--yes", kind="record")[0] == 4
    code, data = send(world, monkeypatch, stop(first), "--yes", kind="record")
    assert code == 0
    second = data["data"]["result"]["entries"][0]
    assert send(world, monkeypatch, proposal() | {"revision": 2}, "--yes")[0] == 0
    code, data = world.run("experiment", "history", "exp-a", "--ref", second["sha256"])
    assert code == 0 and data["data"]["result"] == {
        "experiment_id": "exp-a",
        "execution_authorized": False,
        "entries": [first, second],
        "version": 1,
    }
    assert len(world.run("experiment", "history", "exp-a")[1]["data"]["result"]["entries"]) == 3


def test_cli_usage(world, monkeypatch):
    for args in (
        ("history", "exp-a", "--yes"),
        ("request", "exp-a"),
        ("record", "exp-a", "--stdin", "--stdin"),
        ("history", "exp-a", "--ref", "a" * 64, "--ref", "a" * 64),
        ("history", "exp-a", "--ref", "A" * 64),
        ("request", "exp-A", "--stdin"),
        ("history", "exp-a", "--expect-current", "iss-2003"),
        ("record", "exp-a", "--stdin", "--expect-backend", "github"),
    ):
        assert world.run("experiment", *args)[0] == 2
    for verb in ("request", "record", "history"):
        text = world.run("help", "experiment", verb)[1]["data"]["text"]
        assert "execution_authorized=false" in text and "Proposal only" in text

    class Terminal:
        def isatty(self):
            return True

    monkeypatch.setattr(sys, "stdin", Terminal())
    assert world.run("experiment", "request", "exp-a", "--stdin", "--yes")[0] == 3
    for bad in (
        b"{}{}",
        proposal() | {"assignee": "ghp_fakeprivate"},
        proposal() | {"authority_ref": "https://user:fakeprivate@example.org"},
        proposal() | {"check": {}},
        proposal() | {"terms": {}},
    ):
        code, data = send(world, monkeypatch, bad, "--yes")
        assert code == 3 and not data["effects"] and "fakeprivate" not in str(data)
    assert not location(world).exists()
    assert world.run("experiment", "history", "exp-a")[0] == 4


def test_cli_entry(world, created, monkeypatch):
    class Unreadable:
        def isatty(self):
            pytest.fail("stdin before admission")

    monkeypatch.setattr(sys, "stdin", Unreadable())
    side = created / "spec-dock/.agent/experiment-spec"
    for root in (created, side, created / "spec-dock", side / "spec-dock"):
        for cwd, target in ((root, world.main), (world.main, root)):
            monkeypatch.chdir(cwd)
            for verb in ("request", "record", "history"):
                flags = [] if verb == "history" else ["--yes", "--stdin"]
                code, data = world.run("experiment", verb, "exp-a", *flags, checkout=target)
                assert code == 3 and data["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT" and not data["effects"]
    (created / "spec-dock/.agent/experiment.json").write_text("{")
    assert world.run("experiment", "request", "exp-a", "--stdin", checkout=created)[0] == 3


@pytest.mark.parametrize("flag", ["", "--save", "--discard"])
def test_cli_shared(world, created, monkeypatch, flag):
    from tests.cli_runtime.experiments.test_issue716_observe import fingerprint
    from tests.support.canonical_repo import git

    other = world.worktree("peer")

    def state():
        return (
            fingerprint(
                created,
                world.catalog,
                location(world).parent.parent / "records",
                world.main / "spec-dock/.agent",
                world.main / ".git/refs",
            ),
            (world.main / ".git/index").read_bytes(),
            git(world.main, "show-ref"),
            [world.run("experiment", verb, "exp-a")[1]["data"] for verb in ("diff", "compare")],
        )

    before = state()
    code, data = send(world, monkeypatch, registered(world, created), "--yes")
    assert code == 0
    row = data["data"]["result"]["entries"][0]
    code, data = send(world, monkeypatch, decision(row), "--yes", kind="record")
    assert code == 0
    assert state() == before
    ref = data["data"]["result"]["entries"][0]["sha256"]
    args = ("experiment", "history", "exp-a", "--ref", ref)
    expected = world.run(*args)
    assert expected[0] == 0 and world.run(*args, checkout=other) == expected
    if flag:
        (created / "spec-dock/.agent/experiment-spec" / world.relative("issue", 2003) / "design.md").write_text("変更")
    assert (
        world.run("experiment", "remove", "exp-a", "--path", str(created), *([flag] if flag else []), "--yes")[0] == 0
    )
    assert world.run("experiment", "show", "exp-a")[0] == 4 and world.run(*args) == expected
    assert send(world, monkeypatch, decision(row) | {"decision_id": "d2"}, "--yes", kind="record")[0] == 3
    assert send(world, monkeypatch, stop(row) | {"decision_id": "d2"}, "--yes", kind="record")[0] == 0
    assert world.run(*args) == expected


def test_cli_text_and_failures(world, monkeypatch):
    from spec_dock.cli import main
    from spec_dock.runtime.infra import experiment_store

    code, data = send(world, monkeypatch, proposal(), "--yes")
    assert code == 0
    row = data["data"]["result"]["entries"][0]
    assert main(["--project", str(world.main), "experiment", "history", "exp-a"]) == 0
    out = world.capsys.readouterr().out
    assert '"execution_authorized": false' in out and row["sha256"] in out and "担当" in out
    assert world.run("experiment", "history", "exp-a", "--ref", "f" * 64)[0] == 4
    with experiment_store.locked(world.main / ".git"):
        assert send(world, monkeypatch, stop(row), "--yes", kind="record")[0] == 3
    path = location(world)
    path.write_bytes(path.read_bytes() + b"ghp_private")
    for code, data in (
        world.run("experiment", "history", "exp-a"),
        send(world, monkeypatch, stop(row), "--yes", kind="record"),
    ):
        assert code == 3 and "ghp_private" not in str(data) and not data["effects"]


def test_cli_partial_and_redaction(world, created, monkeypatch):
    import os

    from spec_dock.runtime.application import experiment_history
    from tests.unit.domain.test_issue748_rows import canonical, wrap

    obj = registered(world, created)

    def fail(*a, **kw):
        raise OSError("ghp_fakeprivate")

    with monkeypatch.context() as patch:
        patch.setattr(experiment_history, "observe", fail)
        code, data = send(world, patch, obj, "--yes")
        assert code == 5 and not data["effects"] and "fakeprivate" not in str(data)
    row = send(world, monkeypatch, obj, "--yes")[1]["data"]["result"]["entries"][0]
    replace = os.replace

    def lost(*a, **kw):
        replace(*a, **kw)
        fail()

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", lost)
        code, data = send(world, patch, stop(row), "--yes", kind="record")
        assert (
            code == 6 and data["error"]["code"] == "EXPERIMENT_IO_FAILED" and data["effects"][-1]["status"] == "unknown"
        )
        assert "fakeprivate" not in str(data)
    ref = data["error"]["details"]["sha256"]
    assert world.run("experiment", "history", "exp-a", "--ref", ref)[0] == 0
    location(world).write_bytes(canonical(wrap("request", obj | {"assignee": "ghp_fakeprivate"})) + b"\n")
    code, data = world.run("experiment", "history", "exp-a")
    assert code == 3 and "fakeprivate" not in str(data)


@pytest.mark.parametrize("fault", ["marker", "link", "missing", "corrupt", "creating", "removing", "remote"])
def test_cli_stop(world, created, monkeypatch, fault):
    from spec_dock.runtime.infra.experiment_store import LINK, MARKER, SIDECAR
    from tests.support.canonical_repo import git

    obj = registered(world, created)
    row = send(world, monkeypatch, obj, "--yes")[1]["data"]["result"]["entries"][0]
    side = created / SIDECAR
    ledger = location(world).parent.parent / "records/exp-a.json"
    if fault == "marker":
        (side / MARKER).write_text("{")
    elif fault == "link":
        (created / LINK).unlink()
        (created / LINK).symlink_to(world.tmp_path)
    elif fault == "missing":
        side.rename(side.with_name("moved"))
    elif fault == "remote":
        git(side, "remote", "add", "other", str(world.tmp_path))
    elif fault == "corrupt":
        ledger.write_text("{")
    else:
        ledger.write_text(json.dumps(json.loads(ledger.read_bytes()) | {"phase": fault}))
    assert send(world, monkeypatch, decision(row), "--yes", kind="record")[0] == 3
    obj = stop(row)
    obj["spent"]["seconds"] = obj["remaining"]["seconds"] = None
    for bad in (
        obj | {"revision": 2},
        obj | {"request_sha256": "0" * 64},
        obj | {"experiment_id": "exp-b"},
        obj | {"evidence": {}},
    ):
        assert send(world, monkeypatch, bad, "--yes", kind="record")[0] == 3
    code, data = send(world, monkeypatch, obj, "--yes", kind="record")
    assert code == 0
    entry = data["data"]["result"]["entries"][0]
    assert world.run("experiment", "history", "exp-a", "--ref", entry["sha256"])[1]["data"]["result"]["entries"] == [
        row,
        entry,
    ]
    assert entry["payload"] == obj
    assert send(world, monkeypatch, obj, "--yes", kind="record")[0] == 3


def test_cli_separate_proposals(world, monkeypatch):
    for name in ("exp-a", "exp-b"):
        code, data = send(world, monkeypatch, proposal() | {"experiment_id": name}, "--yes", name=name)
        assert code == 0
        ref = data["data"]["result"]["entries"][0]["sha256"]
    assert world.run("experiment", "history", "exp-a", "--ref", ref)[0] == 4
    code, data = world.run("experiment", "history", "exp-b", "--dry-run")
    assert code == 0 and data["status"] == "planned" and not data["effects"]


def test_cli_adoption_independent(world, monkeypatch):
    from tests.cli_runtime.experiments.test_issue716_observe import fingerprint
    from tests.cli_runtime.experiments.test_issue717_plan import setup_proposal

    _, file, _ = setup_proposal(world)
    args = ("experiment", "adopt", "exp-a", "--decision", str(file), "--offline")
    before = world.run(*args)
    assert before[0] == 0
    state = fingerprint(world.state)
    obj = registered(world, world.tmp_path.resolve() / "exp-a")
    code, data = send(world, monkeypatch, obj, "--yes")
    assert code == 0
    row = data["data"]["result"]["entries"][0]
    assert send(world, monkeypatch, decision(row), "--yes", kind="record")[0] == 0
    assert state == fingerprint(world.state)
    assert world.run(*args) == before


def test_cli_unrelated_clone(world, monkeypatch):
    from dataclasses import replace

    from tests.support.canonical_repo import clone

    other = world.tmp_path / "other"

    ref = send(world, monkeypatch, proposal(), "--yes")[1]["data"]["result"]["entries"][0]["sha256"]
    with monkeypatch.context() as patch:
        peer = replace(world, main=clone(world.main, other))
        assert send(peer, patch, proposal() | {"assignee": "別担当"}, "--yes")[0] == 0
        assert peer.run("experiment", "history", "exp-a", "--ref", ref)[0] == 4


def test_cli_registered_after_different_proposal(world, monkeypatch, base):
    row = send(world, monkeypatch, proposal(), "--yes")[1]["data"]["result"]["entries"][0]
    path = world.tmp_path.resolve() / "exp-a"
    assert world.run("experiment", "create", "exp-a", "iss-2003", "--path", str(path), "--base", base, "--yes")[0] == 0
    assert send(world, monkeypatch, decision(row), "--yes", kind="record")[0] == 3
    latest = send(world, monkeypatch, registered(world, path) | {"revision": 2}, "--yes")[1]["data"]["result"][
        "entries"
    ][0]
    assert send(world, monkeypatch, decision(latest), "--yes", kind="record")[0] == 0
    assert world.run("experiment", "history", "exp-a", "--ref", row["sha256"])[1]["data"]["result"]["entries"] == [row]


def test_cli_no_unknown_issue_or_private_error(world, monkeypatch):
    from spec_dock.cli import main

    assert send(world, monkeypatch, proposal() | {"issue": "iss-00000"}, "--yes")[0] == 3
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b'{"secret":"privatebody"}')))
    assert main(["--project", str(world.main), "experiment", "request", "exp-a", "--stdin", "--yes"]) == 3
    output = world.capsys.readouterr()
    assert "privatebody" not in output.out + output.err
    assert "exp-a" in output.err and "input" in output.err


@pytest.mark.parametrize("recheck", [False, True], ids=["initial", "recheck"])
def test_cli_history_git_failure(world, created, monkeypatch, recheck):
    import hashlib

    from spec_dock.cli import main
    from spec_dock.runtime.application import experiment_history
    from spec_dock.runtime.infra.experiment_git import git
    from spec_dock.runtime.infra.git_process import GitProcessError

    obj = registered(world, created)
    obj["base"] = "sha256:" + hashlib.sha256(git(world.catalog, "cat-file", "commit", "HEAD")).hexdigest()
    path = location(world)
    linked = experiment_history.require_linked

    def fail_at_check(*args, **kwargs):
        if recheck and not path.parent.exists():
            return linked(*args, **kwargs)
        raise GitProcessError(("git", "-C", "/private/hidden-argv"), b"hidden-stderr", 128, stdout=b"hidden-stdout")

    monkeypatch.setattr(experiment_history, "require_linked", fail_at_check)
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(obj).encode())))
    code = main(["--project", str(world.main), "experiment", "request", "exp-a", "--stdin", "--yes", "--json"])
    output = world.capsys.readouterr()
    data = json.loads(output.out)
    assert code == data["exit_code"] == (6 if recheck else 5)
    assert data["status"] == ("partial" if recheck else "failed")
    assert data["error"]["code"] == "EXPERIMENT_IO_FAILED"
    assert data["error"]["details"]["stage"] == ("verify" if recheck else "registration")
    assert "hidden-" not in output.out + output.err and str(world.main) not in output.out + output.err
    assert not path.exists()
    if recheck:
        assert data["effects"] == [
            {"kind": "experiment.history.mkdir", "status": "succeeded", "target": "spec-dock-experiments/v1/history"}
        ]
        assert list(path.parent.iterdir()) == []
    else:
        assert data["effects"] == [] and not path.parent.exists()
