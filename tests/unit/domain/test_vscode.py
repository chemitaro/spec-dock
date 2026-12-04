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


@pytest.mark.parametrize(
    ("peer", "expected"),
    [
        ("127.0.0.1", "local"),
        ("::1", "local"),
        ("::ffff:127.0.0.1", "local"),
        ("192.0.2.10", "local"),
        ("::ffff:c000:020a", "local"),
        ("192.0.2.11", "remote"),
        ("invalid", "remote"),
        (None, "remote"),
    ],
)
def test_classify_client_by_peer_address(peer: str | None, expected: str) -> None:
    from spec_dock.runtime.domain.vscode import classify_client

    assert classify_client(peer, {"192.0.2.10", None}) == expected


@pytest.mark.parametrize(
    ("ssh_host", "dns", "address", "host", "expected"),
    [
        ("dev@ssh-alias", "host.example.ts.net", "192.0.2.10", "192.0.2.10", "dev@ssh-alias"),
        (None, "host.example.ts.net", "192.0.2.10", "192.0.2.10", "192.0.2.10"),
        (None, "host.example.ts.net", "192.0.2.10", "host.example.ts.net", "host.example.ts.net"),
        (None, "host.example.ts.net", "192.0.2.10", "localhost", "host.example.ts.net"),
        (None, None, "192.0.2.10", "127.0.0.1", "192.0.2.10"),
    ],
)
def test_enabled_target_prefers_explicit_ssh_host_then_admitted_tailscale_host(
    ssh_host: str | None, dns: str | None, address: str | None, host: str, expected: str
) -> None:
    from spec_dock.runtime.domain.vscode import VsCodeSettings, vscode_target

    assert vscode_target(VsCodeSettings(ssh_host=ssh_host), client="remote", dns=dns, address=address, host=host) == {
        "enabled": True,
        "client": "remote",
        "authority": expected,
        "problem": None,
    }


def test_local_target_without_ssh_authority_stays_enabled_and_reports_the_reason() -> None:
    from spec_dock.runtime.domain.vscode import VsCodeSettings, vscode_target

    assert vscode_target(VsCodeSettings(), client="local", dns=None, address=None) == {
        "enabled": True,
        "client": "local",
        "authority": None,
        "problem": "SSH の接続先が決まりません（ssh_host を設定するか Tailscale を動かしてください）",
    }


@pytest.mark.parametrize("problem", [None, "vscode.enabled must be true or false"])
def test_disabled_target_retains_its_problem_without_authority(problem: str | None) -> None:
    from spec_dock.runtime.domain.vscode import VsCodeSettings, vscode_target

    settings = VsCodeSettings(False, ssh_host="dev@ssh-alias", problem=problem)
    assert vscode_target(
        settings, client="remote", dns="host.example.ts.net", address="192.0.2.10", host="192.0.2.10"
    ) == {
        "enabled": False,
        "client": "remote",
        "authority": None,
        "problem": problem,
    }
