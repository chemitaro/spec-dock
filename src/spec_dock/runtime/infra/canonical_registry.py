"""The registry of catalogs this user's periodic job syncs: `<state root>/canonical-registry.json` (contract C9)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Final

from spec_dock.runtime.domain.canonical_sync_state import StateFormatError, SyncRegistry
from spec_dock.runtime.infra.canonical_state import directory_lock, read_json, read_unique_json, write_json_atomic

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

REGISTRY_FILE: Final = "canonical-registry.json"


class RegistryUnreadable(Exception):
    """The registry is unreadable, malformed or of an unknown version; it is never overwritten."""

    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f"{path}: {reason}")
        self.path = path
        self.reason = reason


def registry_path(root: Path) -> Path:
    return root / REGISTRY_FILE


def is_unregistered(root: Path, catalog: str) -> bool:
    """True only when a readable registry lacks the catalog; an unreadable one is not proof of removal."""
    try:
        return read_registry(root).entry_for(catalog) is None
    except RegistryUnreadable:
        return False


def read_registry(root: Path, *, lossless: bool = False) -> SyncRegistry:
    """Normally missing means empty. Lossless mode requires a present file that can be rewritten intact."""
    path = registry_path(root)
    try:
        if lossless:
            payload = read_unique_json(path)
            registry = SyncRegistry.from_json(payload)
            encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False)
            encoded.encode("utf-8")
            if encoded != json.dumps(registry.to_json(), sort_keys=True, ensure_ascii=False):
                raise ValueError("rewriting the registry would change or discard fields")
            return registry
        payload = read_json(path)
    except (OSError, ValueError, RecursionError) as error:
        raise RegistryUnreadable(path, str(error)) from error
    if payload is None:
        return SyncRegistry(None, ())
    try:
        return SyncRegistry.from_json(payload)
    except StateFormatError as error:
        raise RegistryUnreadable(path, str(error)) from error


def write_registry_locked(root: Path, registry: SyncRegistry) -> None:
    """Write the registry while the caller holds directory_lock(root) (canonical link steps 6a-6b)."""
    write_json_atomic(root, REGISTRY_FILE, registry.to_json())


def update_registry(
    root: Path, mutate: Callable[[SyncRegistry], SyncRegistry], *, timeout: float = 10.0
) -> tuple[SyncRegistry, SyncRegistry]:
    """Re-read under a flock on the state root, apply `mutate`, write when it changed; return (before, after)."""
    with directory_lock(root, timeout=timeout):
        before = read_registry(root)
        after = mutate(before)
        if after != before:
            write_json_atomic(root, REGISTRY_FILE, after.to_json())
        return before, after
