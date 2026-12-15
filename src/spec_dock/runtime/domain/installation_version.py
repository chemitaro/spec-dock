from dataclasses import dataclass
import re
from typing import Literal

ObservationFailure = Literal["missing", "unsafe", "unreadable", "changed", "invalid"]
MAX_MARKER_BYTES = 64
_RELEASE = re.compile(rb"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")


@dataclass(frozen=True)
class VersionComparison:
    package: str | None
    checkout: str | None
    relation: str
    reason: str | None = None


def compare_versions(package: str, marker: bytes | ObservationFailure) -> VersionComparison:
    checkout = None
    if (
        isinstance(marker, bytes)
        and len(marker) <= MAX_MARKER_BYTES
        and marker.endswith(b"\n")
        and _RELEASE.fullmatch(marker[:-1])
    ):
        checkout = marker[:-1].decode("ascii")
    if len(package) >= MAX_MARKER_BYTES or not package.isascii() or not _RELEASE.fullmatch(package.encode()):
        return VersionComparison(None, checkout, "undetermined", "package_invalid")
    if checkout is None:
        return VersionComparison(package, None, "undetermined", "invalid" if isinstance(marker, bytes) else marker)
    if package == checkout:
        return VersionComparison(package, checkout, "match")
    newer = tuple(map(int, package.split("."))) > tuple(map(int, checkout.split(".")))
    return VersionComparison(package, checkout, "checkout_older" if newer else "package_older")
