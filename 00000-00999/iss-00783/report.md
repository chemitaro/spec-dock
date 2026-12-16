---
種別: レポート（Issue）
ID: "iss-00783"
関連GitHub: ["#783"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

2026-12-16、iss-00783 の Phase A は仕様審査第1回で合格。対象は 0.9.19 の閲覧部分。六項目の判断シート、全14種の囲み、資料リンク、同梱 PlantUML の隔離描画、図ごとの原文復旧、題だけの旧記録を4手順・12試験にまとめた。A から独立し、推奨理由の直後を C（iss-00784）の回答操作に渡す。版更新、実装、製品試験、配布、マージ、work finish は未実施。

## Verification

- 外部 spec-dock 0.9.17、cue v0.17.1。active show と scope show で対象・親を確認。spec-dock scope check iss-00783 は checked=true、valid=true、仕様エラー・警告0。
- node tests/browser/explanation-check.mjs --file spec-dock/initiatives/00000-00999/iss-00783/explanation.html --cdn-from-package は VALIDATED。外向き通信を遮断、同梱部品で代替。1図成功、例外0、390px で scrollWidth=390。説明資料の検査であり製品の DOM 合格ではない。
- 非変更計測。Node 単独では window や SVG DOM が必要だったため、一時 loopback と専用 Chrome で同梱版を計測。行配列で sequence と component の SVG、誤記で診断 SVG。生成中に CSP が style-src-attr inline を拒否（正常2図で5件・2件）。詳細は D-04。Chrome 起動の require_escalated はホストの approval policy Never で拒否されたため、既に full access の通常実行を使用。CDP Browser.close と一時プロファイル削除。常駐 Dashboard、launchd、実在 todo に変更なし。
- chemitaro/iss-00783、HEAD と phase_a_base は 215e5cb7a70f16643d09f99b3d612aa3e6dd44fc。作業ツリー clean、git diff --name-status 215e5cb7a..HEAD は空。正本は自動保存。workbench はテンプレート8か所が候補に出たため、指定 worktree 直下に use-workbench の作成処理を使い ensure で対象を確認。

## レビュー記録

review-run 0.3.3、kind=spec。以下の審査記録の基点は `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00783/.workbench/spec-review/iss-00783`。正本は packet.json の実体パスで固定。カタログ cbb620d8702b09ef01f16f858cdc083b9f6afabc で10件一致。上位 D-10 は統括が A の公開契約更新を追記した版で、B の境界は不変。

| 担当 | 記録 | 結果 |
| --- | --- | --- |
| 主審 anthropic claude-opus-5-5 high | round-1.json | exit 0、P0/P1/P3 各0、P2 3 |
| 追加 openai gpt-6.3-astra high | secondary/round-1.json | exit 0、指摘0 |
| 追加 google gemini-web neon | gemini/failed-runs/rr-a116e88cdb404ec59a17bb97783e64d5-spec-r1-google-d6dc446998c34573bf275dfd9c8bb42c.json | exit 20、worktree_changed、未取得 |

通常2担当は自動フォールバックで subscription を使用。validate-review.py で両結果を再検証し、各 round-1.check.json と一致。対応記録は review-response.md。外部の判断シート規則は Epic D-11 の収録内容を提示。

Gemini は予約、専用 Beta 9224、doctor、Desktop Commander を確認。初回 preview は binding_mismatch で未送信。Gemini 用 packet の worktree を実体パスに合わせ、説明資料を除いた CUE 9件で preview。prompt、manifest、全コピー、canonical_head・git_blob・SHA-256 を照合し 6f25d2cf97392ae340580f4e3d7c936824b726c6176a28fb3d07075587b6f5fa を承認。回答後に invalid、recoverable=false。確認時の canonical HEAD は d63e0a8ae7746f80d712e6c0cb0789d35235f4a1 で、差分は iss-00782 と iss-00786 のみ。対象10件は再照合でも一致。未検証回答の指摘は0件、合格証拠には含めない。再送なし、予約解放済み。

### 固定した資料と結果

| ファイル | SHA-256 |
| --- | --- |
| packet.json | `5d99cc48ca86e6d5e65b3e14c2042de7c66804c7cab17327cc06f81c24ec2965` |
| gemini-packet.json | `1d31b214358f953a8ac4a4e8d468bc0bc1248c29a1f974c9b16d55bd5a2533b7` |
| round-1.json | `afc9c86123c539b2a8b9683942b85920336cd69c2bbe1a94fb52950d07b5f165` |
| secondary/round-1.json | `56b4641b61467d20f6560ae343782bd759f746ff53590e49fe9504353a76330b` |
| gemini/failed-runs/rr-a116e88cdb404ec59a17bb97783e64d5-spec-r1-google-d6dc446998c34573bf275dfd9c8bb42c.json | `49f97a37eb323ea3d48f40ab8da0396abba0c204cbc589d283a989c163a7a455` |
| iss-00783/explanation.html | `f1cd1e187fbde075d2ef267c8c574b62323f81182616152cf593c2b664fd9d6f` |
| init-00780/requirement.cue | `930b678381e84aac90ed0cfcfb96b077cb5fda2f7e626f36bd27379881f334cc` |
| init-00780/design.cue | `65cbdf189ab7208b5c8feae5ba107902924321cc12dab494fb75753107b21128` |
| init-00780/plan.cue | `5f58d71691d03901a4c184565ca5f303dff851075e4cf49d3133004264b32bd1` |
| epic-00781/requirement.cue | `377afe101f4c7b6f1bf72bb81bb8e1763ee9537c40b4b7d7bce222b1d03cc2c5` |
| epic-00781/design.cue | `72b1bd8822e5235bf49892baab494fd9e0c886d2059d38e399c6d078f7139545` |
| epic-00781/plan.cue | `c72dc1cf6d80e4618be339cbabcd7c4280796f58454b9e7e5dd3b802c59088a9` |
| iss-00783/requirement.cue | `d36e7caa00ede3321c0189d29650ad0f4e2d075aa4c39119635269326e9124f4` |
| iss-00783/design.cue | `bd3812472051882d4a95fc5a27160d43a5696b1b53302b4ce31499934ad901d2` |
| iss-00783/plan.cue | `0c5705f59b29c877f9e4bdb5466f6770a043334e84855a9f50f616ef9a4b401b` |

## Residual Risks / Follow-ups

- スマホ幅は t-5cwq の答え待ちで仮置き・未採用。統括が plan.mobile に従って反映する。
- 主審の P2 は、番号リストの途中に図や囲みを置いた場合の採番、前付け付き本文の扱い、通常 pytest・CI でブラウザがない場合の扱い。情報として記録し、審査対象は変更していない。実装時の I 完走証拠は同一 SHA で必要。

## Phase B 実装記録

基点 215e5cb7a70f16643d09f99b3d612aa3e6dd44fc clean、指定3件の SHA-256 一致。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。基点 make lint exit 0。全件は依頼により S-04 後の1回に限定。以下 U は uv run pytest tests/unit/infra tests/unit/application -k dashboard、I は uv run pytest tests/integration -k todo、L は make lint、C は spec-dock scope check iss-00783 --offline。C の snapshot stale は外部照会禁止のためで、仕様診断と区別。plan.cue は固定。

- S-01 059277d555e4542f21e43a955c59fba13a43a8be。uv run pytest -q tests/unit/application/test_dashboard_http.py -k todo_body は GET/HEAD 404 の2失敗から2合格。I の old は一覧に open 状態語なし、追加後合格。既存 postMessage 検査の失敗は固定初期化と専用 port の6行を明示照合して解消。U 397、I 2（CLI 追加・更新4通り、旧記録、A→B→A、dispose）、L、C 全て exit 0。Chrome の require_escalated は approval policy Never で拒否、既存 full access で実行。初期タブ試行の timeout は専用タブと mock keychain で解消。試行のうち1回は Node が150秒で timeout、試行プロセスの終了を確認。既定 Orca 連携要求は CDP で遮断し fixture でも無効化。
- S-02 4983b38261a7af231f9c8daf5e7f07a30dfff401。I の decision は見出し0、components は summary 欠落、materials は不許可候補もリンク、前付けは原文表示なしで各 exit 1。DOM 構築とリンク検査の追加後 U 397、I 5、L、C 全て exit 0。途中の CDP 破棄競合は高さの受信後に破棄、mypy は fixture の引数を明示。P2 は分断後の ol.start、前付けの文字表示、ブラウザなしの理由付き skip（合格に算入しない）で扱う。
- S-03 84e00faa25f7ca63f00a66f250f73213ebe59d79。I の diagrams は figure 0/6、絶対 URL import と xml:space 処理後に正常2図・失敗4図。narrow は表の scrollLeft 0 から修正。U 397、I 8、L、C 全て exit 0。CDP で Wasm instantiate 成功、生成時の拒否は同梱 plantuml.js の style-src-attr inline のみ。shot0.png と shot1.png で Alice→Bob と Client→Server の文字・線・矢印を目視。390 CSS px の採用要件を確認（Chrome の幅指定）。試験用モジュールと時計で XML・診断・遅延成功・例外・失敗 callback の前後を確認。
- S-04 f087486ca4caf8797a4659ab15c139e19e8e3e5c。I の untrusted で stroke:none・opacity 0・文字 fill:none を成功扱い、materials で www のみの文字を GFM が http に補完、missing で欠落時に描画成功の反例（各 exit 1）。可視属性と継承、元の URL、CSS の実効トークンを検査。CDP はキャッシュを無効化し、資料は別ポートの一時 HTTP で受信1回、Referer なし、opener null を確認。U 398、I 11（skip 0）、L、C 全て exit 0。I では実際の同梱部品と障害注入を分け、既存 v1 の human-minimal、agent-checklist、done-with-choice、偽通知、危険な SVG、JS、各 CSS、ページ、marked、viz-global、plantuml の欠落と無応答を検証。
- W は git archive 215e5cb7a70f16643d09f99b3d612aa3e6dd44fc からの基点と S-04 の provider に対し uv build --wheel --out-dir を別々の外部一時ディレクトリで実行、zipfile 比較まで exit 0。版は両方 0.9.17。圧縮 3,925,136 → 3,935,949 B（+10,813）、展開 14,376,643 → 14,405,046 B（+28,403）。差は views/todos.js、todos.css、todos/{body.js,body.css,frame.js}、dashboard_http.py と RECORD のみ。marked 18.0.14、PlantUML 1.2026.6 各1組。LICENSE を含む static-inventory と vendor manifest の該当7件の SHA-256 一致。初回の外部一時物の削除指定はホストが rm -f 禁止で実行前拒否、TemporaryDirectory に変更して自動削除。
- C への引継ぎは .td-decision 末尾のコメント todo-answer。tests/integration/test_dashboard_todo_body.py の decision と test_decision に見出し・番号の入力、tests/browser/todo-body.mjs に DOM 順の検査。書込経路・共通 shell・既存 API・静的 consumer に変更なし。390 CSS px は採用。実装担当による仕様変更なし、P3 指摘なし。

## 統括による変更（2026-12-16、本人の t-5cwq の答え）

本人が t-5cwq で iphone（出先で iPhone でも見えるようにする）を選んだ（CTO の status msg_221a78dec1fd）。スマホの幅の要件の「仮置き・未採用」を「採用」に直し、未決の問い（questions）から外した。要件・受け入れの中身は変えていないので、仕様の審査はやり直していない。plan.cue の mobile の戻し方は記録として残した。

## Phase B 最終検証

chemitaro/iss-00783、HEAD f087486ca4caf8797a4659ab15c139e19e8e3e5c。S-04 コミット後の UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest は1回、exit 0。6,632件中6,625件合格・7件 skip、4085.27秒。skip は test_help_completion_vnext.py、test_dashboard_todo_body.py は11件全て合格。ログは worktree の .workbench/implement/iss-00783/full.log と full.exit。git diff --check 215e5cb7a..HEAD は exit 0、作業ツリー clean。統括の iphone 採用反映後も spec-dock scope check iss-00783 --offline は exit 0、checked=true、valid=true。390 CSS px は Chrome で検証し、iPhone 実機では未検証。最終品質ゲート・PR は統括側に引き継ぐ。
