"""What the dashboard server serves: the repository list and each repository's reading (iss-00529 D-03).

The registry, the hidden marks and the dashboard settings (the user's `config.json` and each catalog's
`dashboard.json`, iss-00552 D-03) are re-read when their files change, so a new `canonical link` or a settings
edit applies without a restart (Epic R-01). Each repository keeps its last readable snapshot: an unreadable file (broken, or
caught mid-write) keeps showing it, marked unreadable (Epic D-12, F-04); a missing or unknown-version file does
not. Models are rebuilt per request because staleness and pull request certainty change with time.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import threading
from typing import TYPE_CHECKING, Literal

from spec_dock.runtime.application.dashboard_nesting import repository_nesting
from spec_dock.runtime.application.dashboard_progress import issues_in_progress, plan_signature
from spec_dock.runtime.domain.canonical_structure import parse_timestamp
from spec_dock.runtime.domain.dashboard_model import STALE_AFTER, build_model
from spec_dock.runtime.domain.dashboard_snapshot import structure_confirmed_at
from spec_dock.runtime.domain.dashboard_visibility import REPOSITORY_FILE, ConfigProblem, Visibility, resolve_config
from spec_dock.runtime.domain.orca_web import OrcaWebSettings
from spec_dock.runtime.domain.vscode import VsCodeSettings
from spec_dock.runtime.infra.canonical_registry import RegistryUnreadable, read_registry, registry_path
from spec_dock.runtime.infra.canonical_state import STATE_FILE, catalog_state_dir
from spec_dock.runtime.infra.dashboard_files import (
    DASHBOARD_DIRECTORY,
    REPOSITORIES_FILE,
    probe_path,
    read_snapshot_file,
    snapshot_path,
)
from spec_dock.runtime.infra.dashboard_store import hidden_repositories
from spec_dock.runtime.infra.github_structure import GithubRepository
from spec_dock.runtime.infra.user_config import (
    read_repository_dashboard,
    read_user_dashboard,
    read_user_orca_web,
    read_user_vscode,
    user_config_path,
)
from spec_dock.runtime.infra.worktree_signature import worktree_signature

if TYPE_CHECKING:
    from collections.abc import Callable

    from spec_dock.runtime.domain.canonical_sync_state import RegistryEntry
    from spec_dock.runtime.domain.dashboard_model import DashboardModel
    from spec_dock.runtime.domain.dashboard_snapshot import ParsedSnapshot
    from spec_dock.runtime.domain.dashboard_visibility import UserDashboard

ReadStatus = Literal["ok", "unreadable", "missing", "unsupported"]
Lookup = Literal["visible", "hidden", "unknown"]
Problem = Literal["ambiguous"]
_Signature = tuple[int, int] | None
_ListingSignature = tuple[_Signature, _Signature, _Signature, tuple[_Signature, ...]]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _signature(path: Path) -> _Signature:
    try:
        info = path.stat()
    except OSError:
        return None
    return (info.st_mtime_ns, info.st_size)


@dataclass(frozen=True)
class SiteRepository:
    """A served repository; `catalog` is None when two clones are registered (`problem` ambiguous)."""

    repository: GithubRepository
    catalog: Path | None
    catalogs: tuple[str, ...]
    problem: Problem | None = None
    checkout: Path | None = None  # the registry's main checkout: where the repository's CUE types live (iss-00535)

    @property
    def key(self) -> str:
        return self.repository.key


@dataclass(frozen=True)
class RegistryRow:
    repository: str | None
    catalog: str
    main_checkout: str
    hidden: bool
    served: bool
    problem: str | None
    visibility: Visibility | None = None  # None for a row whose repository is unknown


@dataclass(frozen=True)
class RepositoryView:
    """One repository's reading: `parsed` is the current or the last readable snapshot (status unreadable)."""

    repository: SiteRepository
    status: ReadStatus
    parsed: ParsedSnapshot | None
    detail: str | None
    model: DashboardModel | None
    revision: str


@dataclass
class _Cache:
    signature: tuple[_Signature, _Signature] = (None, None)  # snapshot.json, probe.json
    status: ReadStatus = "missing"
    detail: str | None = None
    current: ParsedSnapshot | None = None
    last_good: ParsedSnapshot | None = None
    probe: tuple[str | None, bool] = (None, False)  # probe.json: checked_at, recorded an error
    read: bool = False


@dataclass
class _Listing:
    signature: _ListingSignature | None = None
    entries: tuple[RegistryEntry, ...] = ()
    hidden: frozenset[str] = frozenset()  # the marks as read (every served key while never readable)
    registry_error: str | None = None
    marks_unreadable: bool = False
    marks_read: bool = False
    served: dict[str, SiteRepository] = field(default_factory=dict)
    user: UserDashboard | None = None
    visibility: dict[str, Visibility] = field(default_factory=dict)
    problems: tuple[ConfigProblem, ...] = ()
    orca_web: OrcaWebSettings = field(default_factory=OrcaWebSettings)
    vscode: VsCodeSettings = field(default_factory=VsCodeSettings)
    nesting: dict[str, str | None] = field(default_factory=dict)  # each listed repository's parent (iss-00613)


def _resolved(path: str) -> str | None:
    """The resolved path of an absolute registry path; None for one that is not absolute (F-05)."""
    return os.path.realpath(path) if path and Path(path).is_absolute() else None


def _listing_nesting(served: dict[str, SiteRepository], visibility: dict[str, Visibility]) -> dict[str, str | None]:
    """Resolve the paths once per listing read and nest the listed repositories (iss-00613 D-02)."""
    shown = [
        (key, _resolved(str(served[key].checkout)) if served[key].checkout is not None else None)
        for key in sorted(served)
        if not visibility[key].hidden
    ]
    return repository_nesting(shown)


class DashboardSite:
    def __init__(
        self, state_root: Path, *, now: Callable[[], datetime] = _utc_now, user_config: Path | None = None
    ) -> None:
        self.state_root = state_root
        self.now = now
        self.user_config = user_config if user_config is not None else user_config_path()
        self._lock = threading.Lock()
        self._listing = _Listing()
        self._caches: dict[str, _Cache] = {}
        # Imported here: dashboard_todos reaches todo_aggregate and todo_list, which import this module.
        from spec_dock.runtime.application.dashboard_todos import DashboardTodos

        self.todos = DashboardTodos(self.registry_entries, now=lambda: self.now())  # iss-00554 D-02

    # --- Listing ----------------------------------------------------------------------------------------------

    def _file_signatures(self) -> tuple[_Signature, _Signature, _Signature]:
        marks = self.state_root / DASHBOARD_DIRECTORY / REPOSITORIES_FILE
        return (_signature(registry_path(self.state_root)), _signature(marks), _signature(self.user_config))

    @staticmethod
    def _settings_signatures(entries: tuple[RegistryEntry, ...]) -> tuple[_Signature, ...]:
        return tuple(_signature(Path(entry.catalog) / REPOSITORY_FILE) for entry in entries)

    def _refresh_listing(self) -> _Listing:
        # Every signature is taken before its file is read: a write during the read then leaves a signature
        # that differs from the file and the next request reads again (a later one would keep stale contents).
        listing = self._listing
        files = self._file_signatures()
        if listing.signature is not None and listing.signature == (*files, self._settings_signatures(listing.entries)):
            return listing
        entries = listing.entries
        error: str | None = None
        try:
            entries = read_registry(self.state_root).catalogs
        except RegistryUnreadable as failure:
            error = failure.reason  # keep the last readable registry (F-07)
        read = hidden_repositories(self.state_root)
        groups: dict[str, list[RegistryEntry]] = {}
        for entry in entries:
            repository = _parse(entry.repository)
            if repository is not None:
                groups.setdefault(repository.key, []).append(entry)
        served: dict[str, SiteRepository] = {}
        for key, items in groups.items():
            repository = GithubRepository.parse(key)
            if len(items) == 1:
                served[key] = SiteRepository(
                    repository, Path(items[0].catalog), (items[0].catalog,), checkout=Path(items[0].main_checkout)
                )
            else:
                served[key] = SiteRepository(repository, None, tuple(item.catalog for item in items), "ambiguous")
        # Unreadable marks never unhide (fail closed): keep the last readable marks, and before any readable
        # read hide every repository until `dashboard hide`/`show` can be used again.
        if read is not None:
            hidden, marks_read = read, True
        elif listing.marks_read:
            hidden, marks_read = listing.hidden, True
        else:
            hidden, marks_read = frozenset(served), False
        settings = self._settings_signatures(entries)
        user = read_user_dashboard(self.user_config)
        orca_web = read_user_orca_web(self.user_config)
        vscode = read_user_vscode(self.user_config)
        visibility: dict[str, Visibility] = {}
        problems: list[ConfigProblem] = []
        for key, items in groups.items():
            layers = [read_repository_dashboard(Path(item.catalog)) for item in items]
            config = resolve_config(user, layers, key)
            visibility[key] = Visibility(key in hidden, config)
            problems.extend(problem for problem in config.problems if problem not in problems)
        if user.state == "invalid" and not groups:
            problems.extend(resolve_config(user, (), "").problems)
        if orca_web.section_problem:
            problems.append(ConfigProblem("user", str(self.user_config), orca_web.problem or ""))
        if vscode.section_problem:
            problems.append(ConfigProblem("user", str(self.user_config), vscode.problem or ""))
        problems.sort(key=lambda problem: (problem.layer != "user", problem.path))
        self._listing = _Listing(
            (*files, settings),
            entries,
            hidden,
            error,
            read is None,
            marks_read,
            served,
            user,
            visibility,
            tuple(problems),
            orca_web,
            vscode,
            _listing_nesting(served, visibility),
        )
        return self._listing

    def repositories(self) -> tuple[SiteRepository, ...]:
        """The visible (registered, known, not hidden) repositories, by key."""
        with self._lock:
            listing = self._refresh_listing()
            return tuple(listing.served[key] for key in sorted(listing.served) if not listing.visibility[key].hidden)

    def nested_repositories(self) -> tuple[tuple[SiteRepository, str | None], ...]:
        """The visible repositories, by key, each with its parent's key (or None) from the same listing read."""
        with self._lock:
            listing = self._refresh_listing()
            keys = [key for key in sorted(listing.served) if not listing.visibility[key].hidden]
            return tuple((listing.served[key], listing.nesting.get(key)) for key in keys)

    def listing(self) -> tuple[tuple[tuple[SiteRepository, str | None], ...], int | None]:
        """`nested_repositories` and, from the same read, how many known keys are hidden (None while unknown)."""
        with self._lock:
            listing = self._refresh_listing()
            keys = [key for key in sorted(listing.served) if not listing.visibility[key].hidden]
            nested = tuple((listing.served[key], listing.nesting.get(key)) for key in keys)
            count = None if listing.marks_unreadable else len(listing.served) - len(keys)
            return nested, count

    def unknown_count(self) -> int:
        with self._lock:
            return sum(1 for entry in self._refresh_listing().entries if _parse(entry.repository) is None)

    def marks_unreadable(self) -> bool:
        with self._lock:
            return self._refresh_listing().marks_unreadable

    def registry_entries(self) -> tuple[RegistryEntry, ...]:
        """The last readable registry rows (the human tasks choose their catalogs from these, iss-00554 D-02)."""
        with self._lock:
            return self._refresh_listing().entries

    def listing_signature(self) -> object:
        with self._lock:
            listing = self._refresh_listing()
            hidden = sorted(key for key, visibility in listing.visibility.items() if visibility.hidden)
            return (listing.signature, tuple(sorted(listing.hidden)), tuple(hidden))

    def orca_web(self) -> OrcaWebSettings:
        with self._lock:
            return self._refresh_listing().orca_web

    def vscode(self) -> VsCodeSettings:
        with self._lock:
            return self._refresh_listing().vscode

    def config_problems(self) -> tuple[ConfigProblem, ...]:
        """The unreadable settings layers and disagreeing clones, the user's file first."""
        with self._lock:
            return self._refresh_listing().problems

    def visibility(self, key: str, fallback_catalog: Path | None = None) -> Visibility:
        """One repository's answer; an unregistered one reads `fallback_catalog` as its repository layer."""
        with self._lock:
            listing = self._refresh_listing()
        found = listing.visibility.get(key)
        if found is not None:
            return found
        mark = key in listing.hidden or not listing.marks_read  # marks never readable hide (fail closed)
        layers = [read_repository_dashboard(fallback_catalog)] if fallback_catalog is not None else []
        user = listing.user if listing.user is not None else read_user_dashboard(self.user_config)
        return Visibility(mark, resolve_config(user, layers, key))

    def registry_error(self) -> str | None:
        with self._lock:
            return self._refresh_listing().registry_error

    def rows(self) -> tuple[RegistryRow, ...]:
        """Every registry row with its visibility, for `dashboard list`."""
        with self._lock:
            listing = self._refresh_listing()
        rows: list[RegistryRow] = []
        for entry in listing.entries:
            repository = _parse(entry.repository)
            if repository is None:
                rows.append(RegistryRow(None, entry.catalog, entry.main_checkout, False, False, "repository_unknown"))
                continue
            site = listing.served[repository.key]
            visibility = listing.visibility[repository.key]
            hidden = visibility.hidden
            rows.append(
                RegistryRow(
                    repository.key, entry.catalog, entry.main_checkout, hidden, not hidden, site.problem, visibility
                )
            )
        return tuple(rows)

    def lookup(self, host: str, owner: str, name: str) -> tuple[Lookup, SiteRepository | None]:
        try:
            key = GithubRepository(owner, name, host).key
        except ValueError:
            return "unknown", None
        with self._lock:
            listing = self._refresh_listing()
            site = listing.served.get(key)
            if site is None:
                return "unknown", None
            return ("hidden" if listing.visibility[key].hidden else "visible"), site

    # --- One repository --------------------------------------------------------------------------------------

    def view(self, site: SiteRepository) -> RepositoryView:
        """Read (or reuse) the snapshot and build the model; exceptions stay in the caller's response."""
        path = snapshot_path(self.state_root, site.repository)
        with self._lock:
            cache = self._caches.setdefault(site.key, _Cache())
            signature = (_signature(path), _signature(probe_path(self.state_root, site.repository)))
            if not cache.read or signature != cache.signature:
                read = read_snapshot_file(self.state_root, site.repository)
                cache.signature, cache.status, cache.detail, cache.read = signature, read.status, read.detail, True
                cache.current = read.parsed
                if read.status == "ok":
                    cache.probe = (read.probe_checked_at, read.probe_failed)
                if read.status == "ok":
                    cache.last_good = read.parsed
            status, detail = cache.status, cache.detail
            parsed = cache.current if status == "ok" else cache.last_good if status == "unreadable" else None
        now = self.now()
        model = (
            build_model(
                parsed.snapshot,
                now=now,
                confirmed_at=structure_confirmed_at(parsed.snapshot.fetched_at, *cache.probe, now),
            )
            if parsed is not None
            else None
        )
        return RepositoryView(site, status, parsed, detail, model, self._revision(site, signature, status, model, now))

    def _revision(
        self,
        site: SiteRepository,
        signature: tuple[_Signature, _Signature],
        status: ReadStatus,
        model: DashboardModel | None,
        now: datetime,
    ) -> str:
        catalog_state = (
            _signature(catalog_state_dir(self.state_root, str(site.catalog)) / STATE_FILE) if site.catalog else None
        )
        age = now - parse_timestamp(model.fetched_at) if model is not None else None
        stale = age is not None and age > STALE_AFTER
        # While stale, a 10-minute step makes the screens reload the notice text ("N時間前から…").
        step = int(age.total_seconds() // 600) if stale and age is not None else None
        parts = (
            signature,
            catalog_state,
            status,
            stale,
            step,
            model.pull_request_status if model is not None else None,
            site.problem,
            worktree_signature(site.checkout),
            self.todos.signature(site),  # CLI-written tasks reach the 5-second refresh (iss-00554 R-07)
            plan_signature(site.catalog, issues_in_progress(model)),  # a rewritten plan too (iss-00574 D-08)
        )
        return hashlib.sha256(repr(parts).encode()).hexdigest()[:16]


def _parse(value: str | None) -> GithubRepository | None:
    if value is None:
        return None
    try:
        return GithubRepository.parse(value)
    except ValueError:
        return None


def read_visibility(state_root: Path, repository: GithubRepository, fallback_catalog: Path | None = None) -> Visibility:
    """What a server started now would decide for `repository` (iss-00552 D-02): the summary and `todo list` use it."""
    return DashboardSite(state_root).visibility(repository.key, fallback_catalog)
