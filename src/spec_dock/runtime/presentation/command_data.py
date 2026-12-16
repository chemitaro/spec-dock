"""Shared typed CLI payloads without a dependency on command dispatch."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from spec_dock.runtime.presentation.envelope import Diagnostic


@dataclass(frozen=True)
class FamilyData:
    kind: str
    result: dict[str, object]


@dataclass(frozen=True)
class DiagnosticData:
    findings: tuple[Diagnostic, ...] = ()
    unverified: tuple[str, ...] = ()
    kind: str = "diagnostic"


@dataclass(frozen=True)
class CanonicalDiagnosticData(DiagnosticData):
    """`workspace doctor` in canonical mode: today's findings plus the `canonical status` items."""

    canonical: dict[str, object] | None = None


@dataclass(frozen=True)
class ActiveData:
    selection: dict[str, object]
    ancestors: tuple[str, ...]
    kind: str = "active"


@dataclass(frozen=True)
class CanonicalActiveData(ActiveData):
    """`active show` in canonical mode: the selected Scope's place and the structure snapshot time."""

    scope: dict[str, object] | None = None
    snapshot: dict[str, object] | None = None


@dataclass(frozen=True)
class SyncData:
    observed_at: str
    source: str
    complete: bool
    worktrees: tuple[dict[str, object], ...]
    scopes: tuple[dict[str, object], ...]
    counts: tuple[dict[str, object], ...]
    findings: tuple[Diagnostic, ...] = ()
    kind: str = "sync"


@dataclass(frozen=True)
class CanonicalSyncData(SyncData):
    """`workspace sync` in canonical mode; source is `snapshot` or `github`."""

    snapshot: dict[str, object] | None = None


@dataclass(frozen=True)
class CanonicalStatusData:
    """One object per `canonical status` item; each carries status and next_step (Epic design ch. 3)."""

    catalog: dict[str, object]
    link: dict[str, object]
    exclude: dict[str, object]
    access: dict[str, object]
    tools: dict[str, object]
    sync: dict[str, object]
    changes: dict[str, object]
    format: dict[str, object]
    git: dict[str, object]
    snapshot: dict[str, object]
    structure: dict[str, object]
    kind: str = "canonical-status"


@dataclass(frozen=True)
class CanonicalCycleData:
    """`canonical sync`: one object per catalog and per repository of step 7 (Epic design ch. 12)."""

    catalogs: list[dict[str, object]]
    repositories: list[dict[str, object]]
    kind: str = "canonical-sync"


@dataclass(frozen=True)
class PauseData:
    scope_id: str
    kind: str = "work-pause"
