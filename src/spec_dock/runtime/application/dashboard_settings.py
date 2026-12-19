"""The settings screen's repository table and its one write (iss-00821 D-01〜D-04).

The table is read fresh for every request (never the server's cached listing): the registry, the dashboard
settings and the hidden marks. A write changes only the same mark as `spec-dock dashboard hide`/`show`, under
the CLI's lock, after reading all three again and comparing the row's revision.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from typing import TYPE_CHECKING, Final

from spec_dock.runtime.application.dashboard_site import DashboardSite
from spec_dock.runtime.infra.dashboard_store import DashboardStateUnreadable, read_marks, update_mark_checked
from spec_dock.runtime.infra.github_structure import GithubRepository

if TYPE_CHECKING:
    from collections.abc import Mapping
    from datetime import datetime
    from pathlib import Path

    from spec_dock.runtime.application.dashboard_site import RegistryRow

SETTINGS_PATH: Final = "/api/v1/settings/repositories"
_REVISION: Final = re.compile(r"[0-9a-f]{64}")


class SettingsFailure(Exception):
    def __init__(self, status: int, code: str) -> None:
        super().__init__(code)
        self.status = status
        self.code = code


@dataclass(frozen=True)
class SettingsRow:
    repository: str | None
    hidden: bool
    mark: bool
    locked: bool
    reason: str | None
    revision: str | None
    config_hidden: bool = False

    def to_json(self) -> dict[str, object]:
        return {
            "repository": self.repository,
            "hidden": self.hidden,
            "mark": self.mark,
            "locked": self.locked,
            "reason": self.reason,
            "revision": self.revision,
        }


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def settings_input(body: bytes) -> tuple[str, bool, str] | None:
    """(repository, hidden, revision) from a strict UTF-8 JSON object with exactly these fields; None otherwise."""
    try:
        data = json.loads(body.decode("utf-8"), object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or data.keys() != {"repository", "hidden", "revision"}:
        return None
    repository, hidden, revision = data["repository"], data["hidden"], data["revision"]
    if not isinstance(repository, str) or type(hidden) is not bool or not isinstance(revision, str):
        return None
    if not repository.isascii() or not _REVISION.fullmatch(revision) or repository.count("/") != 2:
        return None
    try:
        if GithubRepository.parse(repository).key != repository:
            return None
    except ValueError:
        return None
    return repository, hidden, revision


def observe(state_root: Path, user_config: Path, marks: Mapping[str, object]) -> list[SettingsRow]:
    """The table from a fresh read of the registry and the settings, with `marks` read by the caller."""
    site = DashboardSite(state_root, user_config=user_config)
    if site.registry_error() is not None:
        raise SettingsFailure(503, "SETTINGS_UNREADABLE")
    groups: dict[str, list[tuple[str, str]]] = {}
    known: dict[str, RegistryRow] = {}
    unknown = 0
    for row in site.rows():
        if row.repository is None:
            unknown += 1
            continue
        groups.setdefault(row.repository, []).append((row.catalog, row.main_checkout))
        known[row.repository] = row
    rows: list[SettingsRow] = []
    for key, entries in groups.items():
        found = known[key]
        if found.visibility is None:
            continue
        config = found.visibility.config
        ambiguous = found.problem == "ambiguous"
        mark = key in marks
        reason = (
            "ambiguous"
            if ambiguous
            else "config_invalid"
            if config.source == "invalid"
            else "config_hidden"
            if not config.visible
            else None
        )
        facts = [
            key,
            sorted(entries),
            ambiguous,
            config.visible,
            config.source,
            [problem.to_json() for problem in config.problems],
            marks.get(key),
        ]
        revision = hashlib.sha256(json.dumps(facts, sort_keys=True, ensure_ascii=True).encode()).hexdigest()
        rows.append(
            SettingsRow(key, mark or not config.visible, mark, reason is not None, reason, revision, not config.visible)
        )
    rows.sort(key=lambda row: (row.config_hidden, row.repository or ""))
    rows.extend(SettingsRow(None, False, False, True, "repository_unknown", None) for _ in range(unknown))
    return rows


def settings_document(state_root: Path, user_config: Path) -> list[dict[str, object]]:
    try:
        marks = read_marks(state_root)
    except DashboardStateUnreadable:
        raise SettingsFailure(503, "SETTINGS_UNREADABLE") from None
    return [row.to_json() for row in observe(state_root, user_config, marks)]


def _row(rows: list[SettingsRow], key: str) -> SettingsRow:
    found = next((row for row in rows if row.repository == key), None)
    if found is None:
        raise SettingsFailure(404, "SETTINGS_REPOSITORY_UNKNOWN")
    return found


def update_setting(
    state_root: Path, user_config: Path, key: str, hidden: bool, revision: str, *, now: datetime
) -> dict[str, object]:
    """Set or clear the mark when the row is unchanged since `revision`; the row as read again afterwards."""

    def check(marks: Mapping[str, object]) -> None:
        row = _row(observe(state_root, user_config, marks), key)
        if row.locked:
            raise SettingsFailure(409, "SETTINGS_REPOSITORY_LOCKED")
        if row.revision != revision:
            raise SettingsFailure(409, "SETTINGS_STALE")

    try:
        update_mark_checked(state_root, key, hidden, check, now=now)
    except SettingsFailure:
        raise
    except (DashboardStateUnreadable, OSError):  # unreadable marks, a busy lock (TimeoutError) or a failed write
        raise SettingsFailure(503, "SETTINGS_UNREADABLE") from None
    try:
        return _row(observe(state_root, user_config, read_marks(state_root)), key).to_json()
    except (SettingsFailure, DashboardStateUnreadable, OSError):
        raise SettingsFailure(503, "SETTINGS_UNCONFIRMED") from None
