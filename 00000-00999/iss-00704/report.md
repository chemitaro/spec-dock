---
種別: レポート（Issue）
ID: "iss-00704"
関連GitHub: ["#704"]
最終更新: "2026-12-01"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

## レビュー記録

- 仕様のレビュー（spec-reviewer、Opus 5.5 / high、standard）：round-1 で合格（2026-12-01）。P0〜P2 0、P3 1（項目の追加で壊れる完全一致の試験の期待の書き換えが R-04 の例外に入るか）。実装では、項目（wrap・bandWidth・wrapWidth）の追加に合わせた期待の書き換えも例外に入ると解する。結果 `.workbench/spec-review/iss-00704/round-1.json`（spec-dock の main のチェックアウト）。sha256：requirement.cue `eb23a983422f0283514a4009723f640b7f0d0208323bf11e618198373034b74a`、design.cue `c8ee13dbcfc445c10695ca2fc9e77e3ce172110ad505b72dd117f01efcef17dc`、plan.cue `b0416ed1f31cf7e9af228d3ee9dab6e08c9c9ea2e7c7dd3ae2bed4ef47c426db`

## 実装と確かめ（2026-12-01、タスク担当が同じセッションで implement に従う）

- 開始のコミット 2feeb4c07。worktree `chemitaro/iss-00704`（Orca の worktree）。
- S-01・S-02：コミット 85cd3b4a4（同じファイルにまたがるので1つのコミット。逸脱として記録）。graph/command.js に `bandSizes`・`wrapSizes`（規則の1か所。bandLines・bandRowHeight・bandRowExtent はその上に直した）、bandModel の行に width、allgraph/command.js の bandShape の wrap と crossModel の行の width、compose.js の frameBox（第2引数を行の上の端に）・worldBox の折り返しと frames の bandWidth・other の wrapWidth、arrange.js の frameBox の呼び方。
- 解釈：P3 のとおり、項目の追加（wrap・bandWidth）に合わせた完全一致の試験の期待の書き換えを R-04 の例外に含めた（test_dashboard_allgraph_command.py の2か所、test_dashboard_allgraph_compose.py の1か所）。
- 試験：`make lint` 0。`uv run pytest tests/unit/presentation -k "allgraph or graph"` 624 pass（新しい試験：wrapSizes・bandSizes、compose の枠と other の折り返し、crossModel の wraprows の場面、arrange の乱数の木に wrap のある band と other と行の上の端の不変）。
- 実ブラウザー（T-06）：worktree のソースのダッシュボードを 47821 で状態の写しから立て、Playwright で横断の構造を幅 1600px で撮った（30 秒待って全リポジトリの行が読めた状態）。初めの表示：直す前（47800）倍率 32%・行の右端 4820px、直した後 54%・2811px（Unscoped の項目の多い枠の行が枠の中で折り返し、外側の枠を広げない）。「整えて収める」：前 26%、後 27%（図の高さで決まる）。画像は worktree の `.workbench/coding-task/iss-00704/all2-47800.png`・`all2-47821.png` ほか。立てたサーバーは止めた。
- 最終品質ゲート（2026-12-01）：合格（campaign iss-00704-fqg-1、合格のコミット 85cd3b4a4）。レビュー P0・P1 0、P2 1（outerShelf の候補の測りと compose の一致を直接確かめる試験がない。後の候補）。CI と同じ Python 3.11 で `make lint` 0・`uv run pytest` 4735 passed。
- マージ（2026-12-01）：PR #705、マージコミット 6561e0c。**誤り**：タスク担当が CI の見張りの結果（exit 1、OBSERVED_CI_FAIL・NOT_READY）を確かめる前に、同じ命令の中で `gh pr merge` を続けて実行し、merge.md の条件（CI の合格）を満たさないままマージした。失敗は Provider CI の provider-tests の「Install pinned cue」（github.com からの cue の取得が HTTP 618 で失敗。試験の前の準備で、コードの試験は走っていない）。同じコミットの試験は、手元の CI と同じ Python 3.11 の環境で `make lint` 0・`uv run pytest` 4735 passed。Provider CI の配布の検査（ubuntu・macos）はマージの時点で実行中。失敗した job の再実行は利用者に確かめる。
- 残り：常駐への反映は SpecDock の版の更新が要る。P2（探索の候補の測りの直接の試験）は後の候補。
