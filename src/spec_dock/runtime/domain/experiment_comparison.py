"""Three-way comparison of immutable file values."""

from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING

from spec_dock.runtime.domain.canonical_layout import scope_relative

if TYPE_CHECKING:
    from collections.abc import Mapping

File = tuple[str, bytes]
DOCUMENTS = ("design.cue", "plan.cue", "requirement.cue")


def digest(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def describe(item: File | None) -> dict[str, str] | None:
    if item is None:
        return None
    return {"mode": item[0], "sha256": hashlib.sha256(item[1]).hexdigest()}


def compare_rows(
    issue: str, base: Mapping[str, File], current: Mapping[str, File], final: Mapping[str, File]
) -> list[dict[str, object]]:
    targets = {f"{scope_relative(issue)}/{name}" for name in DOCUMENTS}
    rows: list[dict[str, object]] = []
    for path in sorted(base.keys() | current.keys() | final.keys()):
        b, c, e = base.get(path), current.get(path), final.get(path)
        omitted = b is not None and b[0] == "120000" and e is None
        if omitted:
            e = b
        if b == c:
            kind = "unchanged" if b == e else "experiment_only"
        elif b == e:
            kind = "current_only"
        else:
            kind = "same_change" if c == e else "conflict"
        reason = None
        if kind != "experiment_only":
            reason = kind
        elif path not in targets:
            reason = "outside_issue_documents"
        elif any(v is None or v[0] != "100644" for v in (b, c, e)):
            reason = "missing_or_unsupported_mode"
        rows.append({
            "path": path,
            "base": describe(b),
            "current": describe(c),
            "experiment": describe(e),
            "classification": kind,
            "omitted": omitted,
            "eligible": reason is None,
            "reason": reason,
        })
    return rows
