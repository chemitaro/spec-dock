"""Dependency cycle diagnostics for one observed repository."""

from __future__ import annotations

from typing import TYPE_CHECKING

from spec_dock.runtime.domain.canonical_structure import DEPENDENCY_CYCLE, wait_graph
from spec_dock.runtime.presentation.envelope import Diagnostic

if TYPE_CHECKING:
    from spec_dock.runtime.domain.canonical_structure import StructureSnapshot


def cycle_findings(snapshot: StructureSnapshot, *, stale: bool) -> tuple[Diagnostic, ...]:
    return tuple(
        Diagnostic(
            DEPENDENCY_CYCLE,
            "Dependency cycle (from waits for to): " + ", ".join(f"#{n}" for n in cycle.members),
            {
                "repository": snapshot.repository,
                "fetched_at": snapshot.fetched_at,
                "stale": stale,
                "members": list(cycle.members),
                "edges": [
                    {"from": edge.source, "to": edge.target, "kind": edge.kind, "declared_by": edge.declared_by}
                    for edge in cycle.edges
                ],
            },
        )
        for cycle in wait_graph(snapshot).cycles
    )
