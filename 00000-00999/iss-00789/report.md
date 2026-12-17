---
種別: レポート（Issue）
ID: "iss-00789"
関連GitHub: ["#789"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

## Outcome

2026-12-16 Phase A。0.9.19、standard。要件・設計・計画と説明資料を作成し、仕様審査に合格。実装、画面の実測、保存試験、製品の合格は後続。統括指定で work start なし。依存先完了後に開始する。

担当は決定1〜4・9と8のページ、次の未回答、帯の取付位置。782（555f80f4f）・783（9b9e8c1e3）の両方で横断・個別が list_item の todo: dict(record) を返すため、行の推奨に API 拡張不要。

## Verification

- 作業ツリー chemitaro/iss-00784、HEAD d33e3df9a5d702dce98a8765e96b5e3bec4a7376。git status clean、git diff --name-status d33e3df9a..HEAD は空。
- 当該 worktree の active show は CANONICAL_NOT_LINKED。リンクと launchd は変更せず、同一 clone の main を --project に指定し scope show と scope check --offline を実施。構造の保存値には stale 警告、文書検査は checked=true、valid=true、errors・warnings と参照漏れは0。説明資料は共有 DS の形を検査。見本は main の .workbench/coordinate/todo-ui/ を参照。
- review-run 0.4.1、kind=spec。現行 review-execution §1 の共通キューを使用、個別予約なし。主審 anthropic claude-opus-5-5 high、追加 openai gpt-6.3-astra high、並行追加 google gemini-web neon。課金経路は CLI に委任。

## レビュー記録

基点 `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00784/.workbench/spec-review/iss-00789`。第1回。各結果と同名の .check.json と .meta.json、対応記録 review-response.md は同じ基点以下。
 
- round-1.json　pass　P0 0 / P1 0 / P2 2 / P3 1
- secondary/round-1.json　pass　P0 0 / P1 0 / P2 1 / P3 0 

主審・GPT とも再検証 pass、P0/P1 なし。主審は784の雛形段階で Epic と分担を確認。画像比較と実装受入は後続。Epic の割当表は統括の所管。pending の期限については784の D-03 も参照。

Gemini は queue_timeout（共通キュー1800秒、gate done、run exit 20、未送信・再送なし）。preview の prompt、manifest、9件のコピー、canonical_head 32387f4bc9a9c15e006c26d0cf550ffc0d330335、git_blob と SHA-256 を照合し e0428e33ad1b8409947cb37012e1bd36ef32d7d5445d5210902431c8e00686cc を承認。結果なし。

Gemini は9件の CUE に限定。explanation.html と owner-decision-01.md は通常審査のみ。見本自体は審査資料に同梱せず、仕様に根拠を記載。

### SHA-256

- `packet.json`　`e3c98f68fb17ffa1cf6971165aab5cbe70d764b7d769aac514b1b361afb511b3`
- `gemini-packet.json`　`6bbe007a5641a9c174493e6296028405be2b1bb8365fe80e856ddd6a7f010c05`
- `iss-00789/explanation.html`　`f2601f0409aeac6f1898b1dbfcd7bf3e0f3d67514cfca6f6bd945a2348a2935e`
- `init-00780/discussions/owner-decision-01.md`　`ab0755e2ea9d7d25e18e1aeb23ece8e1357ae27a2bdc424cbeea10bd41db1bf0`
- `init-00780/requirement.cue`　`ba3e3a628e367480614d3ebf398025fc7d729b7cd93d84f8422c870e680ed1ae`
- `init-00780/design.cue`　`65cbdf189ab7208b5c8feae5ba107902924321cc12dab494fb75753107b21128`
- `init-00780/plan.cue`　`5f58d71691d03901a4c184565ca5f303dff851075e4cf49d3133004264b32bd1`
- `epic-00781/requirement.cue`　`29c6c3b333d737eb8b08e4004dfaa49b6f10f69c3e92c217db2b994e3dd35e31`
- `epic-00781/design.cue`　`72b1bd8822e5235bf49892baab494fd9e0c886d2059d38e399c6d078f7139545`
- `epic-00781/plan.cue`　`a9a1ab6f4e8813ff79f7ac14305314a1701bbc81843e92a591f46c85b1661a06`
- `iss-00789/requirement.cue`　`09ac7d7482f4d3ba17651ffc9336e35bcc12d717814c4b9bce83423db4228e19`
- `iss-00789/design.cue`　`d029206457af39654e9743959653dfeb4d24ede54713967c6244ab4b831e5571`
- `iss-00789/plan.cue`　`e5db5e99a7a9311cec6f11575c87a4272638d2629a7cd9d95b2237244bc179a3`

## Residual Risks / Follow-ups

未決の本人判断なし。次は依存先の取込と実装。参考指摘は未修正。

- [P2] Epic 計画に iss-00789 がなく、C2 が3群の統合を 784 に割り当てたまま
- [P2] 受入の基準にする見本の写しが、正本の外の .workbench にしかない
- [P3] 未知・矛盾した状態の親を2段のどこに出すかが決まっていない
- [P2] 回収待ちの期限を既存表示に渡すと超過時間が残り時間になる

### 参照した第1版の実体（main checkout、審査対象外）

/Volumes/990p2t/workspace/company-os/tools/spec-dock/.workbench/coordinate/todo-ui

- todo-ui-v1.html　1a25ba07ba70db0d6cf373b2df52fa543350ac92d2e0fbb19031d69365fb8cd1
- shots/detail-a-1440x900.png　1e6f0c5db56a52230ea42183694ef8541a64f09ce478755ef7d6ac9c46e849f0
- shots/detail-a-390-full.png　0afd93c1d44c0538b28f2baba3d6ceca94fff3b48b306c90d932d02df0b8ac63
- shots/detail-a-390.png　97b0992003318f551641d037cbf413f5510a648d35b21578a65f7f9b9342eb51
- shots/detail-old-1440x900.png　9d9ea95c352a63da7c427cf7a115752737845766d0383c3205560f1b1d549c6b
- shots/detail-old-390.png　6f90c4ffa245f98b23c59fb08fba40567344e1127f7bfb29b4f1736aa932fc88
- shots/list-a-1440x900.png　90b10dfe5208fa99d1113a65b4e4400fd851df0edcc1fe3d00a9698c0dbd3585
- shots/list-a-390-full.png　55b0412839488be9bb1fa9fd96624f8b21c40c4e4e1dd1b9eef9f01c9e59da4c
- shots/list-a-390.png　1f91b8cf6c7edb8a322bca842140a1dd91c76f798b5283ebc37aeb500fab622c

## Phase B 実装 2026-12-17

chemitaro/iss-00789、基点 8fa924ce41fea3faaa64f200ae96da312c14591a clean、3件のハッシュ一致。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。U は uv run pytest tests/unit/application tests/unit/infra -k 'dashboard or todo'、I は uv run pytest tests/integration -k todo。ログ・写しは作業ツリーの .workbench/implement/iss-00789/{logs,shots}。基点 make lint 合格。全件は統括指定で最後の1回のみ。

- S-01　uv run pytest -q tests/unit/application/test_dashboard_todos.py -k decision_data は既存 GET で2件合格。uv run pytest -q tests/unit/infra/test_dashboard_todos_js.py -k turns は集計関数なしで1件失敗（exit 1）→ U 414件合格、make lint 合格（各 exit 0）。未確定の親は2段の外で警告し候補から除外。
- S-01 commit a978a20ef1ea2e9f3b16f6d1d78fc202fdae0498。
- S-02　uv run pytest -q tests/integration/test_dashboard_todo_body.py -k turn_list は帯が空で失敗（exit 1）→1件合格（exit 0）。fixture の期限と題の上限を修正。実 GET で回答・訂正・回収も検証。U は escape 検査1件失敗後に修正し414件、I 13件合格。make lint は import 順を修正後合格（各最終 exit 0）。list-a-{390,1440}.png と同名 JSON に DOM・通信・座標。件数6/2/4/3、24時間以内1、最長超過16時間、5 Scope、回収待ち2・対応中1。回収待ちは絶対時刻で期限を示し残り時間の誤表示を回避。ホストの approval policy never が require_escalated を拒否したため、既に danger-full-access の通常実行で隔離 Chrome を使用。
- S-02 commit 483e409349b1249c8a67513f678ee36126ab7f92。
- S-03　uv run pytest -q tests/integration/test_dashboard_todo_body.py -k 'decision or old_todo' 2件失敗（exit 1）→2件合格。U 414件、I 13件合格。時刻差の追加反例は uv run pytest -q tests/unit/infra/test_dashboard_todos_js.py -k groups_filters が「あと3時間」で失敗（exit 1）→1件合格。期限判定と時計が食い違えば絶対時刻を使用。I の 'decision or old_todo or turn_list' 3件と make lint 再合格（各成功 exit 0）。detail-a・detail-old・options の両幅を記録。推奨枠2px、通常1px、理由1件、選択済み別案・推奨なし・部分欠落を確認。番号の分断・前付けは既存 components で続き番号2と原文を確認し、隔離側は無変更。
- S-03 commit d65059c9703916f64dede60cd0643b470989ddd4。
- S-04　uv run pytest -q tests/integration/test_dashboard_todo_body.py -k next_unanswered は末尾の差込なしで1件失敗（exit 1）→1件合格。追加 -k 'next_unanswered or narrow_detail' は2件合格。U 414件、I 14件（Chrome、skip 0）、make lint 合格（各 exit 0）。横断同一ID、末尾から先頭、個別・直リンク、embed、repo/tag/kind/closed、回答差込両方、未確定・欠落・逆順・失敗復帰を照合。通信は既存 CDP 遮断とサーバー観測、両カタログの todos bytes 不変。next-390、long-{390,1440} も保存。

### 判断と引継ぎ

- D-03 の起点はビュー内。app.js が別 repo に location.assign で移動してメモリを破棄するため、横断から別文書に渡る瞬間だけ history.pushState と reload で許可済みフィルタを渡し、新しいビューの初期化で replaceState(null) して消す。Navigation API の state は実測で遷移後 null だった。任意の戻り URL、Web Storage、共通 JS/CSS・HTTP の変更なし。直接開くと個別。再読込前に新文書の初期化が失敗すれば履歴にフィルタが残り得る。
- 見本8枚の SHA-256 は Phase A と一致。実測は使い捨てのデータで、見本と同じ指定箇所を比較。幅ごとの配置と色・枠・折返しを確認、文面・データ・共通ヘッダー・回答側は異なる。見本の外部保管と Epic の割当表は統括所管のまま。ブラウザーなしの skip は合格根拠にしていない。担当は決定1〜4・9と8のページ、次の未回答、帯の取付位置。回答処理と帯の中身は784。dogfood への静的更新なし。

### Phase B 完了

S-04 commit / HEAD 7517d881b136c4e00b76155c91db91e13136f5f2、作業ツリー clean。基点からの git diff --check は exit 0。変更は src/spec_dock/assets/dashboard/views/{todos.js,todos.css,todos/logic.js}、tests/browser/todo-body.mjs、tests/integration/test_dashboard_todo_body.py、tests/unit/{application/test_dashboard_todos.py,infra/test_dashboard_todos_js.py}。仕様3件は不変。

同じ HEAD で TODO_SHOTS を上記 shots の絶対パスに設定し、uv run pytest tests/ を1回実行。6753 passed、7 skipped、4824.75秒、exit 0。skip は tests/cli_runtime/test_help_completion_vnext.py、実 Chrome の todo は14件全て合格。logs/full、logs/full-exit、logs/full-head と shots/ を保持。Phase C ゲートと公開は統括担当。
