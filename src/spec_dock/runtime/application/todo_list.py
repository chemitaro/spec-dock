"""`spec-dock todo list` and `todo show` in a checkout (epic-00547 D-13, D-14 file rules; iss-00549 D-05).

Readers take no lock and write nothing. A broken record or a conflict copy is reported and never stops the
reading of the other records.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import re
from typing import TYPE_CHECKING

from spec_dock.runtime.application import todo_common
from spec_dock.runtime.application.dashboard_site import read_visibility
from spec_dock.runtime.application.todo_check import conflict_warning
from spec_dock.runtime.application.todo_common import open_repository, todo_handler
from spec_dock.runtime.domain.todo_model import Filters, count_limits, matches, order, tally
from spec_dock.runtime.domain.todo_record import (
    REASK_CLOSED,
    REASK_CLOSED_CODE,
    SCHEMA,
    TodoError,
    normalize_id,
    parent_id,
    validate,
)
from spec_dock.runtime.infra.file_publication import read_regular_file
from spec_dock.runtime.infra.todo_store import decode
from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import Diagnostic, OperationResult
from spec_dock.runtime.presentation.todo_document import list_item, repository_row, todo_list_document, todo_view

if TYPE_CHECKING:
    import argparse
    from datetime import datetime
    from pathlib import Path

    from spec_dock.runtime.application.project_context import ProjectContext
    from spec_dock.runtime.application.todo_common import TodoRepository
    from spec_dock.runtime.domain.todo_settings import Effective
    from spec_dock.runtime.infra.file_publication import FileSnapshot
    from spec_dock.runtime.infra.github_structure import GithubRepository
    from spec_dock.runtime.infra.todo_store import ReadAll, StoredRecord, TodoStore

CHECK_STEP = "spec-dock todo check"


@dataclass(frozen=True)
class Classified:
    valid: tuple[StoredRecord, ...]
    invalid_files: tuple[str, ...]
    conflict_copies: tuple[str, ...]
    warnings: tuple[Diagnostic, ...]
    read_only: tuple[StoredRecord, ...] = ()

    @property
    def visible(self) -> tuple[StoredRecord, ...]:
        return self.valid + self.read_only


def _close_warning(path: str) -> Diagnostic:
    return Diagnostic(REASK_CLOSED_CODE, f"{path}: {REASK_CLOSED.message}", {"path": path, "next_step": CHECK_STEP})


def _placed(path: Path, record: dict[str, object]) -> bool:
    return record.get("id") == path.stem and str(record["created_at"])[:7] == path.parent.name


def classify(store: TodoStore, read: ReadAll) -> Classified:
    """Valid v1 records, and the files that are not (each reported once, pointing to `todo check`)."""
    valid: list[StoredRecord] = []
    read_only: list[StoredRecord] = []
    invalid: list[str] = [store.relative(path) for path, _reason in read.invalid]
    for item in read.records:
        problems = validate(item.record)
        if (not problems or problems == (REASK_CLOSED,)) and _placed(item.path, item.record):
            (read_only if problems else valid).append(item)
        else:
            invalid.append(store.relative(item.path))
    warnings = [
        Diagnostic(
            "TODO_RECORD_INVALID",
            f"{path} is not a valid specdock.todo/v1 record and is not listed",
            {"path": path, "next_step": CHECK_STEP},
        )
        for path in sorted(invalid)
    ]
    copies = tuple(store.relative(path) for path in read.scan.conflict_copies)
    warnings += [conflict_warning(path) for path in copies]
    warnings += [_close_warning(store.relative(item.path)) for item in read_only]
    return Classified(tuple(valid), tuple(sorted(invalid)), copies, tuple(warnings), tuple(read_only))


_SCOPE_INPUT = re.compile(r"(init|epic|iss)-0*([1-9][0-9]*)")


def normalize_scope(value: str) -> str:
    """A Scope ID from input; the number needs no zero padding (`iss-531` is `iss-00531`)."""
    matched = _SCOPE_INPUT.fullmatch(value.strip().lower())
    if matched is None:
        raise TodoError(
            "TODO_INVALID",
            f"{value!r} is not a Scope ID (init-, epic- or iss- and its number)",
            exit_code=2,
            details={"problems": [{"field": "scopes", "message": "must be a Scope ID"}], "missing": []},
        )
    return f"{matched.group(1)}-{int(matched.group(2)):05d}"


@todo_handler
def list_todos(namespace: argparse.Namespace, context: ProjectContext) -> OperationResult[object]:
    repository = open_repository(context, namespace)
    now = todo_common.utc_now()
    classified = classify(repository.store, repository.store.read_all())
    filters = Filters(
        status=namespace.status,
        scope=normalize_scope(namespace.scope) if namespace.scope else None,
        kind=namespace.kind,
        tag=namespace.tag,
        blocking=namespace.blocking,
        overdue=namespace.overdue,
    )
    by_record = {id(item.record): item for item in classified.visible}
    records = [item.record for item in classified.visible]
    shown = [record for record in order(records, now) if matches(record, filters, now)]
    store = repository.store
    open_scopes = todo_common.open_scope_ids(repository.repository, repository.state_root)
    items = [
        list_item(
            record,
            now=now,
            open_scopes=open_scopes,
            repository=repository.repository,
            path=store.relative(by_record[id(record)].path),
        )
        for record in shown
    ]
    document = todo_list_document(
        now=now,
        filters=filters.to_json(),
        repositories=[checkout_row(repository, records, classified, now)],
        items=items,
    )
    warnings = (*repository.warnings(), *classified.warnings)
    return OperationResult(namespace.command_path, "succeeded", FamilyData("todo", document), 0, warnings=warnings)


def counts_of(records: list[dict[str, object]], settings: Effective, now: datetime) -> dict[str, object]:
    """A row's `counts`: the parent-task tally and the agent tasks against their limit (epic-00547 D-09, D-13)."""
    return {
        **tally(records, now),
        "answered": sum(record.get("status") == "answered" for record in records),
        "agent_parents": {
            "count": count_limits(records).agent_parents,
            "limit": settings.value("parent_limit"),
            "source": settings.source("parent_limit"),
        },
    }


def checkout_row(
    repository: TodoRepository, records: list[dict[str, object]], classified: Classified, now: datetime
) -> dict[str, object]:
    hidden = (
        read_visibility(repository.state_root, repository.repository, repository.catalog).hidden
        if repository.repository is not None
        else False
    )
    return repository_row(
        repository=repository.repository.key if repository.repository is not None else None,
        catalog=str(repository.catalog),
        main_checkout=str(repository.linked.layout.main_checkout),
        hidden=hidden,
        status="ok",
        problem=None,
        counts=counts_of(records, repository.settings, now),
        invalid_files=list(classified.invalid_files),
        conflict_copies=list(classified.conflict_copies),
    )


@dataclass(frozen=True)
class LoadedRecord:
    path: Path
    snapshot: FileSnapshot
    record: dict[str, object]
    read_only: bool = False


def todo_revision(store: TodoStore, repository: GithubRepository | None, path: Path, payload: bytes) -> str:
    parts = (repository.key if repository else "", str(store.catalog.resolve()), store.relative(path))
    return sha256(b"\0".join([*(part.encode() for part in parts), payload])).hexdigest()


def load_record(store: TodoStore, todo_id: str, *, for_display: bool = False) -> LoadedRecord:
    """Writers require a valid record. Only the detail view may expose an early close."""
    path = store.find(todo_id)
    relative = store.relative(path)
    try:
        snapshot = read_regular_file(path)
        record = decode(snapshot.payload)
    except (OSError, ValueError) as error:
        raise _record_invalid(relative, f"cannot be read as JSON: {error}") from error
    if not isinstance(record, dict):
        raise _record_invalid(relative, "is not a JSON object")
    if record.get("schema") != SCHEMA:
        raise TodoError(
            "TODO_SCHEMA_UNSUPPORTED",
            f"{relative} declares {record.get('schema')!r}; this SpecDock reads and writes only {SCHEMA}",
            details={"path": relative, "schema": record.get("schema")},
            next_step="Update SpecDock to a version that reads this record.",
        )
    problems = validate(record)
    if problems and not (for_display and problems == (REASK_CLOSED,)):
        raise _record_invalid(relative, "; ".join(f"{item.field} {item.message}" for item in problems))
    if not _placed(path, record):
        raise TodoError(
            "TODO_RECORD_MISPLACED", "task ID or creation month differs from its path", next_step=CHECK_STEP
        )
    return LoadedRecord(path, snapshot, record, read_only=bool(problems))


def _record_invalid(relative: str, reason: str) -> TodoError:
    return TodoError(
        "TODO_RECORD_INVALID",
        f"{relative} is not a valid task record: {reason}",
        details={"path": relative, "reason": reason},
        next_step=CHECK_STEP,
    )


def record_conflicts(store: TodoStore, todo_id: str) -> tuple[Diagnostic, ...]:
    prefix = f"{parent_id(todo_id)}.conflict-"
    return tuple(
        conflict_warning(store.relative(path)) for path in store.scan().conflict_copies if path.name.startswith(prefix)
    )


@todo_handler
def show_todo(namespace: argparse.Namespace, context: ProjectContext) -> OperationResult[object]:
    repository = open_repository(context, namespace)
    view, warnings = show_from_store(
        repository.store,
        repository.repository,
        normalize_id(namespace.id),
        now=todo_common.utc_now(),
        warnings=repository.warnings(),
    )
    return OperationResult(namespace.command_path, "succeeded", FamilyData("todo", view), 0, warnings=warnings)


def show_from_store(
    store: TodoStore,
    repository: GithubRepository | None,
    todo_id: str,
    *,
    now: datetime,
    warnings: tuple[Diagnostic, ...] = (),
) -> tuple[dict[str, object], tuple[Diagnostic, ...]]:
    """One task's result, shared by the checkout's `todo show ID` and `todo show REF` (iss-00550 D-05)."""
    loaded = load_record(store, todo_id, for_display=True)
    subtasks = loaded.record.get("subtasks")
    if todo_id != parent_id(todo_id) and not any(
        isinstance(item, dict) and item.get("id") == todo_id
        for item in (subtasks if isinstance(subtasks, list) else [])
    ):
        raise TodoError(
            "TODO_NOT_FOUND",
            f"{parent_id(todo_id)} has no subtask {todo_id}",
            details={"id": todo_id},
            next_step=f"spec-dock todo show {parent_id(todo_id)}",
        )
    warnings = (*warnings, *record_conflicts(store, todo_id))
    if loaded.read_only:
        warnings = (*warnings, _close_warning(store.relative(loaded.path)))
    view = todo_view(
        loaded.record,
        open_scopes=todo_common.open_scope_ids(repository),
        now=now,
        repository=repository,
        path=store.relative(loaded.path),
        warnings=warnings,
        revision=todo_revision(store, repository, loaded.path, loaded.snapshot.payload),
    )
    return view, warnings
