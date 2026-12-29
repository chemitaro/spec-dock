---
種別: レポート（Issue）
ID: "iss-00736"
関連GitHub: ["#736"]
最終更新: "2026-12-14"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

### 2026-12-14 Phase B　実行部の固定

開始は chemitaro/iss-00736 の `221949d5b00b168365162569442c263085491ec9`。選択と親を offline で確認。epic-00733/report.md の「iss-00734 実測後の Phase A 改訂」の合格記録にある3件の SHA-256 と開始前・実行部固定後に一致。担当は gpt-6.3-astra medium。CUE は変更していない。

- S-01　公開前検証済み。 `5f8203546dbbca53cb96c06cbcb9571c7d17467a` で呼出元とイベントの確認、例外ラベル確保、完了ラベルの再確認と削除、一覧取得、配布物を検証する workflow の fixture を追加。
- S-02　実行部を `396a0d96edd7680b35244b0d4108f83175eb6a32` に固定。既存の evaluate_batch を共用し、現 HEAD に pending を投稿、各最終投稿の前に全件を照合。変化時は一度再走査し、再変動・観測不能・投稿不能時は巡回失敗。公開配布物と後続の再利用定義の照合は未完了。

## Verification

Python 3.11.10、`UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311`。実機操作なし。

- S-01　`uv run pytest -q tests/cli_runtime/test_pr_workflow.py` で巡回入口の欠落、未対応イベント・一覧不明の誤受理、completed ラベル残存を順に再現。実装後11件合格。`uv run pytest -q tests/integration/test_pr_workflow.py` で定義欠落から、壊れた ZIP の導入前拒否を確認。`uv run pytest -k 'pr_gate or pr_workflow' -q` は439件合格、4980件非選択。`make lint` 合格。
- S-02　同じ個別テストで別 HEAD への未投稿、投稿前の変更見逃し、共有 SHA への複数投稿、書込拒否・期限超過時の error 欠落、再読失敗後の誤った緑を再現し、修正後40件合格。実 wheel と gh・curl のスタブで digest 確認、隔離導入、ゼロ件起動を含む結合2件合格。`uv run pytest -k 'pr_gate or pr_workflow' -q` は469件合格、4980件非選択。`make lint` は Ruff、format、mypy 全て合格。`git diff --check origin/main...HEAD` 合格。

## Residual Risks / Follow-ups

- D-01・D-02 の公開は統括確認待ち。候補は tests/fixtures/pr-workflow/reusable.yml.in。固定した実行部の wheel、Linux x86_64 の gh と cue v0.17.1 を直下に入れた gate.zip を想定。公開先候補は chemitaro/spec-dock の Release pr-gate-<実行部の完全 SHA>。実在する配布物の digest と実行部の SHA を後続コミットの .github/workflows/spec-dock-pr-gate-reusable.yml に固定する。公開前の仮値で稼働させない。
- push、公開、Actions の実行、最終品質ゲート、PR、マージは行っていない。マージの際は待機中の巡回がなく、最新実行の成功と現 HEAD のマージ欄の緑、status の target_url と実行 URL の一致を確認する。

## レビュー記録

2026-12-13 に epic-00733 の Phase A で一括レビューに合格。開始時点と検証時点の main は `b8f279b0b7acc7112f5917fcb161ddcc7af7d277`。正本は下の SHA-256 で固定し、自動保存を使用。8 Scope の scope check はエラー・警告ともにゼロ。

- 合否担当の第2回は `.workbench/spec-review/epic-00733/round-2.json`。exit 0、P0〜P3 各0件。
- 追加担当の第2回は `.workbench/spec-review/epic-00733/secondary/round-2.json`。exit 0、P0/P1 各0件、P2 2件、P3 0件。
- 第1回の追加 P1 は例外 PR の Epic・Initiative 識別漏れ。判定表と検査条件を修正し両担当が解消を確認。第1回を含む P2 は重複を除き3件（非既定宛ての定義、投稿直前のタイトル・本文照合、再発時の増分監査）。記録のみ。
- 両担当とも --resume を指定。合否担当は前セッションを取得できず review-run が同じモデルで指摘を引き継いで新規実行。追加担当は再開。両結果を validate-review.py で再確認。
- `.workbench/spec-review/epic-00733/packet.json` の SHA-256 は `f6a49f3518235749dc6c8aab411fefb470fcd89d795ca1df6f065cd6a062f675`。実機確認と製品実装は未実施。

| Scope | 正本 | SHA-256 |
|---|---|---|
| iss-00736 | requirement.cue | `b13170ccf45a33d0800d1fbeb22a46ca71a7f17b3895ef80db293eea7a2fe918` |
| iss-00736 | design.cue | `7f8aa572ab1ca450522b0ac182bf30e4d290000ef42ae6025c35b784b51b8805` |
| iss-00736 | plan.cue | `0bc803484e93a562673ce11add5d7346d82b33f0f302af1ea382790d72c97ff0` |

## 2026-12-29 公開と実機確認

- #887 のマージ先 596387091227fdbb98b99a6ec4d7251b279cf9ed で再利用定義を確認。実行部 396a0d96edd7680b35244b0d4108f83175eb6a32 の Release から再取得した gate.zip の SHA-256 は 10e06ccd0cffdda9b7b9c10c4dc402ff0a86a344778b2a57390a20b86018f290。Provider CI 52536223633 は 6993 件合格、27 件スキップ。
- 非公開の手動確認先 chemitaro/spec-dock-manual-test-20260212-161415 の main で workflow_dispatch を3回実行。PR #7 は例外ラベル付き、init-00006 の HEAD 1812d830287fa49276a544f8c5c80895c4d922c4 を固定。#6 の依存先 #5 の開・完了・再開の順で 52544701405、52544822839、52544941453。各巡回は成功、spec-dock/pr-gate は各回 pending の後 failure、success、failure。全 target_url が実行 URL と一致。PR API の mergeStateStatus は UNSTABLE、CLEAN、UNSTABLE、mergeable は全回 MERGEABLE。強制的なマージ禁止は確認していない。
- #5 の spec-dock:in-progress は完了で消え、再開後も戻らず、種別は維持。#5、#6、PR #7 を閉じ、枝と手動呼出定義を保持。利用先への導入、自動イベントでの起動、保護設定の変更はしていない。
