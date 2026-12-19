"""The shipped CLI guide explains the answer notification sender (iss-00832 S-03)."""

from __future__ import annotations

from pathlib import Path

from spec_dock.runtime.cli.catalog import LEAF_PATHS

DOCS = Path(__file__).resolve().parents[3] / "src/spec_dock/assets/spec_dock/docs"


def test_the_reference_row_sets_clears_and_explains_the_unconfigured_case() -> None:
    reference = (DOCS / "reference_cli.md").read_text("utf-8")
    (row,) = [line for line in reference.splitlines() if line.startswith("| C87 | `dashboard sender` |")]
    for word in (
        "--set HANDLE",
        "--clear",
        "--dry-run",
        "dashboard/orca-sender.json",
        "orca_session_id:",
        "term_",
        "XDG_STATE_HOME",
        "--state-root",
        "終了コード2",
        "sender_not_configured",
        "未送信（送信元未設定）",
    ):
        assert word in row, word
    assert f"公開{len(LEAF_PATHS)} leaf" in reference
    assert f"全{len(LEAF_PATHS)} leaf" in (DOCS / "README.md").read_text("utf-8")


def test_the_task_contract_describes_the_notification_apart_from_the_saved_answer() -> None:
    reference = (DOCS / "reference_cli.md").read_text("utf-8")
    (item,) = [line for line in reference.splitlines() if line.startswith("- **回答の通知**")]
    for word in (
        "dashboard sender --set",
        "--clear",
        "--from",
        "reply_to",
        "notification",
        "recorded",
        "answer-notifications",
        "再送しません",
        "回収待ち",
        "sender_not_configured",
        "accepted",
        "timeout",
        "unknown",
    ):
        assert word in item, word
    assert "todo show" in item and "含みません" in item


def test_the_html_guide_lists_the_sender_command() -> None:
    html = (DOCS / "cli-redesign-guide.html").read_text("utf-8")
    assert "<tr><td>C87</td><td><code>dashboard sender</code></td>" in html
