from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock.cli import main
from spec_dock.runtime.application import experiments
from spec_dock.runtime.infra import experiment_store as store
from tests.support.canonical_repo import git
from tests.support.canonical_scopes import CanonicalWorld

if TYPE_CHECKING:
    from collections.abc import Iterator

RELATIVE = "spec-dock-experiments/v1/saved/exp-a"
REF = {"base": "git_common_dir", "relative": RELATIVE, "experiment_id": "exp-a"}


@pytest.fixture
def clone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], request: pytest.FixtureRequest
) -> Iterator[CanonicalWorld]:
    root = tmp_path.resolve() / getattr(request, "param", "ghp_one")
    root.mkdir()
    world = CanonicalWorld.create(root, monkeypatch, capsys)
    world.scope("initiative", 1)
    world.scope("epic", 2, parent=1)
    world.scope("issue", 3, parent=2)
    git(world.catalog, "add", "-A")
    git(world.catalog, "commit", "-qm", "base")
    assert world.run("scope", "show", "iss-3")[0] == 0
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    world.select("iss-00003", 3)
    calls = world.requests()

    def protected() -> tuple:
        return (
            git(world.catalog, "rev-parse", "HEAD"),
            git(world.catalog, "status", "--porcelain"),
            git(world.main, "show-ref"),
            [p.read_bytes() for p in (world.main / "spec-dock/.agent/work-target").glob("*.json")],
            [p.read_bytes() for p in sorted(world.state.rglob("*.json"))],
        )

    before = protected()
    yield world
    assert world.requests() == calls
    assert protected() == before


def create(world: CanonicalWorld, w: Path, *flags: str) -> tuple[int, dict[str, Any]]:
    return world.run(
        "experiment",
        "create",
        "exp-a",
        "iss-3",
        "--path",
        str(w),
        "--base",
        git(world.catalog, "rev-parse", "HEAD"),
        *flags,
    )


@pytest.mark.parametrize("text", [False, True])
@pytest.mark.parametrize("clone", ["ghp_one", "ordinary"], indirect=True, ids=["hidden", "normal"])
def test_locator_recovery(clone: CanonicalWorld, text: bool) -> None:
    w = clone.tmp_path.parent / "exp-a"
    hidden = clone.tmp_path.name == "ghp_one"
    common = clone.main / ".git"
    actual = common / RELATIVE
    unrelated = clone.tmp_path.parent / "[redacted]/main/.git" / RELATIVE
    unrelated.mkdir(parents=True)
    (unrelated / "unrelated").write_text("other")
    for create_flags in ((), ("--yes",)):
        code, data = create(clone, w, *create_flags)
        assert code == 0, data
        if hidden:
            assert data["data"]["result"]["identity"] is None
            assert data["effects"][0]["target"] is data["effects"][-1]["target"] is None

    assert clone.run("experiment", "show", "exp-a")[1]["data"]["result"]["editable"]
    assert clone.run("experiment", "diff", "exp-a")[0] == 0
    record = common / "spec-dock-experiments/v1/records/exp-a.json"
    linked = clone.tmp_path.parent / "linked"
    git(clone.main, "worktree", "add", "--detach", str(linked))
    assert Path(git(linked, "rev-parse", "--path-format=absolute", "--git-common-dir")) == common
    before = record.read_bytes()
    for flags in ((), ("--yes", "--dry-run"), ("--yes",)):
        apply = flags == ("--yes",)
        args = ["experiment", "remove", "exp-a", "--path", str(w), "--save", *flags]
        code = main([
            "--project",
            str(linked if "--dry-run" in flags else clone.main),
            *args,
            *([] if text else ["--json"]),
        ])
        out, err = clone.capsys.readouterr()
        status = "succeeded" if apply else "planned"
        assert code == 0 and not err
        assert str(unrelated) not in out and "ghp_one" not in out
        if text:
            assert f"spec-dock: {status}" in out
            result = json.JSONDecoder().raw_decode(out[out.index("{") :])[0]["result"]
            for kind in ("experiment.save.create", "experiment.save", "experiment.removing", "experiment.removed"):
                line = next(line for line in out.splitlines() if line.startswith(f"effect {kind} "))
                assert f"status={status}" in line and (" target=" in line) != hidden
        else:
            payload = json.loads(out)
            assert payload["status"] == status and payload["exit_code"] == code
            result = payload["data"]["result"]
            assert [e["target"] for e in payload["effects"]] == [None if hidden else str(actual)] * 2 + [
                None if hidden else str(record),
                str(w),
                None if hidden else str(record),
            ]
            assert all(e["status"] == status for e in payload["effects"])
        assert result["saved_ref"] == REF and result["disposition"] == "save"
        assert result["saved"] == (None if hidden else str(actual))
        assert common / result["saved_ref"]["relative"] == actual
        if not apply:
            assert record.read_bytes() == before and w.exists() and not actual.parent.exists()
    assert not w.exists()
    assert json.loads(record.read_text())["saved"] == str(actual)
    assert json.loads(record.read_text())["phase"] == "removed"
    assert (actual / "sidecar/.git").is_dir() and (actual / "patch.json").is_file()
    assert json.loads((actual / "record.json").read_text())["experiment_id"] == "exp-a"
    assert list(unrelated.iterdir()) == [unrelated / "unrelated"] and (unrelated / "unrelated").read_text() == "other"


@pytest.mark.parametrize("clone", ["ghp_one", "ordinary"], indirect=True, ids=["hidden", "normal"])
@pytest.mark.parametrize("legacy", [True, False])
@pytest.mark.parametrize("fault", ["occupied", "mkdir", "copy", "removing", "removed"])
@pytest.mark.parametrize("text", [False, True])
def test_locator_interrupted(
    clone: CanonicalWorld, monkeypatch: pytest.MonkeyPatch, legacy: bool, fault: str, text: bool
) -> None:
    from spec_dock.runtime.infra import experiment_removal as removal

    w = clone.tmp_path.parent / ("ghp_two" if legacy else "exp-a")
    with monkeypatch.context() as patch:
        patch.setattr(experiments, "redact_text", lambda value: value)
        assert create(clone, w, "--yes")[0] == 0
    actual = clone.main / ".git" / RELATIVE
    public = None if clone.tmp_path.name == "ghp_one" else str(actual)
    record = actual.parents[1] / "records/exp-a.json"

    def fail(*args: Any, **kwargs: Any) -> None:
        raise OSError(f"private failure {actual}\n{w}")

    if fault == "occupied":
        actual.parent.mkdir(mode=0o700)
        actual.mkdir()
    elif fault == "mkdir":
        mkdir = Path.mkdir

        def interrupt_mkdir(path: Path, *args: Any, **kwargs: Any) -> None:
            if path == actual:
                fail()
            mkdir(path, *args, **kwargs)

        monkeypatch.setattr(Path, "mkdir", interrupt_mkdir)
    elif fault == "copy":
        monkeypatch.setattr(removal, "preserve", fail)
    else:
        write = store.write_record

        def interrupt(path: Path, value: store.Record) -> None:
            if value["phase"] == "removed":
                fail()
            write(path, value)
            if fault == "removing":
                fail()

        monkeypatch.setattr(store, "write_record", interrupt)
    count = {"occupied": 0, "mkdir": 1, "copy": 2, "removing": 3, "removed": 5}[fault]
    args = ["experiment", "remove", "exp-a", "--path", str(w), "--save", "--yes"]
    if text:
        code = main(["--project", str(clone.main), *args])
        out, err = clone.capsys.readouterr()
        assert code == (3 if fault == "occupied" else 6)
        assert f"saved_ref base=git_common_dir relative={RELATIVE} experiment_id=exp-a" in err
        assert f"saved={public or 'null'}" in err
        assert all(value not in out + err for value in ("ghp_one", "ghp_two", "[redacted]", "private failure"))
        assert len([line for line in out.splitlines() if line.startswith("effect ")]) == count
    else:
        code, data = clone.run(*args)
        assert code == data["exit_code"] == (3 if fault == "occupied" else 6)
        assert data["error"]["code"] == ("EXPERIMENT_BLOCKED" if fault == "occupied" else "EXPERIMENT_IO_FAILED")
        details = data["error"]["details"]
        assert details["saved_ref"] == REF and details["saved"] == public and details["experiment_id"] == "exp-a"
        assert "[redacted]" not in json.dumps(data) and "private failure" not in json.dumps(data)
        effects = data["effects"]
        assert len(effects) == count
        if count:
            assert [e["status"] for e in effects] == ["succeeded"] * (count - 1) + ["unknown"]
            assert all(e["target"] == public for e in effects[:2])
    assert w.exists() == (fault != "removed")
    phase = "removing" if fault in ("removing", "removed") else "ready"
    assert json.loads(record.read_text())["phase"] == phase
    item = clone.run("experiment", "show", "exp-a")[1]["data"]["result"]
    assert clone.run("experiment", "list")[1]["data"]["result"]["items"] == [item]
    if text:
        for command in (["show", "exp-a"], ["list"]):
            assert main(["--project", str(clone.main), "experiment", *command]) == 0
            out, err = clone.capsys.readouterr()
            assert not err and all(value not in out for value in ("ghp_one", "ghp_two", "[redacted]"))
            result = json.JSONDecoder().raw_decode(out[out.index("{") :])[0]["result"]
            assert (result["items"][0] if command == ["list"] else result) == item
    if phase == "removing":
        assert item["saved_ref"] == REF and item["saved"] == public and not item["editable"]
    else:
        assert "saved_ref" not in item


def test_locator_unusable(world: CanonicalWorld, created: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.infra import experiment_removal as removal

    original = experiments.redact_text
    monkeypatch.setattr(experiments, "redact_text", lambda value: "changed" if value == RELATIVE else original(value))

    def unexpected(*args: Any, **kwargs: Any) -> None:
        pytest.fail("unexpected write")

    monkeypatch.setattr(store, "write_record", unexpected)
    monkeypatch.setattr(removal, "remove_worktree", unexpected)
    for flags in ((), ("--yes",)):
        code, data = world.run("experiment", "remove", "exp-a", "--path", str(created), "--save", *flags)
        assert code == 3 and not data["effects"] and "saved_ref" not in data["error"]["details"]
    assert not (world.main / ".git" / RELATIVE).parent.exists()


def test_locator_corrupt(world: CanonicalWorld, created: Path) -> None:
    record = world.main / ".git/spec-dock-experiments/v1/records/exp-a.json"
    original = json.loads(record.read_text())
    saved = world.main / ".git" / RELATIVE
    for phase, disposition, path in (
        ("removing", "save", saved.with_name("exp-b")),
        ("removed", "save", world.main / RELATIVE),
        ("removing", "save", saved / ".." / "exp-a"),
        ("ready", "save", saved),
        ("removed", "discard", saved),
        ("removing", None, None),
    ):
        record.write_text(
            json.dumps(dict(original, phase=phase, disposition=disposition, saved=str(path) if path else None))
        )
        code, data = world.run("experiment", "list")
        assert code == 3 and not data["effects"] and "saved_ref" not in json.dumps(data)
        assert str(saved.parent) not in json.dumps(data) and created.exists()


def test_locator_hidden_patch_and_legacy(clone: CanonicalWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    w = clone.tmp_path.parent / "exp-a"
    legacy = w.with_name("ghp_two")
    for flags in ((), ("--yes",)):
        assert create(clone, legacy, *flags)[0] == 3
    assert create(clone, w, "--yes")[0] == 0
    names = ["ghp_one.md", "ghp_two.md"]
    for name in names:
        (w / store.SIDECAR / clone.relative("issue", 3) / name).write_text(name)
    code, data = clone.run("experiment", "diff", "exp-a")
    assert code == 3 and not data["effects"] and "remove --save" in data["error"]["message"]
    with monkeypatch.context() as patch:
        patch.setattr(experiments, "redact_text", lambda value: value)
        assert (
            clone.run(
                "experiment",
                "create",
                "exp-b",
                "iss-3",
                "--path",
                str(legacy),
                "--base",
                git(clone.catalog, "rev-parse", "HEAD"),
                "--yes",
            )[0]
            == 0
        )
    item = clone.run("experiment", "show", "exp-b")[1]["data"]["result"]
    assert not item["editable"] and item["worktree"] is item["sidecar"] is item["identity"] is None
    assert clone.run("experiment", "diff", "exp-b")[0] == 3
    assert clone.run("experiment", "remove", "exp-b", "--path", str(w), "--save", "--yes")[0] == 3
    assert clone.run("experiment", "remove", "exp-b", "--path", str(legacy), "--discard", "--yes")[0] == 3
    code, data = clone.run("experiment", "remove", "exp-b", "--path", str(legacy), "--save", "--yes")
    assert code == 0 and not legacy.exists() and w.exists()
    assert data["data"]["result"]["saved_ref"]["experiment_id"] == "exp-b" and "[redacted]" not in json.dumps(data)
    assert clone.run("experiment", "remove", "exp-a", "--path", str(w), "--save", "--yes")[0] == 0
    patch_data = json.loads((clone.main / ".git" / RELATIVE / "patch.json").read_text())
    assert sorted(Path(entry["path"]).name for entry in patch_data) == names


@pytest.mark.parametrize("clone", ["line\u2028paragraph\u2029next\u0085end"], indirect=True)
def test_locator_text_separators(clone: CanonicalWorld) -> None:
    w = clone.tmp_path.parent / "exp-a"
    assert create(clone, w, "--yes")[0] == 0
    assert main(["--project", str(clone.main), "experiment", "remove", "exp-a", "--path", str(w), "--save"]) == 0
    out, err = clone.capsys.readouterr()
    assert not err
    result = json.JSONDecoder().raw_decode(out[out.index("{") :])[0]["result"]
    assert result["saved"] == str(clone.main / ".git" / RELATIVE)
    assert result["saved_ref"] == REF
