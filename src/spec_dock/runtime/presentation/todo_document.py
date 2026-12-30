"""The JSON contracts and text of `spec-dock todo` (epic-00547 D-13; iss-00549 D-07).

- One task (add, show, update, done, snooze, cancel, reopen): `{todo, derived, ref, repository, path, warnings_detail}`.
- `todo list`: `specdock.todo-list/v1`. This version writes `mode: repository`; the all-repositories mode is iss-00550.
Fields may be added without a new version; removing one or changing its meaning needs a new version.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Final

from spec_dock.runtime.domain.todo_model import LIST_GROUPS, derived, format_time, parse_time
from spec_dock.runtime.domain.todo_record import ANSWER_ACTIONS, history_action

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence
    from datetime import datetime

    from spec_dock.runtime.infra.github_structure import GithubRepository
    from spec_dock.runtime.presentation.envelope import Diagnostic

LIST_SCHEMA: Final = "specdock.todo-list/v1"


def todo_ref(repository: GithubRepository | None, todo_id: str) -> str | None:
    """`<owner>/<name>/t-xxxx`, with the host first when it is not github.com; None for an unknown repository."""
    if repository is None:
        return None
    prefix = repository.slug if repository.host == "github.com" else repository.key
    return f"{prefix}/{todo_id}"


def warning_details(warnings: Iterable[Diagnostic]) -> list[dict[str, object]]:
    return [{"code": item.code, "message": item.message, "details": item.details} for item in warnings]


def _presented_record(record: Mapping[str, object]) -> dict[str, object]:
    """Expose the question at its stored position without mutating the record used for revisions."""
    history = record.get("history")
    if not isinstance(history, list):
        return dict(record)
    shown = []
    for event in history:
        if history_action(event) == "reasked":
            event = {**event, "action": "reasked"}
            event.pop("reasked", None)
        shown.append(event)
    return {**record, "history": shown}


def todo_view(
    record: Mapping[str, object],
    *,
    now: datetime,
    repository: GithubRepository | None,
    path: str,
    revision: str,
    open_scopes: set[str] | None = None,
    warnings: Sequence[Diagnostic] = (),
) -> dict[str, object]:
    view = derived(record, now, open_scopes)
    result: dict[str, object] = {
        "revision": revision,
        "todo": _presented_record(record),
        "derived": view,
        "ref": todo_ref(repository, str(record.get("id"))),
        "repository": repository.key if repository is not None else None,
        "path": path,
        "warnings_detail": warning_details(warnings),
    }

    task = record["id"]
    if view.get("record_error"):
        result["next_step"] = "spec-dock todo check"
    elif view["answer_state"] == "pending":
        target = repository.key if repository else "このリポジトリ"
        result["next_step"] = f"{target} の checkout で spec-dock todo collect {task} --expect-revision {revision}"
    elif view["answer_state"] == "collected" and record["status"] == "open":
        result["next_step"] = (
            f"回収内容と反映先を照合し、残りの子を閉じてから spec-dock todo done {task} --by agent --expect-collection {view['collection_id']} --record <原文の参照先>"
        )
    elif view["answer_state"] == "reasked" and record["status"] == "open":
        result["next_step"] = "再回答を待ち、回答が届いたら新しい版を回収してください。"
    elif view["parent_closable"]:
        result["next_step"] = f"spec-dock todo done {task}"
    return result


def list_item(
    record: Mapping[str, object],
    *,
    now: datetime,
    repository: GithubRepository | None,
    path: str,
    open_scopes: set[str] | None = None,
) -> dict[str, object]:
    return {
        "ref": todo_ref(repository, str(record.get("id"))),
        "repository": repository.key if repository is not None else None,
        "path": path,
        "derived": derived(record, now, open_scopes),
        "todo": _presented_record(record),
    }


def repository_row(
    *,
    repository: str | None,
    catalog: str,
    main_checkout: str,
    hidden: bool,
    status: str,
    problem: Mapping[str, object] | None,
    counts: Mapping[str, object] | None = None,
    invalid_files: Sequence[str] = (),
    conflict_copies: Sequence[str] = (),
) -> dict[str, object]:
    """One `repositories[]` row; `unreadable` and `duplicate` rows have no counts (iss-00550 D-03)."""
    return {
        "repository": repository,
        "catalog": catalog,
        "main_checkout": main_checkout,
        "hidden": hidden,
        "status": status,
        "problem": dict(problem) if problem is not None else None,
        "counts": dict(counts) if counts is not None else None,
        "invalid_files": list(invalid_files),
        "conflict_copies": list(conflict_copies),
    }


def todo_list_document(
    *,
    now: datetime,
    filters: Mapping[str, object],
    repositories: Sequence[Mapping[str, object]],
    items: Sequence[Mapping[str, object]],
    mode: str = "repository",
) -> dict[str, object]:
    return {
        "schema": LIST_SCHEMA,
        "generated_at": format_time(now),
        "mode": mode,
        "filters": dict(filters),
        "repositories": [dict(row) for row in repositories],
        "items": sorted(
            [dict(item) for item in items],
            key=lambda item: LIST_GROUPS.index(str(_object(item["derived"])["list_group"])),
        ),
    }


def _local(value: object) -> str:
    try:
        return parse_time(str(value)).astimezone().strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return str(value)


def _marks(view: Mapping[str, object], record: Mapping[str, object]) -> str:
    if view.get("record_error"):
        return "記録に異常"
    status = record.get("status")
    if status == "done":
        return "済"
    if status == "cancelled":
        return "取消"
    marks = []
    if view.get("answer_state") == "pending":
        marks.append("回収待ち")
    elif view.get("answer_state") == "reasked":
        marks.append("再回答待ち")
    elif view.get("answer_state") == "collected":
        marks.append("回収済み")
    if view.get("overdue"):
        marks.append("!期限切れ")
    elif view.get("due_soon"):
        marks.append("期限間近")
    if view.get("blocking"):
        marks.append("止める")
    if view.get("effective_status") == "snoozed":
        marks.append("延期中")
    return " ".join(marks) or "-"


def _line(view: Mapping[str, object], record: Mapping[str, object], ref: object = None) -> str:
    name = ref or record.get("id")
    label = str(view.get("display_group")) + ("（旧形式）" if view.get("legacy_checklist") else "")
    return f"{name}  {label}  {_marks(view, record)}  {_local(record.get('due'))}  {record.get('title')}"


def _rows(value: object) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _object(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def todo_text(command: str, result: Mapping[str, object]) -> list[str]:
    """Short lines for people; JSON carries everything."""
    if command.startswith("todo summary "):
        lines: list[str] = []
        for row in _rows(result.get("summaries")) if "summaries" in result else [dict(result)]:
            lines.append(
                f"{row['id']} {row['title']} 残り {row['remaining']}/{row['total']} 期限 {row['due']} {row['purpose']}"
            )
            for entry in _rows(row["entries"]):
                mark = "次 " if entry in _rows(row["next"]) else ""
                lines.append(
                    f"  {mark}{entry['number']} {entry['repo']}#{entry['id']} {entry['status']} {entry.get('title', '')}"
                )
        return lines or ["(no summaries)"]
    if command == "todo list":
        lines = []
        across = result.get("mode") == "all_repositories"
        for row in _rows(result.get("repositories")):
            name = row.get("repository") or row.get("catalog")
            problem = _object(row.get("problem"))
            if row.get("status") == "unreadable":
                lines.append(f"{name}: unreadable [{problem.get('code')}] {problem.get('message')}")
                if problem.get("next_step"):
                    lines.append(f"  {problem['next_step']}")
                continue
            if row.get("status") == "duplicate":
                lines.append(f"{name}: duplicate {row.get('catalog')} ({problem.get('message')})")
                continue
            counts = _object(row.get("counts"))
            lines.append(
                f"{name}: open={counts.get('open')} "
                f"overdue={counts.get('overdue')} blocking={counts.get('blocking')} snoozed={counts.get('snoozed')} answered={counts.get('answered')}"
            )
        selection = _object(result.get("filters")).get("repositories")
        flags = "".join(f" --repository {repo}" for repo in selection) if isinstance(selection, list) else ""
        lines.append(
            "回収待ち: spec-dock todo list --status answered" + (flags or (" --all-repositories" if across else ""))
        )
        items = _rows(result.get("items"))
        group = None
        for item in items:
            view = _object(item.get("derived"))
            if group != view["list_group"]:
                group = view["list_group"]
                lines.append(str(group))
            lines.append(_line(view, _object(item.get("todo")), item.get("ref") if across else None))
        if not items:
            lines.append("(no tasks)")
        return lines
    if command == "todo check":
        errors = _rows(result.get("errors"))
        lines = [
            f"valid={str(result.get('valid')).lower()} files={result.get('checked_files')} "
            f"errors={len(errors)} cue={_object(result.get('cue')).get('status')}"
        ]
        for item in errors:
            field = f" field={item['field']}" if item.get("field") else ""
            lines.append(f"error [{item['code']}] file={item['file']}{field} ({item['source']}) {item['message']}")
        return lines
    if command == "todo settings":
        values = _object(result.get("values"))
        lines = [
            f"{key}={_object(entry).get('value')} source={_object(entry).get('source')}"
            for key, entry in values.items()
        ]
        for layer in _rows(result.get("layers")):
            reason = f" reason={layer['reason']}" if layer.get("reason") else ""
            lines.append(f"layer {layer['layer']} state={layer['state']} path={layer['path']}{reason}")
        return lines
    record = _object(result.get("todo"))
    view = _object(result.get("derived"))
    if not record or not view:
        return []
    lines = [_line(view, record)]
    lines.append(f"kind={record.get('kind')} status={record.get('status')} path={result.get('path')}")
    origin = _object(record.get("origin"))
    if origin.get("by") == "agent":
        lines.append(f"from={origin.get('role')} reply_to={record.get('reply_to')} effort={record.get('effort')}")
    subtasks = _rows(record.get("subtasks"))
    lines.extend(f"  {item.get('id')} [{item.get('status')}] {item.get('title')}" for item in subtasks)
    remaining = _rows(view.get("open_subtasks"))
    if subtasks:
        titles = "、".join(str(item.get("title")) for item in remaining)
        lines.append(f"残り {len(remaining)} 件：{titles}" if remaining else "残り 0 件")
    if command in ("todo show", "todo collect", "todo reask"):
        lines.append(f"revision={result.get('revision')}")
        for i, event in enumerate(_rows(record.get("history"))):
            action = event.get("action")
            if action in ANSWER_ACTIONS:
                value = event["collection_id"] if action == "answer_collected" else event["note"]
                lines.append(f"[{i}] {event['at']} {event['by']} {action} {value}")
    if result.get("next_step"):
        lines.append(f"next: {result['next_step']}")
    return lines
