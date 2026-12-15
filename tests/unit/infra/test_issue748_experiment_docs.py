"""iss-00748 S-05 (D-07): the shipped guide fixes a proposal, records decisions and reads them back, proposal only."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src/spec_dock/assets"
DOCS = ASSETS / "spec_dock/docs"
# iss-00717 マージ後（4055eb6de）に配った版。既存の導入先の installation update が通るよう known_old_sha256 に残す。
BEFORE_ISS_00748 = {
    "spec-dock/docs/README.md": "cb6e781a938b949c010556353a1e13a6624e85b37b19388f9974619a7699e2ee",
    "spec-dock/docs/canonical.md": "15fc22d5e3c08481a612906a156a59cac3208901864d053e9e64835d908e5642",
    "spec-dock/docs/cli-redesign-guide.html": "0564c7d40cfa45560972f306edfe3cbcdec40a4d84d4f88ff2a9152f5239396f",
    "spec-dock/docs/reference_cli.md": "c9ef595321642ec209c68ced3f850e9a06ec3a2243853ed73b6b70b3201b758a",
}
HEADING = "### 提案と判断の記録"


def _section(text: str, heading: str) -> str:
    start = text.index(heading + "\n")
    level = heading.split(" ", 1)[0]
    ends = [i for i in (text.find(f"\n{h} ", start + len(heading)) for h in ("##", level)) if i != -1]
    return text[start : min(ends)] if ends else text[start:]


def guide() -> str:
    text = (DOCS / "canonical.md").read_text(encoding="utf-8")
    section = _section(text, HEADING)
    assert section in _section(text, "## 実験のworktree")
    return section


def examples() -> dict[str, dict]:
    """The guide's JSON examples by role: request, the three measurement results and the stop."""
    found: dict[str, dict] = {}
    for block in re.findall(r"```json\n(.*?)```", guide(), re.DOTALL):
        obj = json.loads(block)
        if "terms" in obj:
            found["request"] = obj
        elif obj["mode"] == "stop":
            found["stop"] = obj
        else:
            found[obj["result"]] = obj
    assert set(found) == {"request", "支持", "反証", "判定不能", "stop"}
    return found


def test_the_json_examples_are_complete_valid_inputs() -> None:
    from spec_dock.runtime.domain.experiment_rows import History
    from spec_dock.runtime.domain.experiment_terms import decode, request

    found = examples()
    proposal = found["request"]
    assert request(decode(json.dumps(proposal).encode()), proposal["experiment_id"]) == proposal
    history = History(proposal["experiment_id"])
    row = history.add("request", deepcopy(proposal))
    for result, actual, validity in (
        ("支持", "7 mm", "valid"),
        ("反証", "9 mm", "valid"),
        ("判定不能", None, "missing"),
    ):
        item = found[result] | {"request_sha256": row["sha256"]}
        assert (item["baseline"], item["actual"], item["validity"]) == ("10 mm", actual, validity)
        assert history.add("record", deepcopy(item))["payload"] == item
    last = found["判定不能"]["remaining"]
    assert last["trials"] == 0  # 回数の上限に達しても自動で延長しない

    stopped = History(proposal["experiment_id"])
    first = stopped.add("request", deepcopy(proposal))
    item = found["stop"] | {"request_sha256": first["sha256"]}
    assert item["trial_id"] == "before-trial" and item["validity"] == "unverified" and item["result"] == "判定不能"
    assert stopped.add("record", deepcopy(item))["payload"] == item


def test_the_guide_keeps_proposal_only_and_walks_through_the_records() -> None:
    section = guide()
    for term in ("B1", "B2", "B3", "B4", "B5", "B6", "B7"):
        assert f"**{term}**" in section, term
    for phrase in (
        "`spec-dock experiment request ID --stdin [--yes]`",
        "`spec-dock experiment record ID --stdin [--yes]`",
        "`spec-dock experiment history ID`",
        "`spec-dock experiment history ID --ref H`",
        '`"execution_authorized": false`',
        "提案で止め",
        "iss-00718",
        "有効化",
        "権限が分からない",
        "書込の権限を渡しません",
        "未確定",
        "観測できない",
        "矛盾",
        "`check`",
        "--yes",
        "別の版",
        "予算だけ",
        "`spec-dock experiment show ID`",
        "再照合",
        "保全",
        "未照合",
        "`stop_ref`",
        "`null`",
        "試行のたび",
        "日誌",
        "clone",
        "参照だけ",
        "`partial`",
        "`EXPERIMENT_NOT_FOUND`",
        "`EXPERIMENT_BLOCKED`",
        "`EXPERIMENT_IO_FAILED`",
        "自動で再送",
        "remove",
        "自動で延長",
        "勝者",
        "同じ条件",
        "証拠だけ",
        "iss-00717",
        "自動では採用",
        "GitHub",
    ):
        assert phrase in section, phrase
    order = ("反証の条件", "基準値", "最小の変更", "実測", "判定")
    flow = section[section.index("#### 測る順") :]
    positions = [flow.index(word) for word in order]
    assert positions == sorted(positions)
    before = _section((DOCS / "canonical.md").read_text(encoding="utf-8"), "### 始める前")
    assert "提案で止め" in before and "有効化" in before


def test_the_reference_and_the_guide_list_the_three_commands() -> None:
    reference = (DOCS / "reference_cli.md").read_text(encoding="utf-8")
    html = (DOCS / "cli-redesign-guide.html").read_text(encoding="utf-8")
    for number, leaf in ((82, "experiment request"), (83, "experiment record"), (84, "experiment history")):
        (row,) = re.findall(rf"^\| C{number} \| `{leaf}` \|.*$", reference, re.MULTILINE)
        assert "許可" in row, leaf
        assert f"<td>C{number}</td><td><code>{leaf}</code>" in html, leaf
    errors = reference[reference.index("実験（C82〜C84）のエラー") :].split("\n", 1)[0]
    for code in ("EXPERIMENT_NOT_FOUND", "EXPERIMENT_BLOCKED", "EXPERIMENT_IO_FAILED", "CANONICAL_EXPERIMENT_CHECKOUT"):
        assert f"`{code}`" in errors, code
    assert "`partial`（6）" in errors


def test_the_inventory_and_dogfood_copies_follow_the_changed_documents() -> None:
    entries = {e["path"]: e for e in json.loads((ASSETS / "static-inventory.json").read_text())["files"]}
    for path, before in BEFORE_ISS_00748.items():
        data = (ASSETS / "spec_dock" / path.removeprefix("spec-dock/")).read_bytes()
        entry = entries[path]
        assert entry["sha256"] == hashlib.sha256(data).hexdigest(), path
        assert entry["sha256"] != before, path
        assert before in entry["known_old_sha256"], path
        assert len(entry["known_old_sha256"]) == len(set(entry["known_old_sha256"])), path
        assert (ROOT / path).read_bytes() == data, path
