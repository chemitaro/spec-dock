"""Ordered references across the readable catalog registry. Only source fields are published."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import re
import secrets
from typing import TYPE_CHECKING, Any

from spec_dock.runtime.application.canonical_catalog import catalog_changes
from spec_dock.runtime.application.canonical_writes import CATALOG_LOCK_TIMEOUT
from spec_dock.runtime.application.todo_aggregate import read_catalog, registry_or_stop, select_catalogs
from spec_dock.runtime.application.todo_commands import _actor, _invalid
from spec_dock.runtime.application.todo_common import TodoRepository, open_repository, todo_handler
from spec_dock.runtime.domain.todo_record import ID_PATTERN, TodoError
from spec_dock.runtime.infra.file_publication import FileSnapshot, read_regular_file
from spec_dock.runtime.infra.github_structure import GithubRepository
from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import OperationResult

if TYPE_CHECKING:
    import argparse
    from pathlib import Path

    from spec_dock.runtime.application.project_context import ProjectContext
    from spec_dock.runtime.application.todo_aggregate import CatalogRead

Key = tuple[str, str]
Row = dict[str, Any]
SID = re.compile(r"s-[a-z0-9]{4}")


def reference(value: str, local: str) -> Key:
    repo, sep, key = value.rpartition("#")
    name = GithubRepository.parse(repo).key if sep else local
    if not name or not (ID_PATTERN.fullmatch(key) or SID.fullmatch(key)):
        raise ValueError(f"invalid reference: {value}")
    return name, key


def validate(row: Row) -> None:
    if not isinstance(row, dict) or set(row) != {"title", "purpose", "entries"} or not isinstance(row["entries"], list):
        raise ValueError("expected title, purpose and entries")
    for name in ("title", "purpose"):
        if not isinstance(row[name], str) or not row[name].strip():
            raise ValueError(name)
    if len([s for s in re.split(r"[。！？!?]+|\.(?:\s|$)", row["purpose"]) if s.strip()]) > 2:
        raise ValueError("purpose must be one or two sentences")
    last = 0
    for e in row["entries"]:
        if (
            not isinstance(e, dict)
            or set(e) != {"number", "repo", "id"}
            or type(e["number"]) is not int
            or e["number"] < max(1, last)
        ):
            raise ValueError("expected positive ordered entry numbers")
        if reference(f"{e['repo']}#{e['id']}", "") != (e["repo"], e["id"]):
            raise ValueError("invalid reference")
        last = e["number"]


@dataclass
class Summaries:
    rows: dict[Key, Row] = field(default_factory=dict)
    tasks: dict[Key, dict[str, object]] = field(default_factory=dict)
    snapshots: dict[Key, FileSnapshot] = field(default_factory=dict)
    errors: list[tuple[str, str]] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)

    def scan(self, name: str, catalog: Path, checkout: str, *, read: CatalogRead | None = None) -> None:
        reading = read or read_catalog(catalog, checkout, user_layer=None)
        if reading.classified:
            for item in reading.classified.valid:
                self.tasks[name, str(item.record["id"])] = item.record
        root = catalog / "summaries"
        if root.is_symlink() or (root.exists() and not root.is_dir()):
            self.errors.append((str(root), "expected physical directory"))
            return
        for path in sorted(root.glob("*.json")):
            if ".conflict-" in path.name:
                self.conflicts.append(str(path))
                continue
            try:
                if not SID.fullmatch(path.stem) or path.is_symlink():
                    raise ValueError("invalid summary path")
                snapshot = read_regular_file(path)
                row = json.loads(snapshot.payload)
                validate(row)
                self.rows[name, path.stem] = row
                self.snapshots[name, path.stem] = snapshot
            except (OSError, ValueError, RuntimeError) as exc:
                self.errors.append((str(path), str(exc)))

    def violations(self) -> list[tuple[str, str]]:
        owners: dict[Key, Key] = {}
        errors = []
        for parent, row in self.rows.items():
            for entry in row["entries"]:
                key = (entry["repo"], entry["id"])
                if key in owners:
                    errors.append(("#".join(parent), f"{key} already belongs to {owners[key]}"))
                owners[key] = parent
        for key, parent in owners.items():
            if key[1].startswith("s-") and parent in owners:
                errors.append(("#".join(parent), "only one nested summary level is allowed"))
        return errors

    def view(self, key: Key, *, nested: bool = False) -> Row:
        row = self.rows[key]
        entries = []
        dates = []
        for ref in row["entries"]:
            target = (ref["repo"], ref["id"])
            item = {**ref, "status": "unknown"}
            if target in self.tasks:
                task = self.tasks[target]
                item.update(
                    title=task["title"],
                    status=task["status"] if task["status"] in ("done", "cancelled") else "open",
                    due=task.get("due"),
                )
            elif target in self.rows and not nested:
                child = self.view(target, nested=True)
                item.update(title=child["title"], status="done" if child["closed"] else "open", due=child["due"])
            if item["status"] == "open" and item.get("due"):
                dates.append(item["due"])
            entries.append(item)
        opened = [e for e in entries if e["status"] == "open"]
        unknown = [e for e in entries if e["status"] == "unknown"]
        remaining = len(opened) + len(unknown)
        return {
            **row,
            "repo": key[0],
            "id": key[1],
            "entries": entries,
            "unknown": unknown,
            "next": [e for e in opened if e["number"] == opened[0]["number"]],
            "remaining": remaining,
            "total": len(entries),
            "closed": bool(entries) and not remaining,
            "due": min(dates, default=None),
        }


def load_summaries(repo: TodoRepository) -> Summaries:
    index = Summaries()
    local = repo.repository.key if repo.repository else ""
    index.scan(local, repo.catalog, str(repo.linked.layout.main_checkout))
    for selected in select_catalogs(registry_or_stop(repo.state_root)):
        if (
            selected.repository
            and not selected.chosen
            and selected.repository.key != local
            and selected.catalog != repo.catalog
        ):
            index.scan(selected.repository.key, selected.catalog, selected.entry.main_checkout)
    return index


def edited(ns: argparse.Namespace, local: str, row: Row) -> Row:
    entries = list(row.get("entries", []))

    def remove(value: str) -> None:
        key = reference(value, local)
        for e in entries:
            if (e["repo"], e["id"]) == key:
                entries.remove(e)
                return
        raise ValueError(f"unknown member {value}")

    for value in getattr(ns, "remove", None) or []:
        remove(value)
    for flag in ("entry", "add", "move"):
        for value in getattr(ns, flag, None) or []:
            number, _, target = value.partition("=")
            if flag == "move":
                remove(target)
            name, key = reference(target, local)
            entries.append({"number": int(number), "repo": name, "id": key})
    result = {
        "title": ns.title if ns.title is not None else row.get("title"),
        "purpose": ns.purpose if ns.purpose is not None else row.get("purpose"),
        "entries": sorted(entries, key=lambda e: e["number"]),
    }
    validate(result)
    return result


@todo_handler
def summary_command(namespace: argparse.Namespace, context: ProjectContext) -> OperationResult[object]:
    repo = open_repository(context, namespace)
    local = repo.repository.key if repo.repository else ""
    command = namespace.command_path
    verb = command.split()[-1]
    key = (local, getattr(namespace, "id", None) or "s-" + secrets.token_hex(2))
    if not SID.fullmatch(key[1]):
        raise _invalid("id", "invalid summary ID")
    try:
        if verb in ("create", "edit"):
            by, role = _actor(namespace)
            if by == "agent" and not (role or "").strip():
                raise _invalid("--role", "required for agent")
            if not local:
                raise ValueError("repository identity required")
            with catalog_changes(
                repo.catalog, command=command, origin="command", timeout=CATALOG_LOCK_TIMEOUT
            ) as changes:
                index = load_summaries(repo)
                if verb == "edit" and key not in index.rows:
                    raise ValueError("unknown summary")
                if verb == "create" and key in index.rows:
                    raise ValueError("ID collision, retry")
                row = edited(namespace, local, index.rows.get(key, {}))
                index.rows[key] = row
                problems = index.violations()
                if problems:
                    raise ValueError(problems[0][1])
                path = repo.catalog / "summaries" / f"{key[1]}.json"
                if path.parent.is_symlink():
                    raise ValueError("invalid summary directory")
                if not namespace.dry_run:
                    if verb == "create":
                        repo.store.write_new(path, row)
                    else:
                        repo.store.write_replace(path, row, index.snapshots[key])
                    changes.add(repo.store.relative(path))
        else:
            index = load_summaries(repo)
        result: dict[str, object]
        if verb == "list":
            result = {"summaries": [index.view(k) for k in index.rows if k[0] == local]}
        elif key in index.rows:
            result = index.view(key)
        else:
            raise TodoError("TODO_NOT_FOUND", "unknown summary")
    except ValueError as exc:
        raise _invalid("summary", str(exc)) from exc
    except (OSError, RuntimeError) as exc:
        raise TodoError("TODO_RECORD_INVALID", str(exc)) from exc
    return OperationResult(
        command, "planned" if getattr(namespace, "dry_run", False) else "succeeded", FamilyData("todo", result), 0
    )
