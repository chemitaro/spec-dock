---
種別: レポート（Issue）
ID: "iss-00861"
関連GitHub: ["#861"]
最終更新: "2026-12-19"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

- 代替コマンドの準備失敗後にヘルプと active show・scope show を実行。統括が Dashboard の PID 不変と canonical-sync の正常動作を確認し、以後は毎回3本のパス一致を必須として再開。

- PR #862（b6ede7bddab4fa9b33ff0d78a9604bab67023dc5）。新規試験5件の失敗後、make lint、uv lock --check、uv run pytest tests/integration -k release（131件合格）は終了0。Provider CI、Commit identity、SpecDock check 合格。マージは統括担当。
