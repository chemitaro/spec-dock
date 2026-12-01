---
種別: レポート（Issue）
ID: "iss-00706"
関連GitHub: ["#706"]
最終更新: "2026-12-01"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

## レビュー記録

- 仕様のレビュー（spec-reviewer、Opus 5.5 / high、standard）：round-1 で合格（2026-12-01、固定 6561e0c49 と sha256）。P0〜P2 0、P3 1（計画の仕様レビューの時機の記載が S-01 の後になっている。実際は S-01 の前に行った。記録の正確さだけの指摘）。結果 `.workbench/spec-review/iss-00706/round-1.json`（spec-dock の main）。sha256：requirement.cue `b6b6c48e4d67414c7f2057637f5d8a473d704e4a330c19da652dbc56f92284ea`、design.cue `c808cef827a4b622023ec03fb98864a28fd2ffd10a9b1ac70fcd383e1a136572`、plan.cue `7ef391f4f644ac813298446bd2ce6e8dc7e8e0c54ab3c6ae803f8101ef999ff8`

## 実装と配布（2026-12-01、タスク担当が同じセッションで）

- S-01：コミット c3fd62602（版 0.9.13、migration.md の 0.9.13 の節、inventory の2行、fixture `tests/fixtures/issue706/`（v0.9.12 のバイト）、`test_issue706_release_0_9_13.py`、`test_issue700` の版固定を外し見出しの検査を緩めた）。`uv lock --check`、`make lint`、`-k release` 94 passed。
- 最終品質ゲート：合格（iss-00706-fqg-1、c3fd62602。レビュー P0〜P3 0、Python 3.11 で `make lint` 0・`uv run pytest` 4739 passed）。
- PR #707：CI すべて合格（provider-tests を含む。#705 の変更もこの CI の全試験で確かめられた）、READY を確かめてからマージ（8c22cf2e1）。`release-tag.yml` が成功し、`v0.9.13^{commit}` = 8c22cf2e1。
- S-02：`git archive --prefix=src/ v0.9.13` から `uv build --wheel` した `spec_dock-0.9.13-py3-none-any.whl` を `uv tool install --force`。uv がツールの venv を Python 3.14.10 から 3.15.2 で作り直し、常駐は 0.9.12 の直しどおり約18秒で終了コード75で起動し直した（14:21:46、0.9.13）。
- **障害と回復**：3.15.2 で起動し直した常駐のダッシュボードは、リポジトリごとの API（revision・summary・structure）が 60 秒で返らず、画面が真っ白になった。同じ頃に 3.15.2 で始まった `canonical sync --registered`（pid 29520）も spec-dock の canonical の `cycle.lock` を持ったまま `os.scandir` の `open` で止まった（CPU 0）。外付けの `/Volumes/990p2t` を開くところで止まるので、新しい Python の実行ファイルへの macOS のアクセスの許可（リムーバブルボリューム）待ちと推測（ログでは確かめられなかった）。同じ wheel を `uv tool install --force --python 3.14` で入れ直し（3.14.10）、`launchctl kickstart -k gui/$(id -u)/io.github.chemitaro.spec-dock.dashboard` を1回。常駐は 0.9.13 で running、API は 200（structure 1.35 秒）。止まった sync の終了は自動の安全判定に止められたので、利用者に頼む。
- 実画面（47800、Playwright、幅 1600px）：『横断の構造』の初めの表示が倍率 54%（直す前 32%）、構造の図（Unscoped の項目の多いリポジトリ、範囲『これから』で「整えて収める」）で行が2段・倍率 51%（直す前 35%）。画像は worktree の `.workbench/coding-task/iss-00706/live-all.png`・`live-graph-next.png`。
