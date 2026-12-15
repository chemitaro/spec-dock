"""The JSON seen by a Gantt client, before HTTP transport (iss-00758)."""

import json

import pytest

from spec_dock.runtime.application.dashboard_site import RepositoryView, SiteRepository
from spec_dock.runtime.domain.dashboard_model import build_model
from spec_dock.runtime.domain.gantt import build_gantt
from spec_dock.runtime.infra.github_structure import GithubRepository
from spec_dock.runtime.presentation import dashboard_api
from tests.support.dashboard import NOW
from tests.support.dashboard_gantt import GanttExamples


def _render(data):
    model = build_model(data, now=NOW)
    site = SiteRepository(GithubRepository.parse(data.repository), None, ())
    view = RepositoryView(site, "ok", None, None, model, "opaque")
    document = dashboard_api.gantt_document(view, build_gantt(model, "all"), now=NOW)
    result = json.loads(json.dumps(document))
    structure = dashboard_api.structure_document(view, now=NOW, baseline=None, latest=None)
    assert set(result) == {"schema", "repository", "revision", "snapshot", "notices", "gantt"}
    assert result["schema"] == "specdock.dashboard/v1"
    assert result["repository"] == data.repository
    assert result["revision"] == "opaque"
    for key in ("snapshot", "notices"):
        assert result[key] == structure[key]
    chart = result["gantt"]
    assert set(chart) == {"range", "nodes", "edges", "focus"}
    assert chart["range"] == "all"
    return chart


class TestGanttDocument(GanttExamples):
    @pytest.fixture
    def render(self):
        return _render
