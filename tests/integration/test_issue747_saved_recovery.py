"""iss-00747 S-06 / T-09: a fresh consumer follows the shipped guide to plan, save, remove and recover an experiment.

A fresh wheel runs non-editable from a temporary environment. `installation init` of that console makes the
consumer, which is committed as the product repository and linked to a test catalog in process (only the in-process
stand-in scheduler may ensure the periodic sync job). Every experiment command then runs through the installed
console with HOME, state, Git configuration and a fake gh isolated in the temporary directory.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

import pytest

from spec_dock.runtime.infra import github_snapshot, runtime_environment
from tests.cli_runtime.experiments.test_issue716_diff import contents, restore
from tests.support.canonical_repo import _clean_environment, clone, configure, environment, git, isolate_user_state
from tests.support.canonical_scopes import REPOSITORY, CanonicalWorld
from tests.support.fake_github import FakeGithub, install_fake_gh

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ("spec-dock/docs/canonical.md", "spec-dock/docs/reference_cli.md")


@pytest.fixture(scope="module")
def console(tmp_path_factory: pytest.TempPathFactory) -> Path:
    outside = tmp_path_factory.mktemp("issue747-wheel").resolve()
    env = {key: value for key, value in os.environ.items() if key not in {"PYTHONPATH", "PYTHONHOME"}}
    wheels = outside / "wheels"
    subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", str(wheels)], cwd=ROOT, env=env, check=True, capture_output=True
    )
    venv = outside / "installed"
    subprocess.run([sys.executable, "-m", "venv", str(venv)], env=env, check=True, capture_output=True)
    python = venv / "bin/python"
    subprocess.run(
        [str(python), "-m", "pip", "install", "--no-index", "--no-deps", str(next(wheels.glob("*.whl")))],
        env=env,
        check=True,
        capture_output=True,
    )
    imported = subprocess.check_output(
        [str(python), "-I", "-c", "import spec_dock; print(spec_dock.__file__)"], text=True, env=env, cwd=outside
    ).strip()
    assert Path(imported).is_relative_to(venv) and not Path(imported).is_relative_to(ROOT)
    return venv / "bin/spec-dock"


class Consumer:
    def __init__(self, executable: Path, world: CanonicalWorld) -> None:
        self.executable = executable
        self.world = world

    def run(self, *argv: str, json_output: bool = True) -> tuple[int, Any, str]:
        env = {key: value for key, value in os.environ.items() if key not in {"PYTHONPATH", "PYTHONHOME"}}
        env.update(PYTHONDONTWRITEBYTECODE="1", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        completed = subprocess.run(
            [str(self.executable), *argv, *(["--json"] if json_output else [])],
            cwd=self.world.main,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        out = json.loads(completed.stdout) if json_output else completed.stdout
        return completed.returncode, out, completed.stderr


@pytest.fixture
def consumer(
    console: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Consumer:
    tmp_path = tmp_path.resolve()
    isolate_user_state(monkeypatch, tmp_path)
    monkeypatch.setattr(runtime_environment, "detect_runtime_environment", lambda *a, **k: environment())
    github_snapshot.clear_memory()
    seed = tmp_path / "seed"
    subprocess.run(["git", "init", "-q", "--initial-branch=main", str(seed)], check=True, env=_clean_environment())
    configure(seed)
    gh = install_fake_gh(tmp_path, monkeypatch, FakeGithub(REPOSITORY))
    init = Consumer(console, CanonicalWorld(tmp_path, capsys, seed, gh, tmp_path / "state"))
    code, payload, err = init.run("installation", "init", str(seed), "--yes")
    assert code == 0 and not err, payload
    git(seed, "add", "-A")
    git(seed, "commit", "-qm", "installation init")
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "--initial-branch=main", str(remote)], check=True)
    git(seed, "push", "-q", str(remote), "HEAD:refs/heads/main")
    world = CanonicalWorld(tmp_path, capsys, clone(remote, tmp_path / "main"), gh, tmp_path / "state")
    code, payload = world.run("canonical", "link")
    assert code == 0, payload
    git(world.main, "remote", "set-url", "origin", f"https://github.com/{REPOSITORY}.git")
    world.scope("initiative", 1)
    world.scope("epic", 2, parent=1)
    world.scope("issue", 3, parent=2)
    git(world.catalog, "add", "-A")
    git(world.catalog, "commit", "-qm", "base")
    code, payload = world.run("scope", "show", "iss-3")
    assert code == 0, payload
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    return Consumer(console, world)


def _section(text: str, heading: str) -> str:
    start = text.index(heading + "\n")
    end = text.find("\n## ", start + len(heading))
    return text[start:] if end == -1 else text[start:end]


def _outside(world: CanonicalWorld) -> tuple[str, ...]:
    return (
        git(world.main, "show-ref"),
        git(world.main, "status", "--porcelain", "--ignored=no"),
        git(world.catalog, "rev-parse", "HEAD"),
        git(world.catalog, "status", "--porcelain"),
        git(world.catalog, "remote", "-v"),
    )


def _create_and_edit(consumer: Consumer, experiment_id: str, base: str) -> tuple[Path, dict, dict]:
    world = consumer.world
    path = world.tmp_path / experiment_id
    code, payload, _ = consumer.run(
        "experiment", "create", experiment_id, "iss-3", "--path", str(path), "--base", base, "--yes"
    )
    assert code == 0, payload
    side = path / "spec-dock/.agent/experiment-spec"
    initial = contents(side)
    (side / world.relative("issue", 3) / "design.md").write_text(f"proposal {experiment_id}\n")
    (side / world.relative("issue", 3) / "notes.md").write_text("new\n")
    return path, initial, contents(side)


def test_issue747_saved_recovery_follows_the_shipped_guide(consumer: Consumer) -> None:
    world = consumer.world
    main = world.main
    calls = world.requests()

    # The consumer carries the shipped guide, matching the wheel's inventory, and the help shows the same command.
    installed = Path(
        subprocess.check_output(
            [
                str(consumer.executable.with_name("python")),
                "-I",
                "-c",
                "import spec_dock, pathlib; print(pathlib.Path(spec_dock.__file__).parent)",
            ],
            text=True,
        ).strip()
    )
    inventory = {e["path"]: e for e in json.loads((installed / "assets/static-inventory.json").read_text())["files"]}
    for shipped in GUIDE:
        data = (main / shipped).read_bytes()
        assert data == (ROOT / "src/spec_dock/assets/spec_dock" / shipped.removeprefix("spec-dock/")).read_bytes()
        assert hashlib.sha256(data).hexdigest() == inventory[shipped]["sha256"], shipped
    guide = _section((main / GUIDE[0]).read_text(encoding="utf-8"), "## 実験のworktree")
    plan_command = "spec-dock experiment remove ID --path W --save"
    assert f"`{plan_command}` を `--yes` なしで計画" in guide
    assert f"`{plan_command} --yes`" in guide
    assert "`git rev-parse --path-format=absolute --git-common-dir`" in guide
    code, help_text, _ = consumer.run("experiment", "remove", "--help", json_output=False)
    assert code == 0
    flat = " ".join(help_text.split())
    example = re.search(r"spec-dock experiment remove (\S+) --path (\S+) --save", flat)
    assert example is not None, flat
    assert example.group(2).startswith("/") and example.group(2).endswith(example.group(1))
    assert example.group(0) == plan_command.replace("ID", example.group(1)).replace("W", example.group(2))
    for flag in ("--save", "--discard", "--yes"):
        assert flag in flat, flag

    base = git(world.catalog, "rev-parse", "HEAD")
    before = _outside(world)
    path, initial, final = _create_and_edit(consumer, "exp-a", base)
    remove = ("experiment", "remove", "exp-a", "--path", str(path))

    # An edited experiment without a disposition stops with 3 and changes nothing.
    code, payload, _ = consumer.run(*remove)
    assert code == 3 and payload["error"]["code"] == "EXPERIMENT_BLOCKED" and not payload["effects"], payload
    code, payload, _ = consumer.run(*remove, "--yes")
    assert code == 3 and not payload["effects"] and path.exists(), payload

    # The --save plan shows the range, the disposition and the locator; nothing is written.
    common = Path(git(main, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    ref = {"base": "git_common_dir", "relative": "spec-dock-experiments/v1/saved/exp-a", "experiment_id": "exp-a"}
    code, payload, err = consumer.run(*remove, "--save")
    assert code == 0 and payload["status"] == "planned" and not err, payload
    result = payload["data"]["result"]
    assert result["disposition"] == "save" and result["saved_ref"] == ref
    assert result["saved"] == str(common / ref["relative"])
    assert all(effect["status"] == "planned" for effect in payload["effects"])
    assert str(path) in [effect["target"] for effect in payload["effects"]]
    assert path.exists() and not (common / ref["relative"]).exists()

    # A destination already in use stops the apply before any change, naming the ID, stage and locator.
    occupied = common / ref["relative"]
    occupied.parent.mkdir(mode=0o700)
    occupied.mkdir(mode=0o700)
    code, payload, err = consumer.run(*remove, "--save", "--yes")
    details = payload["error"]["details"]
    assert code == 3 and payload["error"]["code"] == "EXPERIMENT_BLOCKED" and not payload["effects"], payload
    assert details["experiment_id"] == "exp-a" and details["stage"] == "preflight" and details["saved_ref"] == ref
    code, _, text_err = consumer.run(*remove, "--save", "--yes", json_output=False)
    assert code == 3 and "error [EXPERIMENT_BLOCKED] Backup destination occupied" in text_err
    assert "saved_ref base=git_common_dir relative=spec-dock-experiments/v1/saved/exp-a experiment_id=exp-a" in text_err
    assert "recovery: Have the coordinator check the private record" in text_err
    assert payload["recovery"]["instructions"] and not payload["recovery"]["can_resume"]
    assert path.exists() and not any(occupied.iterdir())
    occupied.rmdir()

    # The same arguments plus --yes save and remove.
    code, payload, err = consumer.run(*remove, "--save", "--yes")
    assert code == 0 and payload["status"] == "succeeded" and not err, payload
    assert payload["data"]["result"]["saved_ref"] == ref and not path.exists()

    # Recovery as the guide says: C from the ordinary checkout, then saved_ref.relative under it.
    saved = common / payload["data"]["result"]["saved_ref"]["relative"]
    assert {p.name for p in saved.iterdir()} == {"record.json", "patch.json", "manifest.json", "sidecar"}
    record = json.loads((saved / "record.json").read_text())
    assert record["experiment_id"] == "exp-a" and record["base"] == base
    assert restore(initial, json.loads((saved / "patch.json").read_text())) == final
    assert contents(saved / "sidecar") == final
    git(saved / "sidecar", "fsck", "--full")
    assert consumer.run("experiment", "show", "exp-a")[0] == 4

    # Old output only (no saved_ref): match the ID against the private record under C, then the saved copy.
    path_b, initial_b, final_b = _create_and_edit(consumer, "exp-b", base)
    code, _, _ = consumer.run("experiment", "remove", "exp-b", "--path", str(path_b), "--save", "--yes")
    assert code == 0 and not path_b.exists()
    ledger = json.loads((common / "spec-dock-experiments/v1/records/exp-b.json").read_text())
    saved_b = common / "spec-dock-experiments/v1/saved/exp-b"
    assert ledger["experiment_id"] == "exp-b" and ledger["phase"] == "removed" and ledger["saved"] == str(saved_b)
    copy = json.loads((saved_b / "record.json").read_text())
    assert (copy["experiment_id"], copy["base"], copy["initial"]) == (
        ledger["experiment_id"],
        ledger["base"],
        ledger["initial"],
    )
    assert json.loads((saved_b / "manifest.json").read_text())
    assert restore(initial_b, json.loads((saved_b / "patch.json").read_text())) == final_b
    assert contents(saved_b / "sidecar") == final_b

    # Outside the experiments nothing changed, and GitHub was never called.
    assert _outside(world) == before
    assert world.requests() == calls
