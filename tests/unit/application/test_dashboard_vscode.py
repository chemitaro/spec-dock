"""Dashboard VS Code settings and repositories API (iss-00709)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from spec_dock.runtime.application.dashboard_http import DashboardHttp, Request
from spec_dock.runtime.application.dashboard_site import DashboardSite
from spec_dock.runtime.infra.user_config import read_user_todo_settings
from tests.support.dashboard_site import register

if TYPE_CHECKING:
    from pathlib import Path

REPOSITORY = "github.com/o/r"


def _write_config(path: Path, section: object) -> None:
    document = {
        "schema": "specdock.config/v1",
        "dashboard": {"visible": False, "repositories": {"o/r": {"visible": True}}},
        "todo": {"parent_limit": 42},
        "orca_web": {"port": 9001},
        "vscode": section,
    }
    replacement = path.with_suffix(".new")
    replacement.write_text(json.dumps(document), encoding="utf-8")
    replacement.replace(path)


def test_dashboard_settings_reload_and_isolate_a_bad_vscode_section(tmp_path: Path) -> None:
    state, config = tmp_path / "state", tmp_path / "spec-dock" / "config.json"
    config.parent.mkdir()
    register(state, REPOSITORY, tmp_path / "r" / "catalog")
    site = DashboardSite(state, user_config=config)
    assert site.vscode().enabled and site.vscode().ssh_host is None
    assert site.config_problems() == ()

    _write_config(config, {"enabled": 0})
    assert not site.vscode().enabled
    (problem,) = site.config_problems()
    assert (problem.layer, problem.path, problem.reason) == (
        "user",
        str(config),
        "vscode.enabled must be true or false",
    )
    assert [item.key for item in site.repositories()] == [REPOSITORY]
    assert site.visibility(REPOSITORY).config.source == "user"
    assert site.orca_web().enabled and site.orca_web().port == 9001
    assert read_user_todo_settings({"XDG_CONFIG_HOME": str(tmp_path)}).values == {"parent_limit": 42}

    _write_config(config, {"ssh_host": "dev@host"})
    assert site.vscode().enabled and site.vscode().ssh_host == "dev@host"
    assert site.config_problems() == ()


def test_dashboard_vscode_has_a_problem_for_an_unreadable_file(tmp_path: Path) -> None:
    config = tmp_path / "config.json"
    config.mkdir()
    site = DashboardSite(tmp_path / "state", user_config=config)
    assert not site.vscode().enabled and site.vscode().problem == "is a directory"
    (problem,) = site.config_problems()
    assert (problem.layer, problem.path, problem.reason) == ("user", str(config), "is a directory")


@pytest.mark.parametrize(
    ("host", "authority"),
    [
        ("127.0.0.1", "host.example.ts.net"),
        ("HOST.EXAMPLE.TS.NET", "host.example.ts.net"),
        ("192.0.2.10", "192.0.2.10"),
    ],
)
@pytest.mark.parametrize(
    ("peer", "client"),
    [(None, "remote"), ("127.0.0.1", "local"), ("::ffff:192.0.2.10", "local"), ("192.0.2.11", "remote")],
)
def test_dashboard_vscode_uses_peer_for_client_and_host_for_authority(
    tmp_path: Path, host: str, authority: str, peer: str | None, client: str
) -> None:
    http = _http(tmp_path, tailscale_address="192.0.2.10", tailscale_dns="host.example.ts.net")
    response = http.handle(
        Request(
            "GET",
            "/api/v1/repositories",
            headers={"host": f"{host}:47800", "x-forwarded-for": "127.0.0.1"},
            peer=peer,
        )
    )
    assert response.status == 200 and response.header("Cache-Control") == "no-store"
    assert json.loads(response.body)["server"]["vscode"] == {
        "enabled": True,
        "client": client,
        "authority": authority,
        "problem": None,
    }


def test_dashboard_vscode_applies_updated_settings_to_the_next_response(tmp_path: Path) -> None:
    http = _http(tmp_path, tailscale_address="192.0.2.10")
    request = Request("GET", "/api/v1/repositories", headers={"host": "127.0.0.1:47800"}, peer="192.0.2.11")
    first = json.loads(http.handle(request).body)["server"]["vscode"]
    assert first == {"enabled": True, "client": "remote", "authority": "192.0.2.10", "problem": None}

    _write_config(http.site.user_config, {"ssh_host": "dev@host"})
    override = json.loads(http.handle(request).body)["server"]["vscode"]
    assert override == {"enabled": True, "client": "remote", "authority": "dev@host", "problem": None}

    _write_config(http.site.user_config, {"enabled": False})
    disabled = json.loads(http.handle(request).body)["server"]["vscode"]
    assert disabled == {"enabled": False, "client": "remote", "authority": None, "problem": None}

    _write_config(http.site.user_config, {"ssh_host": "-dev@host"})
    invalid = json.loads(http.handle(request).body)["server"]["vscode"]
    assert invalid == {
        "enabled": False,
        "client": "remote",
        "authority": None,
        "problem": "vscode.ssh_host must be null or a valid [user@]host",
    }


def _http(path: Path, *, tailscale_address: str | None = None, tailscale_dns: str | None = None) -> DashboardHttp:
    return DashboardHttp(
        DashboardSite(path / "state", user_config=path / "config.json"),
        hosts=("127.0.0.1", "192.0.2.10", "host.example.ts.net"),
        port=47800,
        embed_hosts=("127.0.0.1",),
        local_url="http://127.0.0.1:47800/",
        version="0.5.1",
        started_at="2026-12-04T11:00:00Z",
        tailscale_address=tailscale_address,
        tailscale_dns=tailscale_dns,
    )
