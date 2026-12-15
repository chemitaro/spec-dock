"""Exercise the shipped screen with paired documents and the shell's DOM substitute."""

import json
import subprocess

from spec_dock.runtime.application.dashboard_site import RepositoryView, SiteRepository
from spec_dock.runtime.domain.dashboard_model import build_model
from spec_dock.runtime.domain.gantt import Span, build_gantt
from spec_dock.runtime.infra.github_structure import GithubRepository
from spec_dock.runtime.presentation import dashboard_api
from tests.support.dashboard import NOW
from tests.support.dashboard_gantt import band_observation
from tests.unit.presentation.test_dashboard_graph_js import ASSETS, ROOT


def documents(data):
    spans: tuple[Span, ...] = ("all", "now", "next")
    model = build_model(data, now=NOW)
    site = SiteRepository(GithubRepository.parse(data.repository), None, ())
    view = RepositoryView(site, "ok", None, None, model, "opaque")
    return {
        "structure": dashboard_api.structure_document(view, now=NOW, baseline=None, latest=None),
        **{span: dashboard_api.gantt_document(view, build_gantt(model, span), now=NOW) for span in spans},
    }


def test_dashboard_gantt_view():
    examples = {"band": documents(band_observation())}
    subprocess.run(
        ["node", str(ROOT / "tests/js/dashboard_gantt.mjs"), str(ASSETS)],
        input=json.dumps(examples),
        text=True,
        check=True,
        timeout=60,
    )
