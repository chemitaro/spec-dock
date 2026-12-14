"""Exact, non-coercing schemas for private experiment input."""

from __future__ import annotations

import json
import re
from typing import Any
import unicodedata

Object = dict[str, Any]
HASH = re.compile(r"[0-9a-f]{64}")
VERSION = re.compile(r"(?:git:[0-9a-f]{40}(?:[0-9a-f]{24})?|sha256:[0-9a-f]{64})")
ID = re.compile(r"exp-[a-z0-9][a-z0-9-]{0,58}")
UNSET = {"未定", "未確定", "適宜", "TBD", "十分に小さい"}


class InvalidField(ValueError):
    """Only schema-owned labels may be reported to the coordinator."""


def require(ok: bool, field: str) -> None:
    if not ok:
        raise InvalidField(field)


def unique(pairs: list[tuple[str, Any]]) -> Object:
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate")
    return obj


def inspect_json(value: Any, depth: int = 0) -> None:
    if isinstance(value, (list, dict)):
        require(depth < 8, "depth")
        for child in value.values() if isinstance(value, dict) else value:
            inspect_json(child, depth + 1)
    elif isinstance(value, str):
        value.encode()
    elif isinstance(value, float):
        raise ValueError("number")


def decode(raw: bytes) -> Object:
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    except RecursionError as exc:
        raise ValueError("depth") from exc
    require(isinstance(obj, dict), "object")
    inspect_json(obj)
    return obj


def natural(value: Any) -> bool:
    return type(value) is int and 0 <= value < 2**53


def validate(value: Any, schema: Any, field: str = "payload", *, settled: bool = False) -> None:
    if isinstance(schema, dict):
        require(isinstance(value, dict) and value.keys() == schema.keys(), field)
        for key, child in schema.items():
            validate(value[key], child, key, settled=settled)
    elif isinstance(schema, list):
        require(isinstance(value, list) and bool(value), field)
        for item in value:
            validate(item, schema[0], field, settled=settled)
    elif isinstance(schema, re.Pattern) or schema is str or isinstance(schema, tuple):
        require(
            isinstance(value, str)
            and bool(value.strip())
            and not re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]", value),
            field,
        )
        if isinstance(schema, re.Pattern):
            require(bool(schema.fullmatch(value)), field)
        elif isinstance(schema, tuple):
            require(value in schema, field)
        elif settled:
            require(value.strip() not in UNSET, field)
    else:
        require(schema(value), field)


HEADER = {"version": lambda n: natural(n) and n == 1, "experiment_id": ID, "revision": lambda n: natural(n) and n > 0}
REQUEST = {
    **HEADER,
    "brief": {"ref": str, "sha256": HASH},
    "assignee": str,
    "issue": re.compile(r"iss-(?!00000$)(?:[0-9]{5}|[1-9][0-9]{5,})"),
    "code": VERSION,
    "base": VERSION,
    "worktree": str,
    "authority_ref": str,
    "terms": {
        "purpose": str,
        "hypothesis": {"prediction": str, "refuted_if": str},
        "change": [str],
        "keep": [str],
        "evaluation": {
            "metric": str,
            "method": str,
            "criterion": {
                "operator": ("lt", "le", "eq", "ge", "gt"),
                "value": re.compile(r"-?[0-9]+(?:\.[0-9]+)?"),
                "unit": str,
            },
            "mandatory_checks": str,
        },
        "budget": {"trials": HEADER["revision"], "seconds": HEADER["revision"], "cost": natural, "cost_unit": str},
        "stop": [str],
    },
    "check": {"by": str, **{k: lambda v: v is True for k in ("settled", "observable", "consistent")}},
}


def request(value: Object, experiment_id: str) -> Object:
    validate(value, REQUEST, settled=True)
    require(value["experiment_id"] == experiment_id, "experiment_id")
    path = value["worktree"]
    require(path.startswith("/") and not set(path.split("/")[1:]) & {"", ".", ".."}, "worktree")
    names = value["terms"]["change"] + value["terms"]["keep"]
    normalized = {unicodedata.normalize("NFKC", name.strip()).casefold() for name in names}
    require("" not in normalized and len(names) == len(normalized), "change/keep")
    return value
