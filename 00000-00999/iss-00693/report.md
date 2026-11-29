---
種別: レポート（Issue）
ID: "iss-00693"
関連GitHub: ["#693"]
最終更新: "2026-11-29"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

## レビュー記録

- 仕様のレビュー round-1（spec-reviewer opus / high、standard、sha256 で固定、開始のコミット a018faad1）：合格。P0/P1 0、P2 6（待ちの後始末が gen で守られない、plan のない押下の待ちの間の大きさ・範囲の変化、準備の途中の押下で2回 routing、contentKey の高さ、今のテストの期待との食い違い、準備の key の planCtx）、P3 1（pool の作り方）。実装の不具合になるので、合格の後に直して再レビューにした（worktree の `.workbench/spec-review/iss-00693/review-response.md`）。結果 `round-1.json`、検査 `round-1.check.json`。
- 仕様のレビュー round-2（同じレビュアー）：**合格**。P0〜P2 0、P3 2。結果 `round-2.json`、検査 `round-2.check.json`（valid、status pass）。P3 は意味を変えない解釈として実装担当に渡す：(1) 待ちの間の表示領域の変化で押下をやり直すとき、`resize` の値によらず、やり直す前に `A.width`・`A.height` を新しい大きさにする（幅が変われば `updateDepths()`）。(2) R-04 の本文の「今のテストの振る舞いは変わらない」は、受け入れ条件 3 と R-07 の最小の直しの範囲として読む。
- 合格した文書の sha256：requirement.cue `37f2c3f6bd9eceb0c58067fc8cc906b918b5c8c85497a1e33961b966c730d112`、design.cue `3b11f2274eb9e1b33ff8f16a16975c119a82d763d124f630344c7206454a7fb2`、plan.cue `1cef19942e1f5f183717ec02482a7fb5d423e78bc761dbef4bab53a950c2afe8`（以後 plan.cue は手順の status だけを書き換える）。

## 開始の測定（タスク担当、2026-11-29）

- 立て方：main a018faad1（開始のコミット）から `uv build --wheel` した wheel（0.9.11）を worktree の `.workbench/coding-task/iss-00693/venv`（Python 3.12）に入れ、常駐の状態の置き場の写し（同じ所の `state`。server.lock・server.json・ログを除く）とポート 47840 で `spec-dock dashboard serve --offline`。Playwright 1.49.1 の Chromium（iss-00690 の `repro/node_modules` への symlink）、ヘッドレス、deviceScaleFactor 1。常駐のダッシュボード（47800）と道具の環境は変えていない。
- 対象：登録のリポジトリ 11（一番外 4、親のあるもの 7、入れ子は最大2段）。
- 測り方：範囲を localStorage で選んで `/graph` を開き、`busy` でなくなってから 1.5 秒待ち、「整えて収める」を click。click から「requestAnimationFrame の後の setTimeout 0」までを「描画まで」とした。占める割合 = 一番外の枠の面積の和 ÷ world の面積、図の割合 = 図の本体の面積の和 ÷ world の面積。スクリプトは同じ所の `profile.mjs`（CPU プロファイル付き）、`perrepo.mjs`（図ごとの routing の ms）、`capture.mjs`（押す時点の探索の入力を CDP のブレークポイントで取り出す）、`harness.mjs`（node で探索を再現）、`proto.mjs`（組み合わせの探索の試作）。

| 場面 | 描画まで（ms） | 押す前の倍率 → 後 | 占める割合 前 → 後 | 図の割合 前 → 後 | world（後） | 探索の layout / compose | routing の図 |
|---|---|---|---|---|---|---|---|
| 1440 × 900「全体」 | 2139〜2222 | 0.1031 → 0.0374 | 0.803 → 0.743 | 0.511 → 0.505 | 38066 × 17013 | 201 / 98 | 5 |
| 1440 × 900「これから」 | 251〜255 | 0.3250 → 0.1672 | 0.911 → 0.795 | 0.529 → 0.434 | 8516 × 4363 | 156 / 92 | 6 |
| 390 × 844「全体」 | 1357〜1394 | 0.74 → 0.0174 | 0.746 → 0.720 | 0.395 → 0.471 | 21538 × 32228 | 196 / 96 | 3 |
| 390 × 844「これから」 | 71 | 0.74 → 0.0702 | 0.859 → 0.795 | 0.472 → 0.452 | 5330 × 8427 | 149 / 90 | 1 |

（押す前の倍率は表示の倍率。押す前の world は収まっていない。）

- CPU プロファイル（1440「全体」、プロファイラー込みで計 1.87 秒）：`planArrange` 0.11 秒、`layoutRepo` → `routeLayout` 1.59 秒（`nudgePass` 0.76、`pop` 0.25、`routeOne` 0.20 など）、`draw` 0.16 秒、`checkRows` → `measureMarks` 0.10 秒。390「全体」も同じ形（routing 0.96 / 1.24 秒）。
- 図ごとの routing（1440「全体」、押した後に routing し直した図）：0.53、1.20、0.11、0.03、0.01 秒。押す前（読み込み時）の routing で一番長い図は 4.37 秒（その図は押しても折返しが変わらず、routing し直さなかった）。
- 折返しと layout：11 の図で、幅 300〜9000 の 50 点を配線なしで layout し、`wrapsKey` が同じ組の layout（箱の位置・大きさ、全体の幅と高さ）は全て同じ（違い 0）。`routeLayout` の結果は `structuredClone` できる（大きい図で JSON 約 290KB）。
- Worker：`/graph` のページ（CSP `default-src 'self'; script-src 'self'`）で、`new Worker("/assets/views/graph/layout.js", {type: "module"})` が Chromium と WebKit でエラーなく動いた（hardwareConcurrency 10 と 8）。
- 探索の試作（node、押す時点の入力。予測の値）：

| 場面 | 今の探索 倍率 / 占める割合 / ms | 試作（K=10、行の規則を守る） 倍率 / 占める割合 / ms |
|---|---|---|
| 1440「全体」 | 0.0384 / 0.747 / 179 | 0.0601 / 0.861 / 118 |
| 1440「これから」 | 0.1682 / 0.796 / 57 | 0.2337 / 0.906 / 26 |
| 390「全体」 | 0.0182 / 0.721 / 233 | 0.0283 / 0.959 / 85 |
| 390「これから」 | 0.0732 / 0.792 / 42 | 0.1034 / 0.966 / 24 |

  ページの予測と node の再現は同じ値（1440「全体」0.03843 など）。試作は図の候補を対数の格子 12 点、枠の候補を 10 に間引いた。K=4 では 1440「全体」0.0523、K=6 で 0.0579。
