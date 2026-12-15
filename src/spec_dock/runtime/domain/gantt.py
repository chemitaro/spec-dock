"""Repository-wide work and completion stages for one dashboard observation."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, NamedTuple

from spec_dock.runtime.domain import canonical_structure as cs
from spec_dock.runtime.domain.lifecycle import observe_github_state

if TYPE_CHECKING:
    from collections.abc import Mapping

    from spec_dock.runtime.domain.canonical_readiness import ScopeReadiness
    from spec_dock.runtime.domain.dashboard_model import DashboardModel, DashboardState, ScopeModel, ScopeReason

Span = Literal["all", "now", "next"]


@dataclass(frozen=True)
class Edge:
    source: int
    target: int
    declared_by: int
    inherited: bool
    boundary: str


@dataclass(frozen=True)
class Diagnostic:
    code: str
    cause: int


class Counts(NamedTuple):
    open: int
    completed: int
    not_planned: int
    unknown: int


@dataclass(frozen=True)
class Summary:
    counts: Counts
    min_stage: int | None
    max_stage: int | None
    unplaced: int
    closing: bool
    empty: bool


@dataclass(frozen=True)
class Node:
    number: int
    id: str | None
    kind: str
    title: str
    parent: int | None
    stage: int | None
    diagnostics: tuple[Diagnostic, ...]
    lifecycle: str
    state: DashboardState | None = None
    reason: ScopeReason | None = None
    readiness: ScopeReadiness | None = None
    keep_visible: bool = False
    cleanup_codes: tuple[str, ...] = ()
    summary: Summary | None = None


@dataclass(frozen=True)
class Focus:
    number: int
    direct: tuple[int, ...]
    indirect: tuple[int, ...]
    children_of_prerequisites: tuple[int, ...]


@dataclass(frozen=True)
class Gantt:
    range: Span
    nodes: tuple[Node, ...]
    edges: tuple[Edge, ...]
    focus: tuple[Focus, ...]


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


def _cycles(numbers: set[int], following: dict[int, set[int]]) -> set[int]:
    """Kosaraju's two passes, using explicit stacks even for long chains."""
    reverse: dict[int, set[int]] = defaultdict(set)
    for source, targets in following.items():
        for target in targets:
            reverse[target].add(source)
    order = []
    seen = set()
    for root in numbers:
        stack = [(root, False)]
        while stack:
            n, finished = stack.pop()
            if finished:
                order.append(n)
            elif n not in seen:
                seen.add(n)
                stack.append((n, True))
                stack.extend((v, False) for v in following[n] if v not in seen)
    cyclic = set()
    while order:
        root = order.pop()
        if root not in seen:
            continue
        component = set()
        pending = [root]
        while pending:
            n = pending.pop()
            if n in seen:
                seen.remove(n)
                component.add(n)
                pending.extend(reverse[n])
        if len(component) > 1 or root in following[root]:
            cyclic.update(component)
    return cyclic


def _propagate(numbers: set[int], links: set[tuple[int, int]], problems: dict[int, set[Diagnostic]]) -> None:
    following: dict[int, set[int]] = defaultdict(set)
    for u, v in links:
        following[u].add(v)
    for n in _cycles(numbers, following):
        problems[n].add(Diagnostic("DEPENDENCY_CYCLE", n))
    queue = deque((n, d) for n in numbers for d in problems[n])
    while queue:
        u, d = queue.popleft()
        for v in following[u]:
            if d not in problems[v]:
                problems[v].add(d)
                queue.append((v, d))


def _parents(
    rows: dict[int, ScopeModel], issues: Mapping[int, cs.ScopeNode], problems: dict[int, set[Diagnostic]]
) -> dict[int, int]:
    """Only valid direct links. Kinds strictly decrease in depth toward each root."""
    parents = {}
    for n, row in rows.items():
        expected = cs.PARENT_KINDS[row.kind]
        parent = issues[n].parent
        if Diagnostic(cs.PARENT_FOREIGN_REPOSITORY, n) in problems[n]:
            continue
        if parent is None:
            if expected is not None:
                problems[n].add(Diagnostic(cs.PARENT_MISSING, n))
        elif parent not in rows or rows[parent].kind != expected:
            problems[n].add(Diagnostic(cs.PARENT_INVALID, n))
        else:
            parents[n] = parent
    return parents


def _dependencies(
    model: DashboardModel, rows: dict[int, ScopeModel], parents: dict[int, int], problems: dict[int, set[Diagnostic]]
) -> tuple[list[Edge], dict[int, tuple[str, str, str]]]:
    issues = model.snapshot.issues
    chains = {}
    for n in rows:
        chain = [n]
        while chain[-1] in parents:
            chain.append(parents[chain[-1]])
        chains[n] = chain
    declared: dict[int, set[int]] = defaultdict(set)
    for n, chain in chains.items():
        for u in issues[n].blocked_by:
            if u in chain or n in chains.get(u, []):
                problems[n].add(Diagnostic(cs.DEPENDENCY_INVALID, n))
            else:
                declared[n].add(u)
    boundaries: dict[int, tuple[str, str, str]] = {}
    unknown = {
        n
        for n, chain in chains.items()
        if rows[chain[-1]].kind != "initiative" or any(d.code.startswith("PARENT_") for k in chain for d in problems[k])
    }
    edges = []
    for n, chain in chains.items():
        seen = set()
        for owner in chain:
            if owner != n:
                problems[n].update(
                    d
                    for d in problems[owner]
                    if d.cause == owner
                    and (
                        d.code.startswith("PARENT_")
                        or d.code in (cs.DEPENDENCY_INVALID, cs.DEPENDENCY_FOREIGN_REPOSITORY)
                    )
                )
            for u in declared[owner]:
                if u in seen:
                    continue
                seen.add(u)
                if u not in rows:
                    external = model.snapshot.external.get(u)
                    if u not in issues and external:
                        boundary = "external"
                        boundaries[u] = (boundary, external.title, external.state)
                    else:
                        boundary = "missing"
                        boundaries[u] = (boundary, "", "unknown")
                        if not problems[u]:
                            problems[u].add(Diagnostic("DEPENDENCY_NOT_IN_SNAPSHOT", u))
                elif u in unknown or n in unknown:
                    boundary = "unknown"
                elif chains[u][-1] != chain[-1]:
                    boundary = "other_initiative"
                elif len(chain) > 1 and len(chains[u]) > 1 and chains[u][-2] == chain[-2]:
                    boundary = "same_epic"
                else:
                    boundary = "other_epic"
                edges.append(Edge(u, n, owner, owner != n, boundary))
    return edges, boundaries


def _summary(
    n: int, children: dict[int, list[int]], states: dict[int, str], visible: set[int], stages: dict[int, int]
) -> Summary:
    direct = [states[c] for c in children[n]]
    counts = Counts(
        direct.count("open"), direct.count("completed"), direct.count("not-planned"), direct.count("unknown")
    )
    descendants = list(children[n])
    for child in children[n]:
        descendants.extend(children[child])
    closing = (
        states[n] == "open"
        and bool(descendants)
        and all(states[c] in ("completed", "not-planned") for c in descendants)
    )
    placed = [stages[c] for c in descendants if c in stages]
    unplaced = sum(c in visible and c not in stages for c in descendants)
    return Summary(counts, min(placed, default=None), max(placed, default=None), unplaced, closing, not direct)


def _visible(model: DashboardModel, span: Span, cleanup: dict[str, set[str]]) -> set[int]:
    rows = model.scopes
    if span == "all":
        return {s.number for s in rows.values()}
    # Match the dashboard's nesting even where a link cannot certify completion.
    parents = {key: p for key, row in rows.items() if (p := row.parent_id) is not None and p != key and p in rows}
    if span == "now":
        seeds = {
            key
            for key, row in rows.items()
            if row.open
            or (key in parents and rows[parents[key]].open and "all_descendants_closed" not in cleanup[parents[key]])
        }
    else:
        frames = set(parents.values())
        seeds = {key for key, row in rows.items() if row.open and key not in frames and not cleanup[key]}
    visible = set()
    for key in seeds:
        while key not in visible:
            visible.add(key)
            if key not in parents:
                break
            key = parents[key]
    return {rows[key].number for key in visible}


def _focus(visible: set[int], edges: list[Edge], completion: dict[int, int]) -> tuple[Focus, ...]:
    incoming: dict[int, set[int]] = defaultdict(set)
    children: dict[int, set[int]] = defaultdict(set)
    for edge in edges:
        incoming[edge.target].add(edge.source)
    for child, parent in completion.items():
        children[parent].add(child)
    result = []
    for n in sorted(visible):
        seen: set[int] = {n}
        pending = [n]
        explained: set[int] = set()
        while pending:
            current = pending.pop()
            explained.update(children[current])
            for u in incoming[current] | children[current]:
                if u not in seen:
                    seen.add(u)
                    pending.append(u)
        seen.remove(n)
        explained.discard(n)
        direct = incoming[n]
        result.append(Focus(n, tuple(sorted(direct)), tuple(sorted(seen - direct)), tuple(sorted(explained))))
    return tuple(result)


def build_gantt(model: DashboardModel, span: Span) -> Gantt:
    """Diagnose the full observation before filtering and numbering the requested range.

    Edges point from prerequisite to waiter. Child-to-parent completion links are
    encoded separately by Node.parent and never contribute to direct counts.
    """
    rows = {s.number: s for s in model.scopes.values()}
    issues = model.snapshot.issues
    problems: dict[int, set[Diagnostic]] = defaultdict(set)
    for anomaly in model.snapshot.anomalies:
        problems[anomaly.number].add(Diagnostic(anomaly.code, anomaly.number))
    parents = _parents(rows, issues, problems)
    edges, boundaries = _dependencies(model, rows, parents, problems)
    links = {(e.source, e.target) for e in edges} | set(parents.items())
    _propagate(set(rows) | set(boundaries), links, problems)
    cleanup: dict[str, set[str]] = defaultdict(set)
    for candidate in model.cleanup:
        cleanup[candidate.scope_id].add(candidate.code)
    visible = _visible(model, span, cleanup)
    edges = [e for e in edges if e.target in visible and (e.source in visible or e.source in boundaries)]
    if span == "next":
        edges = [
            e
            for e in edges
            if rows[e.target].open
            and (rows[e.source].open if e.source in rows else boundaries[e.source][2] != "closed")
        ]
    included = visible | {e.source for e in edges}
    completion = {child: p for child, p in parents.items() if child in visible and p in visible}
    links = {(e.source, e.target) for e in edges} | set(completion.items())
    known = {n for n in visible if not problems[n]}
    stages = _stages(known, {(u, v) for u, v in links if u in known and v in known})
    children: dict[int, list[int]] = defaultdict(list)
    for child, parent in parents.items():
        children[parent].append(child)
    states: dict[int, str] = {n: observe_github_state(issues[n].state, issues[n].state_reason) for n in rows}
    nodes = []
    for n in sorted(included):
        diagnostics = tuple(sorted(problems[n], key=lambda d: (d.code, d.cause)))
        if n in boundaries:
            kind, title, state = boundaries[n]
            nodes.append(Node(n, None, kind, title, None, None, diagnostics, state))
        else:
            row = rows[n]
            summary = _summary(n, children, states, visible, stages) if row.kind != "issue" else None
            nodes.append(
                Node(
                    n,
                    row.id,
                    row.kind,
                    row.title,
                    completion.get(n),
                    stages.get(n),
                    diagnostics,
                    states[n],
                    row.state,
                    row.reason,
                    row.readiness,
                    row.keep_visible,
                    tuple(sorted(cleanup[row.id])),
                    summary,
                )
            )
    return Gantt(
        span, tuple(nodes), tuple(sorted(edges, key=lambda e: (e.source, e.target))), _focus(visible, edges, completion)
    )
