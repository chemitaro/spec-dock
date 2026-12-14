from __future__ import annotations

import json
import subprocess
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock.cli import main
from spec_dock.runtime.application import experiments
from spec_dock.runtime.infra import experiment_removal as removal, experiment_store as store
from tests.support.canonical_repo import git

if TYPE_CHECKING:
    from tests.support.canonical_scopes import CanonicalWorld


def check(
    world: CanonicalWorld, args: list[str], code: int, reason: str, stage: str = "preflight", *, text: bool = False
) -> None:
    result = main(["--project", str(world.main), "experiment", *args, *([] if text else ["--json"])])
    out, err = world.capsys.readouterr()
    assert result == code
    assert all(s not in out + err for s in ("ghp_one", "[redacted]", "INJECTED"))
    expected = {
        3: "EXPERIMENT_BLOCKED",
        4: "EXPERIMENT_NOT_FOUND",
        5: "EXPERIMENT_IO_FAILED",
        6: "EXPERIMENT_IO_FAILED",
    }[code]
    experiment_id = None if args[0] == "list" else "exp-a"
    if text:
        assert f"experiment_id={experiment_id or 'null'} stage={stage}" in err
        assert expected in err and reason in err and "recovery:" in err
        assert ("effect " in out) == (code == 6)
        if stage.startswith("experiment.save") or stage == "verify" or reason == "occupied":
            assert "base=git_common_dir" in err and "relative=spec-dock-experiments/v1/saved/exp-a" in err
            assert f"saved={world.main}/.git/spec-dock-experiments/v1/saved/exp-a" in err
    else:
        data = json.loads(out)
        assert data["exit_code"] == code and data["status"] == ("partial" if code == 6 else "failed")
        error = data["error"]
        assert error["code"] == expected and reason in error["message"]
        assert error["details"]["experiment_id"] == experiment_id and error["details"]["stage"] == stage
        assert bool(data["effects"]) == (code == 6)


def test_diagnostic_read(world: CanonicalWorld, base: str) -> None:
    for text in (False, True):
        check(world, ["show", "exp-a"], 4, "Unknown", text=text)
    records = store.private_dir(world.main / ".git", "records", create=True)
    (records / "ghp_one.json").write_text("INJECTED")
    for text in (False, True):
        check(world, ["list"], 3, "integrity", text=text)


@pytest.mark.parametrize("text", [False, True])
@pytest.mark.parametrize(
    ("fault", "reason", "code", "stage"),
    [
        ("path", "path does not match", 3, "preflight"),
        ("marker", "marker or link", 3, "preflight"),
        ("product", "Product", 3, "preflight"),
        ("side", "Sidecar", 3, "preflight"),
        ("occupied", "occupied", 3, "preflight"),
        ("ref", "safely", 3, "preflight"),
        ("git", "Git", 5, "preflight"),
        ("timeout", "Git", 5, "preflight"),
        ("spawn", "Git", 5, "preflight"),
        ("write", "Backup write", 6, "experiment.save"),
        ("verify", "I/O", 6, "verify"),
        ("create", "I/O", 6, "git.worktree.add"),
    ],
)
def test_diagnostic_hidden(
    world: CanonicalWorld,
    base: str,
    monkeypatch: pytest.MonkeyPatch,
    text: bool,
    fault: str,
    reason: str,
    code: int,
    stage: str,
) -> None:
    def fail(*args: Any, **kwargs: Any) -> None:
        raise OSError("ghp_one\nINJECTED")

    w = world.tmp_path.resolve() / "ghp_one"
    create = ["create", "exp-a", "iss-2003", "--base", base, "--path", str(w), "--yes"]
    if fault == "create":
        create[-2] = str(w.with_name("exp-a"))
        monkeypatch.setattr(experiments, "git", fail)
        check(world, create, code, reason, stage, text=text)
        return
    with monkeypatch.context() as patch:
        patch.setattr(experiments, "redact_text", lambda value: value)
        assert world.run("experiment", *create)[0] == 0
    check(world, ["diff", "exp-a"], 3, "remove --save", text=text)
    args = ["remove", "exp-a", "--path", str(w), "--save", "--yes"]
    if fault == "path":
        args[3] = str(w.with_name("[redacted]"))
    elif fault == "marker":
        (w / store.MARKER).write_text("{}")
    elif fault == "product":
        (w / "private").touch()
    elif fault == "side":
        git(w / store.SIDECAR, "remote", "add", "other", str(world.main))
    elif fault == "occupied":
        (store.private_dir(world.main / ".git", "saved", create=True) / "exp-a").mkdir()
    elif fault == "ref":
        original = experiments.redact_text
        monkeypatch.setattr(
            experiments, "redact_text", lambda value: "changed" if value == "git_common_dir" else original(value)
        )
    elif fault in ("git", "timeout", "spawn"):
        run = subprocess.run

        def inject(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
            if "rev-list" in cmd and str(w / store.SIDECAR) in cmd:
                if fault == "timeout":
                    raise subprocess.TimeoutExpired(cmd, 1, stderr=b"ghp_one\nINJECTED")
                if fault == "spawn":
                    fail()
                return subprocess.CompletedProcess(cmd, 1, b"", b"ghp_one\nINJECTED")
            return run(cmd, **kwargs)

        monkeypatch.setattr(subprocess, "run", inject)
    elif fault == "write":
        monkeypatch.setattr(removal, "preserve", fail)
    elif fault == "verify":
        monkeypatch.setattr(removal, "verify_saved", fail)
    check(world, args, code, reason, stage, text=text)
    assert w.exists()
