"""Private clone-local experiment records and physical checkout identities."""

from __future__ import annotations

from contextlib import contextmanager
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from sys import platform
import tempfile
from typing import TYPE_CHECKING

from spec_dock.runtime.domain.experiment_errors import checking
from spec_dock.runtime.infra.experiment_git import check_configuration, git, head, inventory

if TYPE_CHECKING:
    from collections.abc import Iterator

Record = dict[str, object]
MARKER = "spec-dock/.agent/experiment.json"
LINK = "spec-dock/initiatives"
SIDECAR = "spec-dock/.agent/experiment-spec"


@contextmanager
def locked(common: Path) -> Iterator[None]:
    fd = os.open(common, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("Another experiment operation is in progress") from exc
        yield
    finally:
        os.close(fd)


def private_dir(common: Path, leaf: str, *, create: bool = False) -> Path:
    path = common
    for component in ("spec-dock-experiments", "v1", leaf):
        path /= component
        if create:
            path.mkdir(mode=0o700, exist_ok=True)
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise ValueError(f"Unsafe experiment directory {path}")
    return path


def sync_dir(path: Path) -> None:
    fd = os.open(path, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def confirmed_absent(path: Path) -> bool:
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return False


def write_record(path: Path, record: Record, *, new: bool = False) -> None:
    pending = path.with_suffix(".publishing")
    publishing = record["phase"] == "ready"
    if publishing:
        pending.touch(mode=0o600, exist_ok=False)
        sync_dir(path.parent)
    raw = json.dumps(record, ensure_ascii=False, sort_keys=True).encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".pending-", delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            # All writers hold the clone lock. Publish a single-link inode in one rename.
            if new and os.path.lexists(path):
                raise FileExistsError(path)
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
    sync_dir(path.parent)
    if publishing:
        pending.unlink()


def marker(record: Record) -> dict[str, object]:
    return {key: record[key] for key in ("version", "experiment_id", "base", "sidecar")}


def put_marker(root: Path, record: Record) -> None:
    path = root / MARKER
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(marker(record), stream, ensure_ascii=False)


def regular(path: Path) -> bytes:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"Expected single regular file at {path}")
    return path.read_bytes()


def physical_path(path: Path) -> Path:
    try:
        return path.resolve(strict=True)
    except RuntimeError as exc:  # Python 3.11 reports symlink loops as RuntimeError.
        raise ValueError("Circular experiment path") from exc
    except OSError as exc:
        if exc.errno == errno.ENOTDIR:
            raise ValueError("Non-directory component in experiment path") from exc
        if exc.errno == errno.ELOOP:
            raise ValueError("Circular experiment path") from exc
        raise


def identify(common: Path, worktree: Path, sidecar: Path) -> dict[str, object]:
    if sidecar != worktree / SIDECAR or physical_path(worktree) != worktree or physical_path(sidecar) != sidecar:
        raise ValueError("Unexpected physical paths")
    raw = regular(worktree / ".git")
    admin = Path(raw.removeprefix(b"gitdir: ").removesuffix(b"\n").decode())
    if not raw.startswith(b"gitdir: ") or admin.parent != common / "worktrees" or physical_path(admin) != admin:
        raise ValueError("Wrong worktree administration directory")
    paths = {"clone": common, "worktree": worktree, "admin": admin, "sidecar": sidecar, "git": sidecar / ".git"}
    identities: dict[str, object] = {}
    for key, path in paths.items():
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"Expected directory {path}")
        identities[key] = {"path": str(path), "device": info.st_dev, "inode": info.st_ino}
    if (
        regular(admin / "gitdir").removesuffix(b"\n") != os.fsencode(worktree / ".git")
        or regular(admin / "commondir").strip() != b"../.."
    ):
        raise ValueError("Worktree registration mismatch")
    return identities


def check_mounts(*roots: Path) -> None:
    if platform != "linux":
        if any(root.is_mount() for root in roots):
            raise ValueError("Experiment root is mounted")
        return
    # st_dev and is_mount() miss bind mounts on the same filesystem.
    lines = Path("/proc/self/mountinfo").read_bytes().splitlines()
    if not lines:
        raise ValueError("Missing mount inventory")
    for line in lines:
        fields = line.split()
        if len(fields) < 10 or b"-" not in fields[6:] or not fields[4].startswith(b"/"):
            raise ValueError("Malformed mount inventory")
        raw = re.sub(rb"\\([0-7]{3})", lambda match: bytes([int(match[1], 8)]), fields[4])
        mount = Path(os.fsdecode(raw))
        if any(mount.is_relative_to(root) for root in roots):
            raise ValueError("Mount inside experiment")


def verify(common: Path, record: Record) -> None:
    w = Path(str(record["worktree"]))
    s = Path(str(record["sidecar"]))
    check_mounts(w)
    if identify(common, w, s) != record["identity"] or w not in inventory(common.parent):
        raise ValueError("Experiment identity changed")
    with checking("Experiment marker or link mismatch"):
        for root in (w, s):
            path = root / MARKER
            if physical_path(path.parent) != path.parent or path.lstat().st_size > 65536:
                raise ValueError("Unsafe experiment marker")
            value = json.loads(regular(path).decode())
            if value != marker(record) or type(value["version"]) is not int:
                raise ValueError("Experiment marker mismatch")
        link = w / LINK
        if not stat.S_ISLNK(link.lstat().st_mode):
            raise ValueError("Expected experiment link")
        try:
            literal = os.readlink(link)  # noqa: PTH115 - require the exact link text
        except OSError as exc:
            if exc.errno == errno.EINVAL:
                raise ValueError("Expected experiment link") from exc
            raise
        if literal != ".agent/experiment-spec" or physical_path(link) != s:
            raise ValueError("Wrong experiment link")
    # Reject redirected storage before any Git command touches the sidecar.
    with checking("Sidecar integrity check failed"):
        manifest(s / ".git")
        check_configuration(s)
        if git(s, "rev-parse", "--show-toplevel").removesuffix(b"\n") != os.fsencode(s):
            raise ValueError("Unexpected sidecar worktree")
        for name in ("commondir", "objects/info/alternates", "objects/info/http-alternates", "shallow", "info/grafts"):
            if os.path.lexists(s / ".git" / name):
                raise ValueError(f"External Git storage or history override: {name}")
        if git(s, "remote") or git(s, "rev-parse", "--absolute-git-dir").removesuffix(b"\n") != os.fsencode(s / ".git"):
            raise ValueError("Sidecar is not independent")
        if str(record["initial"]) not in git(s, "rev-list", "--max-parents=0", head(s)).decode().splitlines():
            raise ValueError("Initial commit is not an ancestor")


def manifest(root: Path) -> dict[str, tuple[int, str]]:
    result = {}

    def visit(path: Path) -> None:
        info = path.lstat()
        if info.st_dev != root.stat().st_dev or path.is_mount():
            raise ValueError(f"Unexpected mount {path}")
        directory = stat.S_ISDIR(info.st_mode)
        digest = "" if directory else hashlib.sha256(regular(path)).hexdigest()
        result[str(path.relative_to(root))] = (info.st_mode, digest)
        if directory:
            for child in path.iterdir():
                visit(child)

    visit(root)
    return result


def digest(root: Path) -> str:
    return manifest_digest(manifest(root))


def manifest_digest(entries: dict[str, tuple[int, str]]) -> str:
    return hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()


def records(common: Path) -> dict[str, Record]:
    directory = private_dir(common, "records")
    result: dict[str, Record] = {}
    if not directory.exists():
        return result
    for path in sorted(directory.iterdir()):
        info = path.lstat()
        if info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise ValueError(f"Unsafe experiment record {path}")
        if re.fullmatch(r"\.pending-[a-z0-9_]+", path.name) or (
            path.suffix == ".publishing" and path.with_suffix(".json").exists()
        ):
            regular(path)
            continue
        if path.suffix != ".json":
            raise ValueError(f"Unsafe experiment record {path}")
        value = json.loads(regular(path).decode())
        if (
            not isinstance(value, dict)
            or value.get("version") != 1
            or value.get("experiment_id") != path.stem
            or value.get("phase") not in ("creating", "ready", "removing", "removed")
            or not isinstance(value.get("worktree"), str)
        ):
            raise ValueError(f"Invalid experiment record {path}")
        validate_record(value, path)
        if value["phase"] == "ready" and os.path.lexists(path.with_suffix(".publishing")):
            value["phase"] = "creating"
        result[path.stem] = value
    return result


def validate_record(value: Record, path: Path) -> None:
    from spec_dock.runtime.domain.canonical_structure import parse_timestamp

    required = {
        "version",
        "experiment_id",
        "issue",
        "ancestors",
        "fetched_at",
        "worktree",
        "sidecar",
        "base",
        "initial",
        "code",
        "phase",
        "identity",
        "omitted_links",
        "saved",
        "disposition",
    }
    creating = value["phase"] == "creating"
    if not creating:
        required.add("digest")
    if (
        set(value) != required
        or type(value["version"]) is not int
        or not re.fullmatch(r"exp-[a-z0-9][a-z0-9-]{0,58}", path.stem)
    ):
        raise ValueError(f"Invalid experiment record fields: {path}")
    disposition = value["disposition"]
    if value["phase"] in ("creating", "ready"):
        valid = disposition is None and value["saved"] is None
    elif disposition == "save":
        valid = value["saved"] == str(path.parent.parent / "saved" / path.stem)
    else:
        valid = disposition in ("clean", "discard") and value["saved"] is None
    if not valid:
        raise ValueError("Invalid experiment disposition or backup destination")
    w = Path(str(value["worktree"]))
    if not w.is_absolute() or ".." in w.parts or str(w) != value["worktree"] or str(w / SIDECAR) != value["sidecar"]:
        raise ValueError("Invalid experiment paths")
    if not isinstance(value["fetched_at"], str):
        raise ValueError("Invalid observation time")
    parse_timestamp(value["fetched_at"])
    ancestors = value["ancestors"]
    if not isinstance(ancestors, list) or len(ancestors) != 2:
        raise ValueError("Invalid ancestors")
    for prefix, item in zip(("iss", "epic", "init"), [value["issue"], *ancestors], strict=True):
        if not isinstance(item, str) or not re.fullmatch(prefix + r"-[0-9]{5,}", item):
            raise ValueError("Invalid scope")
    for key in ("code", "base", "initial"):
        if key == "initial" and creating and value[key] is None:
            continue
        if not isinstance(value[key], str) or not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", str(value[key])):
            raise ValueError(f"Invalid {key}")
    omitted = value["omitted_links"]
    if not isinstance(omitted, list) or not all(isinstance(name, str) for name in omitted):
        raise ValueError("Invalid omitted link list")
    if not creating and (
        not isinstance(value["identity"], dict) or not re.fullmatch(r"[0-9a-f]{64}", str(value["digest"]))
    ):
        raise ValueError("Invalid identity or digest")
