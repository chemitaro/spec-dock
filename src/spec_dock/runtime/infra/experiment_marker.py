"""Read the worktree-local SpecDock experiment marker."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import PurePosixPath
import stat
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from pathlib import Path

EXPERIMENT_MARKER_RELATIVE = PurePosixPath("spec-dock/.agent/experiment.json")
_MAX_BYTES = 64 * 1024


@dataclass(frozen=True)
class ExperimentMarker:
    checkout: Path
    path: Path
    state: Literal["valid", "unreadable", "unknown"]
    experiment_id: str | None = None
    base: str | None = None
    sidecar: str | None = None

    def details(self) -> dict[str, object]:
        details: dict[str, object] = {
            "checkout": str(self.checkout),
            "marker": str(self.path),
            "marker_state": self.state,
        }
        for key, value in (("experiment_id", self.experiment_id), ("base", self.base), ("sidecar", self.sidecar)):
            if value is not None:
                details[key] = value
        return details


def read_experiment_marker(checkout: Path) -> ExperimentMarker | None:
    checkout = checkout.absolute()
    path = checkout / EXPERIMENT_MARKER_RELATIVE
    try:
        metadata = os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        return ExperimentMarker(checkout, path, "unknown")

    unreadable = ExperimentMarker(checkout, path, "unreadable")
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > _MAX_BYTES:
        return unreadable
    try:
        payload = _read_payload(checkout, path)
    except (OSError, ValueError, RuntimeError):
        return unreadable
    if not isinstance(payload, dict):
        return unreadable

    experiment_id = payload.get("experiment_id")
    base = payload.get("base")
    sidecar = payload.get("sidecar")
    return ExperimentMarker(
        checkout,
        path,
        "valid",
        experiment_id if isinstance(experiment_id, str) else None,
        base if isinstance(base, str) else None,
        sidecar if isinstance(sidecar, str) else None,
    )


def _read_payload(checkout: Path, path: Path) -> object:
    # Follow the supplied checkout spelling, but never links below that boundary.
    root = os.open(checkout, os.O_RDONLY | os.O_DIRECTORY)
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    try:
        workspace = os.open("spec-dock", flags, dir_fd=root)
        try:
            parent = os.open(".agent", flags, dir_fd=workspace)
        finally:
            os.close(workspace)
    finally:
        os.close(root)
    try:
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(descriptor, "rb") as stream:
            metadata = os.fstat(stream.fileno())
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1 or metadata.st_size > _MAX_BYTES:
                return None
            contents = stream.read(_MAX_BYTES + 1)
    finally:
        os.close(parent)
    if len(contents) > _MAX_BYTES:
        return None
    payload = json.loads(contents.decode("utf-8"), parse_constant=_reject_constant)
    # A lone surrogate decodes from a JSON escape but cannot be written as UTF-8 output.
    json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return payload


def _reject_constant(name: str) -> object:
    raise ValueError(f"not a JSON value: {name}")
