from argparse import Namespace
import hashlib
import json
import os

import pytest

from spec_dock.runtime.application.project_context import resolve_context
from spec_dock.runtime.infra import experiment_store
from spec_dock.runtime.infra.experiment_git import git
from tests.unit.domain.test_issue748_rows import decision, stop
from tests.unit.domain.test_issue748_terms import proposal


def submit(world, obj, kind="request", apply=True):
    from spec_dock.runtime.application.experiment_history import execute

    ctx = resolve_context(str(world.main), world.main)
    args = Namespace(
        command_path="experiment " + kind, experiment_id="exp-a", timeout=30, yes=apply, dry_run=False, ref=None
    )
    return execute(args, ctx, json.dumps(obj).encode())


def location(world):
    return world.main / ".git/spec-dock-experiments/v1/history/exp-a.jsonl"


def test_store_proposal(world, monkeypatch):
    path = location(world)
    plan = submit(world, proposal(), apply=False)
    assert plan.status == "planned" and not path.parent.parent.parent.exists()
    result = submit(world, proposal())
    assert result.exit_code == 0 and result.data == plan.data
    assert not (path.parent.parent / "records").exists()
    row = json.loads(path.read_bytes())
    assert submit(world, decision(row), "record").exit_code == 4
    monkeypatch.setattr(experiment_store, "records", lambda *_: pytest.fail("ledger read"))
    assert submit(world, stop(row), "record").exit_code == 0
    assert submit(world, stop(row), "record").exit_code == 3
    assert submit(world, None, "history").exit_code == 0


def registered(world, created):
    return proposal() | {
        "worktree": str(created),
        "code": "git:" + git(world.main, "rev-parse", "HEAD").decode().strip(),
        "base": "git:" + git(world.catalog, "rev-parse", "HEAD").decode().strip(),
    }


def test_store_registered(world, created):
    obj = registered(world, created)
    for k, v in (
        ("experiment_id", "exp-b"),
        ("issue", "iss-02004"),
        ("worktree", "/tmp/w"),
        ("code", "git:" + "f" * 40),
        ("base", "git:" + git(created / experiment_store.SIDECAR, "rev-parse", "HEAD").decode().strip()),
    ):
        assert submit(world, obj | {k: v}).exit_code == 3
    assert submit(world, obj).exit_code == 0
    for i, (key, root) in enumerate((("code", world.main), ("base", world.catalog)), 2):
        obj[key] = "sha256:" + hashlib.sha256(git(root, "cat-file", "commit", "HEAD")).hexdigest()
        obj["revision"] = i
        assert submit(world, obj).exit_code == 0
    row = json.loads(location(world).read_bytes().splitlines()[-1])
    assert submit(world, decision(row), "record").exit_code == 0
    (created / experiment_store.MARKER).write_text("{}")
    assert submit(world, decision(row) | {"decision_id": "d2"}, "record").exit_code == 3
    assert submit(world, stop(row) | {"decision_id": "d2"}, "record").exit_code == 0


def test_store_unsafe(world, monkeypatch):
    path = location(world)
    assert submit(world, proposal()).exit_code == 0
    raw = path.read_bytes()
    outside = world.tmp_path / "outside"
    path.rename(outside)
    path.symlink_to(outside)
    assert submit(world, None, "history").exit_code == 3
    path.unlink()
    path.hardlink_to(outside)
    assert submit(world, None, "history").exit_code == 3
    path.unlink()
    os.mkfifo(path)
    assert submit(world, None, "history").exit_code == 3
    path.unlink()
    path.write_bytes(raw)
    path.chmod(0o644)
    assert submit(world, None, "history").exit_code == 3
    path.chmod(0o600)
    with experiment_store.locked(world.main / ".git"):
        assert submit(world, proposal() | {"revision": 2}).exit_code == 3
    with monkeypatch.context() as patch:
        patch.setattr(os, "geteuid", lambda: 1234567)
        assert submit(world, None, "history").exit_code == 3
    old = path.parent.with_name("other")
    path.parent.rename(old)
    path.parent.symlink_to(old)
    assert submit(world, proposal() | {"revision": 2}).exit_code == 3
    assert outside.read_bytes() == raw


def test_store_faults(world, monkeypatch):
    path = location(world)

    def fail(*a, **kw):
        raise OSError("private")

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", fail)
        result = submit(world, proposal())
        assert result.exit_code == 6 and len(result.effects) == 1
    assert submit(world, proposal()).exit_code == 0
    raw = path.read_bytes()
    obj = proposal() | {"revision": 2}
    for name in ("fsync", "replace"):
        with monkeypatch.context() as patch:
            patch.setattr(os, name, fail)
            result = submit(world, obj)
            assert result.exit_code == 5 and not result.effects and path.read_bytes() == raw
    replace = os.replace

    def lost(*a, **kw):
        replace(*a, **kw)
        fail()

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", lost)
        result = submit(world, obj)
        assert result.exit_code == 6 and result.effects[-1].status == "unknown"
    assert path.read_bytes().startswith(raw) and len(path.read_bytes().splitlines()) == 2
    assert submit(world, obj).exit_code == 3


def test_store_limits(world):
    from spec_dock.runtime.application.experiment_history import execute

    ctx = resolve_context(str(world.main), world.main)
    args = Namespace(command_path="experiment request", experiment_id="exp-a", timeout=30, yes=True, dry_run=False)
    raw = json.dumps(proposal()).encode().ljust(1024**2)
    assert execute(args, ctx, raw + b" ").exit_code == 3
    assert execute(args, ctx, raw).exit_code == 0
    with location(world).open("ab") as stream:
        stream.truncate(64 * 1024**2 + 1)
    assert submit(world, None, "history").exit_code == 3


def test_store_recheck_link(world, created):
    obj = registered(world, created)
    assert submit(world, obj).exit_code == 0
    row = json.loads(location(world).read_bytes())
    link = created / experiment_store.LINK
    link.unlink()
    link.write_text("not a link")
    assert submit(world, decision(row), "record").exit_code == 3
    assert submit(world, stop(row), "record").exit_code == 0


def test_store_response_loss(world, monkeypatch):
    path = location(world)
    assert submit(world, proposal()).exit_code == 0
    old = path.read_bytes()
    sync = os.fsync

    def after(fd):
        if path.read_bytes() != old:
            raise OSError("private")
        sync(fd)

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", after)
        result = submit(world, stop(json.loads(old)), "record")
        assert result.exit_code == 6 and result.effects[-1].status == "unknown"
    assert json.loads(path.read_bytes().splitlines()[-1])["sha256"] == result.error.details["sha256"]
    assert submit(world, stop(json.loads(old)), "record").exit_code == 3


def test_store_swap(world, monkeypatch):
    path = location(world)
    assert submit(world, proposal()).exit_code == 0
    old = path.read_bytes()
    sync = os.fsync

    def swap(fd):
        sync(fd)
        path.rename(path.with_suffix(".old"))
        path.write_bytes(old)
        path.chmod(0o600)

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", swap)
        assert submit(world, proposal() | {"revision": 2}).exit_code == 3
    assert path.read_bytes() == old


def test_store_full_boundaries():
    from spec_dock.runtime.domain.experiment_rows import History
    from tests.unit.domain.test_issue748_rows import canonical

    h = History("exp-a")
    lines = []
    for i in range(1, 33):
        obj = proposal() | {"revision": i}
        size = (
            len(
                canonical({
                    "kind": "request",
                    "seq": i,
                    "previous": None if i == 1 else "e" * 64,
                    "payload": obj,
                    "sha256": "d" * 64,
                })
            )
            + 1
        )
        obj["assignee"] += "x" * (2 * 1024**2 - size)
        lines.append(canonical(h.add("request", obj)) + b"\n")
    raw = b"".join(lines)
    assert len(raw) == 64 * 1024**2 and len(History.load("exp-a", raw).rows) == 32
    with pytest.raises(ValueError):
        History.load("exp-a", raw + b"\n")
    with pytest.raises(ValueError):
        History.load("exp-a", b" " + lines[0])


@pytest.mark.parametrize("fault", ["create", "write", "read", "cleanup", "published"])
def test_store_io(world, monkeypatch, fault):
    from spec_dock.runtime.infra import experiment_history as files

    path = location(world)
    assert submit(world, proposal()).exit_code == 0
    old = path.read_bytes()
    original_open = os.open
    original_read = files.read

    def fail(*a, **kw):
        raise OSError("secret")

    def create(name, *a, **kw):
        if str(name).startswith(".pending-"):
            fail()
        return original_open(name, *a, **kw)

    def read(fd, target):
        if (fault == "read" and target.name.startswith(".pending-")) or (
            fault == "published" and path.read_bytes() != old
        ):
            fail()
        return original_read(fd, target)

    with monkeypatch.context() as patch:
        if fault == "create":
            patch.setattr(os, "open", create)
        elif fault == "write":
            original = os.fdopen

            def writer(fd, mode, *a, **kw):
                stream = original(fd, mode, *a, **kw)
                if mode == "wb":
                    stream.write = fail
                return stream

            patch.setattr(os, "fdopen", writer)
        elif fault == "cleanup":
            patch.setattr(os, "unlink", fail)
            patch.setattr(os, "fsync", fail)
        else:
            patch.setattr(files, "read", read)
        result = submit(world, proposal() | {"revision": 2})
    assert result.exit_code == (6 if fault == "published" else 5)
    assert result.error.details["temporary_remaining"] == (fault == "cleanup")
    assert (path.read_bytes() == old) == (fault != "published")
    assert bool(list(path.parent.glob(".pending-*"))) == (fault == "cleanup")


def test_store_alias_mount_and_process(world, monkeypatch):
    import subprocess
    import sys

    path = location(world)
    assert submit(world, proposal()).exit_code == 0
    old = path.read_bytes()
    with monkeypatch.context() as patch:
        names = os.listdir
        patch.setattr(os, "listdir", lambda fd: [n.upper() if n == path.name else n for n in names(fd)])
        assert submit(world, None, "history").exit_code == 3
    with monkeypatch.context() as patch:

        def mount(*roots):
            if path.parent in roots:
                raise ValueError("mount")

        patch.setattr(experiment_store, "check_mounts", mount)
        assert submit(world, None, "history").exit_code == 3
    code = "import fcntl,os,sys; fd=os.open(sys.argv[1],os.O_RDONLY); fcntl.flock(fd,fcntl.LOCK_EX); print('locked',flush=True); input()"
    with subprocess.Popen(
        [sys.executable, "-c", code, str(world.main / ".git")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    ) as proc:
        assert proc.stdout is not None and proc.stdout.readline().strip() == "locked"
        try:
            assert submit(world, proposal() | {"revision": 2}).exit_code == 3
            assert world.run("experiment", "remove", "exp-a", "--path", str(world.tmp_path / "exp-a"), "--yes")[0] == 3
        finally:
            proc.communicate("\n", timeout=10)
    assert path.read_bytes() == old
