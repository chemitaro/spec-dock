"""Replay a clone-local experiment history, retaining only verified references."""

from __future__ import annotations

from datetime import datetime
import json
import re

from spec_dock.runtime.domain.experiment_comparison import digest
from spec_dock.runtime.domain.experiment_terms import (
    HASH,
    HEADER,
    VERSION,
    Object,
    decode,
    natural,
    request,
    require,
    validate,
)


def line(row: Object) -> bytes:
    return json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode() + b"\n"


TOKEN = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
ARTIFACT = {"artifact_ref": str, "artifact_version": VERSION}
MEASUREMENT = {"measurement_ref": str, "measurement_sha256": HASH, "baseline_at": str, "actual_at": str}
AXES = ("trials", "seconds", "cost")


def decision(obj: Object, latest: Object, spent: dict[str, int], seen: set[str]) -> dict[str, int]:
    stopping = obj.get("mode") == "stop"
    evidence = obj.get("evidence")
    if not isinstance(evidence, dict):
        raise ValueError("evidence")
    schema: Object = {}
    for group in (ARTIFACT, MEASUREMENT):
        if stopping and all(evidence.get(k) is None for k in group):
            schema.update(dict.fromkeys(group, lambda v: v is None))
        else:
            schema.update(group)
    if stopping:
        schema["stop_ref"] = {"ref": str, "sha256": HASH, "location": str}
    amounts = dict.fromkeys(AXES, lambda v: natural(v) or (stopping and v is None))
    validate(
        obj,
        {
            **HEADER,
            "mode": ("measurement", "stop"),
            "request_sha256": HASH,
            "trial_id": TOKEN,
            "decision_id": TOKEN,
            "at": TIME,
            **dict.fromkeys(("decider", "stage", "decision", "reason", "next"), str),
            "evidence": schema,
            **{key: str if obj.get(key) is not None else lambda v: v is None for key in ("baseline", "actual")},
            "validity": ("unverified",) if stopping else ("valid", "invalid", "missing"),
            "result": ("支持", "反証", "判定不能"),
            "spent": amounts,
            "remaining": amounts,
        },
    )
    require(not obj["at"].endswith("-00:00"), "at")
    datetime.fromisoformat(obj["at"].replace("Z", "+00:00"))
    require(bool(latest) and obj["request_sha256"] == latest["sha256"], "request_sha256")
    source = latest["payload"]
    require(obj["experiment_id"] == source["experiment_id"] and obj["revision"] == source["revision"], "revision")
    require(obj["decision_id"] not in seen, "decision_id")
    require(obj["validity"] == "valid" or obj["result"] == "判定不能", "result")
    if stopping:
        require(obj["decision"] == "停止", "decision")
        if evidence["measurement_ref"] is None:
            require(obj["baseline"] is None and obj["actual"] is None, "measurement")
    else:
        require(obj["trial_id"] != "before-trial", "trial_id")
        require((obj["validity"] == "missing") == (obj["baseline"] is None or obj["actual"] is None), "validity")
    known = spent.copy()
    for key in AXES:
        total, left = obj["spent"][key], obj["remaining"][key]
        if total is None:
            require(left is None, key)
        else:
            require(total >= spent.get(key, 0) and left == max(0, source["terms"]["budget"][key] - total), key)
            known[key] = total
    return known


class History:
    def __init__(self, experiment_id: str) -> None:
        self.experiment_id = experiment_id
        self.rows: list[Object] = []
        self.latest: Object = {}
        self.seen: set[str] = set()
        self.spent: dict[str, int] = {}

    def add(self, kind: str, payload: Object) -> Object:
        if kind == "request":
            request(payload, self.experiment_id)
            require(payload["revision"] == (self.latest["payload"]["revision"] + 1 if self.latest else 1), "revision")
        else:
            require(kind == "record", "kind")
            known = decision(payload, self.latest, self.spent, self.seen)
        row = {
            "kind": kind,
            "seq": len(self.rows) + 1,
            "previous": self.rows[-1]["sha256"] if self.rows else None,
            "payload": payload,
        }
        row["sha256"] = digest(row)
        if kind == "request":
            self.latest = row
            self.spent = {}
        else:
            self.spent = known
            self.seen.add(payload["decision_id"])
        self.rows.append(row)
        return row

    @classmethod
    def load(cls, experiment_id: str, raw: bytes) -> History:
        require(bool(raw) and raw.endswith(b"\n") and len(raw) <= 64 * 1024**2, "history")
        history = cls(experiment_id)
        for chunk in raw.split(b"\n")[:-1]:
            require(len(chunk) < 2 * 1024**2, "line")
            obj = decode(chunk)
            require(isinstance(obj.get("payload"), dict), "payload")
            expected = history.add(obj.get("kind", ""), obj["payload"])
            require(line(expected) == chunk + b"\n", "chain")
        return history

    def select(self, ref: str | None) -> list[Object]:
        if ref is None:
            return self.rows
        for row in self.rows:
            if row["sha256"] == ref:
                return [row] if row["kind"] == "request" else [*self.select(row["payload"]["request_sha256"]), row]
        raise LookupError("ref")
