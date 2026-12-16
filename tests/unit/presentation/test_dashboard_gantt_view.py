"""Exercise the shipped screen with paired documents and the shell's DOM substitute."""

import json
import subprocess

from spec_dock.runtime.application.dashboard_site import RepositoryView, SiteRepository
from spec_dock.runtime.domain.dashboard_model import build_model
from spec_dock.runtime.domain.gantt import Span, build_gantt
from spec_dock.runtime.infra.github_structure import GithubRepository
from spec_dock.runtime.presentation import dashboard_api
from tests.support.dashboard import NOW, closed, node, snapshot
from tests.support.dashboard_gantt import (
    band_observation,
    graph_next,
    graph_parents,
    large_observation,
    progress_observation,
    sibling_observation,
)
from tests.unit.application.test_dashboard_http import _cycle_structure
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
    examples = {
        k: documents(f())
        for k, f in (
            ("band", band_observation),
            ("large", large_observation),
            ("progress", progress_observation),
            ("next", graph_next),
            ("parents", graph_parents),
            ("siblings", sibling_observation),
        )
    }
    examples["counts"] = documents(
        snapshot(
            node(1, "initiative"),
            node(2, "epic", parent=1),
            node(3, "issue", parent=2, in_progress=True, title="<img>"),
            closed(4, "issue", parent=2),
            closed(5, "issue", parent=2, reason="not_planned"),
            node(6, "issue", parent=2, state="closed"),
            node(7, "issue", parent=2, state="closed"),
        )
    )
    examples["join"] = documents(
        snapshot(
            node(1, "initiative"),
            node(2, "epic", parent=1),
            node(3, "issue", parent=2),
            node(4, "issue", parent=2, blocked_by=(3,)),
            node(5, "issue", parent=2, blocked_by=(3,)),
            node(6, "issue", parent=2, blocked_by=(4, 5)),
            node(7, "issue", parent=2, blocked_by=(6,)),
        )
    )
    examples["successor"] = documents(
        snapshot(
            node(1, "initiative"),
            node(2, "epic", parent=1),
            node(3, "issue", parent=2),
            node(4, "issue", parent=6, blocked_by=(1,)),
            node(5, "epic", parent=7),
            node(6, "epic", parent=7),
            node(7, "initiative"),
            node(8, "issue"),
        )
    )
    examples["cycle"] = documents(_cycle_structure())
    examples["pair"] = documents(_cycle_structure(inherited=False))
    examples["parallel"] = documents(
        snapshot(
            node(1, "initiative"),
            node(2, "epic", parent=1),
            node(3, "issue", parent=2),
            closed(4, "issue", parent=2),
            node(7, "issue", parent=2, blocked_by=(3,)),
            node(5, "epic", parent=1, blocked_by=(3,)),
            node(6, "issue", parent=5, blocked_by=(4,)),
        )
    )
    examples["fold"] = documents(
        snapshot(
            node(1, "initiative"),
            node(2, "epic", parent=1),
            node(3, "issue", parent=2),
            closed(4, "issue", parent=2),
            node(5, "epic", parent=1),
            node(6, "issue", parent=5, blocked_by=(3, 4)),
            node(7, "issue", parent=5, blocked_by=(6,)),
        )
    )
    subprocess.run(
        ["node", str(ROOT / "tests/js/dashboard_gantt.mjs"), str(ASSETS)],
        input=json.dumps(examples),
        text=True,
        check=True,
        timeout=60,
    )
