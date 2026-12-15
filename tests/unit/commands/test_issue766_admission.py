from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

import spec_dock
from spec_dock.runtime.application import canonical_worktrees, direct_installation
from spec_dock.runtime.commands import canonical_dispatch as routes
from spec_dock.runtime.commands.runtime_dispatch import dispatch
from spec_dock.runtime.presentation.command_data import DiagnosticData
from spec_dock.runtime.presentation.envelope import OperationResult
from tests.cli_runtime.test_issue765_reads import marker
from tests.unit.commands.test_canonical_dispatch import _namespace, _repository
from tests.unit.commands.test_issue765_routes import CHANGES

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.parametrize("dry", [False, True])
@pytest.mark.parametrize("version", [None, "0.9.9", "0.9.10", "0.9.11"])
def test_changes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dry: bool, version: str | None) -> None:
    monkeypatch.setattr(spec_dock, "__version__", "0.9.10")
    monkeypatch.setenv("CI", "true")
    root = _repository(tmp_path / "target", 4)
    cwd = _repository(tmp_path / "cwd", 4)
    marker(cwd, "0.9.9" if version == "0.9.10" else "0.9.10")
    if version:
        marker(root, version)
    calls: list[str] = []

    def handler(*args: object) -> OperationResult[object]:
        calls.append("called")
        return OperationResult("test", "succeeded", DiagnosticData(), 0)

    monkeypatch.setattr(direct_installation, "install_static_assets", handler)
    monkeypatch.setattr(canonical_worktrees, "install_with_expectation", handler)
    for command in sorted(CHANGES | {"installation uninstall"}):
        uninstall = command == "installation uninstall"
        if not uninstall:
            monkeypatch.setitem(routes.CANONICAL_HANDLERS, command, handler)
        for expect in [None, "iss-00001"] if uninstall else [None]:
            ns = _namespace(
                command,
                root,
                registered=False,
                offline=True,
                dry_run=dry,
                yes=True,
                target=str(root),
                expect_current=expect,
            )
            calls.clear()
            code, out, err = dispatch(ns, cwd / "spec-dock")
            assert not err
            result = json.loads(out)
            if version == "0.9.10":
                assert (code, calls) == (0, ["called"]), (command, result)
            else:
                assert (code, calls, result["status"], result["effects"]) == (3, [], "failed", []), command
                assert result["error"]["details"]["target"] == str(root)
                assert result["error"]["details"]["actual"] == version


@pytest.mark.parametrize("mode", ["target", "project", "conflict", "cwd"])
def test_uninstall_resolution(tmp_path: Path, mode: str) -> None:
    root = _repository(tmp_path / "target", 4)
    other = _repository(tmp_path / "other", 4)
    marker(other, spec_dock.__version__)
    ns = _namespace("installation uninstall", root, target=None, yes=True)
    if mode in ("target", "cwd"):
        ns.project = None
    if mode == "target":
        ns.target = str(root)
    if mode == "conflict":
        ns.target = str(other)
    code, out, err = dispatch(ns, root if mode == "cwd" else other)
    result = json.loads(out)
    assert (code, err, result["effects"]) == (3, "", [])
    if mode == "conflict":
        assert result["error"]["code"] == "PRECONDITION_FAILED"
    else:
        assert result["error"]["details"]["target"] == str(root)
        assert result["error"]["details"]["reason"] == "missing"
