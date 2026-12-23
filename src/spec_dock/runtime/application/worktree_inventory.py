"""Compare Git observations without treating sibling commits as conflicts."""

from __future__ import annotations

from dataclasses import fields
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from spec_dock.runtime.application.contracts import GitWorktreeRecord


class InventoryChanged(ValueError):
    code = "WORKTREE_INVENTORY_CHANGED"

    def __init__(self, path: str | Path, change: str) -> None:
        self.details: dict[str, object] = {"worktree": Path(path).name, "change": change}
        super().__init__("Git worktree or direct target changed")


def verify_record(before: GitWorktreeRecord, after: GitWorktreeRecord, *, sibling: bool) -> None:
    for field in fields(before):
        if sibling and field.name == "head":
            continue
        if getattr(before, field.name) != getattr(after, field.name):
            raise InventoryChanged(before.path, field.name)
