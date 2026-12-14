"""Retire an exact registry entry without operating on the checkout or scheduler."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from spec_dock.runtime.application.canonical_errors import (
    CANONICAL_REGISTRY_UNREADABLE,
    CANONICAL_STATE_UNREADABLE,
    CanonicalCommandError,
)
from spec_dock.runtime.application.canonical_experiment import protected_error
from spec_dock.runtime.domain.canonical_layout import CATALOG_RELATIVE, exact_absolute_path
from spec_dock.runtime.infra.canonical_registry import RegistryUnreadable, read_registry, registry_path
from spec_dock.runtime.infra.canonical_state import StateUnreadable, catalog_state_dir
from spec_dock.runtime.infra.experiment_marker import read_experiment_marker
from spec_dock.runtime.infra.state_root import resolve_state_root
from spec_dock.runtime.infra.unregister import inspect_state, missing_paths, present
from spec_dock.runtime.presentation.command_data import FamilyData
from spec_dock.runtime.presentation.envelope import Effect, OperationResult

if TYPE_CHECKING:
    import argparse

    from spec_dock.runtime.domain.canonical_sync_state import RegistryEntry, SyncRegistry

NOTICE = (
    "Confirm retirement and check mounts. Remaining specs stop syncing automatically. "
    "The sync baseline, holds and errors will be lost. No automatic backup. A preview is not a backup or reservation. "
    "If needed, quiesce sync and back up the registry and target state first. "
    "Avoid concurrent edits, remove, manual sync or relinking. To register again, restore the checkout and declaration, "
    "inspect history and unsaved files, then run spec-dock canonical link. This cannot restore the old baseline or holds."
)


@dataclass(frozen=True)
class Registration:
    registry: SyncRegistry
    entry: RegistryEntry
    missing: tuple[str, ...]
    state_present: bool

    def data(self, root: Path) -> FamilyData:
        return FamilyData(
            "canonical-unregister",
            {
                "registry_path": str(registry_path(root)),
                "entry": self.entry.to_json(),
                "missing": self.missing,
                "state_path": str(catalog_state_dir(root, self.entry.catalog)),
                "state_present": self.state_present,
                "notice": NOTICE,
            },
        )


def _observe(root: Path, catalog: str) -> Registration:
    path = registry_path(root)
    registry = read_registry(root, lossless=True) if present(path, file=True) else None
    entries = [item for item in registry.catalogs if item.catalog == catalog] if registry else []
    if not entries or registry is None:
        raise CanonicalCommandError(
            "CANONICAL_NOT_REGISTERED",
            f"{catalog} not registered in {path}",
            recovery=("Check the registered path and state root.",),
        )
    entry = entries[0]
    main = Path(entry.main_checkout)
    if not exact_absolute_path(entry.main_checkout) or str(main / CATALOG_RELATIVE) != catalog:
        raise ValueError("registered checkout and catalog paths do not agree")
    directory = catalog_state_dir(root, catalog)
    if sum(catalog_state_dir(root, item.catalog) == directory for item in registry.catalogs) != 1:
        raise ValueError(f"duplicate registration or shared state key at {directory}")
    missing = missing_paths(main, Path(catalog))
    if "main_checkout" not in missing and (marker := read_experiment_marker(main)) is not None:
        raise protected_error(marker)
    if not missing:
        raise CanonicalCommandError(
            "CANONICAL_REGISTRATION_ACTIVE",
            f"checkout, declaration and catalog exist for {catalog}",
            recovery=("Inspect spec-dock canonical status and use spec-dock canonical remove --dry-run if needed.",),
        )
    return Registration(registry, entry, missing, inspect_state(root, catalog))


def run_unregister(namespace: argparse.Namespace, _cwd: Path) -> OperationResult[object]:
    catalog = namespace.catalog
    try:
        root = resolve_state_root(override=Path(namespace.state_root) if namespace.state_root else None).resolve()
        observed = _observe(root, catalog)
        return _plan(namespace, root, observed)
    except (RegistryUnreadable, StateUnreadable, OSError, ValueError, RuntimeError) as error:
        code = "CANONICAL_UNREGISTER_UNSAFE"
        if isinstance(error, RegistryUnreadable):
            code = CANONICAL_REGISTRY_UNREADABLE
        elif isinstance(error, StateUnreadable):
            code = CANONICAL_STATE_UNREADABLE
        raise CanonicalCommandError(
            code,
            f"{catalog}: {error}",
            recovery=(
                "Check mounts, permissions, registry and state contents. Preserve unexpected files before retrying.",
            ),
        ) from error


def _plan(namespace: argparse.Namespace, root: Path, observed: Registration) -> OperationResult[object]:
    catalog = observed.entry.catalog
    if namespace.yes and not namespace.dry_run:
        raise CanonicalCommandError("CANONICAL_UNREGISTER_UNSAFE", "Apply unavailable", recovery=("Use --dry-run.",))
    effects = [Effect("canonical.registry", "planned", str(registry_path(root)))]
    if observed.state_present:
        effects.append(Effect("canonical.state", "planned", str(catalog_state_dir(root, catalog))))
    return OperationResult(namespace.command_path, "planned", observed.data(root), 0, effects=tuple(effects))
