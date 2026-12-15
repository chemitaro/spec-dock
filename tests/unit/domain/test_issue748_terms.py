from copy import deepcopy
import json

import pytest


def proposal():
    return {
        "version": 1,
        "experiment_id": "exp-a",
        "revision": 1,
        "brief": {"ref": "brief", "sha256": "b" * 64},
        "assignee": "担当",
        "issue": "iss-02003",
        "code": "git:" + "a" * 40,
        "base": "sha256:" + "d" * 64,
        "worktree": "/tmp/exp-a",
        "authority_ref": "決定1",
        "terms": {
            "purpose": '寸法"案"を選ぶ',
            "hypothesis": {"prediction": "20%減", "refuted_if": "8mm超"},
            "change": ["内径"],
            "keep": ["外形"],
            "evaluation": {
                "metric": "寸法",
                "method": "定規",
                "criterion": {"operator": "ge", "value": "-20.5", "unit": "%"},
                "mandatory_checks": "外形一致",
            },
            "budget": {"trials": 2, "seconds": 30, "cost": 0, "cost_unit": "円"},
            "stop": ["時間切れ"],
        },
        "check": {"by": "統括", "settled": True, "observable": True, "consistent": True},
    }


def test_terms_round_trip():
    from spec_dock.runtime.domain.experiment_terms import decode, request

    for code in ("git:" + "a" * 40, "git:" + "b" * 64, "sha256:" + "c" * 64):
        obj = proposal() | {"code": code}
        assert request(decode(json.dumps(obj).encode()), "exp-a") == obj


def mutations(value):
    for k, v in value.items():
        yield {name: item for name, item in value.items() if name != k}
        for replacement in ("　 ", None, False, ["適宜"]):
            yield value | {k: replacement}
        if isinstance(v, dict):
            for changed in mutations(v):
                yield value | {k: changed}


def test_terms_incomplete():
    from spec_dock.runtime.domain.experiment_terms import request

    obj = proposal()
    for bad in mutations(obj):
        with pytest.raises(ValueError):
            request(bad, "exp-a")
    cases: dict[str, list[object]] = {
        "terms.change": [[], [" 外形 "], ["ａｂ", "AB"]],
        "terms.hypothesis.refuted_if": [" TBD ", "未定", "未確定", "適宜", "十分に小さい", "a\nb", "a\x00", "\ud800"],
        "terms.budget.trials": [0, True, 2**53],
        "terms.budget.cost": [-1, 1.0],
        "terms.evaluation.criterion.value": ["1.", "1e5", "１", "十分に小さい"],
        "code": ["git:abc"],
        "worktree": ["w", "//w", "/a/../b", "/a/"],
        "version": [True],
        "issue": ["iss-1"],
        "execution_authorized": [True],
    }
    for path, values in cases.items():
        for val in values:
            bad = deepcopy(obj)
            node = bad
            *keys, last = path.split(".")
            for k in keys:
                node = node[k]
            node[last] = val
            with pytest.raises(ValueError):
                request(bad, "exp-a")


def test_terms_json():
    from spec_dock.runtime.domain.experiment_terms import decode

    for raw in (
        b'{"x":{"a":1,"a":2}}',
        b'{"a":NaN}',
        b'{"a":1e500}',
        b'{"a":"\\ud800"}',
        b"\xff",
        b"\xef\xbb\xbf{}",
        b"{}{}",
        b'{"a":' * 9 + b"1" + b"}" * 9,
    ):
        with pytest.raises(ValueError):
            decode(raw)
    assert decode(b'{"a":' * 8 + b"1" + b"}" * 8)
