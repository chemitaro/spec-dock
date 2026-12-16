---
種別: レポート（Issue）
ID: "iss-00779"
関連GitHub: ["#779"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# 工程表の枠と達成の状況

## レビュー記録

2026-12-16、Phase A は第2回で合格。直接選択 iss-00779、親 epic-00751、init-00749。chemitaro/iss-00779 の基点・審査時 HEAD は d33e3df9a5d702dce98a8765e96b5e3bec4a7376。作業ツリーは clean、基点からの差分なし。spec-dock scope check iss-00779 は両回とも exit 0、エラー・警告・指摘なし（cue v0.17.1）。

- 第21回の4点を要件4件・設計4項・実装2手順・試験5件にした。基点ですでに独立の◇はない。API が子から親への完了辺を段に数え、画面が親の段に箱を置く。API を維持し、画面で末端が使う段に詰めて親の箱と枠を最後の列にそろえる。枠線は構造の図の状態印と同色。左の輪と数は直下の件数、札は summary.closing。第5版用起動は D-04。
- 実装・製品試験・撮影は未実施。版更新・公開・導入・第5版制作は別作業。未決の問いなし。

### 審査結果

場所は `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00779/.workbench/spec-review/iss-00779`。各結果と同名の .check.json と .meta.json に検証結果と実行条件を保存。第2回は通常2担当をそれぞれ同じセッションで再開した。

| 回 | 担当 | 結果の相対パス | 判定 | P0/P1/P2/P3 |
|---|---|---|---|---|
| 1 | Opus 5.5 high | round-1.json | fail 10 | 0/1/1/0 |
| 1 | GPT-6.3 Astra high | secondary/round-1.json | pass 0 | 0/0/0/0 |
| 1 | Gemini 4 Neon | 未取得 | queue_timeout 20 | — |
| 2 | Opus 5.5 high | round-2.json | pass 0 | 0/0/1/0 |
| 2 | GPT-6.3 Astra high | secondary/round-2.json | pass 0 | 0/0/0/0 |
| 2 | Gemini 4 Neon | 未取得 | queue_timeout 20 | — |

- 第1回の P1 は畳んだ親と最終子の接点の衝突。欄外でも線を描く根拠を review-response.md に記し、R-04・D-01・T-02・verification に、待ちと終了の2本を保ち再展開で実端に戻す条件を明記。第2回で解消。主審の両回の同一 P2 は記録のみ。総列数が基点の完全表示列数を下回る場合に限り、R-04 の「減らず」と T-05 の全列表示合格で文言に差がある。
- 依頼書の旧予約記述に対し、導入済み review-run 0.4.1 と指定の review-execution.md §1 に従い、各回とも通常審査と並行で共通 FIFO に登録。専用 Beta 9224、doctor、preview の全入力・写し・git_blob・ハッシュを照合後 approve-input。両回とも1800秒で queue gate は done / queue_timeout。未送信、回答なし、gemini/state.json の pending は null。再送なし。未取得時の規則により通常2担当で判定した。
- 第1回 canonical_head は 2e174cfe44ae002a3adc0f8159176821c8095c89、第2回は ca2d7bc5bacdbb9685362930f0e57a1f8b3305e6。照合記録は gemini/previews/30107798e4c1d60b633a5d897542c31f/manifest.json と gemini/previews/cac46839f370263ee932b82612298b3c/manifest.json。Gemini の対象は各回の CUE 3件のみ。決定原文・起こりは通常2担当だけに含め、説明資料・報告・見本実体は全 packet の対象外。

### 入力の SHA-256

合格時は packet-2.json。決定原文と起こりは両回同一。review-response.md は第2回の通常2担当に渡した時点の値。

| 対象 | SHA-256 |
|---|---|
| 第2回 owner-decision-21.md | `699102c7c1705526eb3c94a73b2523431865f687766aa05b14c1505f3f10b460` |
| 第2回 origin.md | `0e23d27d6a13697fcea37dd64efeb48f7e3054a7b61ecb666820547cd2b25cb9` |
| 第2回 requirement.cue | `6d65b681c4d396e86f02866407f9504479b23c051b45985909a1af75c6baff19` |
| 第2回 design.cue | `9a2a98835bce2858489fadfd0b5ba9384b228dac51d110b23ffa23e73bbdf640` |
| 第2回 plan.cue | `89fb41628c4df37854a00f3bd8bb10561dba12de81e4b62894096b1e909d6d91` |
| 第1回 requirement.cue | `796bb780596ef5ea44422158bd3b8fa271e82e255b5105b6b80c019b92ebd87a` |
| 第1回 design.cue | `5043c6eb5c32439a27954d4a9a3ede2a7dcc76908a08c354e058ffd7938b1c50` |
| 第1回 plan.cue | `2fe420cb8b46aef7820ac78fcb34089958f358d15ecedcde7adba0f025545f10` |
| explanation.html | `6d5c1fdf661af776c6f0eeca8f0593c58c37f3a0494b421c8b2a028c45f1b504` |
| packet.json | `867b6a12af1f650ffa13bbfe2123c029f8ccbba5db125c6488cb62e371ca2b76` |
| gemini-packet.json | `39f6aa1a7bce17a3331786ac2afbc9c7489472c90cf5ecfa42bba92b62464539` |
| packet-2.json | `21d111612b84c95040574300ccc5ec2e449abe39ee2c6371fbca05c5ee416373` |
| gemini-packet-2.json | `023dd9e3a4f72783e985efa6860123b826a2977b00df4761e44400bb83a83a2c` |
| review-response.md | `dc7177e41446c90d5e5c5c9b6b8a1d520f93fa5c0567b9bd6726d0f54630bab8` |

## Phase B 実装記録（2026-12-16）

担当 impl、gpt-6.3-astra high。direct selection を offline で確認。上記の合格時の CUE 3件の SHA-256 に一致し、仕様は変更していない。以下は UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。全 pytest は依頼に従い S-02 後に1回だけ実行。初回 Chrome の require_escalated は承認ポリシー never で実行前に拒否。元から danger-full-access のため追加権限なしでサンドボックス外の D-04 を実行した。一時プロファイル、MacAppCodeSignClone 無効、CDP Browser.close を使用。

### S-01 34074dc25ee17ffa0614c28f504a8ea2e8415c6a

- 変更は src/spec_dock/assets/dashboard/views/ の gantt.js、gantt/rows.js、gantt/selection.js と tests/browser/gantt.mjs・gantt.py、tests/js/dashboard_gantt.mjs、tests/unit/presentation/test_dashboard_gantt_view.py。範囲内の末端だけで表示列を作り、親のバー・枠・帯・代理を合わせた。計算段と並びは維持。
- uv run pytest -q tests/unit/presentation/test_dashboard_gantt_view.py は基点 1 passed。枠が1〜3・1〜2で失敗（exit 1）→両方1〜1で成功。後続の帯が1〜4で失敗（exit 1）→1〜2。未所属は計算段未定のため後続には所属を設けた。並列代理の試験は同列衝突になるため別の最終子を加え表内代理と線2本の検査を保ち、別例で欄外2対を検査。最終 1 passed、exit 0。make lint 基点・変更後とも成功、変更後 exit 0。
- D-04（plan.cue の wheel 作成・venv・pip install・python -m tests.browser.gantt）は基点 .workbench/gantt.lWjH0E、S-01 コミット直前 .workbench/gantt.YtzkpK とも exit 0。各 run.log に全3回の計測。colors #4 の枠1〜2→1〜1、#1・22 は1〜未定。#218 の実線58・破線59は展開→畳み→再展開で各1本、欄外0→2→0対。crowd #85 は表内代理1・欄外0。◇は前後0。band の親専用列2→0。537件で40→37列、幅2288→2144px。
- P2 は T-05 に従い完全表示列数が min(基点の23, 総番号列数) 以上かを検査し、総列数も記録。実測は37列中23列で R-04 と T-05 をともに満たし、例外は使っていない。

### S-02 fc4831083cb6fb18a875fc91121d9f53e54a61c6

- S-01 の7ファイルに加え src/spec_dock/assets/dashboard/views/gantt.css、tests/support/dashboard_gantt.py、tests/browser/README.md の計10ファイル。親の枠を状態色にし、未選択では完了した祖先を持つバーだけを一律 .45 にした。左列は直下の完了数／全件、13px の輪と summary.closing の札。表の内訳帯を廃止した。固定列は通常320px、最小216pxを選び、表に少なくとも48px残す。狭い親行では入出や人の数を行情報でも確認できる。API、構造の図、版、利用環境の導入状態は変更なし。
- uv run pytest -q tests/unit/presentation/test_dashboard_gantt_view.py は輪0個で失敗（exit 1）→1 passed（exit 0）。D-04 は .workbench/gantt.8NIL97 で init-00010 上辺の色不一致（exit 1）→状態色と薄さを実装し .workbench/gantt.jFecbe で成功。試験整備中の補正も実施。非公開の frame 参照を描画待ちに変更、折り畳んだ際のスクロール量の変化を位置ずれと誤判定しないよう横位置・幅・高さで比較、再取得後に新しい親を展開、構造の図の選択を Space で実行した。
- uv run pytest -q tests/unit/presentation tests/unit/infra tests/integration -k dashboard は 961 passed、1311 deselected、148.29秒、exit 0。make lint は ruff check・format・mypy 全合格、exit 0。D-04 はコミット直前 .workbench/gantt.NA9hzf と clean HEAD .workbench/gantt.SFjVCd で exit 0。最終の wheel SHA-256 は 5ca8012ac1675c7a439c06318efa295e5d8b1b8de39b1c375251d1e4c908b404。比較には単独実行した後者を使用。基点57枚、候補90枚の PNG と各 state.json の実行情報一致・errors 空を確認。
- T-03 は人工 progress の14親を全展開し、2階層×5状態×明暗20組を1440・390の両方で確認。構造の図と同じ番号の印の SVG と色、枠四辺の計算色と線幅、開閉・集約・選択と解除を照合。Initiative の上辺2px、Epic は1px。完了の入れ子・集約も .45、閉じ待ちだけの配下は1、選択時は1に戻り強調あり。T-04 は輪14・札2・表の内訳帯0、0/0・0/2・1/4・2/2・閉じ待ち1/2と完了1/2を確認。幅縮小・選択・範囲変更後も輪・分数・札の矩形の欠けと重なり0。再取得時の分数は Node でも照合。詳細表示で隠れた対象は「選択へ」で表示して撮影。
- 基点 colors の実測は .workbench/implement/iss-00779/base-colors.json。明の Epic 四辺は rgb(223,227,233)、Initiative の上辺は rgb(26,86,196)、暗は順に rgb(43,49,60)、rgb(126,170,255)。追加測定の初回は模擬印ファイル不足のため、同じ基点 wheel に印を用意し別出力先で再照合して一致。初回に基点 run.json の head が作業中の HEAD になったため、全57件の state.json で元の4項目を照合して復元した。元の PNG・state.json・run.log は不変。
- 候補の枠四辺と印の RGB は次表。各状態の計算色と矩形は progress-幅-テーマ.json。構造の図の colors の reference PNG は基点比で390明暗同一、1440の差分はツールバーのホバー位置だけ（明78×33、暗74×32、左上1334,124）。同じ progress を基点と候補の各 wheel に与え #21 を選択、明暗14親ずつの選択・印・色は .workbench/implement/iss-00779/graph-{base,final}.json の cmp で exit 0。

| 状態 | 明 | 暗 |
|---|---|---|
| ready | 36,87,197 | 111,157,255 |
| doing | 11,138,74 | 61,220,132 |
| blocked | 168,110,0 | 255,201,60 |
| unknown | 112,72,192 | 183,155,255 |
| done | 125,134,150 | 127,136,154 |

### T-05 基点と clean HEAD の比較

Apple M4、macOS 27.2.1 arm64、Python 3.11.10、Chrome 159.0.8154.108、明1440×900、倍率1、キャッシュ無効。全体537件・宣言626本、集約行54、全591行。未選択・左上で全展開時は完全32行（Scope 29）・23列、個別印6体と指揮5組では30行（Scope 27）・23列を維持。行高22px、列幅48px。scrollHeight はそれぞれ13024、13144pxで変化なし。両方とも scrollWidth は2288→2144px。独立◇0→0、末端のない番号列3→0、番号列40→37。P2 の例外適用なし。

下記は左から各3回の値、中央値と最大。over50 は50ms超のフレーム間隔数、他は ms。生データは .workbench/gantt.lWjH0E/run.log と .workbench/gantt.SFjVCd/run.log。

| 操作 | 基点3回 | 中央/最大 | 候補3回 | 中央/最大 |
|---|---|---|---|---|
| initial | 229.6, 241.7, 208.8 | 229.6/241.7 | 289.8, 207.2, 206.9 | 207.2/289.8 |
| all | 68.4, 66.4, 68.1 | 68.1/68.4 | 66.2, 115.3, 117.5 | 115.3/117.5 |
| expand | 82.2, 82.1, 80.4 | 82.1/82.2 | 87.1, 87.1, 85.4 | 87.1/87.1 |
| select | 90.3, 80.3, 79.7 | 80.3/90.3 | 103.9, 104.5, 103.4 | 103.9/104.5 |
| detail | 143.1, 145.4, 195.4 | 145.4/195.4 | 145.5, 192.6, 145.3 | 145.5/192.6 |
| replace | 75.6, 74.4, 76.3 | 75.6/76.3 | 83.8, 84.4, 83.3 | 83.8/84.4 |
| clear | 71, 72.7, 64 | 71/72.7 | 77.1, 72.6, 77.7 | 77.1/77.7 |
| vertical | 12.6, 12.3, 14.3 | 12.6/14.3 | 19.4, 10.8, 25.7 | 19.4/25.7 |
| horizontal | 11.8, 12, 14.7 | 12/14.7 | 17.1, 17.5, 13.7 | 17.1/17.5 |
| withNews | 188.8, 187.2, 187.8 | 187.8/188.8 | 216.5, 206.3, 207.4 | 207.4/216.5 |
| restore | 37.5, 37.4, 38.3 | 37.5/38.3 | 41.2, 42.6, 42.8 | 42.6/42.8 |
| collapse | 24, 24.5, 28.9 | 24.5/28.9 | 24.9, 18.5, 15.5 | 18.5/24.9 |
| now | 84.6, 84.8, 95.4 | 84.8/95.4 | 83.4, 83.3, 84.3 | 83.4/84.3 |
| next | 65.3, 66.7, 66.7 | 66.7/66.7 | 66.5, 66.7, 65.9 | 66.5/66.7 |
| returnAll | 118.3, 66.7, 68.1 | 68.1/118.3 | 66.5, 66.2, 67.5 | 66.5/67.5 |
| repeat | 99.8, 100, 98.5 | 99.8/100 | 150.2, 150.4, 149.9 | 150.2/150.4 |
| reexpand | 81.6, 79.2, 82.5 | 81.6/82.5 | 82.8, 82.3, 82.7 | 82.7/82.8 |
| over50 | 4, 3, 4 | 4/4 | 5, 6, 5 | 5/6 |
| longest | 116.7, 116.7, 116.7 | 116.7/116.7 | 133.4, 133.3, 133.4 | 133.4/133.4 |

全3回とも連続選択・置換・取消・縦横末尾・通知中の入力・復帰・範囲再切替から #59 選択に到達。最終43本すべて右出・上下入・曲がり1以下。入力の取りこぼしや停止、端点ずれは観測せず。瞬時とはいえず、通知中の入力では中央値207.4ms。全体への切替、選択、連続切替などは基点より遅く、50ms超の間隔も中央値4→5回。試作では全行の幅判定と選択の子孫照合を使っており、親行だけの幅判定と明示的な選択クラスに絞った。試作から最終で選択中央値110.7→103.9ms、通知中238.8→207.4ms。全体切替は最終3回でも66.2〜117.5msとばらつく。測定は各3回で要因の断定はできない。速度の同等性は主張しない。

### Phase B 終了

- clean HEAD fc4831083cb6fb18a875fc91121d9f53e54a61c6 で D-04 後に `UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest` を1回実行。testpaths は tests、6643件収集、6636 passed、7 skipped、3188.64秒、exit 0。ログは .workbench/implement/iss-00779/full.log。
- 同入力の全体で末端が使わない旧計算段は10・39・40。圧縮後は37列の全てに末端あり。実装の仕様差なし。中間レビューなし、main の取り込み、最終品質ゲート、push、PR、マージ、版更新、本人向け資料は実施していない。
