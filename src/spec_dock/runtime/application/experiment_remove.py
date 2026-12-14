"""Coordinator-only verified removal."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from spec_dock.runtime.domain.experiment_errors import Blocked, checking
from spec_dock.runtime.infra import experiment_removal as removal, experiment_store as store
from spec_dock.runtime.presentation.envelope import Effect

if TYPE_CHECKING:
    import argparse

    from spec_dock.runtime.application.experiments import Progress
    from spec_dock.runtime.application.project_context import ProjectContext
    from spec_dock.runtime.infra.experiment_files import Observation


def remove(
    args: argparse.Namespace,
    context: ProjectContext,
    record: store.Record,
    observation: Observation,
    progress: Progress,
    *,
    snapshot: str | None,
    apply: bool,
) -> tuple[store.Record, tuple[Effect, ...]]:
    common = context.common_dir
    if args.path != record["worktree"]:
        raise Blocked("Worktree path does not match experiment ID")
    w = Path(args.path)
    path = store.private_dir(common, "records") / (args.experiment_id + ".json")
    before = removal.preflight(common, record)
    save_steps = []
    saved = None
    if args.save:
        if before != snapshot:
            raise Blocked("Sidecar changed during observation")
        saved = store.private_dir(common, "saved") / args.experiment_id
        progress.locate(common, args.experiment_id, saved)
        try:
            os.lstat(saved)
        except FileNotFoundError:
            pass
        else:
            raise Blocked("Backup destination occupied")
        save_steps = [("experiment.save.create", saved), ("experiment.save", saved)]
    if not args.save and not args.discard and (any(observation.changes.values()) or before != record["digest"]):
        raise Blocked("Sidecar changed; use --save or explicitly --discard")
    removing = {
        **record,
        "phase": "removing",
        "disposition": "save" if args.save else "discard" if args.discard else "clean",
        "saved": str(saved) if saved else None,
    }
    steps = [("experiment.removing", path), ("git.worktree.remove", w), ("experiment.removed", path)]
    if not apply:
        return removing, tuple(Effect(kind, "planned", str(target)) for kind, target in [*save_steps, *steps])
    if saved is not None:
        store.private_dir(common, "saved", create=True)
        with progress.writing(*save_steps[0]):
            saved.mkdir(mode=0o700)
        with progress.writing(*save_steps[1]):
            removal.preserve(saved, record, observation, before)
    if saved is not None:
        with checking("Backup changed before removal"):
            removal.verify_saved(saved, record, observation, before)
    if store.records(common).get(args.experiment_id) != record or removal.preflight(common, record) != before:
        raise Blocked("Experiment changed before removal")
    with progress.writing(*steps[0]):
        store.write_record(path, removing)
    if saved is not None:
        with checking("Backup changed before removal"):
            removal.verify_saved(saved, record, observation, before)
    if store.records(common).get(args.experiment_id) != removing or removal.preflight(common, removing) != before:
        raise Blocked("Experiment changed after removal was recorded")
    with progress.writing(*steps[1]):
        removal.remove_worktree(context.root, w)
    removed = {**removing, "phase": "removed"}
    with progress.writing(*steps[2]):
        store.write_record(path, removed)
    return removed, tuple(progress.effects)
