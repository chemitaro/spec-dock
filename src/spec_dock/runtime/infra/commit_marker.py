"""Inspect a pinned tree without replacing objects or fetching missing ones."""

from __future__ import annotations

import re
import subprocess
from typing import TYPE_CHECKING

from spec_dock.runtime.domain.installation_version import MAX_MARKER_BYTES, ObservationFailure
from spec_dock.runtime.infra.git_cli import sanitized_git_environment
from spec_dock.runtime.infra.version_marker import VERSION_FILE

if TYPE_CHECKING:
    from pathlib import Path


def observe_commit(root: Path, tip: str, *, timeout: float) -> bytes | ObservationFailure:
    if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", tip):
        return "unreadable"
    env = sanitized_git_environment()
    env.update(GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", GIT_ALLOW_PROTOCOL="", GIT_TERMINAL_PROMPT="0")

    def query(*args: str) -> bytes:
        result = subprocess.run(
            ["git", "-C", str(root), *args], env=env, capture_output=True, timeout=timeout, check=True
        )
        if result.stderr:
            raise ValueError("unexpected Git diagnostic")
        return result.stdout

    try:
        # Old Git ignores GIT_NO_LAZY_FETCH. Only use it for non-promisor repositories.
        prefix = ["git", "-C", str(root)]
        probe = subprocess.run([*prefix, "--no-lazy-fetch", "version"], env=env, capture_output=True, timeout=timeout)
        if probe.returncode:
            config = subprocess.run(
                [
                    *prefix,
                    "config",
                    "--get-regexp",
                    r"^(extensions\.partialclone|remote\..*\.(promisor|partialclonefilter))$",
                ],
                env=env,
                capture_output=True,
                timeout=timeout,
            )
            if config.returncode != 1 or config.stdout or config.stderr:
                return "unreadable"
        oid = tip
        parts = VERSION_FILE.split("/")
        for index, part in enumerate(parts):
            row = query("ls-tree", "-z", "--full-tree", oid, "--", part)
            if not row:
                return "missing"
            match = re.fullmatch(rb"([0-7]{6}) (tree|blob|commit) ([0-9a-f]+)\t([^\0]+)\0", row)
            if not match or match[4] != part.encode() or len(match[3]) != len(tip):
                return "unreadable"
            if (match[1], match[2]) not in {
                (b"040000", b"tree"),
                (b"100644", b"blob"),
                (b"100755", b"blob"),
                (b"120000", b"blob"),
                (b"160000", b"commit"),
            }:
                return "unreadable"
            oid = match[3].decode("ascii")
            if index < len(parts) - 1:
                if (match[1], match[2]) != (b"040000", b"tree"):
                    return "unsafe"
            elif match[1] not in (b"100644", b"100755") or match[2] != b"blob":
                return "unsafe"
        if query("cat-file", "-t", oid) != b"blob\n":
            return "unreadable"
        size = query("cat-file", "-s", oid)
        if not re.fullmatch(rb"(0|[1-9][0-9]*)\n", size):
            return "unreadable"
        if int(size) > MAX_MARKER_BYTES:
            return "invalid"
        payload = query("cat-file", "blob", oid)
        return payload if len(payload) == int(size) else "changed"
    except (OSError, subprocess.SubprocessError, ValueError):
        return "unreadable"
