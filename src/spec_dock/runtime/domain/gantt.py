"""Repository-wide work and completion stages for one dashboard observation."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from spec_dock.runtime.domain.dashboard_model import DashboardModel

Span = Literal["all", "now", "next"]


@dataclass(frozen=True)
class Edge:
    source: int
    target: int
    declared_by: int
    inherited: bool
    boundary: str


@dataclass(frozen=True)
class Node:
    number: int
    id: str | None
    kind: str
    title: str
    parent: int | None
    stage: int | None


@dataclass(frozen=True)
class Gantt:
    range: Span
    nodes: tuple[Node, ...]
    edges: tuple[Edge, ...]


def _stages(numbers: set[int], links: set[tuple[int, int]]) -> dict[int, int]:
    incoming = dict.fromkeys(numbers, 0)
    following: dict[int, list[int]] = defaultdict(list)
    for u, v in links:
        incoming[v] += 1
        following[u].append(v)
    ready = deque(n for n in numbers if not incoming[n])
    stages = dict.fromkeys(numbers, 1)
    while ready:
        u = ready.popleft()
        for v in following[u]:
            stages[v] = max(stages[v], stages[u] + 1)
            incoming[v] -= 1
            if not incoming[v]:
                ready.append(v)
    return stages


def build_gantt(model: DashboardModel, span: Span) -> Gantt:
    rows = {s.number: s for s in model.scopes.values()}
    issues = model.snapshot.issues
    parents = {n: p for n in rows if (p := issues[n].parent) is not None}
    chains = {}
    for n in rows:
        chain = [n]
        while chain[-1] in parents:
            chain.append(parents[chain[-1]])
        chains[n] = chain
    edges = []
    for n, chain in chains.items():
        seen = set()
        for owner in chain:
            for u in issues[owner].blocked_by:
                if u in seen:
                    continue
                seen.add(u)
                if chains[u][-1] != chain[-1]:
                    boundary = "other_initiative"
                elif len(chain) > 1 and len(chains[u]) > 1 and chains[u][-2] == chain[-2]:
                    boundary = "same_epic"
                else:
                    boundary = "other_epic"
                edges.append(Edge(u, n, owner, owner != n, boundary))
    stages = _stages(set(rows), {(e.source, e.target) for e in edges} | set(parents.items()))
    nodes = tuple(Node(n, rows[n].id, rows[n].kind, rows[n].title, parents.get(n), stages[n]) for n in sorted(rows))
    return Gantt(span, nodes, tuple(sorted(edges, key=lambda e: (e.source, e.target))))
