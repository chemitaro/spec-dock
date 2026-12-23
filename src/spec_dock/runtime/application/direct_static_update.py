"""Preserve and replace only hash-verified static files in one worktree."""

from __future__ import annotations

from dataclasses import dataclass
import errno
import os
from pathlib import Path
import secrets
import shlex
import stat
import sys
import tempfile
from typing import TYPE_CHECKING

from spec_dock.runtime.application.project_context import resolve_context
from spec_dock.runtime.application.version_guidance import compare_observation, version_diagnostic
from spec_dock.runtime.application.worktree_inventory import InventoryChanged, verify_record
from spec_dock.runtime.infra.file_publication import (
    DirectoryCreationIncomplete,
    FilePublicationIncomplete,
    FileRetirementIncomplete,
    FileSnapshot,
    create_missing_parents,
    publish_file,
    read_regular_file,
    retire_file,
    verify_existing_parent,
)
from spec_dock.runtime.infra.git_cli import worktree_list
from spec_dock.runtime.infra.git_process import GitProcessError
from spec_dock.runtime.infra.json_store import open_guarded_directory
from spec_dock.runtime.infra.migration_backup import (
    BackupDestinationError,
    BackupTree,
    MigrationBackupIncomplete,
    VerifiedBackup,
    create_verified_backup,
)
from spec_dock.runtime.infra.static_assets import RETIRED_SKILL_SLOTS, package_retired_assets
from spec_dock.runtime.infra.tree_backup import copy_bytes_at, tree_digest
from spec_dock.runtime.infra.version_marker import VERSION_FILE, MarkerObservation, observe_marker
from spec_dock.runtime.presentation.command_data import DiagnosticData, FamilyData
from spec_dock.runtime.presentation.envelope import Diagnostic, Effect, OperationResult, RecoveryInstructions

if TYPE_CHECKING:
    import argparse

    from spec_dock.runtime.application.contracts import GitWorktreeRecord
    from spec_dock.runtime.application.project_context import GitContext, ProjectContext
    from spec_dock.runtime.infra.static_assets import StaticAsset


def update_static_assets(
    namespace: argparse.Namespace, git: GitContext, assets: tuple[StaticAsset, ...], data: dict[str, object]
) -> OperationResult[object]:
    import hashlib

    context = resolve_context(str(git.root), git.root, timeout=namespace.timeout)
    context.require_writer()
    uninstall = namespace.command_path == "installation uninstall"
    inputs: dict[str, FileSnapshot | None] = {
        "spec-dock/workspace.json": read_regular_file(git.root / "spec-dock/workspace.json")
    }
    if not uninstall:
        marker = observe_marker(git.root)
        version = compare_observation(str(data["package_version"]), marker)
        if version.reason == "package_invalid" or version.relation == "package_older":
            diagnostic = version_diagnostic(git.root, version)
            return OperationResult(
                namespace.command_path,
                "failed",
                DiagnosticData(),
                3,
                error=diagnostic,
                recovery=RecoveryInstructions((str(diagnostic.details["next_step"]),)),
            )
        markers = [asset for asset in assets if asset.path == VERSION_FILE]
        if len(markers) != 1 or markers[0].init_only or markers[0].payload != f"{version.package}\n".encode("ascii"):
            raise ValueError("invalid package version marker")
        inputs[VERSION_FILE] = _marker_input(marker)
        if version.reason == "invalid":
            raise ValueError(f"static resource is modified or unknown; merge manually: {VERSION_FILE}")
    changed: list[StaticAsset] = []
    retired: list[str] = []
    for asset in assets:
        if asset.init_only or (uninstall and asset.path == "spec-dock/.gitignore"):
            continue
        if not uninstall and asset.path == VERSION_FILE:
            snapshot = inputs[VERSION_FILE]
        else:
            path = git.root / asset.path
            verify_existing_parent(path)
            snapshot = _read_static_file(path) if os.path.lexists(path) else None
        if snapshot is None:
            inputs[asset.path] = None
            if not uninstall:
                changed.append(asset)
            continue
        digest = hashlib.sha256(snapshot.payload).hexdigest()
        if digest != asset.sha256 and digest not in asset.known_old_sha256:
            raise ValueError(f"static resource is modified or unknown; merge manually: {asset.path}")
        inputs[asset.path] = snapshot
        if uninstall:
            retired.append(asset.path)
        elif digest != asset.sha256:
            changed.append(asset)
    kinds = {
        asset.path: "installation.create" if inputs[asset.path] is None else "installation.change" for asset in changed
    }
    for retired_asset in package_retired_assets():
        if _linked_host_slot(git.root, retired_asset.path):
            continue
        path = git.root / retired_asset.path
        verify_existing_parent(path)
        if os.path.lexists(path):
            snapshot = _read_static_file(path)
            if hashlib.sha256(snapshot.payload).hexdigest() not in retired_asset.known_old_sha256:
                raise ValueError(f"legacy static resource is modified or unknown; merge manually: {retired_asset.path}")
            inputs[retired_asset.path] = snapshot
            retired.append(retired_asset.path)
        else:
            inputs[retired_asset.path] = None
    # A published marker must never precede ordinary changes or retirements.
    replacements = {asset.path: asset for asset in changed}
    order = [name for name in replacements if name != VERSION_FILE]
    order.extend(retired)
    kinds.update(dict.fromkeys(retired, "installation.retire"))
    if VERSION_FILE in replacements:
        order.append(VERSION_FILE)

    def inventory_snapshot() -> list[GitWorktreeRecord]:
        return worktree_list(git.root, timeout=namespace.timeout)

    inventory = inventory_snapshot()
    if not inventory or any(item.inventory_error is not None for item in inventory):
        raise ValueError("native Git worktree inventory is incomplete")
    roots = tuple(item.path for item in inventory)
    destination = None
    if uninstall:
        backup = _backup_destination(namespace.backup_dir, context, roots)
    else:
        destination = update_backup_destination(namespace.backup_dir, context, roots)
        backup = destination.path if destination else None
    if not changed and not retired:
        if not uninstall:
            _verify_marker(git.root, inputs[VERSION_FILE])
        return OperationResult(
            namespace.command_path,
            "planned" if namespace.dry_run else "unchanged",
            FamilyData("installation", {**data, "can_apply": True, "blockers": ()} if namespace.dry_run else data),
            0,
        )
    if not namespace.dry_run and (backup is None or not namespace.yes):
        if not uninstall:
            reason = "missing --backup-dir" if backup is None else "missing --yes"
            raise _backup_error(f"{reason}. Changes require --backup-dir ABS and --yes")
        raise ValueError("static installation changes require --backup-dir ABS and --yes")
    data["backup_path"] = str(backup) if backup is not None else None
    verified: VerifiedBackup | None = None

    def verify() -> None:
        fresh = resolve_context(str(git.root), git.root, timeout=namespace.timeout)
        fresh.require_writer()
        if (fresh.clone_identity, fresh.worktree_identity) != (context.clone_identity, context.worktree_identity):
            raise InventoryChanged(git.root, "identity")
        if fresh.branch != context.branch:
            raise InventoryChanged(git.root, "branch")
        if fresh.head != context.head:
            raise InventoryChanged(git.root, "head")
        records = inventory_snapshot()
        current = {item.path: item for item in records}
        if len(current) != len(records) or len(set(roots)) != len(roots):
            raise InventoryChanged(git.root, "duplicate")
        paths = current.keys() ^ set(roots)
        if paths:
            path = min(paths)
            raise InventoryChanged(path, "added" if path in current else "removed")
        for item in inventory:
            verify_record(item, current[item.path], sibling=item.path != git.root)
        if destination is not None:
            destination.verify()
        if verified is not None:
            verified.verify()
        for name, snapshot in inputs.items():
            if not uninstall and name == VERSION_FILE:
                _verify_marker(git.root, snapshot)
                continue
            if os.path.lexists(git.root / name) if snapshot is None else read_regular_file(git.root / name) != snapshot:
                raise ValueError(f"static update input changed: {name}")

    verify()
    if namespace.dry_run:
        data.update({
            "can_apply": True,
            "blockers": (),
            "planned_paths": tuple(name for name in order if name in replacements),
            "planned_retired_paths": tuple(retired),
            "required_apply_arguments": ("--backup-dir ABS", "--yes"),
        })
        return OperationResult(
            namespace.command_path,
            "planned",
            FamilyData("installation", data),
            0,
            effects=(
                Effect("backup", "planned", str(backup) if backup is not None else None),
                *(Effect(kinds[name], "planned", name) for name in order),
            ),
            warnings=_missing_skill_links(git.root, retired, uninstall=uninstall),
        )
    assert backup is not None
    try:
        with tempfile.TemporaryDirectory(prefix=".specdock-static-backup-") as temporary:
            captured = Path(temporary).resolve(strict=True)
            descriptor = open_guarded_directory(captured)
            try:
                for name in order:
                    backup_snapshot = inputs[name]
                    if backup_snapshot is not None:
                        copy_bytes_at(descriptor, Path(name), backup_snapshot.payload, backup_snapshot.mode)
            finally:
                os.close(descriptor)
            verified = create_verified_backup(
                backup,
                (BackupTree(captured, Path("static"), tree_digest(captured)),),
                verify=verify,
                expected_parent=destination.parent_identity if destination else None,
            )
    except BackupDestinationError as error:
        if uninstall:
            raise
        raise _backup_error(str(error)) from error
    except MigrationBackupIncomplete as error:
        data.update({"backup_verified": error.backup_verified, "restore_verified": error.restore_verified})
        return _incomplete(
            namespace,
            data,
            [
                Effect("backup", "succeeded" if error.backup_verified else "unknown", str(backup)),
                *(Effect(kinds[name], "not_attempted", name) for name in order),
            ],
            error,
        )
    except (OSError, ValueError, RuntimeError) as error:
        if verified is None:
            raise
        data.update({"backup_verified": True, "restore_verified": True})
        return _incomplete(
            namespace,
            data,
            [
                Effect("backup", "succeeded", str(backup)),
                *(Effect(kinds[name], "not_attempted", name) for name in order),
            ],
            error,
        )
    data.update({"backup_verified": True, "restore_verified": True})
    effects: list[Effect] = [Effect("backup", "succeeded", str(backup))]
    applied: list[str] = []
    created: list[str] = []
    removed: list[str] = []
    attempted: str | None = None
    stage: Path | None = None

    def created_directory(path: Path) -> None:
        relative = path.relative_to(git.root).as_posix()
        created.append(relative)
        effects.append(Effect("installation.directory", "succeeded", relative))

    try:
        for name in order:
            attempted = name
            if name not in replacements:
                removal_snapshot = inputs[name]
                assert removal_snapshot is not None
                retire_file(git.root / name, expected=removal_snapshot, verify=verify)
                removed.append(name)
                effects.append(Effect(kinds[name], "succeeded", name))
                attempted = None
                inputs[name] = None
                continue
            asset = replacements[name]
            path = git.root / asset.path
            create_missing_parents(git.root, path, on_created=created_directory, verify=verify)
            stage = path.parent / f".install-{secrets.token_hex(16)}.tmp"
            original = inputs[asset.path]
            published = publish_file(
                path,
                asset.payload,
                stage_name=stage.name,
                verify=verify,
                expected=original,
                mode=original.mode if original is not None else asset.mode,
                preserve_mode=True,
                reader=_read_marker_file if asset.path == VERSION_FILE else read_regular_file,
            )
            (created if original is None else applied).append(asset.path)
            effects.append(Effect(kinds[asset.path], "succeeded", asset.path))
            attempted = None
            stage = None
            inputs[asset.path] = published
        verify()
    except (OSError, ValueError, RuntimeError) as error:
        if isinstance(error, DirectoryCreationIncomplete):
            effects.append(Effect("installation.directory", "unknown", error.path.relative_to(git.root).as_posix()))
        elif isinstance(error, FilePublicationIncomplete) and attempted is not None:
            if error.confirmed:
                (created if kinds[attempted] == "installation.create" else applied).append(attempted)
            effects.append(Effect(kinds[attempted], "succeeded" if error.confirmed else "unknown", attempted))
        elif isinstance(error, FileRetirementIncomplete) and attempted is not None:
            if error.confirmed:
                removed.append(attempted)
            effects.append(Effect("installation.retire", "succeeded" if error.confirmed else "unknown", attempted))
        if stage is not None and os.path.lexists(stage):
            effects.append(Effect("installation.stage", "unknown", stage.relative_to(git.root).as_posix()))
        covered = {
            item.target
            for item in effects
            if item.kind in ("installation.change", "installation.create", "installation.retire")
        }
        effects.extend(Effect(kinds[name], "not_attempted", name) for name in order if name not in covered)
        data["changed_paths"] = tuple(applied)
        data["created_paths"] = tuple(created)
        data["retired_paths"] = tuple(removed)
        return _incomplete(
            namespace,
            data,
            effects,
            error,
            target=attempted,
            warnings=_missing_skill_links(git.root, removed, uninstall=uninstall),
        )
    data["changed_paths"] = tuple(applied)
    data["created_paths"] = tuple(created)
    data["retired_paths"] = tuple(removed)
    return OperationResult(
        namespace.command_path,
        "succeeded",
        FamilyData("installation", data),
        0,
        effects=tuple(effects),
        warnings=_missing_skill_links(git.root, removed, uninstall=uninstall),
    )


def _missing_skill_links(root: Path, retired: list[str], *, uninstall: bool) -> tuple[Diagnostic, ...]:
    """One warning per retired `.claude/skills` slot: Claude Code no longer sees that skill without its link.

    Uninstall also removes the `.agents/skills` targets, so a link would have nothing to reach.
    """
    if uninstall:
        return ()
    warnings: list[Diagnostic] = []
    for slot in RETIRED_SKILL_SLOTS:
        if not any(name.startswith(f"{slot}/") for name in retired):
            continue
        link_target = f"../../.agents/skills/{Path(slot).name}"
        command = (
            f"cd {shlex.quote(str(root))} && find {slot} -mindepth 1 -depth -type d -empty -delete"
            f" && rmdir {slot} && ln -s {link_target} {slot}"
        )
        warnings.append(
            Diagnostic(
                "CLAUDE_SKILL_LINK_MISSING",
                f"{slot}: the retired copy leaves no link to {link_target}, so Claude Code cannot see this skill;"
                f" SpecDock does not create the link. After the update, run sync-project-skills in Claude Code"
                f" or: {command}",
                {"slot": slot, "link_target": link_target, "command": command},
            )
        )
    return tuple(warnings)


def _linked_host_slot(root: Path, name: str) -> bool:
    """A retired host skill slot reached through a symbolic link belongs to the host, not SpecDock."""
    slot = next((slot for slot in RETIRED_SKILL_SLOTS if name.startswith(f"{slot}/")), None)
    if slot is None:
        return False
    directory = root
    for part in Path(slot).parts:
        directory /= part
        if directory.is_symlink():
            return True
        if not directory.is_dir():
            return False
    return False


def _marker_input(observation: MarkerObservation) -> FileSnapshot | None:
    if observation.reason == "unreadable":
        raise OSError("cannot read installation version marker") from observation.error
    if observation.reason == "invalid":
        raise ValueError(f"static resource is modified or unknown; merge manually: {VERSION_FILE}")
    if observation.reason in ("unsafe", "changed"):
        raise ValueError(f"installation version marker is {observation.reason}")
    return observation.snapshot


def _verify_marker(root: Path, expected: FileSnapshot | None) -> None:
    if _marker_input(observe_marker(root)) != expected:
        raise ValueError(f"static update input changed: {VERSION_FILE}")


def _read_marker_file(path: Path) -> FileSnapshot:
    snapshot = _marker_input(observe_marker(path.parents[2], name=path.name))
    if snapshot is None:
        raise ValueError("installation version marker disappeared")
    return snapshot


def _read_static_file(path: Path) -> FileSnapshot:
    try:
        return read_regular_file(path)
    except OSError as error:
        if error.errno in (errno.ELOOP, errno.ENOTDIR):
            raise ValueError(f"static resource must be an unredirected regular file: {path}") from error
        raise


def _backup_error(reason: str) -> ValueError:
    return ValueError(
        f"{reason}. Use --backup-dir with an absolute path without '..', an existing external parent"
        " outside all worktrees, Git metadata and the installed package and its environment,"
        " and an unused final name, for example /absolute/external/new-backup."
    )


def _root_error(root: Path) -> ValueError:
    return _backup_error(
        f"cannot verify protected root {root}. Changing the backup path alone cannot fix this."
        " Restore access to the root or check its registration with git worktree list --porcelain before retrying"
    )


def _identity(info: os.stat_result) -> tuple[int, int]:
    return info.st_dev, info.st_ino


@dataclass(frozen=True)
class UpdateBackup:
    path: Path
    parent_identity: tuple[int, int]
    protected: tuple[Path, ...]
    root_identities: tuple[tuple[int, int], ...]

    def verify(self) -> None:
        identities = _check_external(self.path, self.protected)
        if identities != self.root_identities:
            raise _backup_error("protected root changed during backup")
        try:
            descriptor = open_guarded_directory(self.path.parent)
            try:
                if _identity(os.fstat(descriptor)) != self.parent_identity:
                    raise _backup_error("backup parent changed")
            finally:
                os.close(descriptor)
        except (OSError, RuntimeError) as error:
            raise _backup_error("backup parent changed") from error


def _overlap(path: Path, root: Path) -> bool:
    return path.is_relative_to(root) or root.is_relative_to(path)


def _check_external(path: Path, roots: tuple[Path, ...]) -> tuple[tuple[int, int], ...]:
    try:
        ancestors = {_identity(parent.stat()) for parent in path.parents}
    except (OSError, RuntimeError) as error:
        raise _backup_error("backup parent unavailable") from error
    identities = []
    for root in roots:
        try:
            resolved = root.resolve(strict=True)
            info = resolved.stat()
            if not stat.S_ISDIR(info.st_mode) or _identity(root.stat()) != _identity(info):
                raise ValueError("invalid protected directory")
        except (OSError, RuntimeError, ValueError) as error:
            raise _root_error(root) from error
        if _overlap(path, resolved) or _identity(info) in ancestors:
            raise _backup_error("backup overlaps a protected area")
        identities.append(_identity(info))
    return tuple(identities)


def update_backup_destination(
    value: str | None, context: ProjectContext, roots: tuple[Path, ...]
) -> UpdateBackup | None:
    if value is None:
        return None
    requested = Path(value)
    if not requested.is_absolute() or ".." in requested.parts or not requested.name:
        raise _backup_error("invalid backup path")
    try:
        package = Path(__file__).resolve(strict=True).parents[2]
    except (OSError, RuntimeError) as error:
        raise _root_error(Path(__file__).parents[2]) from error
    protected = (*roots, context.root, context.common_dir, Path(sys.prefix), package)
    if any(_overlap(requested, root) for root in protected):
        raise _backup_error("backup overlaps a protected area")
    try:
        parent = requested.parent.resolve(strict=True)
        descriptor = open_guarded_directory(parent)
        try:
            identity = _identity(os.fstat(descriptor))
            if identity != _identity(requested.parent.stat()):
                raise _backup_error("backup parent changed")
            try:
                os.lstat(requested.name, dir_fd=descriptor)
            except FileNotFoundError:
                pass
            else:
                raise _backup_error("backup destination already exists")
        finally:
            os.close(descriptor)
    except (OSError, RuntimeError) as error:
        raise _backup_error("backup parent unavailable") from error
    path = parent / requested.name
    return UpdateBackup(path, identity, protected, _check_external(path, protected))


def _backup_destination(value: str | None, context: ProjectContext, roots: tuple[Path, ...]) -> Path | None:
    if value is None:
        return None
    backup = Path(value)
    if not backup.is_absolute() or ".." in backup.parts:
        raise ValueError("--backup-dir must be an absolute path without traversal")
    if os.path.lexists(backup):
        raise ValueError("backup destination already exists")
    if any(parent.is_symlink() for parent in (backup.parent, *backup.parent.parents)):
        raise ValueError("backup parent must not be redirected")
    descriptor = open_guarded_directory(backup.parent)
    os.close(descriptor)
    protected = (*roots, context.common_dir, Path(sys.prefix).resolve(), Path(__file__).resolve().parents[2])
    if any(backup.is_relative_to(root) or root.is_relative_to(backup) for root in protected):
        raise ValueError("backup must be outside all clone worktrees, Git metadata and installed package areas")
    return backup


def _incomplete(
    namespace: argparse.Namespace,
    data: dict[str, object],
    effects: list[Effect],
    error: BaseException,
    *,
    target: str | None = None,
    warnings: tuple[Diagnostic, ...] = (),
) -> OperationResult[object]:
    native = error
    while native.__cause__ is not None:
        native = native.__cause__
    details = native.details() if isinstance(native, GitProcessError) else {}
    # Exception messages and filenames can contain private absolute paths.
    if isinstance(native, InventoryChanged):
        details.update(native.details)
    details["exception_type"] = type(native).__name__
    if isinstance(native, OSError) and native.errno is not None:
        details["errno"] = native.errno
    if target is not None:
        details["target"] = target
    return OperationResult(
        namespace.command_path,
        "partial",
        FamilyData("installation", data),
        6,
        effects=tuple(effects),
        warnings=warnings,
        error=Diagnostic(
            "INSTALLATION_INCOMPLETE", "static update stopped; inspect the preserved backup and actual paths", details
        ),
        recovery=RecoveryInstructions((
            "Inspect preserved, applied and remaining static paths before a new explicit operation; no journal or automatic rollback.",
        )),
    )
