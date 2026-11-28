---
種別: レポート（Issue）
ID: "iss-00682"
関連GitHub: ["#682"]
最終更新: "2026-11-28"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

- 仕様のレビュー round-1（spec-reviewer opus / high、standard、sha256 で固定）：不合格。P1 1（探索の measure が `V.cmd.width` で今の配置の幅を下限に含める）、P2 3、P3 4。すべて直した（`.workbench/spec-review/iss-00682/review-response.md`）。結果 `round-1.json`。
- 仕様のレビュー round-2（同じレビュアー）：**合格**。P0〜P3 0。結果 `round-2.json`、検査 `round-2.check.json`（valid、status pass）。
- 合格した文書の sha256：requirement.cue `153c4212938edbe401fff8e60333388e7970378f5030493ec07c13b8ee9d6e1e`、design.cue `e026e72d5bddbb38e5c5ac95528ee588b18b461119b20453c048bc47d9845d01`、plan.cue `f7ae7af0b20dffb9e0371a6334c1d5a58428f9131e8b0eb8194dfe6cf3f094a5`（以後 plan.cue は手順の status だけを書き換える）。

## Outcome

構造の図に「整えて収める」を加えた（`git diff 836d52501 7b098ccb0`）。横断の構造は変えていない。

- S-01（実装担当 Codex GPT-6.2 Sol / medium、dispatch ctx_656d3483f5ab、80f4f2986）：`views/graph/arrange.js`（`ARRANGE`、`wrapsKey`、`scaleOf`、`chooseWidth`、`keepCurrent`）。DOM と layout.js に依存しない。node のテスト `tests/js/dashboard_graph_arrange.mjs`・`tests/unit/presentation/test_dashboard_graph_arrange.py`。独立した 120 Scope・1200 × 600 で倍率 0.256 → 0.508。
- S-02（タスク担当、同じセッションの例外、55001e2e3）：`graph.js` に `V.plan`・`V.counts`・`arrange()`・`fitCamera()`・`specdockArrangeAudit`。道具の列は「整えて収める」と「配置を変えずに収める」（`fit`、`0` キー）。`V.cmd.right`（band の行だけの右端）を記録。ページのテスト `tests/js/dashboard_graph_arrange_screen.mjs`・`test_dashboard_graph_arrange_screen.py`。既存のテストの直し：道具の列、golden の写しの `tools`（ほかの値が変わらないことを確かめて作り直した）、ソースの文字列の確かめ2件（幅の signature、aria-label）。
- S-03（タスク担当、7b098ccb0）：並べ直しの 200ms の動き（箱・枠・畳んだまとまりの translate、基準の Scope をつなぐカメラ、`is-arranging` の間は線と command の層を隠す）、reduced motion と resize は即時、動いている間は checkRows と ResizeObserver を止める、キーボードのフォーカスを戻す。`graph.css` に3行と reduced motion の1行。import の確かめを直した。
- S-04（タスク担当）：実ブラウザーの確かめ（下）。

### 実ブラウザーの確かめ（S-04、HEAD 7b098ccb0）

- 立て方：7b098ccb0 から `uv build --wheel` した wheel を一時の venv（`/private/tmp/sd682-venv`）に入れ、状態の置き場の写し（`/private/tmp/sd682-state`）とポート 47821 で `spec-dock dashboard serve`。ヘッドレスの Chrome（`--disable-features=MacAppCodeSignClone`、CDP `Browser.close` で閉じた）で `/r/github.com/chemitaro/spec-dock/` を開いた。常駐のダッシュボード（47800）と道具の環境は変えていない。orca-web の中継はしていないので指揮の線はなく、band は `Unscoped` の行だけ。
- スクリプトと結果：worktree の `.workbench/browser/check.mjs`、`.workbench/browser/shots/result.json`、写し16枚 `.workbench/browser/shots/*.png`（Git の外）。

| 場面 | 範囲 | 配置を変えずに収める | 整えて収める（予測） | 選んだ W | 評価 | routing | 探索の ms | 全体が収まる | 横スクロール |
|---|---|---|---|---|---|---|---|---|---|
| 1440 × 900 明・暗 | いま | 45.3% | 63.0%（63.0%） | 2207 | 24 | +1 | 13〜17 | はい | なし |
| 1440 × 900 明・暗 | 全体 | 6.8% | 11.2%（13.2%） | 3650 | 24 | +1 | 744〜773 | はい | なし |
| 390 × 844 明・暗 | いま | 12.8% | 32.4%（32.4%） | 1077 | 24 | +1 | 14〜15 | はい | なし |
| 390 × 844 明・暗 | 全体 | 2.9% | 5.8%（7.1%） | 1275 | 24 | +1 | 643〜659 | はい | なし |

- specdockEdgeAudit（boxHits、ownHits、overlaps、diagonal、portShare、failed、missing、drift、markOverflow）は、どの場面も押す前と後で 0。edges は『いま』3、『全体』231。specdockCmdAudit は links・arcs・boxOverlaps・edgeOverlaps が前後とも 0（線の組なし）。
- 押した後に 拡大・拡大・100%・縮小・配置を変えずに収める をしても、箱の style、routing の数、探索の数、wraps が変わらなかった（全場面）。
- ブラウザーのエラーは 0。
- 『全体』では、線を引いた後の幅の広がりで、予測の倍率（13.2%）より実際（11.2%）が小さい。押す前（6.8%）より大きいので安全策には入らない。設計の risks に書いた「線なしで比べる」ことの差。


## Verification

- 区切りのレビュー CP-1（code-reviewer opus / medium、836d52501..80f4f2986）：合格。P0〜P3 0。結果は worktree の `.workbench/code-review/iss-00682-cp1/round-1.json`。
- 最終品質ゲート iss-00682-fqg-1（7b098ccb0）：**合格**。
  - レビュー（quality-gate-reviewer opus / medium、second opinion なし）：P0/P1 0、P2 1（FQG-001：基準の位置と安全策の経路のページのテストがない）、P3 1（FQG-002：動きの途中のピンチの最初の1フレーム）。情報のみ。
  - `make lint` exit 0、`uv run pytest` exit 0（4490 passed、7 skipped）。
  - attempt 1 のテストは worktree の `.venv` が Python 3.14.10 で、`tests/cli_runtime/test_os_support_retirement.py` の9件が失敗した（開始のコミット 836d52501 でも同じく失敗する既存の環境の問題。`fcntl` の import）。`.venv` を Python 3.12.11 で作り直し、同じコミットで流し直して合格。
  - closure：worktree の `.workbench/final-quality-gate/iss-00682-fqg-1/closure.md`（Git の外）。
- PR #684（https://github.com/chemitaro/spec-dock/pull/684）：head は 7b098ccb0（合格のコミット）。記録のコミットはない。CI は合格（SpecDock check、Provider CI、Commit identity）。observer の結果は exit 0、observable_ci PASS、merge_readiness READY（2026-11-28T15:57Z UTC）。マージは統括。

## 逸脱と判断

- 計画の S-02・S-03 は、実装担当がタスク担当と同じモデル（Opus 5.5）になるため、計画どおり同じセッションの例外としてタスク担当が実装した。S-01 は Codex GPT-6.2 Sol / medium。
- 最終品質ゲートの観点の `ui-behavior` は、契約の観点の名前に合わせて `e2e-user-flow` にした。
- ページの signature に plan の幅を足したうえで、表示の領域の大きさの変化の判定には `V.plan.view`（選んだときの見える大きさ）を使った（データの更新が先に描き直しても選び直しが漏れないため。設計 D-02・D-03 の意味の内）。
- 実ブラウザーの確かめは orca-web の中継をしていないので、指揮の線のある band での確かめはページのテスト（band の run）だけ。

## Residual Risks / Follow-ups

- 『全体』のように線を引いた後に広がる構造では、探索の予測（線なし）と実際の倍率に差が出る（1440 × 900 で 13.2% と 11.2%）。候補を複数 routing して比べれば縮まるが、コストが増える。
- FQG-001・FQG-002（上）。
- Python 3.14 で `tests/cli_runtime/test_os_support_retirement.py` の9件が失敗する（main でも同じ、範囲外）。
- iss-00683 への引き継ぎ：`views/graph/arrange.js` の `chooseWidth({measure, view, current, area, maxScale, budget})` は評価の関数を受け取る純粋な部品で、`measure(W)` が `{width, height, key}` を返せば使える。横断の構造では、リポジトリごとの内部の幅と外側の幅の分離が要る（ChatGPT の分析 §4）。`keepCurrent`、`scaleOf`、`wrapsKey` もそのまま使える。動きの部品（`animate`）は graph.js の中にあり、共有するなら `views/graph/` へ切り出す。
