"""VS Code settings, independent of other sections in the user configuration."""

from __future__ import annotations

from dataclasses import dataclass
from ipaddress import IPv4Address, IPv6Address, ip_address
import re
from typing import TYPE_CHECKING, Literal, TypedDict

from spec_dock.runtime.domain.dashboard_visibility import _document
from spec_dock.runtime.domain.todo_settings import USER_SCHEMA

if TYPE_CHECKING:
    from collections.abc import Iterable

_SSH_HOST = re.compile(r"(?:[A-Za-z0-9_][A-Za-z0-9._-]*@)?[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")
ClientLocation = Literal["local", "remote"]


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


def _normalized_ip(value: str | None) -> IPv4Address | IPv6Address | None:
    if value is None:
        return None
    try:
        address = ip_address(value)
    except ValueError:
        return None
    if isinstance(address, IPv6Address) and address.ipv4_mapped is not None:
        return address.ipv4_mapped
    return address


def classify_client(peer: str | None, local_addresses: Iterable[str | None]) -> ClientLocation:
    """Classify the TCP peer using loopback and the server's listening addresses."""
    address = _normalized_ip(peer)
    if address is not None and (address.is_loopback or any(address == _normalized_ip(ip) for ip in local_addresses)):
        return "local"
    return "remote"


class VsCodeTarget(TypedDict):
    enabled: bool
    client: ClientLocation
    authority: str | None
    problem: str | None


def vscode_target(
    settings: VsCodeSettings, *, client: ClientLocation, dns: str | None, address: str | None, host: str | None = None
) -> VsCodeTarget:
    if not settings.enabled:
        return {"enabled": False, "client": client, "authority": None, "problem": settings.problem}
    tailscale_host = host if host in (address, dns) else None
    authority = settings.ssh_host or tailscale_host or dns or address
    problem = None if authority else "SSH の接続先が決まりません（ssh_host を設定するか Tailscale を動かしてください）"
    return {"enabled": True, "client": client, "authority": authority, "problem": problem}
