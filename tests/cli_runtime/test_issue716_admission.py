from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from spec_dock.cli import main
from spec_dock.runtime.commands.canonical_dispatch import CANONICAL_HANDLERS
from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import OperationResult
from tests.support.canonical_scopes import CanonicalWorld

if TYPE_CHECKING:
    import argparse
    from pathlib import Path

    from spec_dock.runtime.application.project_context import ProjectContext


def test_admission_routes_only_normal_checkouts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    calls: list[str] = []

    def handle(args: argparse.Namespace, context: ProjectContext) -> OperationResult[object]:
        assert context.root == world.main
        calls.append(args.command_path)
        if args.command_path == "experiment create":
            assert args.issue == "iss-00716"
        return OperationResult(args.command_path, "succeeded", FamilyData("experiment", {"experiment_id": "exp-a"}), 0)

    commands = [
        ("create", "exp-a", "iss-716", "--base", "a" * 40, "--path", "/new", "--yes"),
        ("list",),
        ("show", "exp-" + "1" * 59),
        ("diff", "exp-a"),
        ("remove", "exp-a", "--path", "/new", "--save", "--yes"),
    ]
    for args in commands:
        leaf = "experiment " + args[0]
        assert leaf in CANONICAL_HANDLERS
        monkeypatch.setitem(CANONICAL_HANDLERS, leaf, handle)
        code, payload = world.run("experiment", *args, "--offline")
        assert code == 0 and payload["data"]["kind"] == "experiment", payload
        assert main(["experiment", *args, "--project", str(world.main)]) == 0
        assert "exp-a" in capsys.readouterr().out
    marker = world.main / "spec-dock/.agent/experiment.json"
    marker.parent.mkdir(exist_ok=True)
    marker.write_text("{}")
    for args in commands:
        code, payload = world.run("experiment", *args)
        assert code == 3 and payload["error"]["code"] == "CANONICAL_EXPERIMENT_CHECKOUT"
        assert payload["effects"] == []
    assert len(calls) == 10
    assert not world.fake().requests


@pytest.mark.parametrize(
    "args",
    [
        *(
            ("show", value)
            for value in ("exp-", "exp-" + "a" * 60, "exp-A", "exp--a", "exp-a/b", "exp-a..b", "exp-a_b")
        ),
        *(
            ("create", "exp-a", issue, "--path", "/new", "--base", "abc")
            for issue in ("init-1", "epic-2", "@current", "iss-local-1", "iss-0")
        ),
        ("create", "exp-a", "iss-1", "--base", "a", "--path", "/new", "--base=b"),
        ("remove", "exp-a", "--path", "/new", "--path=/new"),
        ("remove", "exp-a", "--path", "/new", "--save", "--discard"),
        ("remove", "exp-a", "--path", "/new", "--save", "--save"),
        ("remove", "exp-a", "--path", "/new", "--yes", "-y"),
        ("remove", "exp-a", "--path", "relative"),
        ("list", "--expect-current", "iss-1"),
        ("list", "--expect-backend", "github"),
    ],
)
def test_admission_invalid_arguments(args: tuple[str, ...], capsys: pytest.CaptureFixture[str]) -> None:
    import json

    assert main(["experiment", *args, "--json"]) == 2
    assert json.loads(capsys.readouterr().out)["effects"] == []


def test_admission_help_and_completion(capsys: pytest.CaptureFixture[str]) -> None:
    for action in ("create", "list", "show", "diff", "remove"):
        assert main(["help", "experiment", action]) == 0
        help_text = capsys.readouterr().out
        assert "--expect-" not in help_text
        assert "--offline" in help_text and f"spec-dock experiment {action}" in help_text
        assert ("--yes" in help_text) == (action in ("create", "remove"))
    assert main(["completion", "bash"]) == 0
    line = next(line for line in capsys.readouterr().out.splitlines() if '"experiment remove") choices=' in line)
    assert "--save" in line and "--discard" in line and "--expect-" not in line


def test_admission_confirmation_and_effects(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from spec_dock.runtime.application import experiments
    from spec_dock.runtime.presentation.envelope import Effect

    world = CanonicalWorld.create(tmp_path, monkeypatch, capsys)
    writes: list[str] = []

    def perform(
        args: argparse.Namespace, context: ProjectContext, *, apply: bool, progress: object
    ) -> tuple[dict[str, object], tuple[Effect, ...]]:
        if apply:
            writes.append(args.path)
        return {"worktree": args.path}, (Effect(args.command_path, "succeeded" if apply else "planned", args.path),)

    monkeypatch.setattr(experiments, "perform", perform, raising=False)
    for op in (("create", "exp-a", "iss-716", "--base", "a" * 40), ("remove", "exp-a", "--discard")):
        writes.clear()
        for flags in ((), ("--yes", "--dry-run"), ("--yes",)):
            code, payload = world.run("experiment", *op, "--path", "/new", *flags)
            assert code == 0, payload
            expected = "succeeded" if flags == ("--yes",) else "planned"
            assert payload["status"] == expected
            assert payload["effects"] == [{"kind": "experiment " + op[0], "target": "/new", "status": expected}]
            assert writes == (["/new"] if expected == "succeeded" else [])
