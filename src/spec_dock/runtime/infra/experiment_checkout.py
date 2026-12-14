"""Publish raw files without filters, hooks or shared sidecar objects."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

from spec_dock.runtime.infra.experiment_git import blobs, check_configuration, git, head, tree
from spec_dock.runtime.infra.experiment_store import put_marker, regular

if TYPE_CHECKING:
    from pathlib import Path

    from spec_dock.runtime.infra.experiment_git import Files, Tree
    from spec_dock.runtime.infra.experiment_store import Record


def checkout(root: Path, code: str, product: Tree) -> None:
    check_configuration(root)
    git(root, "read-tree", code)
    git(root, "checkout-index", "--all")
    for name, (mode, raw) in blobs(root, product).items():
        path = root / name
        if mode == "120000":
            if os.fsencode(os.readlink(path)) != raw:  # noqa: PTH115 - preserve the literal link target
                raise ValueError(f"Changed product link {name}")
        elif regular(path) != raw or bool(path.stat().st_mode & 0o100) != (mode == "100755"):
            raise ValueError(f"Changed product file {name}")


def initialize(side: Path, record: Record, files: Files) -> str:
    side.mkdir(mode=0o700)
    put_marker(side, record)
    git(side, "init", "--quiet", "--template=", "--initial-branch=main")
    exclude = side / ".git/info/exclude"
    exclude.parent.mkdir(exist_ok=True)
    exclude.write_text("/spec-dock/.agent/experiment.json\n**/.workbench/*\n!**/.workbench/README.md\n")
    index = bytearray()
    for name, (mode, raw) in files.items():
        path = side / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
        path.chmod(int(mode, 8) & 0o777)
        oid = git(side, "hash-object", "--no-filters", "-w", "--stdin", data=raw).strip()
        index.extend(mode.encode() + b" " + oid + b"\t" + name.encode() + b"\0")
    git(side, "update-index", "-z", "--index-info", data=bytes(index))
    git(
        side,
        "-c",
        "user.name=SpecDock",
        "-c",
        "user.email=experiment@localhost",
        "commit",
        "-qm",
        f"Base {record['base']}",
    )
    initial = head(side)
    if blobs(side, tree(side, initial)) != files or git(side, "status", "--porcelain", "-z", "--untracked-files=all"):
        raise ValueError("Initial sidecar does not match the source")
    return initial
