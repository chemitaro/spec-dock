"""Admission for the one dashboard route that changes a task."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import TYPE_CHECKING
from urllib.parse import quote

from spec_dock.runtime.application.canonical_catalog import require_linked
from spec_dock.runtime.application.canonical_errors import CanonicalCommandError
from spec_dock.runtime.application.dashboard_site import DashboardSite
from spec_dock.runtime.application.project_context import resolve_context
from spec_dock.runtime.application.todo_notification import notify_if_configured
from spec_dock.runtime.domain.answer_notification import target_problem
from spec_dock.runtime.domain.todo_record import ID_PATTERN, TodoError, valid_answer
from spec_dock.runtime.infra import answer_state, orca_handoff
from spec_dock.runtime.infra.github_structure import GithubRepository, repository_for_checkout
from spec_dock.runtime.presentation.command_data import FamilyData

if TYPE_CHECKING:
    from collections.abc import Iterable

    from spec_dock.runtime.domain.canonical_sync_state import RegistryEntry


def answer_route(parts: list[str]) -> bool:
    return len(parts) >= 8 and parts[:3] == ["api", "v1", "r"] and parts[6] == "todos" and parts[-1] == "answer"


def admission(headers: Iterable[tuple[str, str]], origins: frozenset[str]) -> tuple[int, int]:
    values: dict[str, list[str]] = {}
    for key, value in headers:
        values.setdefault(key.lower(), []).append(value)
    hosts = values.get("host", [])
    if len(hosts) != 1 or "http://" + hosts[0] not in origins:
        return 421, 0
    media = values.get("content-type", [])
    if (
        values.get("origin") != ["http://" + hosts[0]]
        or values.get("x-specdock-dashboard") != ["1"]
        or len(media) != 1
        or not re.fullmatch(r"application/json(?:[ \t]*;[ \t]*charset=utf-8)?", media[0], re.I | re.ASCII)
    ):
        return 403, 0
    lengths = values.get("content-length", [])
    if "transfer-encoding" in values or len(lengths) != 1 or not re.fullmatch(r"[0-9]+", lengths[0]):
        return 400, 0
    digits = lengths[0].lstrip("0") or "0"
    if len(digits) > 5 or int(digits) > 65536:
        return 413, 0
    return 200, int(digits)


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def answer_input(parts: list[str], body: bytes) -> tuple[str, str] | None:
    if len(parts) != 9 or not ID_PATTERN.fullmatch(parts[7]):
        return None
    try:
        data = json.loads(body.decode("utf-8"), object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or data.keys() != {"text", "revision"}:
        return None
    text, revision = data["text"], data["revision"]
    if not valid_answer(text) or not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{64}", revision):
        return None
    return text, revision


class AnswerFailure(Exception):
    def __init__(self, status: int, code: str) -> None:
        super().__init__(code)
        self.status = status
        self.code = code


def _target(site: DashboardSite, parts: list[str]) -> RegistryEntry:
    # Do not use the cached fallback registry or visibility marks for writes.
    fresh = DashboardSite(site.state_root, user_config=site.user_config)
    state, target = fresh.lookup(parts[3], parts[4], parts[5])
    if fresh.registry_error() is not None or fresh.marks_unreadable():
        raise AnswerFailure(503, "TODO_REPOSITORY_UNREADABLE")
    if state != "visible" or target is None:
        raise AnswerFailure(404, "TODO_NOT_FOUND")
    if target.problem or target.catalog is None or target.checkout is None:
        raise AnswerFailure(409, "TODO_ID_AMBIGUOUS")
    rows = [row for row in fresh.registry_entries() if row.catalog == str(target.catalog)]
    if len(rows) != 1 or rows[0].main_checkout != str(target.checkout) or not rows[0].repository:
        raise AnswerFailure(409, "TODO_ID_AMBIGUOUS")
    entry = rows[0]
    if GithubRepository.parse(str(entry.repository)).key != target.key:
        raise AnswerFailure(409, "TODO_ANSWER_STALE")
    if fresh.visibility(target.key).config.problems:
        raise AnswerFailure(503, "TODO_REPOSITORY_UNREADABLE")
    try:
        context = resolve_context(entry.main_checkout, target.checkout, timeout=5)
        linked = require_linked(context, timeout=5)
        if (
            linked.layout.is_main
            and context.root == target.checkout
            and linked.catalog == target.catalog
            and repository_for_checkout(context.root, timeout=5).key == target.key
        ):
            return entry
    except (CanonicalCommandError, ValueError):
        pass
    raise AnswerFailure(409, "TODO_ANSWER_STALE")


def publish(site: DashboardSite, parts: list[str], text: str, revision: str, origin: str) -> dict[str, object]:
    from spec_dock.runtime.application.todo_commands import save_answer

    entry = _target(site, parts)
    catalog = Path(entry.catalog)
    repository = GithubRepository.parse(str(entry.repository))

    def recheck() -> bool:
        return _target(site, parts) == entry

    try:
        result = save_answer(catalog, repository, parts[7], text, revision, recheck=recheck)
    except TodoError as error:
        status = 503
        if error.code == "TODO_NOT_FOUND":
            status = 404
        elif error.code in {
            "TODO_STATE_INVALID",
            "TODO_ANSWER_STATE",
            "TODO_CONFLICT_COPY",
            "TODO_ANSWER_STALE",
            "TODO_ID_AMBIGUOUS",
        }:
            status = 409
        raise AnswerFailure(status, error.code) from None
    finally:
        site.todos.invalidate(catalog)
    if result.status != "succeeded" or not isinstance(result.data, FamilyData):
        raise AnswerFailure(503, "TODO_WRITE_INCOMPLETE")
    saved = result.data.result
    return with_notification(saved, notify(site, saved, origin))


def with_notification(view: dict[str, object], notification: dict[str, object]) -> dict[str, object]:
    task = view["todo"]
    assert isinstance(task, dict)
    return {**view, "reply_target_problem": target_problem(task.get("reply_to")), "notification": notification}


def _handoff(root: Path, saved: dict[str, object], origin: str) -> str:
    try:
        sender = answer_state.read_sender(root)
    except (OSError, ValueError, RecursionError):
        return "sender_invalid"
    if sender is None:
        return "sender_not_configured"
    task = saved["todo"]
    if not isinstance(task, dict):
        raise ValueError
    target = task.get("reply_to")
    problem = target_problem(target)
    if problem:
        return problem
    repository, key = str(saved["repository"]), str(task["id"])
    route = "/".join(quote(part, safe="") for part in (*repository.split("/"), "todos", key))
    return orca_handoff.send(sender, str(target), repository, key, f"{origin}/r/{route}")


def notify(site: DashboardSite, saved: dict[str, object], origin: str) -> dict[str, object]:
    # Saving has committed. Neither delivery nor local bookkeeping can undo it.
    try:
        status = notify_if_configured(saved, site.user_config)
        if status is None:
            status = _handoff(site.state_root, saved, origin)
    except Exception:
        status = "unknown"
    try:
        answer_state.record_notification(site.state_root, str(saved["revision"]), status)
    except Exception:
        return {"status": status, "recorded": False}
    return {"status": status, "recorded": True}


def recorded_notification(root: Path, revision: str) -> dict[str, object]:
    try:
        status = answer_state.notification_status(root, revision)
    except Exception:
        return {"status": "unknown", "recorded": False}
    return {"status": status, "recorded": True}
