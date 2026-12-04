"""The shipped reference explains the VS Code integration (iss-00709 T-06)."""

from __future__ import annotations

import ipaddress
from pathlib import Path
import re

REFERENCE = Path(__file__).resolve().parents[3] / "src/spec_dock/assets/spec_dock/docs/reference_cli.md"


def _section() -> str:
    text = REFERENCE.read_text(encoding="utf-8")
    start = text.index("\n## VS Code で開く\n", text.index("\n## orca-web との連携\n"))
    return text[start : text.index("\n## ", start + 1)]


def test_reference_documents_vscode_setting_and_prerequisites() -> None:
    section = _section()
    for term in (
        '"vscode": {"enabled": true, "ssh_host": null}',
        "既定は有効",
        "接続元の TCP アドレス",
        "`ssh_host` → ダッシュボードを開いた `Host` の名前 → MagicDNS → Tailscale の IPv4",
        "`Host` の名前はポート番号を除き、ホストの Tailscale の IPv4 か MagicDNS と一致する場合に使います",
        "`enabled: false`",
        "使える worktree がない",
        "390px 以下",
        "`?embed=1`",
        "リモートで接続先が決まらない",
        "Remote-SSH 拡張",
        "プラットフォーム",
        "window.openFoldersInNewWindow",
        "ブラウザーや VS Code の確認",
    ):
        assert term in section, term
    settings = next(line for line in REFERENCE.read_text(encoding="utf-8").splitlines() if "**設定の3段**" in line)
    assert '"vscode": {...}' in settings


def test_vscode_reference_uses_documentation_addresses() -> None:
    section = _section()
    addresses = re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", section)
    assert addresses
    assert all(ipaddress.ip_address(address) in ipaddress.ip_network("192.0.2.0/24") for address in addresses)
    assert re.findall(r"\b[\w.-]+\.ts\.net\b", section) == ["host.example.ts.net"]
