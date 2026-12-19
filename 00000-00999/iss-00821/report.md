---
種別: レポート（Issue）
ID: "iss-00821"
関連GitHub: ["#821"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Phase A 仕様審査（2026-12-17）

iss-00818〜00821 合同1系列。仕様合格。main 8fa924ce41fea3faaa64f200ae96da312c14591a、work start なし。統括指示により main checkout の --project で確認。4件の scope check は通常実行で各 valid=true、errors=0、warnings=0。実装・実ブラウザーでの製品試験・版変更・Git操作による仕様保存はしていない。

本人決定は init-00816/discussions/owner-decision-01.md の全13問A。第1版の本文と .work/v1.md の一致を確認。見本本体は審査に未添付で、視覚的一致は審査対象外。追加判断は統括 msg_c34c9f6488d5。789・784の両マージ後に818のページ内選択と819のタスク連携、820は819の順の欄を使用、821は優先1後にCLIの印を共用。横断の工程表は後続へ共有口の契約のみ。未決の問いなし。

### 固定した入力と結果

- /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00819/.workbench/spec-review/repositories/packet.json SHA-256 `114ec18be8f60179062047855fddd1eb985a3a968e30f067e25d70fcb16e4ed6`
- /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00819/.workbench/spec-review/repositories/neon.json SHA-256 `ccb29b9ba459a478fbad68969f62965b2c3f67ebd4f3bd722a3233718e9bb0cd`
- claude-opus-5-5 high、exit 0、再検証 valid、P0/P1なし。/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00819/.workbench/spec-review/repositories/primary-high/round-1.json （同じ場所の round-1.meta.json、round-1.check.json も確認）
  - [P2] 埋込の横断で同じ選択と順を共有できる前提が保存領域の分離を扱っていない。情報として記録。
  - [P3] 既定順で親を外したとき、繰り上げた子の並び位置が一意に定まらない。情報として記録。
- gpt-6.3-astra high、exit 0、再検証 valid、P0/P1なし。/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00819/.workbench/spec-review/repositories/secondary/round-1.json （同じ場所の round-1.meta.json、round-1.check.json も確認）
  - [P2] 並べ替え中の一覧更新で保存値が変わる場合の試験判定が曖昧。情報として記録。

初回のOpusは effort を明示し忘れ medium で動いたため、/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00819/.workbench/spec-review/repositories/round-1.json は合否から除外。入力を変えず独立に high を明示した primary-high を採用。GPT は初回から high。両者とも review-run 自動経路で subscription に移った。

Gemini 4 Neon は未取得。review-run 0.5.0 の queue register / gate を使用。説明HTMLと本人のdiscussionsを除く12 CUEを固定。自動保存前の preview は worktree_changed。保存後の canonical_head dd9a3d95cecd79c6cf7370bfeb10a5c0f3c685e5、git_blob、内容とコピーを照合し、preview 30c13e4a9a20eca48fcbd5864675e6e82f1989484a07dd595b80fb3f5bb0192f を承認。混雑中に正本HEADが a3533d7ddbabc3fbdb8fad4f01005ab3ae6c33b4 へ進み、送信前に stale_preview（exit 20、gate done/stale、未送信、保留なし）。/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00819/.workbench/spec-review/repositories/gemini/state.json。再送なし。全18入力の内容は終了時も固定値と一致。追加の未取得として主審とGPTで判定。

### このIssueのSHA-256

- explanation.html `39b7e91b31a98131e53a07f2269b47c0cc0923903e82430ece63a856caa3f93a`
- requirement.cue `f59012cb834a0bed3ceb4f05b5fa29a68a4809e1a7ce4e1bf7e30475c9ee02d8`
- design.cue `f0dbb007a59f225c852d20432901ee2ab74b543bf36a5ecf1c7bd26d5e9a9d55`
- plan.cue `b9eedc52ff2e079b79de9ab625c1899801e19fb817810f7d0e12ff7eca5a6741`

## Phase B 実装（2026-12-19）

統括の依頼（task_76970c90a324）。基点 main `09a7892fd`（818〜820・784 を含む）。phase_a_base `8fa924ce4` からの統合差分は 819・820 の共有口（`core/repositories.js` の `project`・`moveSibling`、`app.js` の `preferences`、`topbar.js` の切り替え）で、仕様の前提どおりに使えた。仕様の SHA-256 は上の記録と一致。本人の決定（2026-12-19）でレビューと最終品質ゲートは行わず、PR の CI（全件の pytest）で判定する。計画の impl は codex gpt-6.3-astra medium だが、統括が claude-opus-5-5 medium で起動した（統括の割り当て）。

### 実装

- S-01：`application/dashboard_settings.py`（新設）、`dashboard_http.py`、`dashboard_site.py`（`listing()` と `hidden_count`）、`infra/dashboard_store.py`（`_apply_mark` を CLI と共用、`update_mark_checked` は CLI と同じ排他の中で登録・設定・印を読み直して照合）。POST は回答の口の `admission` と生の要求行の検査を共用し、道は `/api/v1/settings/repositories` の完全一致だけ。
- S-02：`views/settings.js`・`settings.css`（新設）、`core/api.js`、`core/route.js`、`core/topbar.js`（歯車、切り替え末尾の「表示しない N件（全体の設定）」）、`app.js`、`core/ui.js`（歯車と鍵の形）、`reference_cli.md` と `static-inventory.json`。

### 仕様との差（小）

- 固定理由は `reason` の符号（`config_hidden`、`config_invalid`、`ambiguous`、`repository_unknown`）で返し、文は画面が持つ（道を返さないため）。
- 判別できない登録は1件ずつ名前なしの鍵の行（`repository: null`、`revision: null`）。
- 単独の判定は `window.top === window.self` かつ `embed` なし。`/settings?embed=…` は 404、殻は `frame-ancestors 'none'`。
- 設定の画面は 5 秒ごとと復帰時に読み直す（送信中・停止中は読まない）。

### 試験

- `uv run pytest tests/integration/test_dashboard_repositories.py -k issue821`：3 passed（T-01 実サーバーと CLI の往復、T-02 生 HTTP の拒否、T-03・T-04 実 Chrome の2プロファイル・埋め込み・二度押し・応答喪失・再取得失敗・409）。
- `uv run pytest tests/unit/application/test_dashboard_settings.py`：25 passed。
- 既存の `tests/integration/test_dashboard_*`・`test_todo_answer_http.py`・`test_todo_consumer.py`：88 passed。
- PR #857、HEAD `5f0bfd48de885d0de92c4b8d87c4cbb7212472d8`。Provider CI 全合格（provider-tests：6975 passed、26 skipped。skip 数は main と同じで、issue821 の実ブラウザー試験は CI でも実行）。途中の失敗は2件：既存の画面登録表の試験に settings を足し忘れ（`1081957ed` で修正）、負荷の高い CI で Chrome の DevTools ポートが10秒以内に出ず（`5f0bfd48d` で起動待ちを30秒に）。main（#851・#856）を `47dfc6dd7` で取り込み、`static-inventory.json` の競合は両方の旧ハッシュを残して解消。
- `make lint`：pass。
