---
種別: レポート（Issue）
ID: "iss-00721"
関連GitHub: ["#721"]
最終更新: "2026-12-11"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

### S-01 流れる線の止まった実線（.cl-base）（D-01）

- `views/graph/command_motion.js`：flow の線の `bodyHtml` の止まった SVG に、glow の後に道の全体の `<path class="cl-base">` を描く（wait・done は今の `cl-line` のまま）。`endsHtml` は flow で stubs があるとき、止まった SVG に stub ごとの `cl-base` を、受けた印の縁と矢じりの前（今の wait の stubs と同じ位置）に描く。12枚の絵、boxOf、MOTION は変えない。
- `views/graph.css` 8節：`.gx .cl-base { fill: none; stroke: var(--sd-cmd); stroke-width: 1.5; stroke-linecap: round; opacity: .55; }`、`.gx .cl.is-cmd-hl .cl-base { stroke-width: 2.25; }`。流れる線の注釈に、実線を描くことと理由（iss-00721）を足した。太さ・不透明度は decisions の初期値のまま（S-04 で画面を見て判断）。

### S-02 createOrca の commandSummary と保つ時間（D-02）

- `core/orca.js`：`HOLD_MS = 300000` を export。deps に `now`（既定 `Date.now`）と `holdMs` を足した。内部に `held`・`heldAt`・`expiry` を持ち、`update` の後に、ok なら held を最新にして期限の予約を取り消し、ok でなく held があって予約がなければ `heldAt + holdMs - now()`（0 以上）で予約する。期限の処理は、まだ時間が残れば残りで予約し直し、過ぎていれば held を消して購読者に1回知らせる（各購読者の例外は他を止めない。今の update と同じ `notify` を共有）。`commandSummary()` を足し、off にも `commandSummary: () => null`。`stop()` は期限の予約も取り消す。status・summary・forScope は変えていない。
- 逸脱と判断：既存のテスト `test_one_watcher_notifies_caches_matches_and_discards_failed_reads` の偽の `setTimer` は、どんな呼び出しでも例外を投げていた（「読み込みに成功したら再試行を予約しない」の確かめ）。D-02 で ok から ok でなくなると期限の予約に setTimer を使うため、偽の setTimer を「再試行の 10000ms のときだけ例外」に狭め、`clearTimer` の偽物を足した。status・summary・forScope の確かめ（assert）は1つも変えていない。
- 期限の知らせは購読者すべてに届くため、`views/scope.js` の redraw と board の paintOrca も、Orca が5分以上読めないときに1回だけ余分に呼ばれる（status は変わらないので見た目は変わらない）。

### S-03 構造の図と横断の構造の summaryNow（D-03）

- `views/graph.js`、`views/allgraph.js`：`summaryNow` を design の形にした（`commandSummary` があればそれ、なければ status が ok のときだけ `summary()`。F-04）。使い先（paintCommand、エージェントのパネル、Unscoped の項目のワークツリーのパネル）は変えていない。
- テストの偽物：`tests/js/fake_dom.mjs` の `fakeOrca` に、`opts.command`（`commandSummary` を持つ）、`setStatus`、`expire` を足した。既定（status ok、commandSummary なし）の動きは今と同じ。`summary()`・`forScope` は status が ok でないとき null・[]（本物と同じ）。2つの画面のテストの手順に `{orcaStatus}`・`{expire: true}` を足した。
- 判断（逸脱ではないが要件の受け入れ「線と帯を外さない」の読みに関わる）：保つ間、同じ箱の中の2人のエージェントを結ぶ弧（例 `a-own21>a-impl21`）は描かれない。弧は両方の印の位置が要る（iss-00648 F-01、`views/graph/command.js`）が、Orca が ok でない間は印を出さない（requirement の excludes、Orca の印は今のまま）ため。箱と箱、帯と箱を結ぶ線と帯は残る。design の risks「線の端は印ではなく箱の上辺につく」の延長と判断し、テストでこの1本だけが待つことを固定した。直すには command.js の弧の作り方か印の表示を変える必要があり、この Issue の範囲の外（Residual Risks に記録）。

### S-04 実ブラウザーの確かめ（T-05）

- 環境：HEAD `fde059fff7df5b03c038425deb95c21bb27c94c1` から `uv build --wheel`（spec_dock-0.9.14、worktree の外の一時の場所）、一時の venv に入れ、`dashboard serve --port 51844 --state-root <一時の状態の場所>` で起動（状態の場所には、本番の登録から spec-dock と company-os の2行と、その2つの構造のスナップショットの写しだけを置いた。本番のサービス :47800、本番の状態の記録、利用者の環境の spec-dock は使っていない・変えていない）。ブラウザーは `--disable-features=MacAppCodeSignClone` で自分で起動した headless の Chrome 159（一時のプロファイル、CDP で操作、終わりに `Browser.close`）。
- orca-web は別の番号を許さない：`/api/worktrees/summary` も `/embed/agent-marks.js` も、Origin `http://127.0.0.1:51844` には 403 `forbidden_origin`。そこで plan の代わりの道に従い、CDP の `Fetch` で 8791 への要求を横取りし、`/embed/*` は orca-web の本物のファイル（Origin なしで読んだもの）を、要約はテスト用の合成の要約（spec-dock の main・iss-00721・iss-00715 の2つの worktree に4人のエージェント。flow 2本・wait 1本）を返した。dashboard の createOrca と orca-web の本物の watchWorktreeSummary（10秒ごと）がそのまま動く。
- (a) 横断の構造で、flow の線は実線（`.cl-base`、計算値 stroke-width 1.5px、opacity .55、dasharray none、animation none、ライト `rgb(138,129,0)`・ダーク `rgb(255,240,77)`）の上を点（12枚の絵 × 2本 = 24枚）が流れて見える。点の頭と尾は実線より太く明るく、流れの向きは見分けられる。ライト・ダークとも確かめた。→ 太さ・不透明度は decisions の初期値（1.5px、.55）のまま決めた。
- (b) CDP の `Animation.setPlaybackRate 0` でアニメーションを止め、ページに `.cl-ph { opacity: 0 !important; animation: none !important; }` を足して12枚の絵を全部見えなくしても（見える `.cl-ph` 0）、flow の2本は実線として残った（ライト・ダーク）。
- (c) 要約の要求を接続の拒否（`Fetch.failRequest ConnectionRefused`）にして 25 秒（読み 3 回の失敗）、続けて 403 `forbidden_origin` を 22 秒（2 回）返しても、3本の線（flow 2・wait 1）と帯は残った。Orca の印は消え（印 4 → 1。要件の excludes のとおり今の動き）、線の端は箱の上辺につく（design の risks のとおり）。要約を戻すと印が戻り、線はそのまま。
- 端の短い線（stubs）は、この配置では出なかった（`.gx-cmd-top .cl-base` 0）。stubs の実線は node のテスト（S-01）で確かめている。構造の図（リポジトリごと）は同じ command_motion.js・同じ summaryNow の形で、画面のテスト（S-01、S-03）で確かめ、実ブラウザーでは横断の構造だけを見た（plan のとおり）。
- 写し（`artifacts/`）：`20261211t180208z--iss-00721-s04-a-light-line.png`、`20261211t180210z--iss-00721-s04-a-dark-line.png`、`20261211t180214z--iss-00721-s04-b-light-phases-hidden.png`、`20261211t180219z--iss-00721-s04-b-dark-phases-hidden.png`、`20261211t180223z--iss-00721-s04-c-unreachable-line.png`（`spec-dock artifact import file` で保存）。

## Verification

- 最終品質ゲート（2026-12-12、キャンペーン `iss-00721-fqg-1`、attempt 1、`.workbench/final-quality-gate/iss-00721-fqg-1/`）：合格コミット `fde059fff7df5b03c038425deb95c21bb27c94c1`（範囲 `a7d90989a..fde059fff`）。review lane（quality-gate-reviewer、`review-run`、anthropic / claude-opus-5-5 / low、subscription）→ pass、P0〜P3 すべて0、coverage complete。`make lint` → exit 0。`uv run pytest` → 9 failed、4815 passed、7 skipped（exit 1）。失敗は `tests/cli_runtime/test_os_support_retirement.py` の9件のみで、手元の `.venv` が Python 3.15.2 のため標準ライブラリの pathlib が fcntl を import し import ガードに当たる環境起因の既存の失敗（開始コミット `a7d90989a` でも同じ9件が失敗、同じ HEAD の `uv run --isolated --python 3.11` では11件すべて合格）。依頼元の判断で範囲外として扱い、PR の Provider CI（3.11）を確認の証拠とする。指定の既存の失敗（arrange_screen の200ms テスト）は今回合格。記録：closure.md、review-response.md。
- 基準（開始コミット `a7d90989a`、一時の別のチェックアウトで実行し、後で消した）：`make lint` → 合格。`uv run pytest`（全体）は負荷平均 約225 のため 約5% で止めた（そこまで失敗なし）。既存の失敗として `test_dashboard_allgraph_arrange_screen.py::test_the_frames_and_boxes_move_from_their_old_places_and_settle_in_200ms` を開始コミットで確かめた（時間に敏感なテスト）。全体のテストは最終品質ゲートで行う。
- S-04：上の「S-04 実ブラウザーの確かめ」のとおり (a)(b)(c) を確かめた（合成の要約による。orca-web が別の番号を許さないため）。
- S-03：先に足した画面のテスト（hold の run）が、実装の前に構造の図と横断の構造の両方で失敗し、holdless（F-04）は今のままで通ることを確かめた（Red）。実装の後 `uv run pytest tests/unit/presentation -k "command"` → 187 passed、`uv run pytest tests/unit/infra -k "orca"` → 56 passed。fakeOrca を使う他のテスト（15 ファイル）と `test_dashboard_orca_views_js.py` → 368 passed、1 failed（`test_dashboard_allgraph_arrange_screen.py::test_the_frames_and_boxes_move_from_their_old_places_and_settle_in_200ms`。開始コミットの別のチェックアウトでも同じく失敗する既存の失敗。負荷平均 約225 の下）。`node --check`（graph.js、allgraph.js、fake_dom.mjs）、触ったテストの ruff・mypy → 問題なし。1回目に `test_the_other_places_band_sits_above_every_frame` が1回だけ失敗し、そのファイルだけの再実行で通った（同時に開始コミットの全体のテストを走らせていた負荷の下。基準の結果と比べる）。
- S-02：先に足した T-03 のテスト 7 件が、実装の前に失敗することを確かめた（Red）。実装の後、既存のテスト1件が偽の setTimer の例外で失敗し（上の逸脱）、偽物を狭めて `uv run pytest tests/unit/infra/test_dashboard_orca_js.py` → 12 passed。`uv run pytest tests/unit/infra -k orca` → 56 passed、`uv run pytest tests/unit/application/test_dashboard_orca_web.py` → 3 passed。触ったテストの ruff・mypy → 問題なし。
- S-01：先に足したテスト（flow の body・ends の `.cl-base`、2本の stub と印のある flow、wait・done に base がないこと、CSS の `.cl-base` の規則）が、実装の前に 4 件失敗することを確かめた（Red）。実装の後 `uv run pytest tests/unit/presentation/test_dashboard_graph_command_motion.py tests/unit/presentation/test_dashboard_graph_command_screen.py tests/unit/presentation/test_dashboard_allgraph_command_screen.py tests/unit/presentation/test_dashboard_next_command_screen.py` → 96 passed。触ったテストの `ruff check`・`ruff format --check`・`mypy` → 問題なし。

## Residual Risks / Follow-ups

- S-04 は orca-web が一時の番号を許さないため、要約を合成して確かめた。本物の orca-web の要約で、高負荷・orca-web の再起動のときに線が残ることは、マージ後に本番のダッシュボードで見て確かめたい。
- `test_dashboard_allgraph_arrange_screen.py::test_the_frames_and_boxes_move_from_their_old_places_and_settle_in_200ms` は開始コミットでも失敗する既存の失敗（高負荷の下。この Issue の変更とは関係しない）。

- Orca が ok でない保つ間、同じ箱の中のエージェントどうしの弧は出ない（印の位置が要るため。S-03 の判断）。消さずに出すには、印を出さない間の弧の端の決め方（例：箱の上辺の2点）を command.js に足す別の Issue が要る。

## レビュー記録

### 仕様の自己確認（self-check、2026-12-12）

- 保証レベル light のため、独立した仕様レビューの代わりに自己確認とした。
- 確かめたこと：`spec-dock scope check iss-721`（errors 0、warnings 0）。要件・失敗の条件と設計・手順・テストの対応（R-01→D-01/S-01/T-01,T-02、R-02→D-02,D-03/S-02〜S-04/T-03〜T-05、R-03→D-02,D-03/S-02,S-03/T-03,T-04、F-01〜F-03→D-02/S-02/T-03、F-04→D-03/S-03/T-04）。すべてに対応がある。
- 固定した文書（sha256。仕様は Git で扱わないため）：
  - requirement.cue `f45cb1ec3915de6a8cb16ee095ec57adf6198b1e3b2a2c3f9d64a57246c351ee`
  - design.cue `9247a99b48a50dab791a4213c34f3dfcb2e7c22ef75912dfb268e7531ff28670`
  - plan.cue `c71879f0c040c9a3f580ab474151da1ca2371d5c8fe2566e0d469eff08c1af52`
