"""iss-00767 T-01: the shipped guide for deciding and switching SpecDock versions."""

from __future__ import annotations

from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import re
from typing import Any

from spec_dock.cli import main
from spec_dock.runtime.cli.catalog import LEAF_PATHS
from spec_dock.runtime.commands.canonical_dispatch import VERSION_POLICY
from tests.integration.test_issue413_assets import uninitialized_worktree

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src/spec_dock/assets"
DOCS = ASSETS / "spec_dock/docs"
SKILLS = ASSETS / "install_root/.agents/skills"
FIXTURES = ROOT / "tests/fixtures/issue767"
SECTION_HEADING = "## static資産の更新・削除\n"

# Relative path -> (provider source, base fixture, SHA-256 of the base bytes at 708f157).
ASSETS_767 = {
    "spec-dock/docs/reference_cli.md": (
        DOCS / "reference_cli.md",
        FIXTURES / "reference_cli.md.base.txt",
        "7b007b2d1cf1f0ccaf4b76cd757bb665fcdf78cc573dbd1d44c74b29a1398351",
    ),
    "spec-dock/docs/migration.md": (
        DOCS / "migration.md",
        FIXTURES / "migration.md.base.txt",
        "5c4f51b97a17e10d9035f5003d888f65a6ddb155f89c2f07029bd3634958b5e3",
    ),
    "spec-dock/docs/canonical.md": (
        DOCS / "canonical.md",
        FIXTURES / "canonical.md.base.txt",
        "3cb5b139e10a80e3308c854b935f2f88b0ed7bea7576bb025af25d25a0f844b1",
    ),
    ".agents/skills/spec-dock/SKILL.md": (
        SKILLS / "spec-dock/SKILL.md",
        FIXTURES / "spec-dock.SKILL.md.base.txt",
        "1273f9642b07836f7745e3adeddab9b2fe0d362ac28a555c9f0592364380b37d",
    ),
    ".agents/skills/spec-dock-grill-with-docs/SKILL.md": (
        SKILLS / "spec-dock-grill-with-docs/SKILL.md",
        FIXTURES / "grill.SKILL.md.base.txt",
        "9ce876ff185948d97a9715202bab6b25d0d4e4a4a42ea673e6965fe5a0be862b",
    ),
}
BASE_INVENTORY_SHA256 = "f872c441c1a33f9499668a9544e823fa314d74f273ff4b9bc59784df926ac143"


# Static assets immediately before iss-00808, on 8fa924ce4 after #798.
FIXTURES_808 = ROOT / "tests/fixtures/issue808"
HISTORY_SHA256 = "007e8375d8e2fd2f01d0ae4718bb00424575a42d0bbda7a93f29e0c77ce7b15f"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _inventory() -> dict[str, dict[str, Any]]:
    return {row["path"]: row for row in json.loads((ASSETS / "static-inventory.json").read_text("utf-8"))["files"]}


def _base_inventory() -> dict[str, dict[str, Any]]:
    raw = (FIXTURES / "inventory-base.json").read_bytes()
    assert _sha(raw) == BASE_INVENTORY_SHA256
    return {row["path"]: row for row in json.loads(raw)}


def _section(text: str, heading: str) -> str:
    start = text.index(heading)
    end = text.find("\n## ", start + len(heading))
    return text[start : end if end >= 0 else len(text)]


def _guide(text: str) -> str:
    """The new guide: from the static-update heading to the original command example."""
    section = _section(text, SECTION_HEADING)
    return section[: section.index("```sh\nspec-dock installation update")]


def _table(text: str, header: str) -> list[list[str]]:
    lines = text[text.index(header) :].splitlines()
    rows = []
    for line in lines[2:]:
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return rows


def test_base_bytes_are_pinned_independently() -> None:
    base = _base_inventory()
    assert set(base) == set(ASSETS_767)
    for relative, (_, fixture, previous) in ASSETS_767.items():
        assert _sha(fixture.read_bytes()) == previous, relative
        assert base[relative]["sha256"] == previous, relative


def test_inventory_records_each_change_once() -> None:
    entries = _inventory()
    base = _base_inventory()
    for relative, (source, _, previous) in ASSETS_767.items():
        entry, old = entries[relative], base[relative]
        current = _sha(source.read_bytes())
        assert current != previous, relative
        assert entry["sha256"] == current, relative
        assert {k: entry[k] for k in ("path", "source", "mode", "init_only")} == {
            k: old[k] for k in ("path", "source", "mode", "init_only")
        }, relative
        history = entry["known_old_sha256"]
        assert history[: len(old["known_old_sha256"]) + 1] == [*old["known_old_sha256"], previous], relative
        assert len(history) == len(set(history)) and current not in history, relative


def test_dogfood_and_fresh_install_carry_the_provider_bytes(installed_static_consumer: Path) -> None:
    for relative, (source, _, _) in ASSETS_767.items():
        data = source.read_bytes()
        assert (ROOT / relative).read_bytes() == data, relative
        assert (installed_static_consumer / relative).read_bytes() == data, relative


def test_migration_keeps_history_and_puts_the_guide_before_the_commands() -> None:
    current = DOCS.joinpath("migration.md").read_text("utf-8")
    base = ASSETS_767["spec-dock/docs/migration.md"][1].read_text("utf-8")
    before, release, after = current.partition("## 0.9.18 への更新\n")
    notes, next_release, following = after.partition("## 0.9.19 への更新\n")
    assert next_release and not re.search(r"^## ", notes, re.M)
    notes, latest, following = following.partition("## 0.9.20 への更新\n")
    assert latest and not re.search(r"^## ", notes, re.M)
    notes, latest, following = following.partition("## 0.9.21 への更新\n")
    assert latest and not re.search(r"^## ", notes, re.M)
    notes, latest, following = following.partition("## 0.9.22 への更新\n")
    assert latest and not re.search(r"^## ", notes, re.M)
    notes, latest, following = following.partition("## 0.9.23 への更新\n")
    assert latest and not re.search(r"^## ", notes, re.M)
    notes, latest, following = following.partition("## 0.9.24 への更新\n")
    assert latest and not re.search(r"^## ", notes, re.M)
    notes, latest, following = following.partition("## 0.9.25 への更新\n")
    assert latest and not re.search(r"^## ", notes, re.M)
    notes, latest, following = following.partition("## 0.9.26 への更新\n")
    assert latest and not re.search(r"^## ", notes, re.M)
    notes, introduction, tail = following.partition("## 新規導入\n")
    assert release and introduction and not re.search(r"^## ", notes, re.M)
    history = before + introduction + tail
    prefix, heading, rest = base.partition(SECTION_HEADING)
    assert heading and history.startswith(prefix + heading)
    assert current.endswith(rest[rest.index("```sh\n") :])
    assert re.findall(r"^## (.+)$", history, re.M) == re.findall(r"^## (.+)$", base, re.M)
    guide = _guide(current)
    assert guide.index("過去") < guide.index("freeze-ledger.json")  # the warning against old articles comes first
    for token in (
        "現在の一律の更新に使わず",
        "discussions/freeze-ledger.json",
        "discussions/rules.md",
        "dashboard list --json",
        "main_checkout",
        "git worktree list --porcelain",
        'installation show --project "$ROOT" --json',
        "registry_error",
        'installation update --target "$ROOT" --dry-run --json',
        '--backup-dir "$BACKUP" --yes',
        "package_older",
        "package_invalid",
        ".github/scripts/specdock-ci-check.sh",
        "docs/ci/spec-dock-check.yml",
        "CANONICAL_CHECK_FAILED",
        "終了75",
        "init_only",
        "revert",
        "reference_cli.md",
    ):
        assert token in guide, token


def _ledger(text: str) -> list[dict[str, str]]:
    guide = _guide(text)
    (block,) = re.findall(r"```json\n(.*?)```", guide, re.S)
    rows = json.loads(block)
    assert isinstance(rows, list)
    return rows


def test_the_ledger_example_reads_as_a_time_ordered_history(installed_static_consumer: Path) -> None:
    rows = _ledger((installed_static_consumer / "spec-dock/docs/migration.md").read_text("utf-8"))
    keys = {"repository", "state", "version", "decided_at", "decision", "owner", "release_condition"}
    assert rows and all(set(row) == keys for row in rows)
    assert all(re.fullmatch(r"[a-z0-9.-]+/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", row["repository"]) for row in rows)
    assert all(re.fullmatch(r"\d+\.\d+\.\d+", row["version"]) for row in rows)
    assert {row["state"] for row in rows} == {"frozen", "released"}
    assert [row["decided_at"] for row in rows] == sorted(row["decided_at"] for row in rows)
    latest = {row["repository"]: row["state"] for row in rows}
    history = {repository: [row["state"] for row in rows if row["repository"] == repository] for repository in latest}
    # One repository stays frozen; a different, fictitious one is released after it was frozen.
    assert "frozen" in latest.values()
    assert any(states[-1] == "released" and "frozen" in states for states in history.values())


def test_the_switch_table_example_has_every_column_and_count() -> None:
    guide = _guide(DOCS.joinpath("migration.md").read_text("utf-8"))
    header = next(line for line in guide.splitlines() if line.startswith("| 時点 |"))
    for column in (
        "時点",
        "repository",
        "root",
        "branch",
        "HEAD",
        "担当",
        "worker",
        "本体",
        "relation",
        "reason",
        "current",
        "known-old",
        "missing",
        "unknown",
        "unsafe",
        "台帳",
        "保留",
        "保全先",
        "復旧用",
        "検査",
        "再開",
    ):
        assert column in header, column
    rows = _table(guide, header)
    assert len(rows) >= 3 and all(len(row) == header.count("|") - 1 for row in rows)
    text = "\n".join(" | ".join(row) for row in rows)
    for value in ("checkout_older", "frozen", "未確認"):
        assert value in text, value
    for count in ("登録", "repository", "root", "旧版", "凍結", "要対応", "未確認", "重なり"):
        assert count in guide[guide.index(header) :], count


def test_the_quick_table_classifies_all_86_leaves_like_the_runtime() -> None:
    reference = DOCS.joinpath("reference_cli.md").read_text("utf-8")
    section = _section(reference, "## 版の確認と変更の可否")
    rows = _table(section, "| 区分 |")
    documented: dict[str, set[str]] = {}
    for row in rows:
        (kind,) = re.findall(r"`([a-z_]+)`", row[0])
        leaves = {token.split(" --")[0] for token in re.findall(r"`([^`]+)`", row[1])}
        documented.setdefault(kind, set()).update(leaf for leaf in leaves if leaf in LEAF_PATHS)
    expected: dict[str, set[str]] = {}
    for (route, path), value in VERSION_POLICY.items():
        kind = {"canonical": value, "early": value, "raw": value, "utility": "utility", "installation": "installation"}[
            route
        ]
        expected.setdefault(kind, set()).add(path)
    assert documented == expected
    assert set().union(*documented.values()) == set(LEAF_PATHS) and len(LEAF_PATHS) == 92


def test_the_reference_explains_the_diagnostic_fields_and_points_to_the_guide() -> None:
    reference = DOCS.joinpath("reference_cli.md").read_text("utf-8")
    section = _section(reference, "## 版の確認と変更の可否")
    runtime = "\n".join(path.read_text("utf-8") for path in (ROOT / "src/spec_dock/runtime/application").glob("*.py"))
    locations = set(re.findall(r'change_guidance\([^)]*?"([a-z_]+)"', runtime)) | {"source", "commit"}
    for token in (
        *locations,
        "SPEC_DOCK_VERSION_MISMATCH",
        "SPEC_DOCK_VERSION_UNVERIFIED",
        "spec-dock/system/spec-dock-version",
        "64バイト",
        "data.result",
        "package_version",
        "version_file",
        "match",
        "checkout_older",
        "package_older",
        "undetermined",
        "package_invalid",
        "missing",
        "invalid",
        "unsafe",
        "unreadable",
        "changed",
        "classification",
        "expected",
        "actual",
        "next_step",
        "recovery",
        "specdock.cli/v2",
        "effects",
        "終了3",
        "終了6",
        "--offline",
        "--yes",
        "--target",
        "--project",
        "migration.md#static資産の更新削除",
    ):
        assert token in section, token
    assert {"after_checkout", "remove", "bootstrap"} <= locations
    for number in (37, 38, 39, 40, 43):
        (row,) = [line for line in reference.splitlines() if line.startswith(f"| C{number} |")]
        assert "版" in row, number


def test_canonical_md_separates_the_version_warning_from_asset_failures() -> None:
    text = DOCS.joinpath("canonical.md").read_text("utf-8")
    rows = {
        cells[0]: cells
        for cells in (
            [cell.strip() for cell in line.strip().strip("|").split("|")]
            for line in _section(text, "## エラーと次の1手").splitlines()
            if line.startswith("| `")
        )
    }
    mismatch = rows["`SPEC_DOCK_VERSION_MISMATCH`"]
    assert "終了コード0" in mismatch[1] and "3" in mismatch[1] and "6" in mismatch[1]
    assert "migration.md#static資産の更新削除" in mismatch[2]
    assert "`SPEC_DOCK_VERSION_UNVERIFIED`" in rows
    assert rows["`STATIC_ASSET_INVALID`"][1].startswith("7")
    check = _section(text, "## 既定のブランチの検査")
    assert "SPEC_DOCK_VERSION_MISMATCH" in check and "終了コード0" in check
    advisory = rows["`STATIC_ASSET_UPDATE_AVAILABLE`"]
    assert "終了コード0" in advisory[1] and "installation show" in advisory[2]
    for phrase in ("STATIC_ASSET_UPDATE_AVAILABLE", "`LICENSE`", "`THIRD_PARTY_NOTICES.md`", "両方"):
        assert phrase in check
    inventory = json.loads((ASSETS / "static-inventory.json").read_bytes())
    (doc,) = [row for row in inventory["files"] if row["path"] == "spec-dock/docs/canonical.md"]
    assert "878d36fbc5dcb9d8c01fa304a406faaa0f6022204fff76bf4cae3e15f4c9a54a" in doc["known_old_sha256"]


def _base_lines_kept(relative: str) -> str:
    source, fixture, _ = ASSETS_767[relative]
    current = source.read_text("utf-8")
    expected = fixture.read_text("utf-8")
    if relative == ".agents/skills/spec-dock/SKILL.md":
        # iss-00844 requires the agent to identify itself when closing a task.
        expected = expected.replace("todo done <ID> --record", "todo done <ID> --by agent --record")
        expected = expected.replace("`--reply-to`（答える場所）", "`--reply-to`（回答を知らせる担当の宛先）", 1)
        expected = expected.replace("、`checklist` から選ぶ", " から選ぶ").replace(
            "背景と問い。束にも要る", "背景と問い"
        )
        expected = "\n".join(
            "- まとめ：1つの作業の手順は本文の `:::steps` に書く。" if line.startswith("- 束：") else line
            for line in expected.splitlines()
        )
    missing = [line for line in expected.splitlines() if line.strip() and line not in current]
    assert missing == [], relative
    return current


def test_the_spec_dock_skill_puts_the_ledger_and_diagnostics_first() -> None:
    skill = _base_lines_kept(".agents/skills/spec-dock/SKILL.md")
    section = _section(skill, "## 版と凍結")
    assert skill.index("## 版と凍結") < skill.index("## 仕様の扱い")
    for token in (
        "freeze-ledger.json",
        "SPEC_DOCK_VERSION_MISMATCH",
        "SPEC_DOCK_VERSION_UNVERIFIED",
        "next_step",
        "spec-dock/docs/migration.md",
        "spec-dock/docs/reference_cli.md",
        "canonical link",
        "work finish",
        "installation update",
        "spec-dock-version",
    ):
        assert token in section, token
    assert "CANONICAL_EXPERIMENT_CHECKOUT" in skill


def test_the_grill_skill_checks_the_permission_twice_and_keeps_one_write() -> None:
    skill = _base_lines_kept(".agents/skills/spec-dock-grill-with-docs/SKILL.md")
    preflight = _section(skill, "## Read-only bootstrap preflight")
    for token in ("freeze-ledger.json", "SPEC_DOCK_VERSION_MISMATCH", "SPEC_DOCK_VERSION_UNVERIFIED", "migration.md"):
        assert token in preflight, token
    zero = _section(skill, "## Zero-write")
    assert "freeze" in zero and "version" in zero
    assert "Do not retry automatically and do not issue a second Artifact command" in skill


def _run(*arguments: str) -> tuple[int, dict[str, Any]]:
    output = io.StringIO()
    with redirect_stdout(output):
        code = main([*arguments, "--json"])
    return code, json.loads(output.getvalue())


def test_same_version_update_replaces_the_base_bytes_and_keeps_unknown_edits(tmp_path: Path) -> None:
    target = uninitialized_worktree(tmp_path / "consumer")
    assert _run("installation", "init", str(target), "--yes")[0] == 0
    for relative, (_, fixture, _) in ASSETS_767.items():
        (target / relative).write_bytes(fixture.read_bytes())
    code, shown = _run("installation", "show", "--project", str(target))
    assert code == 0 and shown["data"]["result"]["relation"] == "match"
    classes = {row["path"]: row["classification"] for row in shown["data"]["result"]["assets"]}
    assert {classes[relative] for relative in ASSETS_767} == {"known-old"}

    backup = tmp_path / "backup"
    code, applied = _run("installation", "update", "--target", str(target), "--backup-dir", str(backup), "--yes")
    assert (code, applied["status"]) == (0, "succeeded"), applied["error"]
    assert sorted(applied["data"]["result"]["changed_paths"]) == sorted(ASSETS_767)
    for relative, (source, fixture, _) in ASSETS_767.items():
        assert (target / relative).read_bytes() == source.read_bytes(), relative
        assert (backup / "static" / relative).read_bytes() == fixture.read_bytes(), relative

    edited = target / "spec-dock/docs/migration.md"
    edited.write_bytes(edited.read_bytes() + b"local notes\n")
    assert (
        _run("installation", "update", "--target", str(target), "--backup-dir", str(tmp_path / "second"), "--yes")[0]
        == 3
    )
    assert edited.read_bytes().endswith(b"local notes\n")


def test_freeze_decisions_in_each_shipped_guide() -> None:
    migration = (DOCS / "migration.md").read_text()
    ledger = _guide(migration).split("#### 1. 凍結の台帳を確かめる")[1].split("#### 2.")[0]
    skill = _section((SKILLS / "spec-dock/SKILL.md").read_text(), "## 版と凍結")
    for section in (ledger, skill):
        assert "共有先に台帳がないと確認できれば、未凍結として進め" in section
        assert "正常な台帳に対象行がなければ、未凍結として進め" in section
        assert "空配列" in section and "他の repository の `frozen` だけ" in section
        assert "新設も `released` の追記も別の解除証跡も不要" in section
        assert "対象の最後の行が `released` なら進め" in section
        assert "`frozen` なら全 clone・worktree で変更を止め" in section
        assert "所管不明・読取不能・根拠不足・未同期・破損・矛盾・競合なら変更を止め" in section
        assert "統括（いなければ利用者）" in section and "host/owner/name" in section
        assert "記載が見えないだけでは許可" not in section and "最新の行と共有の状態" not in section
    assert "台帳が未確認" not in migration and "台帳を確認済み" not in migration
    canonical = _section((DOCS / "canonical.md").read_text(), "## エラーと次の1手")
    reference = _section((DOCS / "reference_cli.md").read_text(), "## 版の確認と変更の可否")
    for section, prefix in ((canonical, "| `STATIC_ASSET_INVALID`"), (reference, "- `--yes`")):
        line = next(line for line in section.splitlines() if line.startswith(prefix))
        assert "共有先に台帳がないと確認できた場合と、正常な台帳に対象行がない場合は未凍結として進める。" in line
        assert "凍結・破損・矛盾・競合・確認不能なら変更を止める。" in line
        assert "凍結・未確認" not in line

    grill = (SKILLS / "spec-dock-grill-with-docs/SKILL.md").read_text()
    check = _section(grill, "## Read-only bootstrap preflight").split("\n10. ")[1].split("\n11. ")[0]
    assert "If the ledger is confirmed absent or a valid ledger has no matching row, proceed as unfrozen." in check
    assert "empty array" in check and "only frozen rows for other repositories" in check
    assert "No new ledger, released row or separate release evidence is needed." in check
    assert "last matching row" in check and "`released` allows progress" in check
    assert "`frozen` stops changes across all clones and worktrees" in check
    assert "unknown owner, unreadable or unsynchronized" in check and "corruption, contradiction or conflict" in check
    assert "stop changes and consult the coordinator (or the user if none)" in check
    zero = _section(grill, "## Zero-write")
    assert "freeze check in preflight step 10 stops changes" in zero
    assert "cannot confirm a change" not in zero


def test_inventory_preserves_the_pre_808_history_and_bytes() -> None:
    raw = (FIXTURES_808 / "history.json").read_bytes()
    assert _sha(raw) == HISTORY_SHA256
    history = json.loads(raw)
    assert history.keys() == ASSETS_767.keys()
    entries = _inventory()
    for relative, (_, fixture, _) in ASSETS_767.items():
        expected = history[relative]
        assert _sha((FIXTURES_808 / fixture.name).read_bytes()) == expected[-1]
        assert entries[relative]["known_old_sha256"][: len(expected)] == expected, relative
