"""Dashboard VS Code configuration and target selection (iss-00709)."""

from __future__ import annotations

import json

import pytest


def _payload(section: object) -> bytes:
    return json.dumps({"schema": "specdock.config/v1", "vscode": section}).encode()


def test_missing_vscode_settings_enable_automatic_ssh() -> None:
    from spec_dock.runtime.domain.vscode import VsCodeSettings, parse_vscode

    default = VsCodeSettings(enabled=True, ssh_host=None, problem=None, section_problem=False)
    assert parse_vscode(None) == default
    assert parse_vscode(b'{"schema":"specdock.config/v1"}') == default
    assert parse_vscode(b'{"schema":"specdock.config/v1","vscode":{}}') == default


@pytest.mark.parametrize("host", [None, "host", "user@host", "_my.user-name@host", "work-pc", "192.0.2.10"])
def test_explicit_vscode_settings(host: str | None) -> None:
    from spec_dock.runtime.domain.vscode import VsCodeSettings, parse_vscode

    assert parse_vscode(_payload({"enabled": False, "ssh_host": host})) == VsCodeSettings(False, host)


@pytest.mark.parametrize(
    ("section", "reason"),
    [
        (None, "vscode must be an object"),
        ([], "vscode must be an object"),
        ({"unused": True}, "vscode.unused is unknown"),
        ({"enabled": 0}, "vscode.enabled"),
        ({"enabled": "false"}, "vscode.enabled"),
        *[
            ({"ssh_host": host}, "vscode.ssh_host")
            for host in ("", "x y", "x;y", "x/y", "-host", "-user@host", "user@-host", "host-", "host\n", 42)
        ],
    ],
)
def test_invalid_vscode_section_disables_integration(section: object, reason: str) -> None:
    from spec_dock.runtime.domain.vscode import parse_vscode

    settings = parse_vscode(_payload(section))
    assert (settings.enabled, settings.ssh_host, settings.section_problem) == (False, None, True)
    assert settings.problem is not None and reason in settings.problem


@pytest.mark.parametrize(
    ("payload", "read_error"),
    [(b"{", None), (b"[]", None), (b'{"schema":"other"}', None), (b"\xff", None), (None, "cannot be read")],
)
def test_unreadable_document_disables_integration_without_a_section_problem(
    payload: bytes | None, read_error: str | None
) -> None:
    from spec_dock.runtime.domain.vscode import parse_vscode

    settings = parse_vscode(payload, read_error=read_error)
    assert (settings.enabled, settings.ssh_host, settings.section_problem) == (False, None, False)
    assert settings.problem
