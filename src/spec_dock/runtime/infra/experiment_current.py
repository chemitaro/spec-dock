"""Verify the saved catalog against both its index and the physical Scope trees."""

from __future__ import annotations

import os
import stat
from typing import TYPE_CHECKING
import unicodedata

from spec_dock.runtime.infra.experiment_git import Files, blobs, git, head, tree
from spec_dock.runtime.infra.experiment_store import regular

if TYPE_CHECKING:
    from pathlib import Path


def require_ancestor(root: Path, base: str, current: str) -> None:
    if (
        git(root, "cat-file", "-t", base, allowed=(0, 128)).strip() != b"commit"
        or git(root, "merge-base", base, current, allowed=(0, 1)).strip() != base.encode()
    ):
        raise ValueError("Invalid catalog lineage")


def saved_files(root: Path, current: str, prefixes: list[str]) -> Files:
    entries = tree(root, current, *prefixes)
    index = {}
    for item in git(root, "ls-files", "--stage", "-z", "--", *prefixes).split(b"\0"):
        if item:
            meta, raw_name = item.split(b"\t", 1)
            mode, oid, stage = meta.decode().split()
            if stage != "0":
                raise ValueError("Unmerged catalog")
            index[raw_name.decode()] = (mode, oid)
    if index != entries:
        raise ValueError("Catalog index differs")
    saved = blobs(root, entries)
    missing = set(saved)
    untracked = []
    device = root.stat().st_dev
    pending = []
    for prefix in prefixes:
        directory = root
        for part in prefix.split("/"):
            names = [n.name for n in directory.iterdir() if n.name.casefold() == part.casefold()]
            directory /= part
            if (
                names != [part]
                or directory.is_symlink()
                or not directory.is_dir()
                or directory.stat().st_dev != device
                or directory.is_mount()
            ):
                raise ValueError("Unsafe Scope directory")
        pending.append(directory)
    while pending:
        directory = pending.pop()
        seen = set()
        for path in directory.iterdir():
            name = unicodedata.normalize("NFD", path.name.casefold())
            if name in seen or ".conflict-" in name or name == ".git":
                raise ValueError("Ambiguous catalog name")
            seen.add(name)
            info = path.lstat()
            if info.st_dev != device:
                raise ValueError("Unexpected device")
            if stat.S_ISDIR(info.st_mode):
                if path.is_mount() or (
                    str(directory.relative_to(root)) in prefixes
                    and name
                    in {
                        "requirement.cue",
                        "design.cue",
                        "plan.cue",
                        "requirement.md",
                        "design.md",
                        "plan.md",
                        "explanation.html",
                    }
                ):
                    raise ValueError("Unexpected mount")
                pending.append(path)
                continue
            relative = str(path.relative_to(root))
            if stat.S_ISLNK(info.st_mode):
                value = ("120000", os.readlink(os.fsencode(path)))  # noqa: PTH115 - preserve raw link bytes and redundant separators
            else:
                value = ("100755" if info.st_mode & 0o100 else "100644", regular(path))
            if relative not in saved:
                if (str(directory.relative_to(root)) in prefixes and name.endswith((".md", ".cue", ".html"))) or value[
                    0
                ] == "120000":
                    raise ValueError("Untracked input")
                untracked.append(relative)
            elif saved[relative] != value:
                raise ValueError("Unsaved catalog")
            else:
                missing.remove(relative)
    if untracked:
        ignored = git(
            root,
            "check-ignore",
            "--no-index",
            "-z",
            "--stdin",
            data=b"".join(n.encode() + b"\0" for n in untracked),
            allowed=(0, 1),
        )
        if set(ignored.decode().split("\0")) - {""} != set(untracked):
            raise ValueError("Untracked files")
    if missing or head(root) != current:
        raise ValueError("Incomplete or changed catalog")
    return saved
