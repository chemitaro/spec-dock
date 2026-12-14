"""Read four independent views of a sidecar without refreshing its index."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from spec_dock.runtime.domain.canonical_layout import scope_relative
from spec_dock.runtime.infra.experiment_git import Files, Tree, blobs, git, head, tree
from spec_dock.runtime.infra.experiment_store import MARKER, regular

if TYPE_CHECKING:
    from spec_dock.runtime.infra.experiment_store import Record


def index_tree(root: Path) -> Tree:
    entries: Tree = {}
    for raw in git(root, "ls-files", "--stage", "-z").split(b"\0"):
        if not raw:
            continue
        info, name = raw.split(b"\t", 1)
        mode, oid, stage = info.decode().split()
        if stage != "0":
            raise ValueError("Unmerged index")
        entries[name.decode()] = (mode, oid)
    return entries


@dataclass(frozen=True)
class Observation:
    initial: Files
    final: Files
    changes: dict[str, bool]
    ignored: frozenset[str]


def observe(record: Record) -> Observation:
    side = Path(str(record["sidecar"]))
    scopes = [str(record["issue"]), *list_of_strings(record["ancestors"])]
    prefixes = tuple(str(scope_relative(scope)) + "/" for scope in scopes)
    initial = blobs(side, tree(side, str(record["initial"])))
    current = head(side)
    committed = blobs(side, tree(side, current))
    index = blobs(side, index_tree(side))
    tracked = initial.keys() | committed.keys() | index.keys()
    for files in (initial, committed, index):
        if any(mode not in ("100644", "100755") or not name.startswith(prefixes) for name, (mode, _) in files.items()):
            raise ValueError("Unexpected path or mode in specification tree")
    disk: Files = {}
    pending = list(side.iterdir())
    while pending:
        path = pending.pop()
        name = str(path.relative_to(side))
        if name == ".git" or name.startswith(".git/") or name == MARKER:
            continue
        if path.is_symlink() or path.name.casefold() == ".git":
            raise ValueError(f"Unexpected link or nested repository: {name}")
        if path.is_dir():
            pending.extend(path.iterdir())
            continue
        if not name.startswith(prefixes):
            raise ValueError(f"File outside experiment scopes: {name}")
        disk[name] = ("100755" if path.stat().st_mode & 0o100 else "100644", regular(path))
    new = disk.keys() - tracked
    ignored = set()
    if new:
        excludes = git(side, "config", "--null", "--path", "--get", "core.excludesFile", allowed=(0, 1))
        options = ("-c", "core.excludesFile=" + excludes.removesuffix(b"\0").decode()) if excludes else ()
        raw = git(
            side,
            *options,
            "check-ignore",
            "--no-index",
            "-z",
            "--stdin",
            data=b"".join(name.encode() + b"\0" for name in new),
            allowed=(0, 1),
        )
        ignored = {name.decode() for name in raw.split(b"\0") if name}
    final = {name: item for name, item in disk.items() if name not in ignored}
    changes = {
        "committed": current != record["initial"],
        "staged": index != committed,
        "unstaged": any(disk.get(name) != index.get(name) for name in tracked),
        "untracked": bool(new - ignored),
        "ignored": bool(ignored),
    }
    return Observation(initial, final, changes, frozenset(ignored))


def list_of_strings(value: object) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError("Invalid scope list")
    return value
