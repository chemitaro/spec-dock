"""Dashboard VS Code settings and repositories API (iss-00709)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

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
