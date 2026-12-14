"""Coordinator-only proposal and decision history. No operation grants execution."""

from __future__ import annotations

import errno
import hashlib
import sys
from typing import TYPE_CHECKING

from spec_dock.runtime.application.canonical_catalog import require_linked
from spec_dock.runtime.application.canonical_errors import CanonicalCommandError
from spec_dock.runtime.application.experiments import NotFound, hidden_destination
from spec_dock.runtime.domain.experiment_rows import History, line
from spec_dock.runtime.domain.experiment_terms import InvalidField, Object, decode, require
from spec_dock.runtime.infra import experiment_history as files, experiment_store as store
from spec_dock.runtime.infra.experiment_files import observe
from spec_dock.runtime.infra.experiment_git import git, git_timeout
from spec_dock.runtime.infra.git_process import GitProcessError
from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import Diagnostic, Effect, OperationResult, RecoveryInstructions, _redact

if TYPE_CHECKING:
    import argparse

    from spec_dock.runtime.application.project_context import ProjectContext


def registration(context: ProjectContext, terms: Object, timeout: float, *, required: bool) -> store.Record | None:
    found = store.records(context.common_dir).get(terms["experiment_id"])
    if found is None:
        if required:
            raise NotFound("registration")
        return None
    require(found["phase"] == "ready" and not hidden_destination(found), "registration")
    require(all(found[k] == terms[k] for k in ("experiment_id", "worktree", "issue")), "registration")
    try:
        store.verify(context.common_dir, found)
        observe(found)
    except OSError as exc:
        if exc.errno not in (errno.EINVAL, errno.ENOENT, errno.ENOTDIR, errno.ELOOP):
            raise
        raise ValueError("checkout") from exc
    for key in ("code", "base"):
        oid = str(found[key])
        if terms[key].startswith("git:"):
            require(terms[key] == "git:" + oid, key)
        else:
            root = context.root if key == "code" else require_linked(context, timeout=timeout).catalog
            require(terms[key] == "sha256:" + hashlib.sha256(git(root, "cat-file", "commit", oid)).hexdigest(), key)
    return found


def perform(
    args: argparse.Namespace, ctx: ProjectContext, raw: bytes, p: files.Progress, *, apply: bool
) -> tuple[list[Object], tuple[Effect, ...]]:
    common = ctx.common_dir
    name = args.experiment_id
    kind = args.command_path.split()[-1]
    old = files.snapshot(common, name, p)
    if old.info is None and kind != "request":
        raise NotFound("history")
    history = History.load(name, old.raw) if old.info else History(name)
    require(_redact(history.rows) == history.rows, "redaction")
    if kind == "history":
        try:
            return history.select(args.ref), ()
        except LookupError as exc:
            raise NotFound("ref") from exc
    p.stage = "input"
    require(len(raw) <= 1024**2, "input")
    payload = decode(raw)
    row = history.add(kind, payload)
    require(_redact(row) == row, "redaction")
    extra = line(row)
    require(len(extra) <= 2 * 1024**2 and len(old.raw) + len(extra) <= files.LIMIT, "size")
    p.ref = row["sha256"]
    p.stage = "registration"

    def check() -> store.Record | None:
        if kind == "record" and payload["mode"] == "stop":
            return None
        return registration(ctx, history.latest["payload"], args.timeout, required=kind == "record")

    initial = check()

    def recheck() -> None:
        require(check() == initial, "registration")

    target = name + " " + row["sha256"]
    if not apply:
        return [row], (
            *[Effect("experiment.history.mkdir", "planned", path) for path in old.missing],
            Effect("experiment.history.append", "planned", target),
        )
    files.publish(common, old, old.raw + extra, p, recheck)
    return [row], effects(p, name)


def effects(p: files.Progress, name: str) -> tuple[Effect, ...]:
    items = [Effect("experiment.history.mkdir", "succeeded", path) for path in p.made]
    if p.publication:
        items.append(
            Effect(
                "experiment.history.append",
                "succeeded" if p.publication == "succeeded" else "unknown",
                f"{name} {p.ref}",
            )
        )
    return tuple(items)


def execute(args: argparse.Namespace, ctx: ProjectContext, raw: bytes | None) -> OperationResult[object]:
    command = args.command_path
    writing = command != "experiment history"
    planned = args.dry_run or (writing and not args.yes)
    p = files.Progress()
    try:
        if raw is None:
            p.stage = "stdin"
            raw = b""
            if writing:
                require(sys.stdin is not None and not sys.stdin.isatty(), "stdin")
                raw = sys.stdin.buffer.read(1024**2 + 1)
                require(len(raw) <= 1024**2, "stdin")
        p.stage = "preflight"
        if writing and not planned:
            ctx.require_writer()
        with git_timeout(args.timeout), store.locked(ctx.common_dir):
            entries, changes = perform(args, ctx, raw, p, apply=writing and not planned)
    except (OSError, GitProcessError, ValueError, RecursionError, CanonicalCommandError) as exc:
        changes = effects(p, args.experiment_id)
        code = 5 if isinstance(exc, (OSError, GitProcessError)) else 4 if isinstance(exc, NotFound) else 3
        error = {3: "EXPERIMENT_BLOCKED", 4: "EXPERIMENT_NOT_FOUND", 5: "EXPERIMENT_IO_FAILED"}[code]
        reason = (
            str(exc)
            if isinstance(exc, (InvalidField, NotFound))
            else {3: "invalid input or unsafe state", 4: "not found", 5: "I/O failure"}[code]
        )
        details = {
            "reason": reason,
            "experiment_id": args.experiment_id,
            "stage": p.stage,
            "sha256": p.ref,
            "temporary_remaining": p.residue,
        }
        return OperationResult(
            command,
            "partial" if changes else "failed",
            FamilyData("experiment", {}),
            6 if changes else code,
            effects=changes,
            error=Diagnostic(
                error,
                f"Experiment {args.experiment_id} failed at {p.stage} ({reason}). Row hash {p.ref or 'unavailable'}. Temporary file remaining: {p.residue}.",
                details,
            ),
            recovery=RecoveryInstructions((
                "Preserve private evidence. Check history, revision, decision ID and hash before any retry.",
            )),
        )
    data = FamilyData(
        "experiment",
        {"version": 1, "experiment_id": args.experiment_id, "execution_authorized": False, "entries": entries},
    )
    return OperationResult(command, "planned" if planned else "succeeded", data, 0, effects=changes)


def run_history(namespace: argparse.Namespace, context: ProjectContext) -> OperationResult[object]:
    return execute(namespace, context, None)
