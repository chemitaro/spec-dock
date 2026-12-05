---
種別: レポート（Issue）
ID: "iss-00711"
関連GitHub: ["#711"]
最終更新: "2026-12-04"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

- SpecDock 0.9.14 をリリースした（PR #712、マージ `a7d90989ad22ea9e81fbe541eedc2b3029fc827f`。release-tag.yml がタグ `v0.9.14` を同じコミットに付けた）。
- タグのアーカイブから作った wheel を `uv tool install --force` で入れ、`spec-dock --version` は 0.9.14。常駐のダッシュボード（47800）は入れた直後に自動で起動し直し（started_at 2026-12-05T02:12:28Z）、`server.version` と `installed_version` が 0.9.14、`restart_pending` false。F-02 の kickstart は不要だった。

## Verification

- S-01：`uv run --python 3.12 pytest tests/integration -k release`（98 passed）、`uv lock --check`、`make lint` が合格。コミット `6c058c18f`。
- 最終品質ゲート iss-00711-fqg-1：レビュー（quality-gate-reviewer、Opus 5.5 / medium）合格、P0〜P3 なし。テスト：`make lint` exit 0、`UV_PROJECT_ENVIRONMENT=.workbench/venv312 uv run --python 3.12 pytest` exit 0（4811 passed、7 skipped、68 分）。1回目の全体のテストは背景の実行の上限 60 分で 97% の所で止められた（指摘ではない。同じコミットで再実行して合格）。
- PR #712 の CI：すべて合格。
- 実画面（T-04、ホスト）：Claude in Chrome は未接続のため、一時プロファイルの Google Chrome を `--disable-features=MacAppCodeSignClone` と CDP で起動し、`Browser.close` で閉じた。
  - `http://127.0.0.1:47800` で iss-00711 の欄を開くと、見出しの `.pn-orca` のすぐ後に `Open`（aria-label「Open（VS Code で開く）」）が出て、href は `vscode://file/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00711/`（`artifacts/s02-panel-local.png`）。
  - 押すと Chrome の「Visual Studio Code を開きますか？」、VS Code の「外部アプリケーションが Code で '<worktree>/' を開こうとしています」の2段の確認の後、VS Code がその worktree を開いた（窓の題名 `iss-00711`、ブランチ iss-00711）。Chrome のタブは1つのまま、URL も変わらない（`artifacts/s02-vscode-opened.png`）。
  - `http://100.85.74.8:47800` でも同じ欄で href は `vscode://file/...`（ホスト自身の Tailscale のアドレスは local）。API の `server.vscode` は `{enabled: true, client: local, authority: 100.85.74.8}`（`artifacts/s02-panel-tailscale.png`）。

## Residual Risks / Follow-ups

- VS Code の `window.openFoldersInNewWindow` が既定のため、押すと最前の VS Code の窓が置き換わる（確かめで利用者の `taikyohiyou_project` の窓が置き換わったので、`code -r` で同じフォルダーに戻し、開いていたエディターが戻ったことを確かめた）。新しい窓で開きたいときは、その設定を `on` にする。
- ほかの Mac からの Remote-SSH の確かめは人のタスク t-vhzk のまま。

## レビュー記録

### 仕様レビュー（2026-12-05）

- 結果：合格（1回目）。P0 0、P1 0、P2 0、P3 1。レビュアー：spec-reviewer（Opus 5.5 / medium）。
- 固定した文書（sha256）：requirement.cue `88f15f680af8c43dcb5616d15457828b27b8842956ff4ebd4970766a61a2a81c`、design.cue `75af6d5c92504727de034eb27e2386ff9553ed89bd03230fb9cffb7802bd9a99`、plan.cue `ab2737482717289ba7e388e23e6acb7cd88da844ea048181c5f2a26f38d781c6`。
- 結果の道筋：主のチェックアウトの `.workbench/spec-review/iss-00711/round-1.json`。
- P3：試験の Python 3.12 の環境は、`UV_PROJECT_ENVIRONMENT` で `.workbench` の下の一時の venv を指して実行する（プロジェクトの .venv を作り直さない）。
