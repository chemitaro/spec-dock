"""VS Code settings, independent of other sections in the user configuration."""

from __future__ import annotations

from dataclasses import dataclass
import re

from spec_dock.runtime.domain.dashboard_visibility import _document
from spec_dock.runtime.domain.todo_settings import USER_SCHEMA

_SSH_HOST = re.compile(r"(?:[A-Za-z0-9_][A-Za-z0-9._-]*@)?[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")


@dataclass(frozen=True)
class VsCodeSettings:
    enabled: bool = True
    ssh_host: str | None = None
    problem: str | None = None
    section_problem: bool = False


def parse_vscode(payload: bytes | None, *, read_error: str | None = None) -> VsCodeSettings:
    """A missing file or section enables defaults; unreadable input disables integration."""
    if read_error is not None:
        return VsCodeSettings(False, problem=read_error)
    if payload is None:
        return VsCodeSettings()
    try:
        document = _document(payload)
        if not isinstance(document, dict) or document.get("schema") != USER_SCHEMA:
            raise ValueError(f"schema must be {USER_SCHEMA}")
    except ValueError as error:
        return VsCodeSettings(False, problem=str(error))
    if "vscode" not in document:
        return VsCodeSettings()
    section = document["vscode"]
    if not isinstance(section, dict):
        return VsCodeSettings(False, problem="vscode must be an object", section_problem=True)
    unknown = set(section) - {"enabled", "ssh_host"}
    if unknown:
        return VsCodeSettings(False, problem=f"vscode.{sorted(unknown)[0]} is unknown", section_problem=True)
    enabled, ssh_host = section.get("enabled", True), section.get("ssh_host")
    if not isinstance(enabled, bool):
        return VsCodeSettings(False, problem="vscode.enabled must be true or false", section_problem=True)
    if ssh_host is not None and (not isinstance(ssh_host, str) or _SSH_HOST.fullmatch(ssh_host) is None):
        return VsCodeSettings(
            False, problem="vscode.ssh_host must be null or a valid [user@]host", section_problem=True
        )
    return VsCodeSettings(enabled, ssh_host)
