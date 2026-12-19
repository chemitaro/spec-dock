---
種別: レポート（Issue）
ID: "iss-00854"
関連GitHub: ["#854"]
最終更新: "2026-12-19"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

案1。既存の schema 判定を使い、work start だけが schema 3 の物理識別不一致を未選択として扱う。正常な選択は同一 Scope の開始を引き続き止める。解除処理と work pause は変更なし。

## Verification

旧記録で selection physical identity mismatch を再現（pytest exit 1）。修正後 test_issue440_g1_work_start.py は77件合格、make lint も合格（各 exit 0）。

## Residual Risks / Follow-ups

識別不一致で停止した場合は error.details.record_path と worktree_path に原因のパスを表示する。追加試験で record_path 欠落を再現（exit 1）。修正後は test_issue431_workspace.py と test_issue440_g1_work_start.py の94件と make lint が合格（各 exit 0）。

## 追加 2

移行済みを含む兄弟の物理識別不一致を work start の照合から外し、初回照合で記録ごとに SIBLING_SELECTION_IGNORED を返す。現在の作業ツリーの停止と両パスの表示は維持。作業中の v1 で停止を再現（exit 1）後、3ケースと関連2ファイル95件、make lint が合格（各 exit 0）。
