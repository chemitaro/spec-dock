"""Admission for the one dashboard route that changes a task."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

from spec_dock.runtime.domain.todo_record import ID_PATTERN, valid_answer

if TYPE_CHECKING:
    from collections.abc import Iterable


def answer_route(parts: list[str]) -> bool:
    return len(parts) >= 8 and parts[:3] == ["api", "v1", "r"] and parts[6] == "todos" and parts[-1] == "answer"


def admission(headers: Iterable[tuple[str, str]], origins: frozenset[str]) -> tuple[int, int]:
    values: dict[str, list[str]] = {}
    for key, value in headers:
        values.setdefault(key.lower(), []).append(value)
    hosts = values.get("host", [])
    if len(hosts) != 1 or "http://" + hosts[0] not in origins:
        return 421, 0
    media = values.get("content-type", [])
    if (
        values.get("origin") != ["http://" + hosts[0]]
        or values.get("x-specdock-dashboard") != ["1"]
        or len(media) != 1
        or not re.fullmatch(r"application/json(?:[ \t]*;[ \t]*charset=utf-8)?", media[0], re.I | re.ASCII)
    ):
        return 403, 0
    lengths = values.get("content-length", [])
    if "transfer-encoding" in values or len(lengths) != 1 or not re.fullmatch(r"[0-9]+", lengths[0]):
        return 400, 0
    digits = lengths[0].lstrip("0") or "0"
    if len(digits) > 5 or int(digits) > 65536:
        return 413, 0
    return 200, int(digits)


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def answer_input(parts: list[str], body: bytes) -> tuple[str, str] | None:
    if len(parts) != 9 or not ID_PATTERN.fullmatch(parts[7]):
        return None
    try:
        data = json.loads(body.decode("utf-8"), object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or data.keys() != {"text", "revision"}:
        return None
    text, revision = data["text"], data["revision"]
    if not valid_answer(text) or not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{64}", revision):
        return None
    return text, revision
