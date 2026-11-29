---
種別: レポート（Issue）
ID: "iss-00692"
関連GitHub: ["#692"]
最終更新: "2026-11-29"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

実装担当（claude-opus-5-5 / medium、2026-11-29）。開始のコミット 8f507427c。S-01 `ca3ce3e3c`、S-02 `e6791afec`、S-03 `964199bc9`、S-04 はコードの変更なし（実ブラウザーの確かめ）、S-05 `cda4a1d4e`（統括の確認による仕様の変更：並べ直した後の幅のカメラ、R-07・D-07）。HEAD `cda4a1d4e`。記録は下の「実装の記録」。

## Verification

- 最後（HEAD cda4a1d4e、S-05 の後）：`make lint` 合格（ruff check、ruff format、mypy）、`uv run pytest` 4642 passed、7 skipped、exit 0（1時間2分）。
- S-04 の後（HEAD 964199bc9）：`make lint` 合格（ruff check、ruff format、mypy）、`uv run pytest` 4639 passed、7 skipped、exit 0（34分43秒）。
- 各手順の後：`uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu or toolbar or motion"` 503 → 527 → 550 → 553 passed（S-01〜S-03、S-05）。
- `spec-dock scope check iss-692`：valid、errors 0、warnings 0（S-01〜S-05 の status を done にした後）。
- ベースライン：開始のコミットで `make lint` 合格。`uv run pytest` は背景の実行の時間の上限（30分）で 34% で止められ、それまでに 1 件の失敗（F）があった（要約の前に止まったのでどのテストかは不明。同じ時間に別の pytest が並んで走っていた）。HEAD の全体は失敗 0 なので、この Issue の変更による失敗はない。ベースラインの全体を流し直してはいない。

## Residual Risks / Follow-ups

- 範囲「全体」の構造の図と横断の構造では、横長の枠や深い枠の下限（360px）のため、並べ直しても全体 × 倍率が見える幅を 1.04〜1.88 倍超える（設計の risks の1つ目。計画のないときの初めの配置も同じ）。
- 横は world の幅 × 倍率が見える幅を超えるとき左端を 8 に合わせるので、右側は画面の外に出る（R-07 のとおり。範囲「全体」と深い枠のとき）。
- 実機（iOS Safari）では確かめていない（WebKit の模擬だけ）。
- 最終品質ゲートの P3：横断の構造の幅の plan で、押したときに図を出していなかったリポジトリ（読み込み中、この範囲で図なし）は、後で図が現れると bodyWidth(W, 深さ) ではなく 100% の幅で折り返す（plan.graph を図を出すリポジトリだけにした逸脱の結果。もう一度押せば合う）。
- 既存の不安定なテスト：test_dashboard_allgraph_arrange_screen.py::test_the_frames_and_boxes_move_from_their_old_places_and_settle_in_200ms は、道具（tests/js/dashboard_allgraph_arrange_screen.mjs）が `performance.now = () => realNow() + skew` と実際の時計を使うため、負荷が高いと落ちる（開始のコミットでも単独で 1/12）。時計を止めた偽物にする別の Issue が要る。

## レビュー記録

- 仕様のレビュー（spec-reviewer opus / high、standard）：2回目で合格（2026-11-29）。1回目は P1 1件・P2 2件（新しいデータの routing の受け入れ条件、帯のテストの並びの直し、F-01 の判定）を直した。2回目 P0〜P3 すべて 0。
  - 合格の sha256：requirement.cue `3aaafeaed9ea1dfa4a7cf3258186f4a0935b173e39a89b2efab5b60626ed7cf3`、design.cue `d444b31a75c107e774810fa2a7060dec4301291f25ac35c15f976fb1265119d6`、plan.cue `b5a1e5b9c231cf73c92835f72450671fece81d71363a7094d5ca6d078a3bbf0c`
  - 結果：worktree の `.workbench/spec-review/iss-00692/round-1.json`、`round-2.json`（と `.check.json`、`review-response.md`）。P2/P3 の残り 0。

- 仕様の変更（統括の確認、2026-11-29：押した後に world の左側が画面の外に出ていた）：R-07（幅のカメラ）、D-07、S-05、T-10 を足した。仕様のレビューの新しいシリーズの1回目で合格（P0〜P2 0、P3 1：design.cue の goals の文が cameraAfter のままで D-07 と食い違う。記録のみ）。
  - 合格の sha256：requirement.cue `a9f18d3761918d7e705e4f2dbad0327f802eba424275e6c74a4ca1c4bdb64012`、design.cue `662634107443c6414d1bccd54e610154335fd63e61067674323fd9ee45b79841`、plan.cue `4fe84c74fbc746963c44eef0e771d106b5397e8c693bd934e96efd4f4c91c385`
  - 結果：worktree の `.workbench/spec-review/iss-00692/round-3.json`（と `.check.json`）。セッションの値と手順の割り当ては変わらない（S-05 も同じ実装担当）。

## 実装の記録

- 開始のコミット：`8f507427c453665c42d15c4b24bda0e37edabbbd`（origin/main、PR #695 のマージ）。worktree は Orca の `orca worktree create`、`spec-dock work start iss-692 --branch iss-00692`。
- 実装担当：claude-opus-5-5 / medium（plan の `execution.sessions.impl` と同じ）。最初で唯一のセッション。始める前に3つの仕様の sha256 が合格の値と同じことを確かめた。
- ベースライン（開始のコミット、worktree の `.venv` の Python 3.12）：`make lint` 合格（ruff check・ruff format check・mypy すべて pass）。`uv run pytest` は、全体が長いので、開始のコミットを一時の場所に `git clone --shared` して同じ `.venv` の Python で流した（実装と並べて走らせるため。結果は下に書く）。

### S-01 アイコン fitWidth と帯のボタン（D-01）

- 変更：`core/ui.js` の `ICONS.fitWidth`（`|←→|`、D-01 の path のまま）。`views/graph/draw.js` の `arrangeHtml({disabled, rewrapDisabled = disabled})` が収めるの組を [arrange, rewrap, fit] にする。構造の図の `renderBar` は `rewrapDisabled: o.mode === "tree"`、横断の構造は今のまま `disabled: busy()`（rewrap も一緒に disabled）。
- テスト（T-01）：`test_dashboard_graph_toolbar.py`（組の3つの並びと rewrap の class・title・aria-label・svg だけの中身・木の形で disabled、帯のアイコン 11 個がすべて違う、data-act の並び）、`test_dashboard_allgraph_arrange_screen.py`（組の3つ、アイコン 9 個がすべて違う、読み込みの途中で rewrap が disabled で、終われば外れる）。先に直して 8 件の失敗（Red）を見てから実装した。
- golden：`tests/fixtures/issue614/graph_dom_golden.json` を書き直した。書き出しの道具は Orca の凡例の行も書き込むので、古い写しを元に、各段の `tools` だけを新しいものに置き換えた（39 段）。古い `tools` に rewrap のボタン1つを足したものと新しい `tools` が同じこと、`tools` 以外（world・legend など）が変わらないことを、置き換えのスクリプトで確かめた。golden のテストの説明に iss-00692 の1行を足した。
- 確かめ：`uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu or toolbar or motion"` 503 passed、`make lint` 合格。
- 帯の CSS：今の `.tool-group`・`.tool.is-icon` の規則のまま（D-01。スマホは S-04 で見る）。

### S-02 構造の図の rewrap と plan の種類（D-02、D-03、D-05）

- 変更（`views/graph.js`）：`onClick` に `rewrap`。`rewrap({resize})` は D-03 のとおり（F-02 の隠れたビュー、木の形、F-01 の表示領域と倍率の判定、W = max(1, round(seenWidth ÷ s))、measure 1回で折返しを比べ、同じならカメラも動かさない、違えば描き直し、`anchorOf` と `cameraAfter(true, anchor)`、resize か reduced motion なら即時、それ以外は `animate`）。`arrange()` の plan と `lastArrange` に `kind: "fit"`。「良くない」枝は前の plan の種類を保ち、`width` なら `moved: true` のまま。`relayout()` は `keepsPlan` でなければ種類で `rewrap({resize: true})` か `arrange({resize: true})`。`arrangeAudit().plan` に `kind`。
- テスト（T-02〜T-05）：新しいファイル `tests/unit/presentation/test_dashboard_graph_rewrap_screen.py`（今のハーネス `tests/js/dashboard_graph_arrange_screen.mjs` をそのまま使う。24 件）。先に書いて 18 件の失敗（Red）を見てから実装した。
- 確かめ：`uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu or toolbar or motion"` 527 passed、`make lint` 合格。

### S-03 横断の構造の rewrap と plan の種類（D-02、D-04、D-05）

- 変更（`views/allgraph.js`）：`onClick` に `rewrap`。`rewrap({resize})` は D-04 の手順（resize のとき A.width・深さ・A.height を今に、F-02、busy なら resize のときだけ `A.resizePending` と render、F-01、W = max(1, round(seenWidth ÷ s))、外 = W − 16、`limits` = `bodyWidth(W, 深さ)`、`breaks: null`、`moved: true`、各リポジトリを `layoutRepo`、`draw()`、layout がなく枠の矩形がすべて同じならカメラを動かさない、違えば `anchorOf` と `cameraAfter(true, anchor)`、resize・reduced motion・前の枠なしなら即時、それ以外は `animate`）。`arrange()` の plan と `lastArrange` に `kind: "fit"`、R-09 の枝は前の plan の種類を保ち `width` なら `moved: true`。`relayout()` と `stepLayout()` の待ちの後は、新しい小さな関数 `reapply()`（`kind === "width"` なら `rewrap({resize: true})`、それ以外は `arrange({resize: true})`）。`arrangeAudit().plan` に `kind` と、`width` の plan なら `width`。
- テスト（T-06、T-07）：新しいファイル `tests/unit/presentation/test_dashboard_allgraph_rewrap_screen.py`（23 件）。ハーネス `tests/js/dashboard_allgraph_arrange_screen.mjs` に `{pauseLayouts}` / `{resumeLayouts}`（ページの `stepLayout` の待ちを止めて再開する）を足し、幅の plan のまま「リポジトリが layout を待つ間に幅が変わる」場面を作った（R-04 の3つ目）。テストを書く前に実装を書いてしまったので、元の `allgraph.js`（HEAD）に一時に戻して新しいテストが 18 件失敗する（Red）ことを確かめてから、実装に戻した。
- 確かめ：`uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu or toolbar or motion"` 550 passed、`make lint` 合格。

### S-04 実ブラウザーの確かめ（D-06）

- 手順：HEAD（964199bc9）の wheel（`uv build --wheel`、0.9.11 の番号のまま）を worktree の `.workbench/coding-task/iss-00692/venv` に入れ、常駐の状態の置き場を `.workbench/coding-task/iss-00692/state` に写し（`server.lock`・`server.json` を消す）、ポート 47820 で `spec-dock dashboard serve --offline --state-root …` を立てた。Playwright 1.49.1（iss-00690 の `repro/node_modules` への symlink）で、PC は Chromium 1440×900、スマホは WebKit の iPhone 13 の模擬（390×664、タッチで `tap()`）。範囲は localStorage で選んで開いた。各場面：開く → 「整えて収める」→ 新しいボタン → 縮小（PC の構造の図）または拡大（スマホと PC の横断の構造。横断の構造の収めた倍率は最小の倍率なので縮小できない）→ 新しいボタン。各段でスクリーンショットと `specdockArrangeAudit()` の数。終わってから 47820 を止めた（常駐の 47800 は同じ PID のまま、触っていない）。ページのエラーは 0。
- スクリーンショット（S-05 で撮り直した。下の S-05 の表が今の数で、S-04 の時の 30 枚は消した）：`.workbench/coding-task/iss-00692/shots/`（30 枚、`<pc|phone>-<graph|allgraph>-<range>-<段>-<open|arrange|rewrap|zout|zin|rewrap2>.png`）、数は同じ所の `numbers.json`、スクリプトは `.workbench/coding-task/iss-00692/rewrap.mjs`。
- 数（W = plan の幅、全体 = 構造の図は `shown()` の幅、横断の構造は world の幅、見える幅 = `seenWidth()`）：

| 場面 | 段 | 種類 | 倍率 | W | 全体 | 全体 × 倍率 | 見える幅 |
|---|---|---|---|---|---|---|---|
| PC・構造の図・全体 | 整えて収める | fit | 0.113 | 3650 | 11222 | 1265 | 1424 |
| | 並べ直す | width | 0.113 | 12631 | 16572 | 1868 | 1424 |
| | 縮小 → 並べ直す | width | 0.090 | 15788 | 16499 | 1488 | 1424 |
| PC・構造の図・今 | 整えて収める | fit | 0.574 | 2493 | 2480 | 1424 | 1424 |
| | 並べ直す | width | 0.574 | 2480 | 2480 | 1424 | 1424 |
| | 縮小 → 並べ直す | width | 0.459 | 3100 | 3096 | 1422 | 1424 |
| PC・横断の構造・今 | 整えて収める | fit | 0.097 | — | 11676 | 1133 | 1424 |
| | 並べ直す | width | 0.097 | 14669 | 14536 | 1411 | 1424 |
| | 拡大 → 並べ直す | width | 0.121 | 11736 | 10092 | 1225 | 1424 |
| スマホ・構造の図・全体 | 整えて収める | fit | 0.045 | 1732 | 7188 | 326 | 374 |
| | 並べ直す | width | 0.045 | 8251 | 12990 | 589 | 374 |
| | 拡大 → 並べ直す | width | 0.057 | 6601 | 12404 | 703 | 374 |
| スマホ・構造の図・今 | 整えて収める | fit | 0.259 | 1434 | 1434 | 372 | 374 |
| | 並べ直す | width | 0.259 | 1443 | 1434 | 372 | 374 |
| | 拡大 → 並べ直す | width | 0.324 | 1154 | 1156 | 375 | 374 |
| スマホ・横断の構造・今 | 整えて収める | fit | 0.043 | — | 8732 | 374 | 374 |
| | 並べ直す | width | 0.043 | 8732 | 10092 | 432 | 374 |
| | 拡大 → 並べ直す | width | 0.054 | 6986 | 7437 | 398 | 374 |

- 倍率が変わらない：すべての場面で、並べ直しの前後の倍率が同じ（上の表の各組）。W = round(見える幅 ÷ 倍率)（例 1424 ÷ 0.459 ≈ 3100、374 ÷ 0.324 ≈ 1154）。
- 全体の幅 × 倍率 ≈ 見える幅：範囲「今」の構造の図は 1422〜1424 / 1424（PC）、372〜375 / 374（スマホ）で、見える幅に合わせて折り返している。範囲「全体」の構造の図と横断の構造は、全体が W より広い（1件の幅が折返しの幅を超える横長の枠、横断の構造は深い枠の `bodyWidth` の下限 360px。設計の risks の1つ目と同じ性質）ので、全体 × 倍率が見える幅の 1.04〜1.88 倍になる。開いた直後（計画のないとき）も同じく全体が見える幅を超えている（PC・構造の図・全体は 5724 > 1424）。
- 帯：PC は収めるの組が横に3つ（新しいボタンは x 1196、32×32）。スマホは帯が右下の縦の列で、新しいボタンは (348, 551) 32×32、画面の中にあり（`inView`）、`tap()` で押せて plan が width に変わった。凡例（右端 x 94）と帯の列（左端 x 348）は横に重ならず、帯の下端 652 は画面の高さ 664 の中。CSS は直していない。
- 見た目：スクリーンショットで、アイコンは `|↔|` の形で、sparkle・fit と区別できる。S-04 の時は、並べ直しの後に見ていた Scope の画面の位置（横も）を保ったので、図の左端が画面の外に出ていた（`pc-graph-now-4-rewrap2.png`、46% で押した後）。統括の確認で R-07・D-07 が足され、S-05 で直した。

### 逸脱と判断

- S-02 のテスト：今の高い図（`_tall()`）は「整えて収める」が幅いっぱいに収めるので、その直後の並べ直しは折返しが同じになり、設計どおり描き直さない（layout の幅は前のまま）。R-01 の受け入れ条件1つ目（layout の opts.width がその幅になる）は、高さで縛られて収まる図（`structure()`、1200×800 で倍率 0.748）で確かめ、高い図の場面は「同じ折返しなら何もしない」テストとして残した（意味を保つ判断）。
- S-03 の `graph`：D-04 の4は `graph` を `items()` のすべての key に入れるが、その範囲で図を出していないリポジトリ（範囲「次」の親など）まで入れると、それを layout し、後の「整えて収める」（図を出すリポジトリだけに幅を持つ）でそのリポジトリの幅が元に戻るのに layout が積まれず、`busy()` が残って両ボタンが disabled のままになった（テストで見つけた）。`arrange()` の `graphs` と同じく、図を出しているリポジトリ（`r.eg` があり、`sizes` が ok で shown > 0）だけに `graph` を持たせ、`limits` はすべての枠に持たせた。図を出しているリポジトリの図の幅は bodyWidth(W, 深さ) のままで、R-02 の意味は変わらない。範囲「全体」で親も図を出すときに親の図に bodyWidth(W, 0) が入ることをテストで確かめた。
- S-03 の順：テストより先に実装を書いた。HEAD の `allgraph.js` に一時に戻して新しいテストが失敗することを確かめてから戻した。
- S-05 のテスト：横断の構造で world が見える幅より広い場面は、400 幅の部屋で 125%（world 360 × 1.25 = 450 > 384）で作った。「読み込みの待ちの後の選び直し」の場面は、押した時と選び直しの間に新しいデータの描き直しが入るので、縦の位置は押した時と比べず、横の規則だけを確かめた。S-04 までの「見ていた Scope の画面の位置が同じ（横と縦）」を確かめていたテストは、R-07 に合わせて「縦が同じ、横は幅のカメラ」に直した（構造の図の `_same_screen`・`_same_height`、横断の構造の `_same_screen`）。
- ハーネス：横断の構造のハーネスに `{pauseLayouts}` / `{resumeLayouts}` を足した（テストだけの変更。今の手順の意味は変えない）。
- D-02 の「良くない」枝で幅の plan の `moved: true` を保つ所は、その枝を幅の plan から起こすデータを作れず、ページのテストでは確かめていない（コードを読んで確かめた）。
- golden：書き出しの道具の出力をそのまま使わず、古い写しの `tools` だけを置き換えた（S-01）。
- S-04 はコードの変更がないので、コミットはない（report は仕様と同じ canonical の場所で Git で扱わない）。
- ベースラインの全体のテストは、開始のコミットの写し（scratchpad の `git clone --shared`）で worktree の `.venv` の Python で流した。editable の `spec_dock` は worktree の `src` を指すが、変えたのはダッシュボードの静的な資産とテストだけで、テストはその写しの `tests` と資産を読む。
- 最終品質ゲート（quality-gate-reviewer opus / medium、standard、second_opinion none）：キャンペーン iss-00692-fqg1、1回目で合格。合格のコミット `964199bc9e93c33648494acba51165fe797a7ccd`。レビュー P0〜P2 0、P3 1（横断の構造の幅の plan で、押したときに図を出していなかったリポジトリは、後で図が現れると 100% の幅で折り返す）、coverage complete。`make lint` exit 0、`uv run pytest` exit 0（4639 passed、7 skipped）。テストの段は、Orca の再起動での中断と、既存の不安定なテスト（test_dashboard_allgraph_arrange_screen.py::test_the_frames_and_boxes_move_from_their_old_places_and_settle_in_200ms、開始のコミットでも単独で 1/12 落ちる。道具が実際の時計を使うため）で流し直した。closure：worktree の `.workbench/final-quality-gate/iss-00692-fqg1/closure.md`。2026-11-29。

### S-05 幅のカメラ widthCamera（R-07、D-07）

- 統括の確認による仕様の変更（新しい合格の sha256：requirement `a9f18d37…4012`、design `66263410…9841`、plan `4fe84c74…c385`。始める前に一致を確かめた）。
- 変更：`views/graph.js` と `views/allgraph.js` に `widthCamera(anchor)`（D-07 のとおり。倍率そのまま、横は全体の幅 × 倍率が `clientWidth − 16` 以下なら `(clientWidth − 幅 × 倍率) / 2`、広ければ `tx = 8`、縦は anchor があれば押す前の画面の y を保ち、なければ今の ty）。rewrap の配置が変わる枝（動きあり・resize・reduced motion）の終わりのカメラと、same の枝（`setCamera(widthCamera(null))`）で使う。`cameraAfter` と「整えて収める」は変えていない。0.2 秒の動きはそのまま（終わりのカメラが widthCamera）。
- テスト（T-10）：`test_dashboard_graph_rewrap_screen.py`（`_across`：全体が収まれば左端 ≥ 7・右端 ≤ clientWidth − 7・中央、広ければ左端 8、縦は見ていた Scope の 1px 以内。arrange・縮小・拡大の後、same、100% で広い場面（高い図を 156%、1394 > 1184）、幅の変化 900 の後、動きの終わり、reduced）。`test_dashboard_allgraph_rewrap_screen.py`（同じ規則。拡大の後の場面と、400 幅の部屋で広い場面を足した）。先に直して、構造の図 4 件、横断の構造 9 件の失敗（Red）を見てから実装した（横断の構造は HEAD の `allgraph.js` に戻して確かめた）。
- 確かめ：`uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu or toolbar or motion"` 553 passed、`make lint` 合格。
- 実ブラウザー（撮り直し）：HEAD（cda4a1d4e）の wheel を同じ venv に入れ直し、同じ写した状態の置き場と 47820 で立て、S-04 と同じ組み合わせ・手順で撮り直した。スクリーンショット 30 枚・`numbers.json`・`numbers.txt` は `.workbench/coding-task/iss-00692/shots/` と同じ所。終わってから 47820 を止めた（常駐の 47800 は同じ PID のまま）。ページのエラー 0。写した状態が 3 時間ほど古いので、構造の図と横断の構造の上に「更新されていません」の知らせが出ている（帯の位置が下がるだけ）。データが S-04 の時と少し違うので数も違う。
- 数（左端・右端 = world の画面の位置、画面の幅 = clientWidth）：

| 場面 | 段 | 種類 | 倍率 | W | 全体 × 倍率 | 見える幅 | 左端 | 右端 / 画面の幅 |
|---|---|---|---|---|---|---|---|---|
| PC・構造の図・全体 | 整えて収める | fit | 0.100 | 4053 | 1200 | 1424 | 120 | 1320 / 1440 |
| | 並べ直す | width | 0.100 | 14194 | 1654 | 1424 | 8 | 1662 / 1440 |
| | 縮小 | width | 0.086 | 14194 | 1424 | 1424 | 107 | 1531 / 1440 |
| | 並べ直す | width | 0.086 | 16490 | 1410 | 1424 | 15 | 1425 / 1440 |
| PC・構造の図・今 | 整えて収める | fit | 0.514 | 2604 | 1334 | 1424 | 53 | 1387 / 1440 |
| | 並べ直す | width | 0.514 | 2772 | 1418 | 1424 | 11 | 1429 / 1440 |
| | 縮小 | width | 0.411 | 2772 | 1134 | 1424 | 153 | 1287 / 1440 |
| | 並べ直す | width | 0.411 | 3465 | 1378 | 1424 | 31 | 1409 / 1440 |
| PC・横断の構造・今 | 整えて収める | fit | 0.094 | — | 1119 | 1424 | 160 | 1280 / 1440 |
| | 並べ直す | width | 0.094 | 15179 | 1364 | 1424 | 38 | 1402 / 1440 |
| | 拡大 | width | 0.117 | 15179 | 1705 | 1424 | −132 | 1572 / 1440 |
| | 並べ直す | width | 0.117 | 12143 | 1409 | 1424 | 15 | 1425 / 1440 |
| スマホ・構造の図・全体 | 整えて収める | fit | 0.041 | 2354 | 349 | 374 | 21 | 369 / 390 |
| | 並べ直す | width | 0.041 | 9089 | 535 | 374 | 8 | 543 / 390 |
| | 拡大 | width | 0.051 | 9089 | 668 | 374 | −39 | 629 / 390 |
| | 並べ直す | width | 0.051 | 7271 | 638 | 374 | 8 | 646 / 390 |
| スマホ・構造の図・今 | 整えて収める | fit | 0.208 | 1778 | 370 | 374 | 10 | 380 / 390 |
| | 並べ直す | width | 0.208 | 1797 | 370 | 374 | 10 | 380 / 390 |
| | 拡大 | width | 0.260 | 1797 | 462 | 374 | −36 | 426 / 390 |
| | 並べ直す | width | 0.260 | 1438 | 373 | 374 | 9 | 381 / 390 |
| スマホ・横断の構造・今 | 整えて収める | fit | 0.040 | — | 374 | 374 | 8 | 382 / 390 |
| | 並べ直す | width | 0.040 | 9312 | 405 | 374 | 8 | 413 / 390 |
| | 拡大 | width | 0.050 | 9312 | 507 | 374 | −39 | 468 / 390 |
| | 並べ直す | width | 0.050 | 7450 | 433 | 374 | 8 | 441 / 390 |

- 結果：縮小・拡大の後に押したすべての場面（表の各4段目）で、倍率は同じ、world の左端は 8 以上で切れていない（拡大の直後は −132・−39・−36 だったものが 15・8・9 になる）。全体 × 倍率が見える幅以下の場面は中央に収まり、左右とも画面の中（例 PC・構造の図・今 31〜1409 / 1440、スマホ・構造の図・今 9〜381 / 390）。見える幅を超える場面（構造の図・全体、横断の構造のスマホ。横長の枠と深い枠の下限のため）は左端 8 で、右側が外に出る（R-07 のとおり）。スクリーンショットの例：`pc-graph-now-4-rewrap2.png`、`pc-allgraph-now-4-rewrap2.png`、`phone-allgraph-now-4-rewrap2.png`（左端が切れていないことを目で確かめた）。
- スマホの帯：新しいボタンは (348, 551) 32×32 で画面の中、`tap()` で押せた。凡例（右端 94）と重ならない。
- 最終品質ゲート（仕様の変更 R-07 の後、新しいキャンペーン iss-00692-fqg2）：1回目で合格。合格のコミット `cda4a1d4e5895c312e60be615ad3c4d123b9dcb0`。レビュー P0〜P2 0、P3 1（上と同じ横断の構造の P3）、coverage complete。`make lint` exit 0、`uv run pytest` exit 0（4642 passed、7 skipped）。closure：worktree の `.workbench/final-quality-gate/iss-00692-fqg2/closure.md`。2026-11-29。前のキャンペーン iss-00692-fqg1（964199bc9）は仕様の変更で置き換えた。
