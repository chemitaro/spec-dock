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
- S-03（同じセッション）：並べ直しの動きを `views/graph/move.js`（`MOVE_MS`、`reducedMotion`、`moveItems`）に切り出し、`graph.js` の `animate` をこれで書き直した（時間・緩急・カメラのつなぎ方・終わりの処理は同じ。構造の図の今のテストは無修正で通る）。横断の構造は、枠（`section.ax-repo`）を前の枠の位置から、枠の中の箱・枠・畳んだまとまりを world の差から枠の差を引いた分だけ動かし、新しい要素は fade。動いている間は `checkRows`・`onMarksResize` を止め、終わりに1回測る。render・draw・arrange・fit・zoomAt・パン・centerOn・select・onResize は始めに動きを終わりの状態にする。`allgraph.css` に動いている間の線・木の線の非表示。ページのテスト8件を追加（計31件）。
- S-04（同じセッション）：実ブラウザーの確かめ（下）。

### 実ブラウザーの確かめ（S-04、HEAD fa7402b3c）

- 立て方：fa7402b3c から `uv build --wheel` した wheel（0.9.10）を一時の venv（`/private/tmp/sd683-venv`、Python 3.12）に入れ、状態の置き場の写し（`/private/tmp/sd683-state`。server.lock・server.json・ログを除く）とポート 47831 で `spec-dock dashboard serve`。ヘッドレスの Chrome（`--disable-features=MacAppCodeSignClone`、CDP `Browser.close` で閉じた）で `/graph` を開いた。常駐のダッシュボード（47800）と道具の環境は変えていない。終わった後に一時のサーバーを止めた。orca-web の中継はしていないので指揮の線はない。
- 対象：本人の環境の横断の構造。登録のリポジトリ 10（親のあるもの 7、入れ子は最大2段）、図を見せるリポジトリ 10。
- スクリプトと結果：worktree の `.workbench/browser/check.mjs`、`.workbench/browser/shots/result.json`、写し16枚 `.workbench/browser/shots/*.png`（Git の外）。

| 場面 | 範囲 | 配置を変えずに収める | 整えて収める（予測） | side（前→後） | 探索の layout | compose | routing | ms | 全体が収まる | 横スクロール |
|---|---|---|---|---|---|---|---|---|---|---|
| 1440 × 900 明・暗 | これから | 11.7% | 24.1%（24.1%） | 0 → 2 | 152 | 91 | +6 | 43 | はい | なし |
| 1440 × 900 明・暗 | 全体 | 1.9% | 3.8%（3.9%） | 0 → 3 | 197 | 98 | +6〜7 | 2864〜4388 | はい | なし |
| 390 × 844 明・暗 | これから | 6.3% | 9.0%（9.6%） | 0 → 1 | 145 | 86 | +2 | 34〜37 | はい | なし |
| 390 × 844 明・暗 | 全体 | 0.9% | 1.7%（1.9%） | 0 → 2 | 192 | 96 | +3 | 1112〜1161 | はい | なし |

- どの場面も安全策には入らなかった（kept false、same false）。探索の layout は図ごとに24回以下（10図で 145〜197）。
- specdockEdgeAudit の合計：押す前と後で、boxHits・ownHits・overlaps・diagonal・portShare・trunkOverlaps・frameExits・failed・missing・markOverflow がすべて 0（edges は「これから」40、「全体」897 で前後同じ）。specdockCmdAudit：links・arcs・boxOverlaps・edgeOverlaps・spotDrift・spotMissing が前後とも 0（線の組なし）。
- 押した後に 拡大・拡大・100%・縮小・配置を変えずに収める をしても、frames・rows・wraps、routing の数、探索の数が変わらなかった（全場面）。
- 高さだけを 200px 減らすと、計画を選び直した（探索 +143〜+197、計画あり）。
- ブラウザーのエラーは 0。
- 残る無駄（beam search の要否の材料）：world の面積に対する、一番外の枠の面積の割合は 押す前→後 で 1440「これから」0.91 → 0.80、「全体」0.82 → 0.75、390「これから」0.89 → 0.77、「全体」0.75 → 0.74。図の本体の面積の割合は 0.56 → 0.45、0.54 → 0.51、0.56 → 0.42、0.40 → 0.49。倍率は約2倍になったが、兄弟を横に並べた分、world の中の空き（右下など）が1〜2割増える。予測と実際の差は最大 0.6 ポイント（390「これから」9.6% → 9.0%）。

## Verification

- 区切りのレビュー CP-1（code-reviewer opus / medium、ae3b522f3..f82044988）：合格。P0〜P3 0。結果は worktree の `.workbench/code-review/iss-00683-cp1/round-1.json`。

- S-02〜S-04 の検証（fa7402b3c、Python 3.12.11）：各手順の後に `uv run pytest tests/unit/presentation/`（S-02 517 passed、S-03 525 passed）。新しいページのテストは実装前の allgraph.js で失敗することを確かめた（S-02 23 errors、S-03 7 failed）。最後に `make lint` 合格、`uv run pytest` 4530 passed・7 skipped（33分43秒）。ログは worktree の `.workbench/implement/iss-00683/final-{lint,pytest}.log`。

- 最終品質ゲート iss-00683-fqg-1（fa7402b3c、開始 ae3b522f3）：**合格**。レビュー（quality-gate-reviewer opus / medium、second opinion なし）P0〜P2 0、P3 1（動きの終わりの checkRows の1回の測り直しが振る舞いとして検証されていない。情報のみ）、coverage complete。`make lint` exit 0、`uv run pytest` exit 0（4530 passed、7 skipped）。closure：worktree の `.workbench/final-quality-gate/iss-00683-fqg-1/closure.md`（Git の外）。

- PR #686（https://github.com/chemitaro/spec-dock/pull/686）：head は fa7402b3c（合格のコミット）。記録のコミットはない。CI は合格（SpecDock check、Provider CI の provider-tests と distribution parity ubuntu/macos、Commit identity）。observer の結果は exit 0、observable_ci PASS、merge_readiness READY（2026-11-28T18:40Z UTC）。1回目の observer は pytest の長い段で idle 600 秒に達して exit 4、idle 3600 秒で再開して確認。マージは統括。

## 逸脱と判断

- 仕様レビュー round-2 の P2（タスク担当の解釈）：計画を捨てるとき（render の文脈の変化）に `A.resizePending = false` にする。`stepLayout()` の待ちの後の選び直しは `A.plan` があるときだけ行う（押していないのに計画を作らない）。
- 道具の帯の既存のボタンの見た目は変えない（統括の補足 2026-11-29、別 Issue iss-00685）。新しいボタンは iss-00682 と同じ部品・アイコン（sparkle、fit、tool-group）で、名前は title と aria-label に持たせた（D-07 のとおり）。
- `stats.composes` は今のまま描画の数だけを数え、探索の compose の数は `A.lastArrange.composes`（`planArrange` の `counts.composes`）に記録した（ページのテストが「描画は1回」を `composes` の増えで確かめるため）。

- `move.js` の `tick` に「終わった後（finish・cancel の後）に残っていた frame は何もしない」の確かめを足した。実のブラウザーでは `cancelAnimationFrame` で起きないが、fake DOM の `cancelAnimationFrame` は何もしないため、途中の操作の後に古い frame が transform を書き戻さないようにした（構造の図の振る舞いは変わらない）。
- `git-autocommit` は Co-Authored-By の行を付けない（S-01 のコミットも同じ）。git-commit スキルが手書きのメッセージと書き換えを禁じるので、付け足していない。

## Residual Risks / Follow-ups

- 範囲「全体」の押下は、1440 × 900 で 2.9〜4.4 秒、390 × 844 で 1.1〜1.2 秒、画面が止まる（同期の探索と routing）。設計の risks の基準（既定の範囲「これから」で1秒）は満たす（34〜43ms）が、「全体」で図ごとの回数の上限を下げるか、探索を分けるかは統括の判断の材料。
- 兄弟を横に並べた後の world の空き（一番外の枠の割合 0.74〜0.80）は、子の寸法を1つに固定して親を選ぶ単純な方法の限り。beam search の要否の判断の材料（上の数）。
