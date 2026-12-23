"""The board and the timeline of several repositories: the same columns and one order of time, a repository's name on
each card and event, and a repository that cannot be read told once by its name."""

from __future__ import annotations

from datetime import timedelta
import json
import subprocess
from typing import TYPE_CHECKING, Any

import pytest

from spec_dock.runtime.application.dashboard_site import RepositoryView, SiteRepository
from spec_dock.runtime.domain.dashboard_model import build_model
from spec_dock.runtime.infra.github_structure import GithubRepository
from spec_dock.runtime.presentation import dashboard_api
from tests.support.dashboard import NOW, node, snapshot
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT, _node

if TYPE_CHECKING:
    from pathlib import Path

REPOSITORIES = [f"github.com/o/{name}" for name in ("a", "b", "gone", "d", "e")]


def _document(repository: str, hours: int) -> dict[str, Any]:
    at = (NOW - timedelta(hours=hours)).isoformat()
    data = snapshot(
        node(1, "initiative", title=f"{repository[-1]} plan", created_at=at),
        node(2, "epic", parent=1, created_at=at),
        node(3, "issue", parent=2, created_at=at),
        node(4, "issue", parent=2, blocked_by=(3,), created_at=at),
    )
    site = SiteRepository(GithubRepository.parse(data.repository), None, ())
    view = RepositoryView(site, "ok", None, None, build_model(data, now=NOW), "r1")
    document = dashboard_api.structure_document(view, now=NOW, baseline=None, latest=None)
    old = json.dumps(data.repository)[1:-1]
    return json.loads(json.dumps(document).replace(old, repository))


def _draw(tmp_path: Path, view: str, query: str = "") -> dict[str, Any]:
    docs = {
        f"github.com/o/{name}": _document(f"github.com/o/{name}", hours)
        for name, hours in zip("abde", (2, 1, 4, 3), strict=True)
    }
    path = tmp_path / "request.json"
    path.write_text(json.dumps({"docs": docs, "repositories": REPOSITORIES, "view": view, "query": query}))
    harness = ROOT / "tests" / "js" / "dashboard_many_repositories.mjs"
    result = subprocess.run(
        [_node(), str(harness), str(ASSETS), str(path)], capture_output=True, text=True, timeout=60, check=False
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


@pytest.mark.parametrize("view", ["board", "timeline"])
def test_what_cannot_be_read_is_told_once_and_the_rest_is_drawn(tmp_path: Path, view: str) -> None:
    drawn = _draw(tmp_path, view)
    assert drawn["reads"] == 5 and drawn["most"] <= 3
    failed = [note for note in drawn["notes"] if "読めませんでした" in note]
    assert len(failed) == 1 and failed[0].startswith("gone：")
    assert not any("読み込んでいます" in note for note in drawn["notes"])


@pytest.mark.parametrize("query", ["", "group=1"])
def test_the_board_puts_every_repository_in_the_same_columns_with_its_name(tmp_path: Path, query: str) -> None:
    cards = _draw(tmp_path, "board", query)["cards"]
    # the same Scope IDs of four repositories are four cards, each with its own name and address
    issues = [card for card in cards if card[1] == "iss-00003"]
    assert sorted(card[0] for card in issues) == [f"github.com/o/{name}" for name in "abde"]
    for repository, scope, name, href in cards:
        assert name == repository.rsplit("/", 1)[1]
        assert href == f"/r/{repository}/scopes/{scope}"


def test_the_timeline_is_one_order_of_time(tmp_path: Path) -> None:
    drawn = _draw(tmp_path, "timeline")
    names = [name for name, _text in drawn["events"]]
    assert len(names) == 16
    assert list(dict.fromkeys(names)) == ["b", "a", "e", "d"]  # 1, 2, 3 and 4 hours ago
