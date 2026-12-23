"""iss-00748 T-13: a fresh wheel, a consumer made by `installation init`, and the guide's examples, end to end.

Only temporary directories, a local bare origin and the fake GitHub are used; the installed console runs as a
subprocess with the temporary HOME, XDG and state root of the fixture.
"""

from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock.runtime.cli.catalog import LEAF_PATHS
from spec_dock.runtime.infra import github_snapshot, runtime_environment
from tests.integration.test_cue_schema_wheel import _clean_source
from tests.support.canonical_repo import clone, configure, environment, git, isolate_user_state
from tests.support.canonical_scopes import REPOSITORY, CanonicalWorld
from tests.support.fake_github import FakeGithub, install_fake_gh
from tests.unit.infra.test_issue748_experiment_docs import BEFORE_ISS_00748, examples

if TYPE_CHECKING:
    from collections.abc import Iterator

ROOT = Path(__file__).resolve().parents[2]
DOCS = ("README.md", "canonical.md", "reference_cli.md", "cli-redesign-guide.html")


@pytest.fixture(scope="module")
def installed(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The `spec-dock` console of a fresh wheel installed, not editable, into a new virtual environment."""
    work = tmp_path_factory.mktemp("issue748-wheel")
    wheels = work / "wheels"
    subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", str(wheels)],
        cwd=_clean_source(work),
        check=True,
        capture_output=True,
    )
    environ = {key: value for key, value in os.environ.items() if key not in {"PYTHONPATH", "PYTHONHOME"}}
    venv = work / "venv"
    subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True, capture_output=True, env=environ)
    subprocess.run(
        [str(venv / "bin/python"), "-m", "pip", "install", "--no-deps", "--no-index", str(next(wheels.glob("*.whl")))],
        check=True,
        capture_output=True,
        env=environ,
    )
    return venv


class Console:
    def __init__(self, venv: Path, project: Path) -> None:
        self.venv = venv
        self.project = project

    def __call__(self, *argv: str, body: Any = None, project: Path | None = None) -> tuple[int, dict[str, Any]]:
        stdin = None if body is None else json.dumps(body, ensure_ascii=False).encode()
        environ = {key: value for key, value in os.environ.items() if key not in {"PYTHONPATH", "PYTHONHOME"}}
        completed = subprocess.run(
            [str(self.venv / "bin/spec-dock"), "--project", str(project or self.project), *argv, "--json"],
            input=stdin if stdin is not None else b"",
            capture_output=True,
            env=environ,
            check=False,
        )
        return completed.returncode, json.loads(completed.stdout)


@pytest.fixture
def consumer(
    installed: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Iterator[tuple[CanonicalWorld, Console]]:
    """A schema-4 clone whose files come from the installed console's `installation init`, linked canonically."""
    isolate_user_state(monkeypatch, tmp_path)
    monkeypatch.setattr(runtime_environment, "detect_runtime_environment", lambda *a, **k: environment())
    github_snapshot.clear_memory()
    seed = tmp_path / "seed"
    subprocess.run(["git", "init", "-q", "--initial-branch=main", str(seed)], check=True)
    configure(seed)
    code, payload = Console(installed, seed)("installation", "init", str(seed), "--yes")
    assert code == 0 and payload["status"] == "succeeded", payload
    git(seed, "add", "-A")
    git(seed, "commit", "-qm", "installation init")
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "--initial-branch=main", str(remote)], check=True)
    git(seed, "push", "-q", str(remote), "HEAD:refs/heads/main")
    checkout = clone(remote, tmp_path / "main")
    world = CanonicalWorld(
        tmp_path, capsys, checkout, install_fake_gh(tmp_path, monkeypatch, FakeGithub(REPOSITORY)), tmp_path / "state"
    )
    code, payload = world.run("canonical", "link")
    assert code == 0, payload
    git(checkout, "remote", "set-url", "origin", f"https://github.com/{REPOSITORY}.git")
    world.scope("initiative", 1)
    world.scope("epic", 1002, parent=1)
    world.scope("issue", 2003, parent=1002)
    git(world.catalog, "add", "-A")
    git(world.catalog, "commit", "-qm", "Base")
    assert world.run("scope", "show", "iss-2003")[0] == 0
    calls = world.requests()
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")

    def offline(*args: object, **kwargs: object) -> None:
        pytest.fail("network access")

    monkeypatch.setattr(socket.socket, "connect", offline)
    yield world, Console(installed, checkout)
    assert world.requests() == calls


def entries(payload: dict[str, Any]) -> list[dict[str, Any]]:
    result = payload["data"]["result"]
    assert result["execution_authorized"] is False and payload["data"]["kind"] == "experiment"
    return result["entries"]


def test_the_distribution_ships_the_same_guide_and_all_86_commands(
    installed: Path, consumer: tuple[CanonicalWorld, Console]
) -> None:
    world, _ = consumer
    (package,) = installed.glob("lib/python*/site-packages/spec_dock")
    shipped = json.loads((package / "assets/static-inventory.json").read_text(encoding="utf-8"))
    known = {entry["path"]: entry for entry in shipped["files"]}
    for name in DOCS:
        provider = (ROOT / "src/spec_dock/assets/spec_dock/docs" / name).read_bytes()
        assert (package / "assets/spec_dock/docs" / name).read_bytes() == provider, name
        assert (world.main / "spec-dock/docs" / name).read_bytes() == provider, name
        assert (ROOT / "spec-dock/docs" / name).read_bytes() == provider, name
        assert BEFORE_ISS_00748[f"spec-dock/docs/{name}"] in known[f"spec-dock/docs/{name}"]["known_old_sha256"]
    probe = "from spec_dock.runtime.cli.catalog import LEAF_PATHS; print('\\n'.join(LEAF_PATHS))"
    leaves = subprocess.check_output([str(installed / "bin/python"), "-I", "-c", probe], text=True).splitlines()
    assert len(leaves) == 91 and set(leaves) == set(LEAF_PATHS)
    reference = (world.main / "spec-dock/docs/reference_cli.md").read_text(encoding="utf-8")
    for leaf in leaves:
        assert f"`{leaf}`" in reference, leaf
    help_text = subprocess.check_output([str(installed / "bin/spec-dock"), "help", "experiment", "record"], text=True)
    assert "Proposal only" in help_text and "execution_authorized=false" in help_text


def test_the_guide_examples_stop_at_a_proposal_and_trace_decisions_after_removal(
    consumer: tuple[CanonicalWorld, Console],
) -> None:
    world, cli = consumer
    found = examples()
    proposal = found["request"]
    name = proposal["experiment_id"]
    history = world.main / ".git/spec-dock-experiments/v1/history" / f"{name}.jsonl"

    # 提案だけ：計画は場所を作らず、--yes でも許可にならない。
    code, plan = cli("experiment", "request", name, "--stdin", body=proposal)
    assert code == 0 and plan["status"] == "planned" and not history.parent.exists()
    incomplete = deepcopy(proposal)
    del incomplete["terms"]["evaluation"]
    for bad in (incomplete, proposal | {"check": proposal["check"] | {"observable": False}}):
        code, payload = cli("experiment", "request", name, "--stdin", "--yes", body=bad)
        assert code == 3 and payload["effects"] == [] and not history.exists()
    code, payload = cli("experiment", "request", name, "--stdin", "--yes", body=proposal)
    assert code == 0 and payload["status"] == "succeeded"
    (first,) = entries(payload)
    assert first["payload"] == proposal and first == entries(plan)[0]
    assert cli("experiment", "list")[1]["data"]["result"]["items"] == []

    # 未登録の提案には測定の判断を書けず、未照合の停止だけを残せる。
    supported = found["支持"] | {"request_sha256": first["sha256"]}
    assert cli("experiment", "record", name, "--stdin", "--yes", body=supported)[0] == 4
    stop = found["stop"] | {"request_sha256": first["sha256"]}
    code, payload = cli("experiment", "record", name, "--stdin", "--yes", body=stop)
    assert code == 0
    (stopped,) = entries(payload)
    assert cli("experiment", "record", name, "--stdin", "--yes", body=stop)[0] == 3  # 二重投入
    assert entries(cli("experiment", "history", name, "--ref", stopped["sha256"])[1]) == [first, stopped]

    # 登録した後の場所と基点で新しい版を固定し、三つの結果を試行ごとに記録する。
    worktree = (world.tmp_path / name).resolve()
    base = git(world.catalog, "rev-parse", "HEAD")
    code, payload = cli("experiment", "create", name, "iss-02003", "--path", str(worktree), "--base", base, "--yes")
    assert code == 0, payload
    second = proposal | {
        "revision": 2,
        "issue": "iss-02003",
        "worktree": str(worktree),
        "code": "git:" + git(world.main, "rev-parse", "HEAD"),
        "base": "git:" + base,
    }
    assert cli("experiment", "record", name, "--stdin", "--yes", body=supported)[0] == 3  # 旧版の H
    code, payload = cli("experiment", "request", name, "--stdin", "--yes", body=second)
    assert code == 0
    (request,) = entries(payload)
    rows = []
    for result in ("支持", "反証", "判定不能"):
        item = found[result] | {"revision": 2, "request_sha256": request["sha256"]}
        code, payload = cli("experiment", "record", name, "--stdin", "--yes", body=item)
        assert code == 0, payload
        rows += entries(payload)
    assert [row["payload"]["result"] for row in rows] == ["支持", "反証", "判定不能"]
    assert rows[-1]["payload"]["actual"] is None and rows[-1]["payload"]["remaining"]["trials"] == 0

    # 日誌に書くのは参照だけ。別の普通のチェックアウトからも同じ一行と当時の版が読める。
    reference = ("experiment", "history", name, "--ref", rows[0]["sha256"])
    assert entries(cli(*reference)[1]) == [request, rows[0]]
    other = world.worktree("other")
    assert entries(cli(*reference, project=other)[1]) == [request, rows[0]]
    code, payload = cli("experiment", "history", name, "--ref", stopped["sha256"], project=worktree)
    assert code == 3 and payload["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"

    # 実験を消しても履歴は残り、測定の判断は拒まれ、停止は残せる。
    code, payload = cli("experiment", "remove", name, "--path", str(worktree), "--yes")
    assert code == 0, payload
    assert not worktree.exists()
    assert entries(cli(*reference)[1]) == [request, rows[0]]
    late = found["支持"] | {"revision": 2, "request_sha256": request["sha256"], "decision_id": "d-late-1"}
    assert cli("experiment", "record", name, "--stdin", "--yes", body=late)[0] == 3
    after = stop | {
        "revision": 2,
        "request_sha256": request["sha256"],
        "decision_id": "d-stop-2",
        "spent": rows[-1]["payload"]["spent"],
        "remaining": rows[-1]["payload"]["remaining"],
    }
    assert cli("experiment", "record", name, "--stdin", "--yes", body=after)[0] == 0
    everything = entries(cli("experiment", "history", name)[1])
    assert [row["payload"]["revision"] for row in everything] == [1, 1, 2, 2, 2, 2, 2]
    assert everything[:2] == [first, stopped] and everything[2:6] == [request, *rows]
    shutil.rmtree(other, ignore_errors=True)
