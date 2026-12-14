"""Read-only filesystem observations for a retired registration."""

from __future__ import annotations

import stat
from typing import TYPE_CHECKING

from spec_dock.runtime.infra.canonical_state import (
    CYCLE_LOCK_FILE,
    STATE_FILE,
    StateUnreadable,
    catalog_state_dir,
    read_catalog_state,
)

if TYPE_CHECKING:
    from pathlib import Path


def present(path: Path, *, file: bool = False) -> bool:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return False
    if not (stat.S_ISREG(mode) if file else stat.S_ISDIR(mode)):
        raise ValueError(f"unexpected type or symlink at {path}")
    return True


def missing_paths(main: Path, catalog: Path) -> tuple[str, ...]:
    if not all(present(part) for part in (*reversed(main.parents), main)):
        return ("main_checkout", "declaration", "catalog")
    if not present(catalog.parent):
        return ("declaration", "catalog")
    missing = []
    if not present(catalog.parent / "workspace.json", file=True):
        missing.append("declaration")
    if not present(catalog):
        missing.append("catalog")
    return tuple(missing)


def inspect_state(root: Path, catalog: str) -> bool:
    directory = catalog_state_dir(root, catalog)
    if not present(directory.parent) or not present(directory):
        return False
    for child in directory.iterdir():
        if child.name not in (STATE_FILE, CYCLE_LOCK_FILE) or not present(child, file=True):
            raise ValueError(f"unexpected or vanished state file: {child}")
        if child.name == STATE_FILE:
            state = read_catalog_state(root, catalog, unique=True)
            if state is None:
                raise StateUnreadable(child, "null or vanished state")
            if state.catalog != catalog:
                raise ValueError(f"{child} belongs to another catalog")
    return True
