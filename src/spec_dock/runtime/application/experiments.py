"""Coordinator operations for local specification experiments."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from spec_dock.runtime.application.experiment_remove import remove
from spec_dock.runtime.application.experiment_source import prepare
from spec_dock.runtime.domain.experiment_errors import BackupFailure, Blocked, GitFailure, checking
from spec_dock.runtime.domain.experiment_patch import make_patch
from spec_dock.runtime.infra import experiment_store as store
from spec_dock.runtime.infra.experiment_checkout import checkout, initialize
from spec_dock.runtime.infra.experiment_files import observe
from spec_dock.runtime.infra.experiment_git import git, git_timeout
from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import (
    Diagnostic,
    Effect,
    OperationResult,
    RecoveryInstructions,
    redact_text,
)

if TYPE_CHECKING:
    import argparse
    from collections.abc import Iterator

    from spec_dock.runtime.application.project_context import ProjectContext


@dataclass
class Progress:
    effects: list[Effect] = field(default_factory=list)
    hidden: str | None = None
    stage: str = "preflight"
    paths: dict[str, str] = field(default_factory=dict)
    locator: store.Record = field(default_factory=dict)

    def locate(self, common: Path, experiment_id: str, saved: Path) -> None:
        relative = f"spec-dock-experiments/v1/saved/{experiment_id}"
        ref = {"base": "git_common_dir", "relative": relative, "experiment_id": experiment_id}
        if not common.is_absolute() or saved != common / relative or any(redact_text(v) != v for v in ref.values()):
            raise Blocked("Cannot safely identify the backup destination")
        self.locator = {"saved_ref": ref, "saved": public_path(str(saved))}

    @contextmanager
    def writing(self, kind: str, target: Path) -> Iterator[None]:
        self.stage = kind
        try:
            yield
        except (OSError, ValueError):
            if kind == "experiment.reserve" and store.confirmed_absent(target):
                raise
            self.effects.append(Effect(kind, "unknown", str(target)))
            raise
        self.effects.append(Effect(kind, "succeeded", str(target)))
        self.stage = "verify"


class NotFound(Blocked):
    pass


def hidden_destination(record: store.Record) -> str | None:
    if any(redact_text(str(record[key])) != record[key] for key in ("worktree", "sidecar")):
        return (
            f"Redaction would change the path. Match ID {record['experiment_id']} to the original path "
            "in its private record before using experiment remove --save."
        )
    return None


def recovery_view(record: store.Record, reason: str) -> store.Record:
    return {
        **record,
        "worktree": None,
        "sidecar": None,
        "identity": None,
        "editable": False,
        "state": "invalid" if record["phase"] == "ready" else record["phase"],
        "reason": reason,
    }


def public_path(path: str) -> str | None:
    return path if redact_text(path) == path else None


def public_record(record: store.Record) -> store.Record:
    identity = record.get("identity")
    if isinstance(identity, dict) and any(
        not isinstance(item, dict) or not public_path(str(item.get("path"))) for item in identity.values()
    ):
        return {**record, "identity": None}
    return record


def public_effects(effects: tuple[Effect, ...]) -> tuple[Effect, ...]:
    return tuple(
        Effect(item.kind, item.status, None) if item.target and redact_text(item.target) != item.target else item
        for item in effects
    )


def inspect_record(common: Path, record: store.Record) -> store.Record:
    if record["disposition"] == "save":
        progress = Progress()
        progress.locate(common, str(record["experiment_id"]), Path(str(record["saved"])))
        record = {**record, **progress.locator}
    if reason := hidden_destination(record):
        return recovery_view(record, reason)
    result = {**record, "state": record["phase"], "editable": False}
    if record["phase"] == "ready":
        try:
            store.verify(common, record)
            observation = observe(record)
        except (OSError, ValueError) as exc:
            result.update(
                state="missing" if isinstance(exc, FileNotFoundError) else "invalid",
                reason="Experiment files are missing or invalid",
            )
        else:
            result.update(editable=True, changes=observation.changes)
    return public_record(result)


def perform(
    namespace: argparse.Namespace, context: ProjectContext, *, apply: bool, progress: Progress
) -> tuple[dict[str, object], tuple[Effect, ...]]:
    if namespace.command_path == "experiment create":
        common = context.common_dir
        path = store.private_dir(common, "records") / (namespace.experiment_id + ".json")
        existing = store.records(common)
        if namespace.experiment_id in existing or any(
            item["phase"] != "removed" and item["worktree"] == namespace.path for item in existing.values()
        ):
            raise Blocked("Experiment ID or path already reserved")
        source = prepare(namespace, context)
        w, s, record = source.worktree, source.sidecar, source.record
        if hidden_destination(record):
            raise Blocked("Redaction would change the destination. Choose another physical path.")
        steps = [
            ("experiment.reserve", path),
            ("git.worktree.add", w),
            ("experiment.marker", w / store.MARKER),
            ("experiment.checkout", w),
            ("experiment.sidecar", s),
            ("experiment.link", w / store.LINK),
            ("experiment.ready", path),
        ]
        if not apply:
            return record, tuple(Effect(kind, "planned", str(target)) for kind, target in steps)
        progress.paths.update(worktree=str(w), sidecar=str(s), record=str(path))
        store.private_dir(common, "records", create=True)
        with progress.writing(*steps[0]):
            store.write_record(path, record, new=True)
        with progress.writing(*steps[1]):
            git(context.root, "worktree", "add", "--detach", "--no-checkout", str(w), str(record["code"]))
        with progress.writing(*steps[2]):
            store.put_marker(w, record)
        with progress.writing(*steps[3]):
            checkout(w, str(record["code"]), source.product)
        with progress.writing(*steps[4]):
            record["initial"] = initialize(s, record, source.files)
        with progress.writing(*steps[5]):
            (w / store.LINK).symlink_to(".agent/experiment-spec")
        record["identity"] = store.identify(common, w, s)
        store.verify(common, record)
        for target in (store.MARKER, store.SIDECAR, store.LINK):
            git(w, "check-ignore", "--", target)
        if git(w, "status", "--porcelain", "-z", "--untracked-files=all"):
            raise Blocked("Product checkout is not clean")
        record.update(phase="ready", digest=store.digest(s))
        with progress.writing(*steps[6]):
            store.write_record(path, record)
        return record, tuple(progress.effects)
    common = context.common_dir
    records = {key: value for key, value in store.records(common).items() if value["phase"] != "removed"}
    if namespace.command_path == "experiment list":
        return {"items": [inspect_record(common, records[key]) for key in sorted(records)]}, ()
    found = records.get(namespace.experiment_id)
    if found is None:
        raise NotFound("Unknown experiment ID")
    if namespace.command_path == "experiment show":
        return inspect_record(common, found), ()
    progress.hidden = hidden_destination(found)
    if progress.hidden:
        if namespace.command_path != "experiment remove" or not namespace.save:
            raise Blocked("Private path required. Recover with experiment remove --save.")
    else:
        progress.paths.update(worktree=str(found["worktree"]), sidecar=str(found["sidecar"]))
    if found["phase"] != "ready":
        raise Blocked("Experiment is incomplete")
    try:
        store.verify(common, found)
        with checking("Sidecar integrity check failed"):
            saving = namespace.command_path == "experiment remove" and namespace.save
            snapshot = store.digest(Path(str(found["sidecar"]))) if saving else None
            observation = observe(found)
    except FileNotFoundError as exc:
        raise Blocked("Experiment files are missing") from exc
    if namespace.command_path == "experiment diff":
        patch = make_patch(observation.initial, observation.final)
        if any(redact_text(value) != value for entry in patch for value in entry.values()):
            raise Blocked("Redaction would change the patch. Recover original data with experiment remove --save.")
        return {
            **found,
            "state": "ready",
            "editable": True,
            "changes": observation.changes,
            "patch_version": 1,
            "patch": patch,
        }, ()
    result, effects = remove(namespace, context, found, observation, progress, snapshot=snapshot, apply=apply)
    if progress.hidden:
        return recovery_view(result, progress.hidden), public_effects(effects)
    return result, effects


def failure_reason(exc: OSError | ValueError, stage: str) -> str:
    if isinstance(exc, Blocked):
        return str(exc)
    if isinstance(exc, GitFailure):
        return "Git execution failed"
    if isinstance(exc, BackupFailure):
        return "Backup verification failed"
    if isinstance(exc, OSError):
        return "Backup write I/O failed" if stage.startswith("experiment.save") else "Experiment I/O failed"
    return "Experiment integrity check failed"


def run_experiment(namespace: argparse.Namespace, context: ProjectContext) -> OperationResult[object]:
    command = namespace.command_path
    changing = command in ("experiment create", "experiment remove")
    planned = namespace.dry_run or (changing and not namespace.yes)
    progress = Progress()
    try:
        with git_timeout(namespace.timeout), store.locked(context.common_dir):
            result, effects = perform(namespace, context, apply=changing and not planned, progress=progress)
    except (OSError, ValueError) as exc:
        io_failure = isinstance(exc, OSError)
        details = {
            "experiment_id": getattr(namespace, "experiment_id", None),
            "stage": progress.stage,
            **{k: v for k, v in progress.paths.items() if public_path(v)},
            **progress.locator,
        }
        return OperationResult(
            command,
            "partial" if progress.effects else "failed",
            FamilyData("experiment", {}),
            6 if progress.effects else 5 if io_failure else 4 if isinstance(exc, NotFound) else 3,
            effects=public_effects(tuple(progress.effects)),
            error=Diagnostic(
                "EXPERIMENT_IO_FAILED"
                if io_failure
                else "EXPERIMENT_NOT_FOUND"
                if isinstance(exc, NotFound)
                else "EXPERIMENT_BLOCKED",
                failure_reason(exc, progress.stage),
                details,
            ),
            recovery=RecoveryInstructions((
                "Have the coordinator check the private record against the ID, worktree inventory, markers and any backup. Preserve remaining files before cleanup.",
                *((progress.hidden,) if progress.hidden else ()),
            )),
        )
    result = {**public_record(result), **progress.locator}
    return OperationResult(
        command,
        "planned" if planned else "succeeded",
        FamilyData("experiment", result),
        0,
        effects=public_effects(effects),
    )
