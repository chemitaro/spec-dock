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
