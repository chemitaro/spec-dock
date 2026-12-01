---
種別: レポート（Issue）
ID: "iss-00702"
関連GitHub: ["#702"]
最終更新: "2026-12-01"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

## レビュー記録

- 仕様のレビュー（spec-reviewer、Opus 5.5 / high、standard）：round-1 不合格（P1 1：measureAt が候補の幅ごとに行を測らない、P2 1：折り返した項目の高さが未定。どちらも直した）、round-2 で合格（2026-12-01）。P0・P1 0、P2 1・P3 0。
  - round-2 の P2（measureAt の行の top が commandModel の top の上の余白 16px と線の頂点を含まない）は文書を直さず、実装では measureAt の top に commandModel と同じ上の余白（行の上 16px、0 より下げない）を含めると解する。線の頂点は候補では測らない。
  - 結果 `.workbench/spec-review/iss-00702/round-1.json`・`round-2.json`（spec-dock の main のチェックアウト）。sha256：requirement.cue `dae0a7595655da99971e5f6c5a20ec00871405a515fc0dffee5535e15bad0737`、design.cue `380bad370c8d05ca6271fe36673f8c5bc57a5fcc1eaf5635af9f01c6cadfa103`、plan.cue `10186e6b316d99007d2d94d6b16fc2b0df890e66bbd51ed1eb73f1bcbe734a10`

## 実装と確かめ（2026-12-01、タスク担当が同じセッションで implement に従う）

- 開始のコミット 36b20b78c。worktree `chemitaro/iss-00702`（Orca の worktree）。
- S-01：コミット e6e36b71c（`bandLines`・`bandRowExtent`・`bandRowHeight` の幅、`bandModel` の段、`BAND.rowGap` 8、試験）。S-02：4c5f01689（`graph.js` の `rowWidth`・`paintCommand` の幅と top、`measureAt` の候補ごとの行の測り、`V.cmdItems`。S-01 の試験の未使用の変数の lint の直しを含む）。
- 解釈：round-2 の P2 のとおり、`measureAt` の top に行の上の 16px を含め、0 より下げない。
- 基準の試験：`make lint` は開始のコミットで 0。基準の `uv run pytest`（全体、直列）は途中で作業の変更が入り基準として無効になったので止めた。全体の試験は最終品質ゲートの試験の流れで行う。
- 焦点の試験：`uv run pytest tests/unit/presentation -k graph` 617 pass。`make lint` 0。
- 実ブラウザー（T-06）：worktree のソースのダッシュボードを 47820 で、状態の写し（worktree の `.workbench/coding-task/iss-00702/state`）から立て、Playwright で撮った（orca-web の要約は常駐のオリジンに差し替えて読んだ。確かめのためだけ）。Unscoped の項目の多いリポジトリで、範囲「これから」のまま「整えて収める」を押すと、直す前（常駐 47800）は行が 1段・右端 4457px・図のレイアウトの幅 892px・倍率 35%、直した後は行が 2段・右端 2779px・レイアウトの幅 2541px・倍率 51%。範囲「いま」「全体」は図そのものが大きく、前後とも倍率 24%（行は図の内）。画像は worktree の `.workbench/coding-task/iss-00702/` の `r-next-47800.png`・`r-next-47820.png` ほか 10 枚。立てたサーバーは止めた。
- 最終品質ゲート（2026-12-01）：合格（campaign iss-00702-fqg-1、合格のコミット 4c5f01689）。レビュー P0〜P3 0。試験は CI と同じ Python 3.11 の環境で `make lint` 0・`uv run pytest` 4728 passed。worktree の .venv（Python 3.15）では OS サポートの試験 9 件が環境の版で落ちる（変更と無関係）。closure は worktree の `.workbench/final-quality-gate/iss-00702-fqg-1/closure.md`。
- マージ（2026-12-01）：PR #703（CI OBSERVED_CI_PASS・READY、head 4c5f01689）、マージコミット 2feeb4c。main を取り込んだ。
- 残り：常駐のダッシュボード（47800）は道具の環境に入った SpecDock 0.9.12 で動くので、反映には版の更新（リリースと道具の環境の更新）が要る。横断の構造（allgraph）の行の折り返しは後の候補。
