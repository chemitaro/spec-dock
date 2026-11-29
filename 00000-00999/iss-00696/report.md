---
種別: レポート（Issue）
ID: "iss-00696"
関連GitHub: ["#696"]
最終更新: "2026-11-30"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

- 仕様レビュー（spec-reviewer opus / high、standard、sha256 で固定、開始のコミット 1e66fd7ab）：1回目 fail（P1 1：Orca の知らせで残す部品が増えても描き足す道がない。P2 3：moveItems の同期の step(0) で描く範囲が作り直される、まとめた線の要素の数の上限、PC の比べの手順。P3 4）→ 全部を直して 2回目 pass（P0〜P2 0、P3 1：paintOrca の始めの突き合わせで描き足した部品に class が付くよう paint() も行う。実装担当への解釈として渡す）。2026-11-30。
  - 合格の sha256：requirement.cue `0aded73c03b471481c5a38094160ee46812b0f409c1f3198121775e1c7fc6d82`、design.cue `155b1457c60a670818ad00b3a850e4cc5ed1b448e5256416d1beab285d7727fe`、plan.cue `7fd39802f076f5f6fe30bba43b57085ab35f70a577df59c7481180f320d19381`
  - 結果：worktree の `.workbench/spec-review/iss-00696/round-1.json`、`round-2.json`（と `.check.json`、`review-response.md`）

- 区切りのレビュー CP-1（code-reviewer opus / medium、axis both、1e66fd7ab..42b1026aa）：**合格**。P0/P1 0、P2 2（簡略な段階で focus のある簡略な部品が残す部品になっても簡略な形のまま残る（R-05）、動きの始めのテストが詳しい段階→簡略な段階の場面を通らない）、P3 0。P2 は実際の欠陥と守りの抜けなので、タスク担当が S-03 の前に直すよう実装担当へ依頼した（直しは最終品質ゲートで見る）。結果 worktree の `.workbench/code-review/iss-00696-cp1/round-1.json`（検査 `round-1.check.json`、valid）。2026-11-30。
- 仕様の変更（2026-11-30、統括の判断 (C)：S-03 の測定で範囲「全体」の最大が 679MB と R-04 に届かず、残りの大半が routing の Worker のヒープと前もっての準備によるため、触れる端末では Worker を1つにし使わない間は止め、前もっての準備をしない。R-04 の目標は保つ）→ 仕様レビュー round-3（同じ spec-reviewer opus / high、b28ec662d）：**合格**。P0〜P2 0、P3 2（R-08 の受入の「prepared が null」は audit の prepared が真偽値なので、「落ち着いた後に Worker への準備の依頼がなく、prepared が false」と読む。paintOrca の始めの突き合わせの後の paint() は round-2 の解釈どおり）。
  - 合格の sha256：requirement.cue `24657452a4d63b1b73f647a8b587cb169a9962a1f25b7c4eea7c85c90837c998`、design.cue `c6b692c3ff3a86abcf2c0ce32f24eb9683c4e855b42f653c492ef19927d0c3a5`、plan.cue `6ffebf08cc3ca7390117941644d9c59edd18cc08ebf9ca777d0363d5a9200ff7`
  - 結果：worktree の `.workbench/spec-review/iss-00696/round-3.json`（と `.check.json`、`review-response.md` の「Spec change」）
- 仕様の変更 2（2026-11-30、統括の判断：S-04 の測定で範囲「全体」の最大 500MB。触れる端末だけ ROUTES_MAX を 2 にして試し、R-04 の合格の条件を「直す前の範囲『今』以下、520MB 以下、3回目÷1回目 1.15 以下」に変える。450MB は目標として残す）→ 仕様レビュー round-4（同じ spec-reviewer opus / high、0404084b6）：**合格**。P0〜P2 0、P3 2（round-3 と同じ2つ。同じ解釈で扱う）。
  - 合格の sha256：requirement.cue `bddbb5677ec5ed7c393d97070ce10b98f4d584ec8baedad8f44f2e254cc53840`、design.cue `998ae97ec34a3a813fdfb1edef97c5076cca430699d157d1d7b8bc6a14688ae0`、plan.cue `8a1a65dfec7974a0fab39d1ee28b595c92af2daf9babdad9fa9d8664f26ebd87`
  - 結果：worktree の `.workbench/spec-review/iss-00696/round-4.json`（と `.check.json`、`review-response.md` の「Spec change 2」）
- 最終品質ゲート iss-00696-fqg-1（31823da53、開始 1e66fd7ab、仕様の変更 2 の後の新しいキャンペーン）：**合格**。レビュー（quality-gate-reviewer opus / medium、second opinion なし、観点 functional-correctness・requirements-closure・test-adequacy・compatibility-regression・performance-capacity・reliability-recovery）P0〜P2 0、P3 1（最後の HEAD の押してから描くまで・Worker の作り直しの時間が中央値で書かれていない。記録だけの直しで Verification に中央値を足した）、coverage complete。`make lint` exit 0、`uv run pytest` exit 0（4720 passed、7 skipped、35 分 51 秒）。closure：worktree の `.workbench/final-quality-gate/iss-00696-fqg-1/closure.md`（Git の外）。2026-11-30。

## Outcome

### S-01（impl-calc、codex gpt-6.2-sol / medium、2026-11-30、開始のコミット 1e66fd7ab）

Codex のサンドボックスが canonical に書けないので、実装担当の記録（worktree の `.workbench/implement/iss-00696/s01-record.md`）をタスク担当が写した。

- S-01（R-02、R-03、D-02、D-03 の HTML とまとめた線）を実装。ブランチ `iss-00696` のコミットは `173b42a8aa1dffe2e8bcea30642f7ca0063b1fc5`。描画範囲・倍率の段階・部品の選別と簡略 HTML を DOM なしで計算する `virtual.js` を追加。既存の `svg()` の描画順と線・矢じりの形を使う `svgMerged()` を追加。
- T-01・T-02 は Node を pytest から呼ぶ6ケース（level、window、rect、pick、html、svg）。各ケースで未実装による失敗を確認してから実装し、合格を確認。SVG は交差を含む既存 `svg()` の出力を読み、class ごとの d と順序を比較した。
- `uv run pytest tests/unit/presentation/ -k "allgraph or graph_router or graph_js or move"` は 289 passed、384 deselected（86.02 秒）。
- `make lint` 合格。ルーティング回帰 `uv run pytest -q tests/unit/infra/test_dashboard_allgraph_route.py` は 9 passed。wheel をビルドし、新しい JS がソースと同じバイト列で同梱されることを確認。
- 開始コミットで `make lint` 合格。`uv run pytest` は 3980 passed、7 skipped、215 failed、491 errors。失敗・エラー計706件はすべて Homebrew の Node の共有ライブラリ欠落に起因し、同じ開始コミットで Node v24.14.0 を指定した `uv run pytest --lf` は706件全件合格。合算 4686 passed、7 skipped。詳細は `start.md` とログを参照。

#### 逸脱と判断（S-01）

- 簡略 HTML は `graph/draw.js` の `pos` と、そのファイルが使う `graph/marks.js` の `esc` を再利用。正の面積を共有する矩形だけを交差とするため、幅や高さが 0 の矩形も交差から除く。
- `svg()` の差分を生じさせないよう、`svgMerged()` は既存の `RANK`・`pathD`・座標の丸めを再利用し、矢じりの短い式だけを同じ形で持つ。クラス順は rank 順の最初の出現順を保つ。
- canonical への書き込みはサンドボックスで拒否された。タスク担当の指示どおり、plan の S-01 status とこの記録の report への反映はタスク担当が行う。

### S-02（impl-screen、claude-opus-5-5 / medium、2026-11-30）

- コミット `42b1026aa`（親 `173b42a8a`）。`views/allgraph.js` に D-01（`touchLight()`・`A.light`）、D-04（`pinnedOf`・`bodyItems`・`bodyHtml`・`syncBody`）、D-05（`refreshWindow` と呼ぶ所：`draw()`、`applyT()`、`animate()` の始めと `onEnd`、`paintOrca()` の始め、`select()`）、D-06（`paint()` の線の描き分けと書き直しの省略、`edgeAudit()` の全部を描いての測定と `finally` での戻し）、D-07 の `arrangeAudit().drawn` を組み込んだ。`views/allgraph.css` に D-03 の 3 つの規則。PC（`A.light` が false）は今のコードの道をそのまま通る（`graphHtml` は同じ文字列を作るよう木の線と線の SVG を小さな関数に分けただけ）。
- P3 の解釈：`paintOrca()` の始めに描いた全部の本体を `syncBody` し、何か変わったら印を描く前に `paint()` を行う。
- テスト：新しい `tests/js/dashboard_allgraph_light_screen.mjs` と `tests/unit/presentation/test_dashboard_allgraph_light_screen.py`（18 ケース、T-03〜T-07）。触れる端末と PC を同じデータ（生成した 160 Scope のリポジトリと小さなリポジトリ）・同じ手順で走らせ、PC の部品の world の矩形から、触れる端末の描く範囲に描くべき部品を求めて突き合わせる。fake DOM の矩形は部品の style と world の transform から計算する（`centerOn`・`edgeAudit` が意味のある値になる）。`fake_dom.mjs` に `nextElementSibling`・`lastElementChild` を足した（今の道具の振る舞いは変えない）。
- Red：テストを書いた後、`allgraph.js` を `173b42a8a` の版に戻して流し、16 failed・1 passed（PC の道のケース）を確かめてから戻した。
- `uv run pytest tests/unit/presentation/ -k "allgraph or graph_router or graph_js or move"`：307 passed、384 deselected（79 秒）。今のテストは変えずに通った。
- `make lint`：ruff check・ruff format check・mypy 合格。

#### 逸脱と判断（S-02）

- テストは実装の下書きの後に書いた（TDD の順ではない）。その代わり、上のとおり直す前の `allgraph.js` で失敗することを確かめた。
- ~~focus のある部品は、形が違っても作り直さず残す~~ → CP-1 の P2 (1) で直した（下）。
- `syncBody` は、要らない要素を先に外してから要る並びを歩く。残る要素どうしの順は今の HTML の順のままなので、残る要素を動かさず（`insertBefore` で動かすと focus が外れる）、新しい要素だけを入れる。
- F-02 の「本体が見つからない」は、`bodies()` が返さない本体（描いていないリポジトリ）として何もしない。layout が変わっていた場合（`r.drawnFor !== r.eg`）は、その本体を `bodyHtml` で書き直す。テストでは、動きの途中に新しい revision が来て `stepLayout` の `draw()` が動きを終わらせる場面（`onEnd` の `refreshWindow` が古い本体に当たる）で確かめた。
- `drawn.level` は PC では `"detail"`、`drawn.pinned` は PC でも同じ規則で数える（描いている layout の部品に限る）。`drawn.total` は描いている本体（`bodies()`）の layout の部品の数。

#### CP-1 の直し（コミット `b28ec662d`、親 `42b1026aa`）

- P2 (1)：`syncBody` は、形（`is-lite`）の違う要素を focus があっても残さず、今の HTML の要素に置き換え、置き換えた要素（枠は `.gx-fh`）に `focus({preventScroll: true})` で focus を戻す。これで選んだ・focus のある部品は必ず今の HTML になり、`r.drawn` は DOM と合う。テスト `test_a_focused_plain_box_chosen_by_its_key_is_drawn_as_now_and_keeps_the_focus`（簡略な段階で簡略な箱に focus を与え Enter で選ぶ → 今の HTML・`is-sel`・focus が残る・小さなパンで同じ要素・`drawn.repos.lite` が DOM と合う）。直す前に失敗することを確かめた。
- P2 (2)：テスト `test_a_moving_from_the_detail_level_draws_its_end_at_its_first_step`（最初の 0.74 の詳しい段階から「整えて収める」、最初の同期の一歩の後に終わりの見えている範囲の部品が描かれ、終わりに描く範囲が終わりのカメラに合う）。`applyT()` の `!A.moving` の守りを外すとこのテストだけが落ちることを確かめて戻した。
- `uv run pytest tests/unit/presentation/ -k "allgraph or graph_router or graph_js or move"`：309 passed、384 deselected。`make lint` 合格。

#### DOM で部品を探す所の一覧（design の risks）

| 所 | 探すもの | 軽い描き方で見つかるか |
|---|---|---|
| `boxEl`（`keepAbovePanel`・`centerOn`） | 選んだ部品 | 見つかる。`select()` が `A.sel` を決めた直後にそのリポジトリを `syncBody` する（パネルの一覧・`data-goto` も `select` → `centerOn` の順） |
| `focusedBox`・`refocus`（`drawArranged`・`rewrap`） | focus のある部品 | 見つかる。`draw()` の `bodyHtml` の時点でまだ古い要素に focus があり、残す部品になる |
| `hitOf`・`onTap`・`onKey`・`dblclick` | 押された要素から | 押された要素が描かれている |
| `animate` | 本体の中の部品 | 始めに `refreshWindow({force, also: to})` で両端の部品を描いてから集める |
| `measureMarks`・`compactNeeds`・`checkRows` | 印のある枠・縮めた枠 | 残す部品（`slotWorktree` が null でない部品、`compact`）なので PC と同じ |
| `slotIds`・`cmdRepos`・`cmdAudit` | 印の枠 | 印のある枠は残す部品。印のない枠（`markIds` が `[]`）は描いた分だけになるので `crossKey` の文字列は PC と違いうるが、`spotsFor` は印の幅がある枠だけを使うので、線と帯のモデルは同じ（T-06 で `cmdAudit` が PC と同じ） |
| `paint` | 描いた部品 | 描いた要素にだけ class を付ける（新しく入れた部品は `refreshWindow`・`paintOrca`・`edgeAudit` の後の `paint()` で付く） |
| `edgeAudit` | 全部の部品 | `A.full` の間だけ全部を描く |
| `CV.headsAudit`・`paintBandMarks` | 見出し・帯 | 部品ではないので変わらない |

見つからない場合：layout にない Scope（片付けの印に畳まれた Scope など）をパネルから選んだときは、PC でも `boxEl` が null で何もしない（今と同じ）。


## Verification

### S-03 実ブラウザーの測定（impl-screen、2026-11-30、HEAD `b28ec662d`）

道具と生の数は worktree の `.workbench/implement/iss-00696/s03/`（`mem2.mjs`、`pc.mjs`、`summary.py`、`summary.json`、`raw/`、`shots/`）。直す前は開始のコミットの wheel（タスク担当の `venv-base`、ポート 47862）、後は HEAD の wheel（`venv-after`、47863。同梱の `allgraph.js` がソースと同じバイト列であることを確かめた）。写した状態は前と後で別の置き場（server.lock・server.json・ログを除いて写した）。`--offline`。

#### WebKit の iPhone 13 の模擬（390 × 664、D-07 の手順、各 3 回、前後を交互に）

RSS は Playwright の WebKit の WebContent のうち、測る前から動いていたものを除いた最大（macOS では WebContent が XPC で起動され、測る node の子にならないため）。パンは 600px の縦の動きを 150px の wheel 4 つで送った（1 つの 600px は 120 の倍数で、ページの wheel の判定がズームとして読むため）。

| 範囲 | 版 | 開く | 範囲 | 1回目：パン | ズーム | 収める | 整えて収める | 並べ直す | 高さ | 2回目の後 | 3回目の後 | 最大（3回） | 最大の中央値 | 3回目÷1回目 | 描く要素（範囲／収める） |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 次 | 前 | 355 | 355 | 356 | 356 | 359 | 366 | 372 | 376 | 381 | 382 | 382・379・389 | **382** | 1.016 | 5345／5345 |
| 次 | 後 | 333 | 335 | 335 | 335 | 336 | 340 | 341 | 343 | 343 | 343 | 343・337・348 | **343** | 1.000 | 1042／1053 |
| 今 | 前 | 346 | 504 | 505 | 505 | 508 | 523 | 546 | 547 | 563 | 567 | 568・566・568 | **568** | 1.035 | 13267／13267 |
| 今 | 後 | 329 | 398 | 400 | 400 | 401 | 410 | 418 | 418 | 422 | 423 | 423・414・426 | **423** | 1.014 | 2508／2666 |
| 全体 | 前 | 354 | 619 | 885 | 885 | 891 | 917 | 973 | 973 | 914 | 954 | 1083・1077・1064 | **1077** | 0.968 | 32412／34330 |
| 全体 | 後 | 326 | 389 | 514 | 515 | 524 | 558 | 630 | 630 | 657 | 679 | 743・679・669 | **679** | 1.106 | 1728／2607 |

（各段の値は 3 回の中央値、MB。crash 0、`pageerror` 0、全 18 回。）

R-04 の判定：
- 範囲「次」343 ≤ 382 × 1.05、範囲「今」423 ≤ 568 × 1.05：**合格**。
- 範囲「全体」3回目÷1回目 1.106 ≤ 1.15：**合格**。
- 範囲「全体」の最大の中央値 679MB：450MB 以下でなく、直す前の範囲「今」の最大の中央値 568MB 以下でもない：**不合格**。

診断（各 1 回、範囲「全体」、後の wheel。D-07 の判定には使わない）：
| 変種 | 最大 | 開く → 範囲 → パンの後 |
|---|---|---|
| なし（上の表） | 679（中央値） | 326 → 389 → 514 |
| world を `display: none` | 559 | 308 → 494 → 495 |
| 本体（`.ax-body`）を `display: none` | 548 | 301 → 504 → 504 |
| 線と木の線を `display: none` | 649 | 320 → 433 → 548 |
| `Worker` を消す（routing をページで行う。iss-00693 の F-01 の道） | **435** | 280 → 346 → 350 |
| `Worker` を消し、world を `display: none` | 362 | 251 → 316 → 316 |

残りの大半は描く要素ではなく、routing の Worker（iss-00693 の前もっての routing と「整えて収める」の routing。Worker ごとに JS のヒープを持つ）による。範囲を「全体」にした後のパンの間（`schedulePrepare` の idle の時機）に 約 +125MB 増え、Worker がなければ増えない。

#### PC（Chromium、1440 × 900、R-01）

範囲「次」「今」「全体」ごとに、開く・拡大・縮小・パン（wheel）・収める・整えて収める・並べ直すの各段の後（計 21 段）、箱・枠・片付けの印・線の SVG の子孫・木の線の子孫・全体の要素の数と world の transform が、直す前と後ですべて同じ。`drawn.light` は後で false。スクリーンショット 21 枚のうち 18 枚はバイト列が同じ。3 枚（範囲「次」の拡大・縮小、範囲「今」の縮小の直後）は画素が違うが（254〜8907 画素）、並べて見ると同じで、倍率の変わった直後の文字の描画の差。`pageerror` 0。

### S-04 触れる端末の Worker（impl-screen、2026-11-30、コミット `0404084b6`、親 `b28ec662d`）

- `route_pool.js` に `idleMs` と `alive`（D-08）。`allgraph.js` は触れる端末で `createRoutePool({size: 1, idleMs: LIGHT_IDLE_MS})`（3000ms）、`schedulePrepare`・`prepare` は何もしない、`arrangeAudit().workersAlive`。PC は今のまま。
- T-10：`tests/unit/presentation/test_dashboard_allgraph_route_pool.py` に 5 ケース（偽の Worker に terminate の記録を足した）。実装の前に 4 failed を確かめた。T-11：`test_dashboard_allgraph_light_screen.py` に 2 ケース（偽の Worker と偽の requestIdleCallback を道具に足した）。`b28ec662d` の `allgraph.js` で 2 failed を確かめた。P3 の解釈どおり、`prepared` は false で、落ち着いた後に Worker への依頼が 0 であることを確かめる。
- `uv run pytest tests/unit/presentation/ -k "allgraph or graph_router or graph_js or move"`：316 passed。`make lint` 合格。

#### WebKit の iPhone 13 の模擬（D-07 の手順、各 3 回、3 つの版を交互に。道具は S-03 と同じ。生の数は `.workbench/implement/iss-00696/s03/raw2/`、`summary2.json`）

| 範囲 | 版 | 開く | 範囲 | 1回目：パン | ズーム | 収める | 整えて収める | 並べ直す | 高さ | 2回目の後 | 3回目の後 | 最大（3回） | 最大の中央値 | 3回目÷1回目 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 次 | 直す前 | 348 | 348 | 349 | 349 | 352 | 360 | 370 | 372 | 374 | 375 | 386・374・375 | **375** | 1.008 |
| 次 | S-03 | 327 | 329 | 330 | 330 | 330 | 337 | 337 | 341 | 341 | 341 | 342・337・341 | **341** | 1.000 |
| 次 | S-04 | 268 | 271 | 271 | 272 | 272 | 294 | 295 | 295 | 299 | 299 | 299・299・283 | **299** | 1.004 |
| 今 | 直す前 | 344 | 499 | 500 | 500 | 503 | 516 | 538 | 539 | 555 | 559 | 559・553・610 | **559** | 1.037 |
| 今 | S-03 | 326 | 395 | 397 | 397 | 398 | 409 | 416 | 416 | 421 | 421 | 423・406・421 | **421** | 1.012 |
| 今 | S-04 | 282 | 321 | 322 | 322 | 324 | 353 | 361 | 361 | 367 | 367 | 368・367・356 | **367** | 1.017 |
| 全体 | 直す前 | 352 | 630 | 888 | 888 | 893 | 925 | 1002 | 1002 | 1092 | 1031 | 1066・1386・1134 | **1134** | 1.029 |
| 全体 | S-03 | 324 | 391 | 532 | 532 | 540 | 563 | 626 | 626 | 653 | 670 | 675・647・670 | **670** | 1.064 |
| 全体 | S-04 | 279 | 347 | 351 | 351 | 358 | 424 | 448 | 448 | 478 | 500 | 537・500・483 | **500** | 1.100 |

crash 0、`pageerror` 0（27 回）。R-04 の判定（S-04）：範囲「次」「今」は合格（直す前の 1.05 倍以下）。範囲「全体」は、直す前の範囲「今」の最大の中央値 559MB 以下・3回目÷1回目 1.100 ≤ 1.15 は合格、**450MB 以下は不合格（500MB）**。範囲「全体」は「整えて収める」（+66）と「並べ直す」（+24）と繰り返し（+30・+22）で増える。

#### 押してから描き終わるまで（S-04、WebKit の模擬、`press.mjs`、範囲ごとに Worker が止まった後・止まる前 各 5 回）

各回の前に高さを変えて選び直させる。結果が同じ（`last.same`）・Worker を使わない（保った routing を使う）回もあるので、Worker を使った回（`last.worker` > 0）を分けて書く。wall は click から描き終わり（動きの終わり）まで、ms は `last.ms`。生の数は `raw2/press-s04-*.json`。

| 範囲 | 止まった後：Worker を使った回の wall（ms） | 止まる前：Worker を使った回の wall | 5 回全部の wall の中央値（止まった後／止まる前） | Worker の作り直し（作り始め→最初の答え、ms） |
|---|---|---|---|---|
| 次 | 590・542・494・560 | 474・480 | 542／41 | 31・36・216・253 |
| 今 | 1978・107・558・572 | 514・381 | 558／270 | 142・25・141・55・55 |
| 全体 | 6233・1188 | 7285 | 290／78 | 506・1069 |

（作り直しの時間は routing そのものの時間を含む。最初の Worker は答える前に止まったので数えない。）範囲「全体」の最初の押下は、前もっての準備がないので 7 つの routing を Worker 1 つで順に行い 6.2 秒（PC では前もって準備するので、押してすぐ描く）。`pageerror` 0。

### S-04 の続き：触れる端末の `ROUTES_MAX` を 2（コミット `31823da53`、親 `0404084b6`、2026-11-30 の仕様の変更 2）

- 理由：上の測定で範囲「全体」の最大が 500MB（450MB に届かない）。統括の判断で、触れる端末だけリポジトリごとに覚える routing の結果を 2 にして試し、合格の条件を「直す前の範囲『今』以下、520MB 以下、3回目÷1回目 1.15 以下」（450MB は目標）に変えた。
- 実装：`keepRoute()` の上限を `A.light ? ROUTES_MAX_LIGHT : ROUTES_MAX`（2 と 4）。古いものから捨てる規則は今のまま。
- テスト：`test_a_touch_device_keeps_two_routings_per_repository_and_a_pc_four`（iss-00693 R-03 の 2 つの手順をページの routing で、触れる端末と PC で）。arrange → rewrap → arrange の 2 回目の arrange は両方で routes が増えない。arrange → 範囲「全体」→ 範囲「次」→ arrange では、PC は最初の routing を使い回し（routes が増えない）、触れる端末は作り直す（routes が増える）。配置は両方で同じ。実装の前に触れる端末の側で失敗することを確かめた。
- `uv run pytest tests/unit/presentation/ -k "allgraph or graph_router or graph_js or move"`：317 passed。`make lint` 合格。

#### WebKit の iPhone 13 の模擬（D-07 の手順、各 3 回。生の数は `raw3/`、`summary3.json`。直す前と S-03 は上の表の数）

| 範囲 | 開く | 範囲 | 1回目：パン | ズーム | 収める | 整えて収める | 並べ直す | 高さ | 2回目の後 | 3回目の後 | 最大（3回） | 最大の中央値 | 3回目÷1回目 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 次 | 272 | 272 | 274 | 274 | 275 | 289 | 290 | 290 | 292 | 300 | 301・290・300 | **300** | 1.003 |
| 今 | 269 | 310 | 311 | 311 | 313 | 337 | 347 | 347 | 353 | 354 | 354・354・366 | **354** | 1.020 |
| 全体 | 267 | 358 | 361 | 361 | 369 | 424 | 450 | 450 | 476 | 491 | 478・504・491 | **491** | 1.091 |

crash 0、`pageerror` 0（9 回）。R-04 の判定（最後の HEAD）：
- 範囲「次」300 ≤ 375 × 1.05、範囲「今」354 ≤ 559 × 1.05：**合格**。
- 範囲「全体」491MB ≤ 直す前の範囲「今」559MB、≤ 520MB、3回目÷1回目 1.091 ≤ 1.15：**合格**。
- 目標の 450MB には届かない（491MB）。内訳：ページを開いた時点で 約 267MB（WebKit と SpecDock の画面そのもの）、範囲「全体」の読み込みと配置で +91、「整えて収める」で +55（Worker のヒープと routing の結果）、「並べ直す」で +26（ページでの routing）、繰り返しで +26・+15。描く要素は範囲「全体」でも 約 1700〜2600 で、残りは配置の計算（layout・routing・compose と、その保持）のヒープ。ROUTES_MAX を 2 にした差は、範囲「全体」で 500 → 491MB と揺れの内。

押してから描き終わるまで（最後の HEAD、`raw3/press-s04b-*.json`、Worker を使った回の wall、ms）：範囲「次」止まった後 668・525・526・543、止まる前 453・471・257。範囲「今」止まった後 1661・90・549・434、止まる前 503・391。範囲「全体」止まった後 6311・1159、止まる前 6076。Worker の作り直し 25〜1043ms。`pageerror` 0。

各 5 回の中央値（最後の HEAD、タスク担当が同じ `raw3/press-s04b-*.json` から出した。最終品質ゲートの P3 による）：

| 範囲 | 止まった後：5 回の wall／Worker を使った回の wall | 止まる前：5 回の wall／Worker を使った回の wall | Worker の作り直し（ms） |
|---|---|---|---|
| 次 | 526／534.5（4 回） | 257／453（3 回） | 35（5 回） |
| 今 | 434／491.5（4 回） | 273／447（2 回） | 67（5 回） |
| 全体 | 303／3735（2 回：6311・1159） | 77／6076（1 回） | 837.5（2 回：632・1043） |

Worker を使わない回は、保った routing を使うか、配置が同じ（`last.same`）回。

### 最後の HEAD `31823da53` の全体の確かめ（impl-screen、2026-11-30）

- `make lint`：ruff check・ruff format check・mypy 合格。
- `uv run pytest`（全体、Node v24.14.0）：4720 passed、7 skipped（35 分 46 秒、終了コード 0）。ログは worktree の `.workbench/implement/iss-00696/s04-pytest-full.log`。開始のコミットのベースライン 4686 passed・7 skipped から、この Issue のテストの分が増えた。
- 測定のために立てたサーバー（47862・47863・47864・47865）は止めた。

## Residual Risks / Follow-ups

- スマホ（触れる端末）の範囲「全体」で、Worker が止まった後の最初の「整えて収める」は、描き終わるまで 約 6.2 秒かかる（前もっての準備をしないので、7 つの routing を Worker 1 つで順に行う）。その間も画面は止まらず（パン・ズームはでき、ボタンは待ちの表示）、押した操作は捨てない（iss-00693 の R-08）。PC は前もって準備するので変わらない。
- 範囲「全体」のスマホのメモリーは 491MB（目標 450MB に届かない）。残りは配置の計算のヒープで、さらに減らすには layout・routing の保持（`MEASURES_MAX` など）や計算そのものの見直しが要る（別の Issue）。
- RSS の測定は Playwright の WebKit の模擬で、実機の iOS Safari では確かめていない（Mac に iOS シミュレーターの実行環境がない）。
