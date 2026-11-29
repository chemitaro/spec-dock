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

- 実装：S-01 `3c383c9dc`（Codex gpt-6.2-sol / medium）、S-02 `9e332ed22`、S-03 `57520f495`、S-04 `49b23092d`、境界のテストの直し `6ed037d1b`（Claude Opus 5.5 / medium、dispatch ctx_72d44968b325）、統括の確認による仕様の変更の S-06 `862d3b975`（Claude Opus 5.5 / medium、dispatch ctx_45c17da6fc7b。S-07 はコードの変更なし）。HEAD = 合格のコミット `862d3b975`。
- 探索：今の探索（`planArrangeBase`）を候補に含めて、寸法の候補の組み合わせ（子から親、pack の規則を守る行の切れ目）で、良い方を選ぶ。
- 押下：押した「整えて収める」は、取り消されない限り（範囲・並び・親の変化、別の押下、rewrap、dispose、一覧が空）、待ちの間の表示領域・データの変化の後も最新の入力でやり直して必ず描く（1つの予約、3回目はその場で routing）。Worker の失敗が続くと間を置き、3回続けば その場の routing に戻る。実ブラウザー（S-07）で 288 回押して描かれなかった回数 0（開始の HEAD では待ちの間の新しいデータで毎回描かれなかった。S-05 の1回の原因）。
- 速さ：routing の結果を折返しで使い回し、Worker（同じ origin の module worker、最大3）で並行に routing し、待つ間も画面を止めない。落ち着いた時に押下の探索と routing を先回りで準備する。
- 本人の実データ（S-05、開始 → HEAD）：倍率 1440「全体」0.0374 → 0.0518、「これから」0.1672 → 0.2187、390「全体」0.0174 → 0.0224、「これから」0.0702 → 0.1010。占める割合 0.743 → 0.875、0.795 → 0.905、0.720 → 0.880、0.795 → 0.964。準備の後の押下は描画まで 0.24〜0.28 秒（「全体」）、0.04〜0.05 秒（「これから」）。すぐの押下は画面を止める一番長い処理が 0.19 秒以下で、描き終わるまで 3.8〜4.2 秒（「全体」。開始の側の同じデータでは 1.8〜6.9 秒画面が止まった）。

## Verification

- 区切りのレビュー CP-1（code-reviewer opus / medium、axis both、a018faad1..3c383c9dc）：**合格**。P0〜P3 0。結果 worktree の `.workbench/code-review/iss-00693-cp1/round-1.json`（検査 `round-1.check.json`、valid）。タスク担当が `uv run pytest tests/unit/presentation/ -k "allgraph or graph_arrange"` を流し 248 passed。

- 最終品質ゲート iss-00693-fqg-1（6ed037d1b、開始 a018faad1）：**合格**。レビュー（quality-gate-reviewer opus / medium、second opinion なし、観点 functional-correctness・requirements-closure・test-adequacy・compatibility-regression・reliability-recovery）P0/P1 0、P2 1、P3 1、coverage complete。`make lint` exit 0、`uv run pytest` exit 0（4668 passed、7 skipped、36 分 57 秒）。closure：worktree の `.workbench/final-quality-gate/iss-00693-fqg-1/closure.md`（Git の外）。境界のテスト（`test_dashboard_agents_boundary.py`）の直しは、タスク担当とゲートのレビューで、窓への postMessage の検査を弱めていないと判断した。
- PR #698（https://github.com/chemitaro/spec-dock/pull/698）：head は 6ed037d1b（合格のコミット）。記録のコミットはない。CI は合格（Provider CI、SpecDock check、Commit identity）。observer の結果は exit 0、observable_ci PASS、merge_readiness READY（2026-11-29T15:15Z UTC）。マージは統括。
- 最終品質ゲート iss-00693-fqg-2（新しいキャンペーン、862d3b975、開始 a018faad1）：**合格**。レビュー（quality-gate-reviewer opus / medium、同じ5つの観点、second opinion なし）P0〜P2 0、P3 1（report の先頭の節が古い。直した）、coverage complete。`make lint` exit 0、`uv run pytest` exit 0（4686 passed、7 skipped、38 分 41 秒）。closure：worktree の `.workbench/final-quality-gate/iss-00693-fqg-2/closure.md`。PR #698 の head を 862d3b975 に更新（記録のコミットなし）。CI は合格（observer exit 0、observable_ci PASS、merge_readiness READY、2026-11-29T18:31Z UTC）。

## Residual Risks / Follow-ups

- fqg-1 の P2（待ちの間の大きさの変化で押下が描かれない）と P3（Worker の作り直しが続く）、S-05 の描かれなかった1回は、統括の確認による仕様の変更（R-08、R-09）と S-06 で直した（S-07 で確かめた）。
- やり直しの 3 回目はその場で routing するので、「全体」で数秒画面を止めることがある（待ちの間にデータや大きさが変わり続けるときだけ。S-07 では 288 回中 1 回）。
- 準備の前に押すと、「全体」では一番大きい図の routing（3〜4 秒）を待つ（画面は止まらない）。スマホの実機は CPU と Worker の数が違う。
- 先回りの準備は、データが変わるたびに大きい図の routing を Worker で行う（見えていて落ち着いている時だけ）。

## レビュー記録

- 仕様のレビュー round-1（spec-reviewer opus / high、standard、sha256 で固定、開始のコミット a018faad1）：合格。P0/P1 0、P2 6（待ちの後始末が gen で守られない、plan のない押下の待ちの間の大きさ・範囲の変化、準備の途中の押下で2回 routing、contentKey の高さ、今のテストの期待との食い違い、準備の key の planCtx）、P3 1（pool の作り方）。実装の不具合になるので、合格の後に直して再レビューにした（worktree の `.workbench/spec-review/iss-00693/review-response.md`）。結果 `round-1.json`、検査 `round-1.check.json`。
- 仕様のレビュー round-2（同じレビュアー）：**合格**。P0〜P2 0、P3 2。結果 `round-2.json`、検査 `round-2.check.json`（valid、status pass）。P3 は意味を変えない解釈として実装担当に渡す：(1) 待ちの間の表示領域の変化で押下をやり直すとき、`resize` の値によらず、やり直す前に `A.width`・`A.height` を新しい大きさにする（幅が変われば `updateDepths()`）。(2) R-04 の本文の「今のテストの振る舞いは変わらない」は、受け入れ条件 3 と R-07 の最小の直しの範囲として読む。
- 合格した文書の sha256：requirement.cue `37f2c3f6bd9eceb0c58067fc8cc906b918b5c8c85497a1e33961b966c730d112`、design.cue `3b11f2274eb9e1b33ff8f16a16975c119a82d763d124f630344c7206454a7fb2`、plan.cue `1cef19942e1f5f183717ec02482a7fb5d423e78bc761dbef4bab53a950c2afe8`（以後 plan.cue は手順の status だけを書き換える）。
- 仕様の変更（統括の確認、2026-11-30：マージの前に、待ちの間の表示領域・データの変化で押下が描かれない件、実ブラウザーで1回描かれなかった件、Worker の作り直しが続く件を直す）。R-08・R-09・F-04、D-08〜D-10、S-06・S-07、T-11〜T-14 を足し、R-04・F-03・D-04 の 6・T-07・関門を直した。新しいレビューの組：
  - round-3（同じレビュアー）：合格。P0/P1 0、P2 3（resizeTimer が 0 に戻らずやり直しが止まる、上限の数え方のずれ、busy のときの A.again に again の印がない）、P3 1（R-04 の本文）。実装の不具合になるので直して再レビュー。結果 `round-3.json`、検査 `round-3.check.json`。
  - round-4：**合格**。P0〜P2 0、P3 1。結果 `round-4.json`、検査 `round-4.check.json`。P3 の解釈（実装担当に渡す）：`tries` は 3 で止め（増やすのは 3 まで）、3 以上の呼び出しはその場で routing して描く。
  - 合格した文書の sha256：requirement.cue `bb57dd500187a5b6d22ee739bbe2c2e19d71ba9e3cbb46cf281d69d5f1a1a722`、design.cue `1a4f425c78308efcaa1560831ff82e4a0496894261ae382a6971f5c66f55ca45`、plan.cue `6358cd864ec4b73369ba3dc7b3f63c1b0f8a3de8004b9aab66c4b8aca87bdfc8`。S-06・S-07 は新しい実装担当（impl-fix、Claude Opus 5.5 / medium）。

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

## 実装の記録

- 実装担当 impl-calc：Codex gpt-6.2-sol / medium（dispatch ctx_c02eaa8d0206、launch.effective 同じ）。サンドボックスの書き込み範囲の外なので、plan.cue の status と report の記録はタスク担当が反映した。

### S-01 — 寸法候補の組み合わせ探索

- コミット `3c383c9dc2efb176aa26d77926d98d2501ef35a0`。親は開始コミット `a018faad1878dfc8463d9d7774a4925b5d5ee5d6`。従来探索を `planArrangeBase` に移し、新旧で同じ `chooseWidth` の測定結果を共有する。子の枠から順に候補を作り、通常の `pack` で行を再現できる組み合わせを `compose` し直して、従来候補と比較する。枠と world の寸法式は `compose.js` で共有。
- T-01〜T-03。小さな兄弟の例は旧探索で失敗し、新探索で合格。固定種で生成した 240 本の木で、配線なし layout の実呼び出し回数が従来と同じ、倍率が従来以下にならない（許容差 `1e-9`）、再 compose した寸法・倍率・占有率が予測と同じ、`breaks` を除いても同じ行と配置、親子と順序が同じ、再実行で同じ plan を確認。既存の従来探索のテスト 4 件は `planArrangeBase` で期待値を維持。
- `uv run pytest tests/unit/presentation/ -k "allgraph or graph_arrange or toolbar or motion"` は 295 passed（compose の既存テストを含む）。測定回数の検証を追加した後の `uv run pytest tests/unit/presentation/test_dashboard_allgraph_arrange.py` は 6 passed。`uv run pytest tests/unit/infra/test_dashboard_allgraph_route.py` は 9 passed。`make lint` は Ruff と mypy が合格。並行実行の分離に Python 3.12.11 の別 venv を使用。
- 開始コミットのベースライン。別の shared clone の detached HEAD で `make lint` は合格。初回の全件 pytest では clone の Node の共有ライブラリ欠落と Python の参照元のずれが発生した。動作する Node 24.14.0 と clone の Python ソースを固定した全件再実行は 4642 passed、7 skipped（終了コード 0、36 分 27 秒）。結果とログは `.workbench/implement/iss-00693/start.md` と同じディレクトリに保存。

### T-04 — 入力採取時点での探索の予測

`harness.mjs` に開始コミットと S-01 の `arrange.js` を渡し、Node 24.14.0 で入力ごとに両者を交互に 5 回測定。予測倍率は選んだ plan を配線なしで compose し直した倍率と全回一致。ms は探索の中央値（最小〜最大）。画面描画と routing の時間は S-05 の測定項目。

| 場面 | 予測倍率（従来 → S-01） | 占有率（従来 → S-01） | layout（従来 → S-01） | compose（従来 → S-01） | 探索 ms（従来 → S-01） |
|---|---:|---:|---:|---:|---:|
| 1440「全体」 | 0.038435 → 0.057065 | 0.747229 → 0.885886 | 201 → 201 | 98 → 101 | 157（149〜171）→ 180（155〜257） |
| 1440「これから」 | 0.168202 → 0.223696 | 0.796032 → 0.918097 | 156 → 156 | 92 → 95 | 42（41〜64）→ 44（40〜54） |
| 390「全体」 | 0.018196 → 0.025638 | 0.720738 → 0.881840 | 196 → 196 | 96 → 99 | 154（145〜165）→ 158（144〜167） |
| 390「これから」 | 0.073161 → 0.103372 | 0.791969 → 0.963976 | 149 → 149 | 90 → 93 | 47（39〜70）→ 50（41〜71） |

4 場面で予測倍率と占有率が上昇。各場面とも探索時間の範囲は重なる。別のプロファイル計測（1440「全体」、S-01）では、探索内の約 144 ms のうち配線なし layout が約 133 ms、並びの候補生成が約 1.4 ms。各測定の集計元は `.workbench/coding-task/iss-00693/s01-benchmark.json`。

- 実装担当 impl-screen：Claude Opus 5.5 / medium（dispatch ctx_72d44968b325）。S-02〜S-05。

### S-02 — routing の結果と配線なしの寸法の使い回し（D-02、T-05）

- `allgraph.js`：`contentKey`（`sigOf` から幅を除いたもの）、`r.measures`（`contentKey|W` → 配線なしの寸法、上限 128、古いものから捨てる）、`r.routes`（`contentKey|wrapsKey` → routing の結果、上限 4、使ったものを新しくする）、`r.inflight`（S-03 で使う）。`layoutRepo` は `sig` の速い道のあと、その幅の配線なしの寸法（覚えたものか layout）の wrapsKey で `r.routes` を引き、あれば routing せず使う（`stats.reuses`）。`arrange()` の measure は `r.measures` を先に引き、実際に layout した数だけ `stats.measures` に数える。`load()` で新しい構造を読んだら3つとも空にする。`rewrap()` の `same` は使い回した図も「描き直した」と数える。
- T-05（`test_dashboard_allgraph_arrange_screen.py` の4つ、ハーネスの snap に `reuses`・`repoStats`）：arrange → rewrap → arrange の2回目で routes が増えない、arrange → 範囲の往復 → arrange で同じ選択の routing を使い回し配置が1回目と同じ、幅 1440 → 1430（plan なし）で折返しが同じ図は routes が増えない、新しい revision の後はその図だけ routing し直す、2回目の押下の measures は新しい幅の数だけ。
- `uv run pytest tests/unit/presentation/ -k "allgraph or graph_arrange or toolbar or motion"`：300 passed。今のテストの直しはなし。コミット `9e332ed22`。

### S-03 — Worker の routing と押した後の待ち（D-03、D-04、T-06、T-07）

- `views/allgraph/route_worker.js`（module worker、`routeLayout` を import）と `route_pool.js`（`createRoutePool`：`Worker` がない・1つ目を作れないと `null`、最大 `min(3, max(1, cores − 1))`、空いた Worker に順に渡し、ほかは待ち行列、`ok: false`・`error`・`messageerror` はその依頼を reject して Worker を作り直す、`terminate` は残りを reject）。
- `allgraph.js`：`mount` で pool を作り `dispose` で止める。`arrange()` は始めに前の待ちを捨て（`dropPending`：`A.gen++`、`A.pending = null`、帯を戻す）、探索の後、routing が要る図（`sig` が違い、`r.routes` にもない図）を `routingsToWait` で Worker に渡す（`r.inflight` にあれば同じ Promise を待つ）。要る図がない・pool がないときは今と同じその場の手順（`drawArranged`）。待つときは `A.pending` にし、帯の「整えて収める」「今の幅と倍率に合わせて並べ直す」を disabled、「整えて収める」に `aria-busy="true"`。そろったら gen・`A.el`・ビュー・`planCtx`・`arrangeView`・`A.width`・各図の contentKey を照合して描く（失敗した図は `layoutRepo` がその場で routing）。`before`・`from`・見ていた Scope は描く時点の値。待ちを捨てる所：`arrange`・`rewrap` の始め、`render` の `planCtx` の変化、`load` の新しい構造、`dispose`。`relayout` は待ちがあれば捨て、`A.width`・`A.height` を新しくし（幅が変われば `updateDepths`、round-2 P3 (1)）、同じ `resize` で押し直す（読み込みの待ちに当たれば `A.again` に残し、`stepLayout` の終わりで押し直す）。`lastArrange` に `reused`・`worker`・`sync`・`waited`。
- T-06、T-07（`test_dashboard_allgraph_arrange_screen.py` の 12、ハーネスに偽の Worker と `{answer}`）：押した直後は配置もカメラも plan も変わらず、ボタンが disabled・aria-busy、結果で1回の描画、Worker なしの押下と同じ配置。`ok: false`・error・形の違いでその場の routing。範囲・新しいデータ・rewrap・ビューを隠すの後の遅い結果は描かない。もう一度押すと依頼を共有。古い待ちの結果が新しい待ちを消さない（Worker が埋まっているときは pool の待ち行列）。dispose の後の結果で例外なし。待ちの間のズーム・パン。待ちの間の表示領域の変化（plan なし・あり）で押し直す。Worker の本体を node で動かし、ページの `routeLayout` と同じ結果と `ok: false`。
- `uv run pytest tests/unit/presentation/ -k "allgraph or graph_arrange or toolbar or motion"`：313 passed。`make lint`：合格。Worker のない今のページのテストは直しなしで通る（R-04 の受け入れ 3）。コミット `57520f495`。

### S-04 — 先回りの準備と測る項目（D-05、D-06、T-08）

- `allgraph.js`：`schedulePrepare()`（pool があるときだけ、`requestIdleCallback(…, {timeout: 1000})`、なければ `setTimeout(…, 300)` を1つ）を、`stepLayout` が待つ layout をなくした後、描いた後（動きのあるときはその終わり、前へ戻したときも）、表示領域の変化が落ち着いた後に呼ぶ。`prepare()` は F-03 の判定と `busy()`・待ち・動き・ビューと文書が隠れていないことを見て、入力の key（`planCtx`、`arrangeView`、`A.width`、`A.sizes`、帯の形、plan の outer・graph・limits、各図の contentKey と今の幅）が `A.prepared` と違えば探索し、要る図を Worker に渡す（表示は変えない）。`arrange()` は key が同じなら準備の探索を使う。探索の入力の組み立てを `searchGraphs`・`search` に、要る図の判定を `routingsMissing` に分けた。
- `arrangeAudit()` に `pending`、`prepared`（今の key が準備と同じで、要る routing がすべて覚えてある）、`workers`（pool の大きさ）、`reuses`。
- T-08（`test_dashboard_allgraph_arrange_screen.py` の 6、ハーネスに偽の `requestIdleCallback` と `{idle}`・`{reparent}`）：落ち着いた後の準備で Worker への依頼があり、plan・frames・カメラ・compose の数が変わらない。準備の後の押下は新しい依頼も探索の layout もなく、同じ呼び出しの中で描く（Worker で待った押下と同じ配置）。新しいデータ・範囲・親の変化の後は準備を使わない。高さ 900 → 800 → 900 の後、最初の準備の routing をそのまま使う。準備の途中の押下は同じ図を2回渡さない。
- `uv run pytest tests/unit/presentation/ -k "allgraph or graph_arrange or toolbar or motion"`：319 passed。`make lint`：合格。コミット `49b23092d`。

### S-05 — 実ブラウザーの測定（D-07、T-10）

- 立て方：HEAD（`49b23092d`）の wheel を worktree の `.workbench/coding-task/iss-00693/dist2` に作り、同じ所の別の venv（`venv2`、Python 3.12）に入れた。状態の置き場は同じ所の `state` を `state2` に写し（server.lock・server.json・ログを除く）、ポート 47841 で `spec-dock dashboard serve --offline`。開始の側は、タスク担当が立てた 47840（main a018faad1 の wheel、同じ所の `venv` と `state`）を同じ道具で測り直した。ヘッドレスの Chromium（Playwright 1.49.1）、deviceScaleFactor 1。常駐のダッシュボード（47800）と道具の環境は変えていない。測り終えて 47841 を止めた（47840 はタスク担当のもので、触っていない）。
- 道具：同じ所の `measure.mjs`（新しく書いた）。範囲を localStorage で選んで `/graph` を開き、`busy` でなくなるまで待つ。(a) 準備の後：`specdockArrangeAudit().prepared` が true になるまで待って押す。(b) すぐ：`busy` でなくなってすぐ押す。click から「新しい配置が描かれた requestAnimationFrame の後の setTimeout 0」までを「描画まで」、その間の requestAnimationFrame の間隔の最大を「フレームの間」、`PerformanceObserver('longtask')` の最大を「一番長い処理」とした。押した後に 拡大・拡大・100%・縮小・配置を変えずに収める・ドラッグ をして frames・rows・wraps を比べた。HEAD は各場面 2 回（head3）、ほかに 1 回ずつ 2 組（head、head2）。開始の側は 1 回（base）。
- 結果（HEAD は head3 の 2 回。倍率・割合・world・audit は全ての回で同じ）：

| 場面 | 開始の測定 倍率 / 占める割合 / 図の割合 / world（report の開始の測定 ・ base） | HEAD 倍率 / 占める割合 / 図の割合 / world |
|---|---|---|
| 1440「全体」 | 0.0374・0.0311 / 0.743・0.733 / 0.505・0.496 / 28012 × 23050（base） | **0.0518** / **0.875** / 0.736 / 26224 × 13833 |
| 1440「これから」 | 0.1672・0.1530 / 0.795・0.761 / 0.434・0.428 / 7914 × 4681 | **0.2187** / **0.905** / 0.678 / 6512 × 3150 |
| 390「全体」 | 0.0174・0.0172 / 0.720・0.713 / 0.471・0.471 / 19232 × 35983 | **0.0224** / **0.880** / 0.604 / 15072 × 27689 |
| 390「これから」 | 0.0702・0.0716 / 0.795・0.711 / 0.452・0.429 / 5220 × 8522 | **0.1010** / **0.964** / 0.752 / 3702 × 5710 |

（押す前は4つとも開始の測定と同じ：倍率 0.1031・0.3250・0.74・0.74、占める割合 0.803・0.911・0.746・0.859。base の倍率が開始の測定より低いのは、その間に写した状態のデータが変わったため。HEAD はどちらより高い。）

| 場面 | 開始 描画まで（ms、base）/ 一番長い処理 | 準備の後 描画まで / 一番長い処理 / 準備にかかった時間 | すぐ 描画まで / 一番長い処理 / フレームの間の最大 / Worker に渡した図 |
|---|---|---|---|
| 1440「全体」 | 6907 / 6845 | **237・255** / 186・194 / 3.8 秒 | 3901・3764 / **188・190** / 199・206 / 6 |
| 1440「これから」 | 255 / 247 | **44・52** / 0・0 / 0.25 秒 | 131・134 / **0・0** / 37・40 / 1 |
| 390「全体」 | 1838 / 1816 | **263・277** / 238・248 / 3.9〜4.3 秒 | 4219・3829 / **192・181** / 194・187 / 7 |
| 390「これから」 | 71 / 68 | **46・52** / 0・0 / 0.25 秒 | 105・146 / **0・0** / 41・39 / 1 |

（base の 1440「全体」6.9 秒は、開始の測定の 2.1〜2.2 秒より長い。データが変わって押下で routing し直す図が増えたため（その場の routing）。「すぐ」の押下は、読み込みが終わって 1 秒以内の準備が探索を済ませていることがあり、その時は探索を使い、待つのは Worker の routing だけ（`last.prepared`）。「準備の後」の一番長い処理は、同じ呼び出しの中の描画（`draw` と印の測り直し）。）

- 目標：倍率は4つとも開始の測定以上（R-02）。占める割合は 0.875・0.905・0.880・0.964 で、すべて 0.85 以上。準備の後の押下は 0.24〜0.28 秒（1 秒以内、R-06）。すぐの押下の一番長い処理は 0.19 秒以下（0.5 秒以内）、待つ間のフレームの間は 0.21 秒以下で、押した直後に「整えて収める」は `aria-busy="true"`。描き終わるまでは 1440「全体」3.8〜3.9 秒、390「全体」3.8〜4.2 秒（一番大きい図の routing に近い）。
- R-07：4つの場面の全ての回で、押した後の 拡大・拡大・100%・縮小・配置を変えずに収める・ドラッグ で frames・rows・wraps が変わらない。`specdockEdgeAudit` の合計（edges を除く項目の和）と `specdockCmdAudit` の問題の和（boxOverlaps・edgeOverlaps・crowded・spotMissing）は、押す前 0 → 後 0。ページのエラー（pageerror）は 0。コンソールのエラーは、orca-web の埋め込み（別のポートの `agent-marks.js`）が CORS で読めないもので、開始の側（47840）でも同じく出る（この Issue の変更と関係しない）。`last.kept` は全て false。
- 1つだけ外れた回：head2 の 390「全体」すぐの押下は、60 秒待っても新しい配置が描かれなかった（押す前の配置のまま、ページのエラー 0）。同じ組の準備も 12 秒かかっていた。読み込みの数を記録していなかったので原因は確かめていない。待ちを捨てるのは、新しいデータ（revision）・範囲・リポジトリの並びの変化・別の並べ直し・表示領域の変化・照合の不一致（設計 D-04 の 4・6）なので、そのどれかが起きたと推定する（写した状態は生きた正本を読む）。その後、読み込みの数を記録して同じ場面を 8 回（head3 の 2 回と追加の 6 回）押し、全て描かれ、読み込みの数は変わらなかった。
- 全体の確かめ（`49b23092d`）：`make lint` 合格。`uv run pytest` は 1 failed、4667 passed、7 skipped（36 分 36 秒）。落ちたのは `tests/unit/infra/test_dashboard_agents_boundary.py::test_post_message_is_only_the_embed_notice_to_the_parent`（ダッシュボードの JS の `postMessage` は `core/embed.js` の親への知らせ1行だけ、という iss-00593 の境界）。routing の Worker との通信（`route_pool.js` の依頼1行、`route_worker.js` の答え2行）に当たった。テストを、この3行を名指しで除き、窓への `postMessage` は今のとおり `core/embed.js` の1行だけと確かめる形に直した（コミット `6ed037d1b`）。`6ed037d1b` で `make lint` 合格、`uv run pytest` 4668 passed、7 skipped（36 分 53 秒、ログ worktree の `.workbench/implement/iss-00693/s05-pytest-2.log`）。
- スクリーンショット：worktree の `.workbench/coding-task/iss-00693/shots/s05/`（`base-*`、`head*-*`。本人のデータを含むので Git の外）。数の元は同じ所の `base.json`、`head.json`、`head2.json`、`head3.json`。

- 実装担当 impl-fix：Claude Opus 5.5 / medium（dispatch ctx_45c17da6fc7b）。S-06〜S-07。開始の HEAD `6ed037d1b`。始める前に仕様の sha256（round-4 の合格の値）が同じことを確かめた。

### S-06 — 押した意図とやり直し、Worker の失敗の間と上限（D-08、D-04 の 6、D-09、T-11〜T-13、T-07 の直し）

- コミット `862d3b975`（親 `6ed037d1b`）。
- `allgraph.js`（D-08）：`A.intent = {kind: "fit", resize, ctx, tries, waiting}`。`arrange()` はやり直しでない呼び出しで作り直し、`again: true` では `tries = min(3, tries + 1)`（round-4 P3）、意図がなければ何もしない。終わり：`drawArranged` の始め（keepCurrent で戻すときも）と `same`。取り消し（`cancelIntent()`：意図、やり直しの予約（`A.againTimer`・`A.again`）、`dropPending()`）：`render()` の `planCtx()` の違い、`rewrap()` の始め、`dispose`、`showEmpty`、`arrange()` で一覧が空。`againLater()`：予約は1つ（`A.againTimer` か `A.again` があれば何もしない）、`A.settling` なら何もしない、`busy()` なら `A.resizePending`・`A.again = {resize, ctx, again: true}`（`stepLayout` が `arrange(again)` で呼び、やり直しとして数える）、ほかは `setTimeout(0)`。呼ぶ所：待ちの照合の不一致、`load(key)` で新しい構造を読んだ後、`arrange()` の `busy()`。`A.settling`：`onResize()` で true（待ちがあれば `A.pending.stale = true`）、timer の発火の始めと `dispose` で false。`relayout()` は意図があれば（plan の有無によらず）待ちを捨てて大きさを取り、`arrange({resize: intent.resize, again: true})`（D-04 の 6 の直し）。`tries` が 3 の呼び出しは pool を使わず `drawArranged` でその場で routing（`last.final`）。表示領域が 0 以下・ビューが隠れているときは `intent.waiting` にして待ち、`render()` の終わり（見えて大きさがあるとき）か `relayout()` で続ける。`arrangeAudit()` に `intent`（`{kind, tries}` か null）、`last` に `tries`・`final`。
- `route_pool.js`（D-09）：`failures`（失敗で +1、`ok: true` で 0）。失敗した slot は `min(4000, 250 · 2^(failures−1))` ms の間（slot の `timer`）依頼を受けず、その後に Worker を作り直す（作るときの例外も失敗）。3回続けて失敗で `broken`：待ち行列とそれ以後の `route()` をすぐ reject、Worker を作らない。`broken` を読める。ページは `livePool()`（broken なら null）で、押下・準備・audit の `workers`（0）を決める。
- テスト（Red を元の `allgraph.js`・`route_pool.js` で確かめた：20 failed）：
  - T-13：`tests/unit/presentation/test_dashboard_allgraph_route_pool.py`（新規、node、偽の Worker と偽の時計）の 4（250・500 ms の間と3回目で broken・以後すぐ reject・作らない、間の成功で数え直し、作るときの例外も失敗、待つ slot のほかの Worker が依頼を受ける）。
  - T-11・T-12（`test_dashboard_allgraph_arrange_screen.py`、ハーネスに `{clock: true}` で RESIZE_SETTLE の timer を止める `{resize}`・`{settleResize}`、resize の event なしの `{room}`、`{sleep}`）：落ち着く前に結果がそろう、ドラッグで何度も変わる、新しいデータ（一度 resize が落ち着いた後も）、照合の不一致（event なしの高さの変化）、押した時に読み込み・layout の途中（一度 resize が落ち着いた後も）、の各場面で最後に1回描かれ plan が fit、ボタンが戻り、intent が null。やり直すたびに新しいデータで、3回目がその場で描き（`final` true、`tries` 3、Worker への依頼は押下の 3 と2回のやり直しの 2 だけ）、古い結果で描き直さない。範囲・rewrap・dispose・落ち着く前の範囲の変化で取り消し、もう一度の押下が取って代わる。
  - T-07 の直し：`w-data` は新しいデータのやり直しの結果で描く（押下の answer をもう1つ足し、`test_late_results_after_a_change_draw_nothing` から外して `test_new_data_while_waiting_draws_the_press_with_the_new_data` にした）。`w-fail` は作り直しに間があるので、answer の直後は Worker の数が同じで、`{sleep: 300}` の後に増えることを確かめる形にした。
- `uv run pytest tests/unit/presentation/ -k "allgraph or graph_arrange or toolbar or motion or route_pool"`：337 passed。`uv run pytest tests/unit/infra -k dashboard`（境界のテストを含む）：199 passed。`make lint`：合格。

### S-07 — 描かれなかった1回の原因と、押下の繰り返し（D-10、T-14）

- コードの変更はない（HEAD `862d3b975` のまま）。道具は worktree の `.workbench/coding-task/iss-00693/`（Git の外）：新しく書いた `repeat.mjs`（押下の繰り返し）と S-05 の `measure.mjs`（直していない）。
- 立て方：開始の HEAD `6ed037d1b` と直した HEAD `862d3b975` を `git archive` して `uv build --wheel`（同じ所の `dist-s07-base`・`dist-s07-head`）、別々の venv（`venv-s07-base`・`venv-s07-head`、Python 3.12）に入れた。状態の置き場は `state2` を `state-s07-base`・`state-s07-head` に写し（server.lock・server.json・ログを除く）、ポート 47842（開始）と 47843（直した側）で `spec-dock dashboard serve --offline`。配る `allgraph.js` に `againLater` がない（開始）・ある（直した側）ことを確かめた。Playwright 1.49.1 の Chromium（ヘッドレス、deviceScaleFactor 1）と WebKit（`devices["iPhone 13"]`、390 × 664）。常駐（47800）と道具の環境は変えていない。測り終えて 47842・47843 を止めた。
- `repeat.mjs` の押下：帯の「整えて収める」を click し、`specdockArrangeAudit().last` が新しい object で `scale` があり、`pending` が false、`intent` が null（開始の側は項目なし）になれば「描かれた」、60 秒で「描かれなかった」。準備の前＝毎回ページを開き直して読み込みが終わってすぐ押す、準備の後＝同じページで `prepared` が true になってから押す。揺らし方を押すごとに順に変える：なし、高さ（押した直後に `setViewportSize` で高さを 7% 減らす／戻す）、新しいデータ（押した直後に `visibilitychange` で見直しを起こし、`page.route` で描かれている1つのリポジトリの revision と構造の revision を新しい値で答える）、高さと新しいデータの両方。
- 原因（D-10）：Chromium、範囲「全体」、準備の前で、新しいデータと高さを交互に 20 回ずつ。

| 場面 | 開始の HEAD `6ed037d1b` 描かれなかった（新しいデータ / 高さ） | 直した HEAD `862d3b975` |
|---|---|---|
| 1440 × 900「全体」準備の前 | **12 / 20**（10 / 10、2 / 10） | 0 / 20 |
| 390 × 844「全体」準備の前 | **10 / 20**（10 / 10、0 / 10） | 0 / 20 |

  開始の HEAD では、待ちの間に新しいデータが来ると、押下は毎回描かれなかった（押す前の配置のまま、ページのエラー 0。描かれなかった回のスクリーンショット `repro-base-*-missed-*.png`）。S-05 の head2 の1回（390「全体」準備の前）はこれと同じ形で、原因を「待ちの間の新しいデータで待ちを捨て、押した意図が残らなかった」と確かめた。高さの変化でも 1440 で 2 回描かれなかった（ゲートの P2：落ち着く前に結果がそろう場合）。直した HEAD では 40 回とも描かれ、新しいデータの回はやり直し（`tries` 1〜2、一度だけ 3 で `final` true）で描いた。
- 押下の繰り返し（T-14、直した HEAD）：12 の場面 × 24 回（揺らし方 4 種 × 6 回）＝ 288 回。

| 場面 | 回数 | 描かれなかった | ページのエラー | tries（0/1/2/3） | 準備の後の「なし」の押下 描画まで（ms、中央値・最小〜最大） | 倍率 / 占める割合（「なし」） |
|---|---|---|---|---|---|---|
| Chromium 1440「全体」準備の後 | 24 | **0** | 0 | 24/0/0/0 | 303（203〜358） | 0.0518 / 0.875 |
| Chromium 1440「これから」準備の後 | 24 | **0** | 0 | 24/0/0/0 | 3（2〜34） | 0.2187 / 0.905 |
| Chromium 1440「これから」準備の前 | 24 | **0** | 0 | 6/18/0/0 | — | 0.2187 / 0.905 |
| Chromium 1440「全体」準備の前 | 24 | **0** | 0 | 5/13/5/1 | — | 0.0518 / 0.875 |
| Chromium 390「全体」準備の後 | 24 | **0** | 0 | 24/0/0/0 | 7（7〜232） | 0.0224 / 0.880 |
| Chromium 390「これから」準備の後 | 24 | **0** | 0 | 24/0/0/0 | 3（2〜34） | 0.1010 / 0.964 |
| Chromium 390「これから」準備の前 | 24 | **0** | 0 | 8/16/0/0 | — | 0.1010 / 0.964 |
| Chromium 390「全体」準備の前 | 24 | **0** | 0 | 5/13/4/2 | — | 0.0224 / 0.880 |
| WebKit iPhone 13「全体」準備の後 | 24 | **0** | 0 | 24/0/0/0 | 587（367〜593） | 0.0201 / 0.916 |
| WebKit iPhone 13「これから」準備の後 | 24 | **0** | 0 | 24/0/0/0 | 91（81〜97） | 0.0808 / 0.951 |
| WebKit iPhone 13「これから」準備の前 | 24 | **0** | 0 | 6/18/0/0 | — | 0.0808 / 0.951 |
| WebKit iPhone 13「全体」準備の前 | 24 | **0** | 0 | 5/17/1/1 | — | 0.0201 / 0.916 |

  合計 288 回で描かれなかった回数 **0**。準備の前の押下は 24 回とも待ち（`pending`）があり、そのうち 16〜19 回はやり直してから描いた。上限（`tries` 3、その場の routing、`final` true）に届いたのは 4 回（「全体」の準備の前、最長 13.3 秒）。準備の後の押下はやり直しなし（同じ呼び出しで描く。揺らしは描いた後に起きる）。準備の後の「なし」の押下の時間は、同じページで続けて押した値（前の押下の動きと準備のやり直しの後）で、S-05 の測り方（毎回開き直す）と違う。WebKit の倍率・占める割合は表示領域（390 × 664）が違うので Chromium の 390 × 844 と比べない。
  やり直しの中には揺らしのない「なし」の回が3つある（1440「全体」準備の前で `tries` 3、390「全体」と iPhone「全体」で `tries` 1）。待ちの間に照合が合わなくなった原因（作業中の印の時刻による内容の変化など）は確かめていないが、どれも描いた。
- 準備の後の押下の時間と倍率・占める割合（S-05 と同じ道具 `measure.mjs` の `prepared`、各場面 3 回、直した HEAD）：

| 場面 | S-05（`49b23092d`）描画まで / 一番長い処理 | S-07（`862d3b975`）描画まで / 一番長い処理 | 倍率 / 占める割合（S-05 → S-07） |
|---|---|---|---|
| 1440「全体」 | 237・255 / 186・194 | 245・225・246 / 197・177・201 | 0.0518 / 0.875 → 0.0518 / 0.875 |
| 1440「これから」 | 44・52 / 0・0 | 42・39・44 / 0 | 0.2187 / 0.905 → 0.2187 / 0.905 |
| 390「全体」 | 263・277 / 238・248 | 214・216・222 / 191・189・196 | 0.0224 / 0.880 → 0.0224 / 0.880 |
| 390「これから」 | 46・52 / 0・0 | 40・34・59 / 0 | 0.1010 / 0.964 → 0.1010 / 0.964 |

  悪くなっていない（倍率・占める割合は同じ、描画までは同じ範囲）。押した後のズーム・パンで frames・rows・wraps は変わらず、edge/command の audit の問題の和は 0、ページのエラー 0。
- 全体の確かめ（`862d3b975`、実ブラウザーの後に流した）：`make lint` 合格（ruff check・format・mypy）。`uv run pytest` 4686 passed、7 skipped（38 分 8 秒、exit 0、ログ worktree の `.workbench/implement/iss-00693/s07-pytest.log`）。
- 数とスクリーンショット：worktree の `.workbench/coding-task/iss-00693/shots/s07/`（`repro-base.*`、`repro-head.*`、`t14-{pc,phone,iphone}.*`、`s05tool.*`。本人のデータを含むので Git の外）。

## 逸脱と判断

- S-07：「場面ごとに 20 回以上」は、ブラウザーと大きさ（3）× 範囲（2）× 準備の前・後（2）の 12 の場面とし、高さの変化と新しいデータは各場面の中で押すごとに順に変えた（なし・高さ・データ・両方を 6 回ずつ、計 24 回）。新しいデータは `page.route` で revision と構造の答えの revision を変え、押した直後に `visibilitychange` で見直しを起こして待ちの間に届くようにした（5 秒ごとの見直しを待たない）。
- S-07：S-05 の `measure.mjs` は直さずに準備の後の時間の比較に使い、繰り返しと原因の確かめは新しい `repeat.mjs` で行った（開始と直した側で同じ道具）。

- S-06：幅の変わる待ちの間の表示領域の変化は、`relayout()` のやり直し（1）の後、新しい幅で図の layout が要るので `busy()` になり、`stepLayout()` の後のやり直し（2）で描く（設計 D-08 のとおり両方を数える）。ドラッグの場面のテストは `tries` 1 か 2 を受ける。高さだけの変化は 1。
- S-06：「Worker への依頼の数」は、Worker が埋まっている間は pool の待ち行列にあり、前の結果が返ってから Worker に渡る。上限のテストは、終わりに全て答えた後の Worker への postMessage の数（押下 3 + やり直し 2）で確かめた。
- S-06：`A.intent.waiting`（表示領域が 0 以下・ビューが隠れている間）は設計にない項目で、`render()` で続けるときの印に使う（D-08 の「`relayout()` か `render()` で続ける」）。

- S-05：`test_dashboard_agents_boundary.py` の境界のテストを直した（上の全体の確かめ）。このテストの意図は「画面は orca-web の書き込みにも、ほかの窓への postMessage にも関わらない」で、要件の制約（同じ origin の module worker で routing する）が要る Worker との通信は、ほかの窓へ送らない。窓への postMessage の数と相手の確かめは変えていない。境界の確かめを緩める変更なので、タスク担当のレビューで見てほしい。

- S-05：HEAD の wheel は「同じ所の venv」でなく、同じ所の別の venv（`venv2`）に入れ、状態も `state2` に写した。タスク担当の 47840 が同じ `venv`・`state` で動いていて、入れ直すと開始の側の測定ができなくなり、同じ状態の置き場を2つのサーバーで使うことになるため。
- S-05：設計の「待ちを捨てたとき、押した操作は何も描かない」ので、待ちの間に新しいデータが来ると押下は黙って終わり、もう一度押す必要がある（R-04、F-02 のとおり）。head2 の1回はこれと推定するが確かめていない（上の S-05）。新しいデータの後に押し直すかは仕様の外として扱った。

- S-04：`lastArrange` に `prepared`（その押下が準備の探索を使ったか）を足した（D-06 の項目の外。テストと S-05 の測定が読む）。
- S-04：T-08 の「高さだけの変化の後も覚えた routing を使う」は、高さを変えた後の探索が別の折返しを選ぶことがある（合成の例で1つの図）ので、900 → 800 → 900 の後に最初の準備の routing を Worker に頼まずに使うことで確かめた（routing の key に高さを含めないことの確かめ）。

- S-02：arrange → rewrap → arrange の2回目の探索は、rewrap の幅を `current`・`prev` として受けるので、1回目と別の折返しを選ぶことがある（合成のテストでは rewrap と同じ折返し）。T-05 の「2回目で routing が増えない」はそのまま確かめ、加えて「1回目の routing を使い回す」ことを、plan を捨てる範囲の往復で確かめた。
- S-02：使い回しの key は配線なしの折返し（設計のとおり）。routing は隙間を広げて layout をやり直すので、同じ折返しでも幅が違うと routing の後の layout が少し違うことがありうる。使い回すのは、同じ内容で前に routing した、線と箱の合った結果で、描画は正しい。悪くなれば今の `keepCurrent` で前へ戻る。

- `ARRANGE_BEAM` は設計の `{graph: 8, frame: 8, states: 256}` を採用。図の候補は同一折返しの最小 W を代表とし、両幅端・従来選択・現在幅の折返しを間引きから保護した。従来候補自体は探索が選んだ幅を保持する。枠は対数縦横比、行の状態は幅順の等間隔で抽出。既に置いた改行を再現できなくなる状態は候補作成中に落とし、最後に `pack` で照合した。
- 呼び出し側で行を JSON として比較するため、組み合わせを選んだ場合も最終 compose のキー挿入順で `breaks` を返した。合成木のテストでこの順も照合した。
- 画面の復元テストは、従来の 6 Issue の入力では新探索による改善で復元が発生しないため、5 Issue の入力に変更して復元経路と期待値を維持した。
