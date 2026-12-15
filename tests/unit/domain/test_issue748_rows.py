from copy import deepcopy
import hashlib
import json

import pytest

from tests.unit.domain.test_issue748_terms import proposal


def decision(row):
    return {
        "version": 1,
        "mode": "measurement",
        "experiment_id": row["payload"]["experiment_id"],
        "revision": row["payload"]["revision"],
        "request_sha256": row["sha256"],
        "trial_id": "t1",
        "decision_id": "d1",
        "at": "2024-02-29T10:00:00Z",
        "decider": "統括",
        "stage": "比較",
        "decision": "確認",
        "reason": "必須合格",
        "evidence": {
            "artifact_ref": "案",
            "artifact_version": "git:" + "e" * 40,
            "measurement_ref": "資料",
            "measurement_sha256": "a" * 64,
            "baseline_at": "2行目",
            "actual_at": "3行目",
        },
        "baseline": "10 mm",
        "actual": "7 mm",
        "validity": "valid",
        "result": "支持",
        "spent": {"trials": 1, "seconds": 10, "cost": 0},
        "remaining": {"trials": 1, "seconds": 20, "cost": 0},
        "next": "再確認",
    }


def stop(row):
    obj = decision(row)
    return obj | {
        "mode": "stop",
        "trial_id": "before-trial",
        "decision": "停止",
        "reason": "時間切れ",
        "actual": None,
        "baseline": None,
        "validity": "unverified",
        "result": "判定不能",
        "evidence": {
            **dict.fromkeys(obj["evidence"]),
            "stop_ref": {"ref": "時計", "sha256": "d" * 64, "location": "1行目"},
        },
    }


def test_rows_measurement():
    from spec_dock.runtime.domain.experiment_rows import History

    for name, zone, actual, validity, result in (
        ("exp-a", "Z", "7 mm", "valid", "支持"),
        ("exp-b", "+09:00", "9 mm", "valid", "反証"),
        ("exp-c", "-03:30", None, "missing", "判定不能"),
    ):
        h = History(name)
        first = h.add("request", proposal() | {"experiment_id": name})
        item = decision(first) | {
            "at": "2024-02-29T10:00:00" + zone,
            "actual": actual,
            "validity": validity,
            "result": result,
        }
        assert h.add("record", deepcopy(item))["payload"] == item


def test_rows_checks():
    from spec_dock.runtime.domain.experiment_rows import History

    h = History("exp-a")
    r = h.add("request", proposal())
    m = decision(r)
    s = stop(r)
    for obj in (m, s):
        for key in obj:
            with pytest.raises(ValueError):
                h.add("record", {k: v for k, v in obj.items() if k != key})
        for key in obj["evidence"]:
            with pytest.raises(ValueError):
                h.add("record", obj | {"evidence": {k: v for k, v in obj["evidence"].items() if k != key}})
    for bad in [
        m | {"at": at}
        for at in (
            "2024-01-01T00:00:00",
            "2023-02-29T00:00:00Z",
            "2024-01-01T00:00:00-00:00",
            "2024-01-01T00:00:00+01:60",
        )
    ] + [
        m | {"result": "成功"},
        m | {"validity": "invalid"},
        m | {"trial_id": "before-trial"},
        m | {"actual": None, "validity": "missing", "result": "反証"},
        s | {"decision": "続行"},
        s | {"result": "支持"},
        s | {"result": "反証"},
        s | {"actual": "7 mm"},
        s | {"evidence": s["evidence"] | {"artifact_ref": "x"}},
        s | {"evidence": s["evidence"] | {"actual_at": "1"}},
    ]:
        with pytest.raises(ValueError):
            h.add("record", bad)
    for i, group in enumerate((
        [],
        ["artifact_ref", "artifact_version"],
        ["measurement_ref", "measurement_sha256", "baseline_at", "actual_at"],
        list(m["evidence"]),
    )):
        item = s | {"decision_id": f"s{i}", "evidence": s["evidence"] | {k: m["evidence"][k] for k in group}}
        assert h.add("record", item)["payload"] == item


def test_rows_budget():
    from spec_dock.runtime.domain.experiment_rows import History

    h = History("exp-a")
    first = h.add("request", proposal())
    d = decision(first)
    h.add("record", d)
    h.add("record", d | {"decision_id": "d2"})
    unknown = stop(first) | {
        "decision_id": "d3",
        "spent": d["spent"] | {"seconds": None},
        "remaining": d["remaining"] | {"seconds": None},
    }
    h.add("record", unknown)
    for bad in (
        d,
        d | {"decision_id": "d4", "spent": d["spent"] | {"seconds": 9}, "remaining": d["remaining"] | {"seconds": 21}},
        d | {"decision_id": "d4", "remaining": d["remaining"] | {"seconds": 21}},
        d | {"decision_id": "d4", "request_sha256": "e" * 64},
    ):
        with pytest.raises(ValueError):
            h.add("record", bad)
    over = d | {
        "decision_id": "d4",
        "trial_id": "t2",
        "spent": {"trials": 2, "seconds": 33, "cost": 0},
        "remaining": {"trials": 0, "seconds": 0, "cost": 0},
    }
    assert h.add("record", over)["payload"] == over
    with pytest.raises(ValueError):
        h.add("request", proposal() | {"revision": 3})
    new = proposal() | {"revision": 2}
    new["terms"]["budget"]["seconds"] = 40
    second = h.add("request", new)
    with pytest.raises(ValueError):
        h.add("record", d | {"decision_id": "d5"})
    new_item = decision(second) | {"remaining": d["remaining"] | {"seconds": 30}}
    with pytest.raises(ValueError):
        h.add("record", new_item)
    h.add("record", new_item | {"decision_id": "d5"})


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def wrap(kind, payload, previous=None):
    body = {"kind": kind, "payload": payload, "seq": 2 if previous else 1, "previous": previous}
    return body | {"sha256": hashlib.sha256(canonical(body)).hexdigest()}


def test_rows_chain():
    from spec_dock.runtime.domain.experiment_rows import History, line

    first = wrap("request", proposal())
    second = wrap("record", decision(first), first["sha256"])
    a, b = [canonical(x) + b"\n" for x in (first, second)]
    assert line(first) == a and line(second) == b
    h = History.load("exp-a", a + b)
    assert h.select(second["sha256"]) == [first, second]
    assert h.select(first["sha256"]) == [first]
    with pytest.raises(LookupError):
        History.load("exp-a", a).select(second["sha256"])
    for raw in (
        b"",
        a + b[:-1],
        a + b + b"\n",
        b + a,
        a + a,
        b" " + a,
        a + b.replace(b"10 mm", b"11 mm"),
        canonical(wrap("request", proposal() | {"version": 2})) + b"\n",
        a + canonical(wrap("record", decision(first) | {"revision": 2}, first["sha256"])) + b"\n",
    ):
        with pytest.raises(ValueError):
            History.load("exp-a", raw)
    with pytest.raises(ValueError):
        History.load("exp-b", a)
