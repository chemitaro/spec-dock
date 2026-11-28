---
種別: レポート（Issue）
ID: "iss-00683"
関連GitHub: ["#683"]
最終更新: "2026-11-28"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

- 仕様のレビュー round-1（spec-reviewer opus / high、standard、sha256 で固定）：合格。P0/P1 0、P2 2（dispose で動きが残る、計画があるときの大きさの変化で `A.width` が古い・busy の間の選び直しが失われる）、P3 1（routing の回数の言い方）。実装の不具合になるので、合格の後に直して再レビューにした（worktree の `.workbench/spec-review/iss-00683/review-response.md`）。結果 `round-1.json`、検査 `round-1.check.json`。
- 仕様のレビュー round-2（同じレビュアー）：**合格**。P0/P1 0、P2 1（計画を捨てたとき `A.resizePending` を戻さない）。P2 は意味を変えない解釈として実装担当に渡す（計画を捨てるときに `A.resizePending = false`、`stepLayout` の選び直しは `A.plan` があるときだけ。`## 逸脱と判断` に記録する）。結果 `round-2.json`、検査 `round-2.check.json`（valid、status pass）。
- 合格した文書の sha256：requirement.cue `a0e472d29b2f410f60514bba5c11938d270095188aa3b61f3efb70a6a1e973ce`、design.cue `41c24a0b10b81278fe9b7fcb24f4ca23f14aa7f75fa83e7baf7e1580d8a97690`、plan.cue `334daa8a3888d2bdb2bac921db349ce04cf2bf5cc1685b385d128f766842e5f3`（以後 plan.cue は手順の status だけを書き換える）。

## Outcome

- S-01（実装担当 Codex GPT-6.2 Sol / medium、dispatch ctx_3880ece91dde、f82044988）：`allgraph/compose.js` の `plan`（outer・limits・breaks）と返り値の `rows`、`views/allgraph/arrange.js` の `planArrange`。node のテスト。3兄弟の例で収める倍率 0.606 → 0.663。計画なしの compose は開始のコミットの実装と250ケースで一致。

- S-02（実装担当 Claude Opus 5.5 / medium、dispatch ctx_c42d86c87327）：`views/allgraph.js` に計画の状態（`A.plan`、`graphWidthOf`、`planCtx`、`busy`）、`arrange()`（同じ予測は収めるだけ、違えば図ごとに多くても1回の routing と1回の描画、悪くなれば前の routing と計画へ戻す）、`fitCamera`、基準の Scope（repository, scopeId）、大きさの変化での選び直しと待ちの後の選び直し、道具の列の「整えて収める」と「配置を変えずに収める」、`specdockArrangeAudit`。ページのテスト `tests/js/dashboard_allgraph_arrange_screen.mjs` と `test_dashboard_allgraph_arrange_screen.py`（23件）。fake DOM の3兄弟（各20件の Issue、1440 × 900）で、収める倍率 0.485 → 0.673、横に並ぶ行 0 → 1 以上、routing +3、描画 +1。

## Verification

- 区切りのレビュー CP-1（code-reviewer opus / medium、ae3b522f3..f82044988）：合格。P0〜P3 0。結果は worktree の `.workbench/code-review/iss-00683-cp1/round-1.json`。

## 逸脱と判断

- 仕様レビュー round-2 の P2（タスク担当の解釈）：計画を捨てるとき（render の文脈の変化）に `A.resizePending = false` にする。`stepLayout()` の待ちの後の選び直しは `A.plan` があるときだけ行う（押していないのに計画を作らない）。
- 道具の帯の既存のボタンの見た目は変えない（統括の補足 2026-11-29、別 Issue iss-00685）。新しいボタンは iss-00682 と同じ部品・アイコン（sparkle、fit、tool-group）で、名前は title と aria-label に持たせた（D-07 のとおり）。
- `stats.composes` は今のまま描画の数だけを数え、探索の compose の数は `A.lastArrange.composes`（`planArrange` の `counts.composes`）に記録した（ページのテストが「描画は1回」を `composes` の増えで確かめるため）。

## Residual Risks / Follow-ups
