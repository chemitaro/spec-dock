from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from tests.support.canonical_repo import configure, git

if TYPE_CHECKING:
    from tests.support.canonical_scopes import CanonicalWorld


def test_create_two_independent_worktrees(world: CanonicalWorld, base: str) -> None:
    initial = git(world.main, "rev-parse", "HEAD")
    world.select("iss-02003", 2003)
    before = git(world.catalog, "status", "--porcelain")
    sides = []
    for name in ("exp-a", "exp-b"):
        path = world.tmp_path.resolve() / name
        code, payload = world.run(
            "experiment", "create", name, "iss-2003", "--path", str(path), "--base", base, "--yes"
        )
        assert code == 0, payload.get("error")
        record = payload["data"]["result"]
        side = Path(record["sidecar"])
        sides.append(side)
        assert record["phase"] == "ready" and record["initial"] == git(side, "rev-parse", "HEAD")
        assert git(path, "rev-parse", "HEAD") == initial
        assert (side / ".git").is_dir() and not git(side, "remote")
        assert (path / "spec-dock/initiatives").readlink() == Path(".agent/experiment-spec")
        assert not git(path, "status", "--porcelain") and not git(side, "status", "--porcelain")
        for root in (path, side):
            marker = root / "spec-dock/.agent/experiment.json"
            assert json.loads(marker.read_text()) == {
                "version": 1,
                "experiment_id": name,
                "base": base,
                "sidecar": str(side),
            }
            git(root, "check-ignore", str(marker))
        git(path, "check-ignore", str(side))
        git(path, "check-ignore", "spec-dock/initiatives")
    a, b = sides
    other = git(b, "rev-parse", "HEAD")
    file = world.relative("issue", 2003) / "requirement.md"
    configure(a)
    (a / file).write_text("only a")
    git(a, "commit", "-qam", "edit")
    assert (b / file).read_text() == (world.catalog / file).read_text() == "# requirement.md\n"
    assert git(b, "rev-parse", "HEAD") == other and git(world.catalog, "rev-parse", "HEAD") == base
    assert git(world.catalog, "status", "--porcelain") == before
    assert world.run("active", "show", "--offline")[1]["data"]["selection"]["scope_id"] == "iss-02003"


@pytest.mark.parametrize("fault", ["reserve", "add", "marker", "checkout", "commit", "link", "ready"])
def test_create_partial_failure(world: CanonicalWorld, base: str, monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    from spec_dock.runtime.application import experiments
    from spec_dock.runtime.infra import experiment_checkout, experiment_store as store

    path = world.tmp_path.resolve() / "exp-a"
    record = world.main / ".git/spec-dock-experiments/v1/records/exp-a.json"

    def fail(*args: object, **kwargs: object) -> None:
        raise OSError("injected IO")

    write = store.write_record

    def failure(target: Path, data: dict[str, object], *, new: bool = False) -> None:
        if fault == "ready" and not new:
            fail()
        write(target, data, new=new)
        if fault == "reserve":
            fail()

    monkeypatch.setattr(store, "write_record", failure)
    if fault == "add":
        monkeypatch.setattr(experiments, "git", fail)
    if fault == "marker":
        monkeypatch.setattr(store, "put_marker", fail)
    if fault == "checkout":
        monkeypatch.setattr(experiments, "checkout", fail)
    if fault == "commit":
        original_git = experiment_checkout.git

        def fail_commit(root: Path, *args: str, data: bytes | None = None) -> bytes:
            if "commit" in args:
                raise OSError("injected commit failure")
            return original_git(root, *args, data=data)

        monkeypatch.setattr(experiment_checkout, "git", fail_commit)
    if fault == "link":
        monkeypatch.setattr(store, "verify", fail)
    code, payload = world.run("experiment", "create", "exp-a", "iss-2003", "--base", base, "--path", str(path), "--yes")
    assert code == payload["exit_code"] == 6 and payload["status"] == "partial", payload
    assert payload["error"]["code"] == "EXPERIMENT_IO_FAILED"
    assert payload["effects"][0] == {
        "kind": "experiment.reserve",
        "target": str(record),
        "status": "unknown" if fault == "reserve" else "succeeded",
    }
    assert json.loads(record.read_text())["phase"] == "creating"
    assert str(path) in str(payload["error"]["details"])
    assert path.exists() == (fault not in ("reserve", "add"))
    if fault == "commit":
        side = path / store.SIDECAR
        requirement = world.relative("issue", 2003) / "requirement.md"
        assert (side / ".git/index").is_file()
        assert (side / requirement).read_bytes() == (world.catalog / requirement).read_bytes()
        assert str(requirement) in git(side, "ls-files").splitlines()
        assert not git(side, "rev-parse", "--verify", "HEAD", check=False)


def test_create_reserves_missing_worktree_after_interruption(
    world: CanonicalWorld, base: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.application import experiments

    path = world.tmp_path.resolve() / "new"

    def fail(*args: object, **kwargs: object) -> None:
        raise OSError("interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(experiments, "git", fail)
        assert (
            world.run("experiment", "create", "exp-a", "iss-2003", "--base", base, "--path", str(path), "--yes")[0] == 6
        )
    for name, target in (("exp-a", path.parent / "other"), ("exp-b", path)):
        code, payload = world.run(
            "experiment", "create", name, "iss-2003", "--base", base, "--path", str(target), "--yes"
        )
        assert code == 3 and payload["effects"] == [], payload


@pytest.mark.parametrize("same_id", [True, False])
def test_create_parallel_reservations(world: CanonicalWorld, base: str, same_id: bool) -> None:
    import subprocess
    import sys

    runner = """from spec_dock.cli import main
from spec_dock.runtime.infra import runtime_environment
from tests.support.canonical_repo import environment
import sys
runtime_environment.detect_runtime_environment=lambda *a,**kw: environment()
sys.exit(main(sys.argv[1:]))"""
    jobs = []
    for number in (1, 2):
        path = world.tmp_path.resolve() / ("new" + str(number) if same_id else "new")
        name = "exp-a" if same_id else f"exp-{number}"
        jobs.append(
            subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    runner,
                    "--project",
                    str(world.main),
                    "experiment",
                    "create",
                    name,
                    "iss-2003",
                    "--path",
                    str(path),
                    "--base",
                    base,
                    "--yes",
                    "--json",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        )
    outcomes = []
    for job in jobs:
        stdout, stderr = job.communicate(timeout=60)
        assert not stderr, stderr
        payload = json.loads(stdout)
        assert job.returncode == payload["exit_code"]
        outcomes.append(job.returncode)
        if job.returncode:
            assert (
                payload["status"] == "failed"
                and payload["error"]["code"] == "EXPERIMENT_BLOCKED"
                and not payload["effects"]
            ), payload
    assert sorted(outcomes) == [0, 3]


def test_create_ledger_boundary_and_no_change_io(
    world: CanonicalWorld, base: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from spec_dock.runtime.infra import experiment_store

    root = world.main / ".git/spec-dock-experiments"
    external = world.tmp_path / "external"
    external.mkdir()
    root.symlink_to(external)
    args = (
        "experiment",
        "create",
        "exp-a",
        "iss-2003",
        "--base",
        base,
        "--path",
        str(world.tmp_path.resolve() / "new"),
        "--yes",
    )
    code, payload = world.run(*args)
    assert code == 3 and not payload["effects"] and not list(external.iterdir())
    root.unlink()

    def fail(*args: object, **kwargs: object) -> None:
        raise PermissionError("denied")

    monkeypatch.setattr(experiment_store, "private_dir", fail)
    code, payload = world.run(*args)
    assert code == payload["exit_code"] == 5 and payload["status"] == "failed"
    assert payload["error"]["code"] == "EXPERIMENT_IO_FAILED" and not payload["effects"]
