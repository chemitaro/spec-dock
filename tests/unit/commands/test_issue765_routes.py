"""Independent route inventory from iss-00765 D-01."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.cli.catalog import LEAF_PATHS, MUTATING_LEAF_PATHS
from spec_dock.runtime.cli.options import parse_vnext
from spec_dock.runtime.commands import canonical_dispatch as routes

if TYPE_CHECKING:
    from pathlib import Path


def _paths(group: str, verbs: str) -> set[str]:
    return {f"{group} {verb}" for verb in verbs.split()}


READS = (
    _paths("scope", "list show check render")
    | {"active show", "branch show", "canonical status"}
    | _paths("dependency", "list check")
    | _paths("artifact", "list show")
    | _paths("experiment", "list show compare diff history")
    | _paths("worktree", "list show")
    | _paths("workspace", "sync validate doctor")
    | _paths("dashboard", "summary hide show")
    | _paths("todo", "list show check")
    | _paths("todo summary", "list show")
)
CHANGES = (
    _paths("scope create", "initiative epic issue")
    | _paths("scope import github", "initiative epic issue")
    | _paths("scope", "edit move close reopen delete")
    | _paths("active", "set clear")
    | _paths("work", "start pause finish")
    | _paths("branch", "create switch")
    | _paths("dependency", "add remove")
    | {"artifact create", "artifact import file"}
    | _paths("experiment", "create adopt remove request record")
    | _paths("worktree", "create bootstrap remove")
    | _paths("canonical", "link sync accept restore resume remove")
    | _paths("todo", "add update done snooze cancel reopen collect reask")
    | _paths("todo summary", "create edit")
)
DUAL = {"canonical sync", "dashboard summary", "dashboard hide", "dashboard show", "todo list", "todo show"}
EARLY = (
    DUAL
    | {
        "pr link",
        "pr gate",
        "canonical check",
        "canonical unregister",
        "dashboard list",
        "dashboard sender",
        "dashboard serve",
        "todo settings",
    }
    | _paths("dashboard service", "install status uninstall")
)
INSTALL = _paths("installation", "init show update uninstall")
UTILITIES = {"help", "completion"}


def test_route_policy_covers_exactly_the_catalog() -> None:
    assert len(LEAF_PATHS) == len(set(LEAF_PATHS)) == 92
    assert set(LEAF_PATHS) == READS | CHANGES | EARLY | INSTALL | UTILITIES
    assert CHANGES | (INSTALL - {"installation show"}) | {"canonical unregister"} == MUTATING_LEAF_PATHS
    assert set(routes.CANONICAL_HANDLERS) == READS | CHANGES
    assert set(routes.REPOSITORY_INDEPENDENT_HANDLERS) == EARLY
    assert (READS | CHANGES) & EARLY == DUAL
    assert (len(READS), len(CHANGES), len(EARLY), len(DUAL)) == (29, 46, 17, 6)
    assert {
        **{("canonical", p): "read" for p in READS},
        **{("canonical", p): "change" for p in CHANGES},
        **{("early", p): "independent" for p in EARLY - {"canonical check", "todo settings"}},
        ("early", "canonical check"): "commit",
        ("early", "todo settings"): "settings",
        ("raw", "workspace doctor"): "diagnosis",
        **{("installation", p): p.split()[1] for p in INSTALL},
        **{("utility", p): "utility" for p in UTILITIES},
    } == routes.VERSION_POLICY


@pytest.mark.parametrize(
    "argv",
    [
        "canonical sync --registered",
        "canonical sync --registered --loop",
        "canonical sync --registered --loop --detach",
        "dashboard summary owner/name",
        "dashboard show owner/name",
        "dashboard hide owner/name",
        "todo list --all-repositories",
        "todo list --repository owner/name",
        "todo show owner/name/t-abcd",
        "todo show github.com/owner/name/t-abcd",
        "todo show bad/",
        "canonical sync",
        "dashboard summary",
        "dashboard show",
        "dashboard hide",
        "todo list",
        "todo show t-abcd",
    ],
)
def test_dual_routes(argv: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from spec_dock.runtime.application import canonical_sync, version_guidance
    from spec_dock.runtime.commands.runtime_dispatch import dispatch
    from spec_dock.runtime.presentation.command_data import DiagnosticData
    from spec_dock.runtime.presentation.envelope import OperationResult
    from tests.unit.commands.test_canonical_dispatch import _repository

    root = _repository(tmp_path / "repo", 4)
    if argv == "canonical sync":
        from spec_dock import __version__
        from spec_dock.runtime.infra.version_marker import VERSION_FILE

        path = root / VERSION_FILE
        path.parent.mkdir()
        path.write_text(__version__ + "\n")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    ns = parse_vnext([*argv.split(), "--json"])
    selected: list[str] = []
    result: OperationResult[object] = OperationResult(ns.command_path, "succeeded", DiagnosticData(), 0)

    def loop(command: str, state: Path, *, detach: bool) -> OperationResult[object]:
        selected.append("detach" if detach else "loop")
        return result

    def checkout(*args: object) -> OperationResult[object]:
        selected.append("checkout")
        return result

    monkeypatch.setattr(canonical_sync, "_loop_result", loop)
    monkeypatch.setitem(routes.CANONICAL_HANDLERS, ns.command_path, checkout)
    observed: list[Path] = []
    monkeypatch.setattr(version_guidance, "read_guidance", observed.append)
    code, out, err = dispatch(ns, root)
    assert observed == ([root] if argv in (DUAL - {"canonical sync"}) | {"todo show t-abcd"} else [])
    assert not err
    if argv in DUAL or argv == "todo show t-abcd":
        assert selected == ["checkout"] and code == 0
    elif "--loop" in argv:
        assert selected == ["detach" if "--detach" in argv else "loop"]
    else:
        assert selected == []
        if argv == "todo show bad/":
            assert code != 0 and "TODO_" in out


@pytest.mark.parametrize("defect", ["unknown", "duplicate", "decline", "swap"])
def test_inventory_detects_drift(defect: str, monkeypatch: pytest.MonkeyPatch) -> None:
    import sys

    module = sys.modules[__name__]
    if defect == "decline":
        monkeypatch.delitem(routes.REPOSITORY_INDEPENDENT_HANDLERS, "todo list")
    elif defect == "swap":
        monkeypatch.setattr(module, "MUTATING_LEAF_PATHS", (MUTATING_LEAF_PATHS - {"work start"}) | {"active show"})
    else:
        monkeypatch.setattr(module, "LEAF_PATHS", [*LEAF_PATHS, "help" if defect == "duplicate" else "future"])
    with pytest.raises(AssertionError):
        test_route_policy_covers_exactly_the_catalog()
