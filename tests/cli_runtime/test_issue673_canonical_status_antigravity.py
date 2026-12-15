"""Antigravity settings as reported by canonical status and link (iss-00673)."""

from __future__ import annotations

import json
import os
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock import __version__
from spec_dock.cli import main
from spec_dock.runtime.infra import runtime_environment
from tests.support.canonical_repo import add_worktree, bare_remote, clone, environment, isolate_user_state

if TYPE_CHECKING:
    from pathlib import Path

SETTINGS_FILE = "~/.gemini/antigravity-cli/settings.json"
needs_permissions = pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file permissions")


def run(capsys: pytest.CaptureFixture[str], checkout: Path, command: str = "status") -> dict[str, Any]:
    code = main(["--project", str(checkout), "canonical", command, "--json"])
    result = json.loads(capsys.readouterr().out)
    assert code == 0, result
    return result


@pytest.fixture
def isolated(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    home = isolate_user_state(monkeypatch, tmp_path)
    monkeypatch.setattr(runtime_environment, "detect_runtime_environment", lambda: environment())
    return home


@pytest.fixture
def settings(isolated: Path) -> Path:
    path = isolated / ".gemini/antigravity-cli/settings.json"
    path.parent.mkdir(parents=True)
    return path


@pytest.fixture
def linked_clone(capsys: pytest.CaptureFixture[str], isolated: Path, tmp_path: Path) -> tuple[Path, Path]:
    checkout = clone(
        bare_remote(tmp_path / "remote.git", files={"spec-dock/system/spec-dock-version": f"{__version__}\n".encode()}),
        tmp_path / "main",
    )
    run(capsys, checkout, "link")
    linked = add_worktree(checkout, tmp_path / "linked", "feature")
    run(capsys, linked, "link")
    return checkout, linked


def test_missing_settings_show_the_line_and_give_it_priority(
    capsys: pytest.CaptureFixture[str], linked_clone: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    checkout, linked = linked_clone
    catalog = checkout / "spec-dock/.canonical"
    line = f'{{ "permissions": {{ "allow": ["read_file({catalog})", "write_file({catalog})"] }} }}'
    monkeypatch.setenv("ANTIGRAVITY_AGENT", "")
    result = run(capsys, linked)
    tools = result["data"]["tools"]
    assert tools["antigravity"] == {
        "session": True,
        "needed": True,
        "configured": False,
        "sources": [],
        "file": SETTINGS_FILE,
        "line": line,
    }
    assert tools["status"] == "problem" and tools["next_step"] == line
    claude, antigravity = result["warnings"]
    assert claude["details"]["tool"] == "claude_code"
    assert antigravity == {
        "code": "CANONICAL_TOOL_SETTING_MISSING",
        "message": (
            "Antigravity reads and writes the specs of this linked worktree only with an allow rule; "
            f"add this to {SETTINGS_FILE}: {line}"
        ),
        "details": {"item": "tools", "tool": "antigravity", "file": SETTINGS_FILE, "line": line, "next_step": line},
    }
    assert run(capsys, linked, "link")["warnings"] == result["warnings"]


@pytest.mark.parametrize(
    ("use_parent", "deny"),
    [(False, []), (True, []), (False, ["read_file(/some/other/folder)"])],
    ids=["catalog", "parent", "unrelated-deny"],
)
def test_allow_rules_cover_the_catalog_without_rewriting_settings(
    capsys: pytest.CaptureFixture[str],
    linked_clone: tuple[Path, Path],
    settings: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_parent: bool,
    deny: list[str],
) -> None:
    checkout, linked = linked_clone
    catalog = checkout / "spec-dock/.canonical"
    target = checkout if use_parent else catalog
    content = json.dumps(
        {"permissions": {"allow": [f"read_file({target})", f"write_file({target})"], "deny": deny}}, indent=2
    )
    settings.write_text(content, encoding="utf-8")
    monkeypatch.setenv("ANTIGRAVITY_AGENT", "1")
    result = run(capsys, linked)
    tools = result["data"]["tools"]
    assert tools["antigravity"]["configured"] is True
    assert tools["antigravity"]["sources"] == [str(settings)]
    assert tools["antigravity"]["line"] is None
    (claude,) = result["warnings"]
    assert claude["details"]["tool"] == "claude_code"
    assert tools["next_step"] == claude["details"]["next_step"]
    assert settings.read_bytes() == content.encode("utf-8")


@pytest.mark.parametrize(
    ("policy", "rule"),
    [
        ("deny", "read_file({checkout})"),
        ("ask", "write_file({checkout})"),
        ("deny", "read_file(*)"),
        ("ask", "write_file(/some/*)"),
        ("deny", "read_file(~/x)"),
        ("ask", "write_file(relative/path)"),
        ("deny", "read_file()"),
        ("ask", "write_file"),
        ("deny", "read_file(relative/path)"),
    ],
)
def test_covering_or_ambiguous_deny_or_ask_requires_checking_the_rules(
    capsys: pytest.CaptureFixture[str],
    linked_clone: tuple[Path, Path],
    settings: Path,
    monkeypatch: pytest.MonkeyPatch,
    policy: str,
    rule: str,
) -> None:
    checkout, linked = linked_clone
    catalog = checkout / "spec-dock/.canonical"
    permissions = {
        "allow": [f"read_file({catalog})", f"write_file({catalog})"],
        policy: [rule.format(checkout=checkout)],
    }
    settings.write_text(json.dumps({"permissions": permissions}), encoding="utf-8")
    monkeypatch.setenv("ANTIGRAVITY_AGENT", "1")
    result = run(capsys, linked)
    tools = result["data"]["tools"]
    assert tools["antigravity"]["configured"] is None
    assert tools["antigravity"]["line"] is None
    step = (
        f"Check that {SETTINGS_FILE} allows read_file({catalog}) and write_file({catalog}) in permissions.allow, "
        "and that no permissions.deny or permissions.ask rule covers the catalog "
        "or names a read_file or write_file rule with an empty or missing target, *, or a path that is not absolute."
    )
    assert tools["next_step"] == step
    assert result["warnings"][-1] == {
        "code": "CANONICAL_TOOL_SETTING_UNKNOWN",
        "message": f"Could not judge whether Antigravity allows the catalog. {step}",
        "details": {"item": "tools", "tool": "antigravity", "sources": [str(settings)], "next_step": step},
    }


@pytest.mark.parametrize(
    "config",
    ["read-only", "unverified-rules", "wildcard-only", "empty-or-missing-target", "broad-setting", "invalid-path"],
)
def test_settings_without_both_supported_allow_rules_are_missing(
    capsys: pytest.CaptureFixture[str],
    linked_clone: tuple[Path, Path],
    settings: Path,
    monkeypatch: pytest.MonkeyPatch,
    config: str,
) -> None:
    checkout, linked = linked_clone
    catalog = checkout / "spec-dock/.canonical"
    payloads = {
        "read-only": {"permissions": {"allow": [f"read_file({catalog})"]}},
        "unverified-rules": {"permissions": {"allow": ["read_file(~/)", "read_file(spec-dock)", "write_file(/*)"]}},
        "wildcard-only": {"permissions": {"allow": ["read_file(*)", "write_file(*)"]}},
        "empty-or-missing-target": {"permissions": {"allow": ["read_file()", "write_file"]}},
        "broad-setting": {"allowNonWorkspaceAccess": True},
        "invalid-path": {"permissions": {"allow": [f"read_file({catalog})", "write_file(/\ud800)"]}},
    }
    settings.write_text(json.dumps(payloads[config]), encoding="utf-8")
    monkeypatch.setenv("ANTIGRAVITY_AGENT", "1")
    result = run(capsys, linked)
    antigravity = result["data"]["tools"]["antigravity"]
    assert antigravity["configured"] is False and antigravity["sources"] == [str(settings)]
    warning = result["warnings"][-1]
    assert warning["code"] == "CANONICAL_TOOL_SETTING_MISSING" and warning["details"]["tool"] == "antigravity"
    assert warning["details"]["line"] == antigravity["line"]


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(b"{ not JSON", id="invalid-json"),
        pytest.param(b'{"permissions": []}', id="invalid-permissions"),
        pytest.param(b'{"permissions": {"allow": "all"}}', id="invalid-allow"),
        pytest.param(b'{"permissions": {"ask": null}}', id="invalid-ask"),
        pytest.param(b'{"permissions": {"deny": [42]}}', id="invalid-deny"),
        pytest.param(b"\xff", id="invalid-utf8"),
    ],
)
def test_invalid_settings_are_unknown(
    capsys: pytest.CaptureFixture[str],
    linked_clone: tuple[Path, Path],
    settings: Path,
    monkeypatch: pytest.MonkeyPatch,
    content: bytes,
) -> None:
    _, linked = linked_clone
    monkeypatch.setenv("ANTIGRAVITY_AGENT", "1")
    settings.write_bytes(content)
    result = run(capsys, linked)
    assert result["data"]["tools"]["antigravity"]["configured"] is None
    warning = result["warnings"][-1]
    assert warning["code"] == "CANONICAL_TOOL_SETTING_UNKNOWN"
    assert warning["details"]["tool"] == "antigravity" and warning["details"]["sources"] == [str(settings)]
    assert settings.read_bytes() == content


@needs_permissions
def test_an_unreadable_settings_file_is_unknown(
    capsys: pytest.CaptureFixture[str],
    linked_clone: tuple[Path, Path],
    settings: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, linked = linked_clone
    monkeypatch.setenv("ANTIGRAVITY_AGENT", "1")
    settings.write_text("{}", encoding="utf-8")
    settings.chmod(0o000)
    try:
        result = run(capsys, linked)
    finally:
        settings.chmod(0o600)
    assert result["data"]["tools"]["antigravity"]["configured"] is None
    warning = result["warnings"][-1]
    assert warning["code"] == "CANONICAL_TOOL_SETTING_UNKNOWN"
    assert warning["details"]["tool"] == "antigravity" and warning["details"]["sources"] == [str(settings)]


def test_an_unknown_home_shows_the_default_settings_name(
    capsys: pytest.CaptureFixture[str], linked_clone: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _, linked = linked_clone
    monkeypatch.setenv("ANTIGRAVITY_AGENT", "1")
    # Inject the missing runtime fact while keeping the temporary HOME for Git subprocesses.
    values = dict(os.environ)
    values.pop("HOME")
    monkeypatch.setattr(runtime_environment, "detect_runtime_environment", lambda: environment(environ=values))
    result = run(capsys, linked)
    assert result["data"]["tools"]["antigravity"] == {
        "session": True,
        "needed": True,
        "configured": None,
        "sources": [SETTINGS_FILE],
        "file": SETTINGS_FILE,
        "line": None,
    }
    warning = result["warnings"][-1]
    assert warning["code"] == "CANONICAL_TOOL_SETTING_UNKNOWN"
    assert warning["details"]["tool"] == "antigravity" and warning["details"]["sources"] == [SETTINGS_FILE]


def test_outside_antigravity_missing_settings_do_not_affect_claude_warning(
    capsys: pytest.CaptureFixture[str], linked_clone: tuple[Path, Path]
) -> None:
    _, linked = linked_clone
    result = run(capsys, linked)
    tools = result["data"]["tools"]
    assert tools["antigravity"]["session"] is False and tools["antigravity"]["configured"] is False
    assert tools["antigravity"]["line"] is not None
    (warning,) = result["warnings"]
    assert warning["details"]["tool"] == "claude_code"
    assert tools["status"] == "problem" and tools["next_step"] == tools["claude_code"]["line"]
    assert tools["next_step"] == warning["details"]["next_step"]


@pytest.mark.parametrize(
    ("warning_tools", "status"),
    [
        ([], "ok"),
        (["claude_code"], "problem"),
        pytest.param(["codex", "claude_code"], "problem", marks=needs_permissions),
    ],
    ids=["no-warnings", "claude-warning", "codex-and-claude-warnings"],
)
def test_outside_antigravity_invalid_settings_do_not_affect_tools_warnings(
    capsys: pytest.CaptureFixture[str],
    linked_clone: tuple[Path, Path],
    isolated: Path,
    settings: Path,
    monkeypatch: pytest.MonkeyPatch,
    warning_tools: list[str],
    status: str,
) -> None:
    checkout, linked = linked_clone
    catalog = checkout / "spec-dock/.canonical"
    if not warning_tools:
        claude_settings = isolated / ".claude/settings.json"
        claude_settings.parent.mkdir()
        claude_settings.write_text(
            json.dumps({"permissions": {"additionalDirectories": [str(catalog)]}}), encoding="utf-8"
        )
    if "codex" in warning_tools:
        monkeypatch.setenv("CODEX_SANDBOX", "seatbelt")
        catalog.chmod(0o555)
    try:
        settings.write_bytes(b"{ not JSON")
        result = run(capsys, linked)
    finally:
        if "codex" in warning_tools:
            catalog.chmod(0o755)
    tools = result["data"]["tools"]
    assert tools["antigravity"]["session"] is False and tools["antigravity"]["configured"] is None
    warnings = [warning for warning in result["warnings"] if warning["details"]["item"] == "tools"]
    assert [warning["details"]["tool"] for warning in warnings] == warning_tools
    assert tools["status"] == status
    assert tools["next_step"] == (warnings[0]["details"]["next_step"] if warnings else None)


def test_main_checkout_needs_no_settings(
    capsys: pytest.CaptureFixture[str],
    linked_clone: tuple[Path, Path],
    settings: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    checkout, _ = linked_clone
    settings.write_bytes(b"broken")
    monkeypatch.setenv("ANTIGRAVITY_AGENT", "1")
    result = run(capsys, checkout)
    tools = result["data"]["tools"]
    assert tools["antigravity"] == {
        "session": True,
        "needed": False,
        "configured": None,
        "sources": [],
        "file": SETTINGS_FILE,
        "line": None,
    }
    assert tools["status"] == "ok" and tools["next_step"] is None and result["warnings"] == []
