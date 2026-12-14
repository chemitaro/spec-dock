"""Validate exact, complete decisions and independent review evidence."""

from __future__ import annotations

from datetime import datetime
import json
import re
from typing import Any

from spec_dock.runtime.domain.experiment_comparison import digest


def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate key")
    return result


def fields(item: object, keys: str, collection: str = "") -> dict[str, Any]:
    if not isinstance(item, dict) or set(item) != set(keys.split()):
        raise ValueError("Invalid record fields")
    for key, value in item.items():
        if key == collection:
            if not isinstance(value, list):
                raise ValueError("Expected array")
        elif key == "version":
            if type(value) is not int or value != 1:
                raise ValueError("Invalid version")
        elif not isinstance(value, str) or not value.strip():
            raise ValueError("Blank field")
        elif key in ("author", "decider", "reviewer") and not re.fullmatch(r"[a-z0-9-]{1,64}", value):
            raise ValueError("Invalid participant")
        elif key.endswith("_at"):
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
                raise ValueError("Invalid date")
            datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        else:
            value.encode()
    return item


def decision_for(
    raw: bytes, result: dict[str, object], rows: list[dict[str, object]]
) -> tuple[dict[str, Any], list[str]]:
    decision = fields(
        json.loads(raw.decode(), object_pairs_hook=unique),
        "version experiment_id issue comparison_sha256 author decider decided_at items",
        "items",
    )
    if any(decision[k] != result[k] for k in ("experiment_id", "issue", "comparison_sha256")) or any(
        row["classification"] == "conflict" for row in rows
    ):
        raise ValueError("Stale or conflicting comparison")
    pending = {r["path"]: r["eligible"] for r in rows if r["base"] != r["experiment"]}
    selected = []
    for value in decision["items"]:
        item = fields(value, "path choice reason")
        eligible = pending.pop(item["path"], None)
        if eligible is None or item["choice"] not in ("adopt", "reject", "defer"):
            raise ValueError("Unexpected choice")
        if item["choice"] == "adopt":
            if not eligible:
                raise ValueError("Ineligible file")
            selected.append(item["path"])
    if pending or not selected:
        raise ValueError("Incomplete or empty selection")
    return decision, sorted(selected)


def acceptance_changes(evaluations: list[dict[str, object]]) -> list[dict[str, str]]:
    observations = []
    for data in evaluations:
        requirements = data.get("requirements", {})
        if not isinstance(requirements, dict):
            raise ValueError("Invalid requirements")
        observations.append({
            k: digest({"present": True, "acceptance": v.get("acceptance")}) for k, v in requirements.items()
        })
    absent = digest({"present": False, "acceptance": None})
    changes = []
    for key in sorted(set().union(*(d.keys() for d in observations))):
        b, c, e = (d.get(key, absent) for d in observations)
        if not b == c == e:
            changes.append({"id": key, "base": b, "current": c, "candidate": e})
    return changes


def check_review(raw: bytes, decision: dict[str, Any], key: str, changes: list[dict[str, str]]) -> None:
    review = fields(
        json.loads(raw.decode(), object_pairs_hook=unique),
        "version review_key reviewer reviewed_at verdict evidence conditions",
        "conditions",
    )
    if (
        review["review_key"] != key
        or review["reviewer"] in (decision["author"], decision["decider"])
        or review["reviewed_at"] < decision["decided_at"]
        or review["verdict"] != "pass"
    ):
        raise ValueError("Invalid review")
    ids = [fields(item, "id reason original_result assessment")["id"] for item in review["conditions"]]
    if sorted(ids) != [item["id"] for item in changes]:
        raise ValueError("Incomplete condition review")
