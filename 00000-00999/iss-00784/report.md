---
種別: レポート（Issue）
ID: "iss-00784"
関連GitHub: ["#784"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

## Outcome

2026-12-16 Phase A。0.9.19、standard。要件・設計・計画と説明資料を作成し、仕様審査に合格。実装、画面の実測、保存試験、製品の合格は後続。統括指定で work start なし。依存先完了後に開始する。

担当は決定5〜7と8の帯の操作。782 の save_answer に再検査を渡し、783 の隔離と789の表示を維持して実際の保存・回収を結合する。

## Verification

- 作業ツリー chemitaro/iss-00784、HEAD d33e3df9a5d702dce98a8765e96b5e3bec4a7376。git status clean、git diff --name-status d33e3df9a..HEAD は空。
- 当該 worktree の active show は CANONICAL_NOT_LINKED。リンクと launchd は変更せず、同一 clone の main を --project に指定し scope show と scope check --offline を実施。構造の保存値には stale 警告、文書検査は checked=true、valid=true、errors・warnings と参照漏れは0。説明資料は共有 DS の形を検査。見本は main の .workbench/coordinate/todo-ui/ を参照。
- review-run 0.4.1、kind=spec。現行 review-execution §1 の共通キューを使用、個別予約なし。主審 anthropic claude-opus-5-5 high、追加 openai gpt-6.3-astra high、並行追加 google gemini-web neon。課金経路は CLI に委任。

## レビュー記録

基点 `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00784/.workbench/spec-review/iss-00784`。第1回。各結果と同名の .check.json と .meta.json、対応記録 review-response.md は同じ基点以下。
 
- round-1.json　pass　P0 0 / P1 0 / P2 2 / P3 1
- secondary/round-1.json　pass　P0 0 / P1 0 / P2 1 / P3 1 

主審・GPT とも再検証 pass、P0/P1 なし。主審の確認外は390幅・一覧の写し、見本 HTML、789 の plan。画像比較・依存先との動作確認は後続。参考指摘の具体例は、見本の過去期限の相対表示と担当名に対し D-03 は絶対日時、記録主体は agent。Epic D-02 の回収 ID 条件は回答歴のある親に限定。ローカル保存先は Dashboard 稼働側。

Gemini は queue_timeout（共通キュー1800秒、gate done、run exit 20、未送信・再送なし）。preview の prompt、manifest、9件のコピー、canonical_head b5967d9013dd337db10a885ae2492de04c28bf4c、git_blob と SHA-256 を照合し a5a76152d3f34abd5988ea63e9c7d760245fc05401fb0dfcf5eea7c9e5a2df67 を承認。結果なし。

Gemini は9件の CUE に限定。explanation.html と owner-decision-01.md は通常審査のみ。見本自体は審査資料に同梱せず、仕様に根拠を記載。

### SHA-256

- `packet.json`　`9da5b44ecb8b0ced4dee301cb569811af1a625e0190af1e33245547227425e15`
- `gemini-packet.json`　`81fd214829dfde294f3731101eb9c7e265f2e9e740dc5d99d0a8f1045ca52041`
- `iss-00784/explanation.html`　`311468e82e208c6bc558c6799f6ca8f58c95abb05e3f5f0cf58e6caaf5c03cd2`
- `init-00780/discussions/owner-decision-01.md`　`ab0755e2ea9d7d25e18e1aeb23ece8e1357ae27a2bdc424cbeea10bd41db1bf0`
- `init-00780/requirement.cue`　`ba3e3a628e367480614d3ebf398025fc7d729b7cd93d84f8422c870e680ed1ae`
- `init-00780/design.cue`　`65cbdf189ab7208b5c8feae5ba107902924321cc12dab494fb75753107b21128`
- `init-00780/plan.cue`　`5f58d71691d03901a4c184565ca5f303dff851075e4cf49d3133004264b32bd1`
- `epic-00781/requirement.cue`　`29c6c3b333d737eb8b08e4004dfaa49b6f10f69c3e92c217db2b994e3dd35e31`
- `epic-00781/design.cue`　`72b1bd8822e5235bf49892baab494fd9e0c886d2059d38e399c6d078f7139545`
- `epic-00781/plan.cue`　`a9a1ab6f4e8813ff79f7ac14305314a1701bbc81843e92a591f46c85b1661a06`
- `iss-00784/requirement.cue`　`afb7ceb4950b6d24b4b576148e8335f8ad5b92b9c791f403371b660b4c81f220`
- `iss-00784/design.cue`　`550c5496307d095ba736bb79c4daf5a3b6082f4d648d5aec50e25f7ca10ba24d`
- `iss-00784/plan.cue`　`0796452072f3c5787138dedbab3bdf01a9f6256e9938f2f98798b75f0c61cb17`

## Residual Risks / Follow-ups

未決の本人判断なし。次は依存先の取込と実装。参考指摘は未修正。

- [P2] 採用見本と設計で回答後の表示が食い違い、どちらを優先するかが決まっていない
- [P2] 受入の基準にする見本の画像が版もハッシュもなく、Git の外にある
- [P3] Transfer-Encoding を拒否するときの応答ステータスが決まっていない
- [P2] 回収IDを必須とする条件が一般の履歴にも読める
- [P3] 遠隔利用時の保存先を「この PC」と説明している

### 参照した第1版の実体（main checkout、審査対象外）

/Volumes/990p2t/workspace/company-os/tools/spec-dock/.workbench/coordinate/todo-ui

- todo-ui-v1.html　1a25ba07ba70db0d6cf373b2df52fa543350ac92d2e0fbb19031d69365fb8cd1
- shots/answer-collected-1440x900.png　fee3feba61fb42f636bce204adff9ab25255df12e523a212de52443f1f2ad289
- shots/answer-collected-390.png　6d64b9314335b1906f4fb0e66a3da29bf5077111b23970ee0f68aff16a395361
- shots/answer-pending-1440x900.png　f80044230d21f13ca36a46dbfe55667d8966305c06f813a705e47b8dfed2de4a
- shots/answer-pending-390.png　ca0372c7da79b36c8d81a285719cdcb1bfa8e86283542b82ab95fc21b495ddbf
- shots/answer-typing-1440x900.png　4a18a35ff5d8dbfb21c6ea3328d33f6782d0edfa2a5e987576f3e9d442d2797c
- shots/answer-typing-390.png　9a10b1bd5858176b04438b990e2196d010fe0393a62f8a48f80d7cffc3146abf
- shots/detail-a-1440x900.png　1e6f0c5db56a52230ea42183694ef8541a64f09ce478755ef7d6ac9c46e849f0
- shots/detail-a-390-full.png　0afd93c1d44c0538b28f2baba3d6ceca94fff3b48b306c90d932d02df0b8ac63
- shots/detail-a-390.png　97b0992003318f551641d037cbf413f5510a648d35b21578a65f7f9b9342eb51
- shots/list-a-390-full.png　55b0412839488be9bb1fa9fd96624f8b21c40c4e4e1dd1b9eef9f01c9e59da4c

## Phase B 実装記録

2026-12-17、chemitaro/iss-00784、基点 2feb6eccd9709601fb5b66944ee791c9fad67b5f。親を含む9件の SHA-256 と active を照合。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。基点 make lint は0、uv run pytest tests/ は1（6760 passed、7 skipped、3 failed。allgraph の arrange_screen 2件、command_screen 1件）。ログ .workbench/implement/iss-00784/start.md。
以下 U、H、I は plan.cue の verification のコマンド。

- S-01 8d7e8f8544527f9c13c95a1cc86f2a797f0bf96d。uv run pytest -q tests/integration/test_todo_answer_http.py -x と同ファイル -k payload は重複 Host、空 query が405で失敗。検査後 H 0（2件）、U 0（414件）、make lint は書式と raw 文字列を直して 2→0。保存は未公開。
- S-02 2ec06cb1fbb1f4437e77528339a3151198b3859a。uv run pytest -q tests/integration/test_todo_answer_http.py -k save -x は405で失敗後1件成功。H 0（7件）、U 0（415件）、make lint 0。登録不読・重複・実験・排他中の非表示・衝突と公開前後の失敗を確認。公開済みの503は取り消さない。
- S-03 44257f86b1d88bd3a49d5bfbd7b7824558b78674。uv run pytest -q tests/integration/test_todo_answer_http.py -k 'browser and 390' で textarea 0件の Red。両幅で Green 後、I で大文字 ID、追加操作で IME と次の未回答の再読を修正。uv run pytest tests/integration -k 'next_unanswered or browser_answer' 0（3件）、U 0（415件）、I 0（24件）、make lint は引用符修正で2→0。ログ .workbench/implement/iss-00784/s03-{u,i,lint}.log（lint は修正前）。従来の操作なしの表明を親の回答操作1組に変更。外部通信の拒否は維持。
- S-04 21d9c99b31da559d4344abb6cb163b91410cd533。uv run pytest tests/integration/test_todo_answer_http.py -k handoff --tb=short は訂正欄なし（null）で失敗後、1件成功。-k 'snoozed or save' 0（2件）。-k browser は復旧中の iframe 再読による CDP 切断を再現し、同じ親・本文のとき iframe 自体を維持して2件成功。U 0（415件）、I 1→0（26件、H を含む。実 Chrome 使用）、make lint 0。ログ .workbench/implement/iss-00784/s04{,b}-{u,i,lint}.log。写しと通信・DOM・座標は同ディレクトリ shots/ の answer-{typing,pending,collected,reopened}-{1440,390}.{png,json}、detail-a-* など。見本と同じ CSS 幅、人工の題・選択肢・通知のため内容・行数は異なる。固定ヘッダー下で 390 の入力、1440 の sticky、400px 高の送信到達を実測。
- 同版の同時 POST 2件は成功1件と409。版付き回収と訂正、追記と完了の両順序、再回収後の古い回収 ID による完了・取消拒否を確認。草稿の再読失敗、応答消失、不正200、遅着、移動取消、IME と連打を検査。実在 todo は使わず、配布文書と CUE は変更なし。ファイル移動・改名なし。既存の本文の CSP・SVG 検査を維持。

### Phase B 最終実行（2026-12-18）

候補 21d9c99b31da559d4344abb6cb163b91410cd533。make lint は exit 0。uv run pytest tests/ は exit 1（6782件、6773 passed、7 skipped、2 failed、5813.36秒）。ログ .workbench/implement/iss-00784/final.log。基点で失敗した allgraph 3件は通過。今回の失敗は tests/integration/test_issue440_g3_git_boundary.py の test_inventory_git_failure_retains_native_output_and_stops_start[True]（GITHUB_UNAVAILABLE）と test_signalled_checkout_is_observed_without_claiming_failure_certainty[signal]（gh timed out）。同じ HEAD で uv run pytest に上記2件の完全な node ID と --tb=short を指定し exit 0（2 passed）。全体の成功は未確認。依頼どおり最終全実行は1回、範囲外の試験変更なし。

U は uv run pytest tests/unit/application tests/unit/infra -k 'dashboard or todo'、H は uv run pytest tests/integration -k todo_answer_http、I は uv run pytest tests/integration -k todo。ブラウザーは tests/browser/todo-body.mjs の専用 Chrome、CDP Browser.close。初回 require_escalated は approval policy Never で起動前に拒否、既に danger-full-access の実行環境で通常実行した。実機のソフトウェアキーボードは使わず、画面を縮めて検証。同版競合の同時実行は2本の HTTP 接続で検証し、実 Chrome の独立した2タブの同時クリックは未実施。レビュー、品質ゲート、PR、マージは統括へ。
