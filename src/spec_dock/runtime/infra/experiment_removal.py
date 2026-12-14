"""Verify the entire deletion boundary, including ignored data and Git administration."""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import re
import shutil
import stat
from typing import TYPE_CHECKING

from spec_dock.runtime.domain.experiment_errors import BackupFailure, Blocked, checking
from spec_dock.runtime.infra.experiment_files import index_tree
from spec_dock.runtime.infra.experiment_git import blobs, check_configuration, git, head, inventory, tree
from spec_dock.runtime.infra.experiment_store import (
    LINK,
    MARKER,
    SIDECAR,
    check_mounts,
    digest,
    physical_path,
    regular,
    verify,
)

if TYPE_CHECKING:
    from spec_dock.runtime.infra.experiment_files import Observation
    from spec_dock.runtime.infra.experiment_store import Record


def check_admin(admin: Path) -> None:
    for name in (
        "MERGE_HEAD",
        "CHERRY_PICK_HEAD",
        "REVERT_HEAD",
        "BISECT_START",
        "rebase-apply",
        "rebase-merge",
        "sequencer",
        "locked",
        "worktrees",
        "modules",
    ):
        if os.path.lexists(admin / name):
            raise ValueError(f"Busy or shared repository: {admin / name}")
    if any(admin.rglob("*.lock")):
        raise ValueError(f"Git lock in {admin}")


def verify_product(w: Path, code: str) -> None:
    product = tree(w, code)
    if head(w) != code or index_tree(w) != product:
        raise ValueError("Product HEAD or index changed")
    expected = blobs(w, product)
    excluded = {LINK, MARKER, SIDECAR, ".git"}
    parents = {str(parent) for name in (*expected, *excluded) for parent in Path(name).parents}

    def walk(directory: Path) -> None:
        for path in directory.iterdir():
            name = str(path.relative_to(w))
            info = path.lstat()
            if info.st_dev != w.stat().st_dev or (not stat.S_ISLNK(info.st_mode) and path.is_mount()):
                raise ValueError(f"Unexpected product mount {path}")
            if name in excluded:
                continue
            if stat.S_ISDIR(info.st_mode) and name in parents:
                walk(path)
                continue
            if name not in expected:
                raise ValueError(f"Unexpected product data {name}")
            mode, raw = expected.pop(name)
            if mode == "120000":
                if not stat.S_ISLNK(info.st_mode) or os.fsencode(os.readlink(path)) != raw:  # noqa: PTH115
                    raise ValueError(f"Changed product link {name}")
            elif regular(path) != raw or bool(info.st_mode & 0o100) != (mode == "100755"):
                raise ValueError(f"Changed product file {name}")

    walk(w)
    if expected:
        raise ValueError("Missing product files")


def check_product_history(w: Path, admin: Path, code: str) -> None:
    """Protect commits that would lose their last reference with this worktree."""
    history = set[bytes]()
    orig = admin / "ORIG_HEAD"
    if os.path.lexists(orig):
        history.add(regular(orig).strip())
    logs = admin / "logs"
    pending = [logs] if os.path.lexists(logs) else []
    while pending:
        path = pending.pop()
        if stat.S_ISDIR(path.lstat().st_mode):
            pending.extend(path.iterdir())
            continue
        for entry in regular(path).split(b"\n"):
            if entry:
                old, new, _ = entry.split(b" ", 2)
                history.update((old, new))
    if any(not re.fullmatch(rb"[0-9a-f]{40}|[0-9a-f]{64}", oid) for oid in history):
        raise ValueError("Invalid product worktree history")
    history -= {code.encode(), b"0" * len(code)}
    if history:
        revisions = b"\n".join(sorted(history)) + b"\n"
        if git(w, "rev-list", "--max-count=1", "--stdin", "--not", "--branches", "--tags", "--remotes", data=revisions):
            raise ValueError("Product worktree history has unpreserved commits")


def preflight(common: Path, record: Record) -> str:
    w = Path(str(record["worktree"]))
    s = Path(str(record["sidecar"]))
    try:
        verify(common, record)
    except FileNotFoundError as exc:
        raise ValueError("Experiment files are missing") from exc
    with checking("Product integrity check failed"):
        check_configuration(w)
    with checking("Sidecar integrity check failed"):
        check_configuration(s)
    with checking("Product integrity check failed"):
        fields = inventory(common.parent)[w]
        if b"detached" not in fields or any(field.startswith(b"locked") for field in fields):
            raise ValueError("Expected unlocked detached worktree")
        admin = Path(regular(w / ".git").decode().removeprefix("gitdir: ").removesuffix("\n"))
        check_mounts(w, admin)
        check_admin(admin)
        if git(w, "for-each-ref", "--format=%(refname)", "refs/worktree", "refs/rewritten", "refs/bisect"):
            raise ValueError("Product worktree has private refs")
        check_product_history(w, admin, str(record["code"]))
    with checking("Sidecar integrity check failed"):
        check_admin(s / ".git")
        if (
            git(s, "for-each-ref", "--format=%(refname)").splitlines() != [b"refs/heads/main"]
            or git(s, "symbolic-ref", "-q", "HEAD", allowed=(0, 1)).strip() != b"refs/heads/main"
            or set(inventory(s)) != {s}
        ):
            raise ValueError("Unexpected sidecar refs or worktrees")
    with checking("Product integrity check failed"):
        verify_product(w, str(record["code"]))
    return digest(s)


def remove_worktree(root: Path, w: Path) -> None:
    git(root, "worktree", "remove", "--force", str(w))
    if os.path.lexists(w) or w in inventory(root):
        raise OSError("Worktree still present after removal")


def preserve(target: Path, record: Record, observation: Observation, expected_digest: str) -> None:
    from spec_dock.runtime.domain.experiment_patch import make_patch
    from spec_dock.runtime.infra.experiment_store import manifest, manifest_digest, sync_dir

    side = Path(str(record["sidecar"]))
    copy = target / "sidecar"
    before = manifest(side)
    if manifest_digest(before) != expected_digest:
        raise Blocked("Sidecar changed before copying")
    try:
        shutil.copytree(side, copy, symlinks=True)
    finally:
        if digest(side) != expected_digest:
            raise Blocked("Sidecar changed during copying")
    try:
        copied = manifest(copy)
    except ValueError as exc:
        raise BackupFailure("Invalid backup files") from exc
    if copied != before:
        raise BackupFailure("Independent backup verification failed")
    git(copy, "fsck", "--full", "--no-dangling")
    patch = make_patch(observation.initial, observation.final)
    for name, value in (("record.json", record), ("patch.json", patch), ("manifest.json", before)):
        with (target / name).open("x", encoding="utf-8") as stream:
            json.dump(value, stream, sort_keys=True)
    try:
        saved_patch = json.loads(regular(target / "patch.json"))
        if (
            saved_patch != patch
            or json.loads(regular(target / "record.json")) != record
            or json.loads(regular(target / "manifest.json")) != {key: list(value) for key, value in before.items()}
        ):
            raise BackupFailure("Backup metadata changed")
        restored = blobs(copy, tree(copy, str(record["initial"])))
        for entry in saved_patch:
            if entry["op"] == "delete":
                del restored[entry["path"]]
            else:
                restored[entry["path"]] = (entry["mode"], base64.b64decode(entry["content_base64"], validate=True))
        # Ignore decisions belong to the source checkout, even under path-dependent Git configuration.
        final = {
            name: ("100755" if mode & 0o100 else "100644", regular(copy / name))
            for name, (mode, _) in copied.items()
            if stat.S_ISREG(mode)
            and not name.startswith(".git/")
            and name != MARKER
            and name not in observation.ignored
        }
        if restored != observation.final or restored != final:
            raise BackupFailure("Saved patch does not restore the final tree")
    except (ValueError, KeyError) as exc:
        raise BackupFailure("Invalid backup metadata") from exc

    def fail_sync(error: OSError) -> None:
        raise error

    for root, _dirs, files in os.walk(target, topdown=False, onerror=fail_sync):
        for file in files:
            with (Path(root) / file).open("rb") as binary:
                os.fsync(binary.fileno())
        sync_dir(Path(root))
    sync_dir(target.parent)


def verify_saved(target: Path, record: Record, observation: Observation, expected_digest: str) -> None:
    from spec_dock.runtime.domain.experiment_patch import make_patch
    from spec_dock.runtime.infra.experiment_store import manifest

    copy = target / "sidecar"
    try:
        if (
            physical_path(target) != target
            or not target.is_dir()
            or target.stat().st_mode & 0o077
            or physical_path(copy) != copy
        ):
            raise ValueError("Backup path changed")
        if (
            digest(copy) != expected_digest
            or json.loads(regular(target / "record.json")) != record
            or json.loads(regular(target / "patch.json")) != make_patch(observation.initial, observation.final)
            or json.loads(regular(target / "manifest.json"))
            != {key: list(value) for key, value in manifest(copy).items()}
        ):
            raise ValueError("Backup changed before removal")
    except FileNotFoundError as exc:
        raise Blocked("Backup files disappeared before removal") from exc
