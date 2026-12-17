---
種別: レポート（Issue）
ID: "iss-00814"
関連GitHub: ["#814"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

2026-12-17 Phase A のみ完了。iss-00813・00814 を組で仕様審査し第2回で合格。基点 8fa924ce41fea3faaa64f200ae96da312c14591a、chemitaro/iss-00813。811未完のため統括指定で work start なし。main checkout を --project に指定し scope show で親 epic-00809、init-00749 と位置を確認。台帳なしの扱いは統括回答 msg_f5a5c96aa9b2（CTO item 119）。実装・版更新・Git操作による保存・同期操作なし。

811の後、814で表示範囲の帯と全件の円を作り、813でその上の点と812の対象ペアの曲線を描く。API追加不要。実装は各計画2手順を1人で担当。本人の点の色変更を優先し、具体値は第9版の確認後。

## Verification

両Issueの spec-dock scope check は修正前後とも exit 0、errors・warnings・findings 全て空。CUE v0.17.1。作業ツリー clean、基点からHEADの名前差分なし。実装試験は未実施。

## レビュー記録

審査ディレクトリは `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00813/.workbench/spec-review/iss-00813-814`。以下の相対パスはここを起点とする。review-run 0.5.0 の spec。通常2系統とも設定による subscription への自動切替、各回の validate-review.py で valid=true。

| 回 | 主審 Claude Opus 5.5 high | 追加 GPT-6.3 Astra high |
|---|---|---|
| 1 | round-1.json 合格 P2 1件 | secondary/round-1.json 不合格 P1 2件、P2 1件 |
| 2 | round-2.json 合格 指摘なし | secondary/round-2.json 合格 P2 1件 |

同名の .check.json と .meta.json、判断は review-response.md。第1回の親関係と同列の線を統括回答 msg_a77d2c593062 に沿い814 D-01/T-03、813 D-04/T-04で修正。第2回は両者とも P0/P1 なし、P3 なし。主審とGPTは決定文2件・説明2件を含む10件。外部の見本・Orca原本は担当が照合し審査には添付せず。

Gemini 4 Neon は両回とも未取得。現行 review-execution.md §1 に従い手動の別予約を置かず queue register / gate を使用。送付可能なCUE 6件に限定し、discussions、説明HTML、reportは除外。各回 preview の canonical_head、git_blob、SHA-256、全コピーと依頼文を照合後に承認。共通キュー待機後、両回 stale_preview で送信前停止（exit 20、gate done/stale、gemini/state.json の pending なし）。回答なし、同一入力の再送なし。

### 第1回の固定値（SHA-256）

Gemini の確認記録 `gemini/previews/5a59bb92d02d3bd86515dcaad9a8967b/manifest.json`。

- packet.json `ba233cf3ad1d921c109a3b64198ecb43df2ba92893591f84f88776ef09a5d3f0`
- init-00749/discussions/owner-answers-22.md `e645373b818dcf947aef14d6c03806bf56ccdd8f0fc397f206ddf6fb03ce4c22`
- init-00749/discussions/owner-decision-23.md `25686cbbff243e4ed81dc6c6fac5d3601979afdf158b10ad4d96eacc6ae1ef6d`
- iss-00813/explanation.html `52584c0b3a7d0897080f6eb9c38e93053a1020645a5b97563ab13cc93f1e58d0`
- iss-00814/explanation.html `dcbb6f17bc659423dabcf4ca709e7f0ece9574ee8ce2a0486b90160904defd8d`
- iss-00814/requirement.cue `9dbf3ed0b1433e0766297c94f133cf9e7cbfbe372c42b7496490df7186f2a6af`
- iss-00814/design.cue `52364fa98e915e08bc0921afa6237bfd9dc33af9b96fcc5282d9502b79238304`
- iss-00814/plan.cue `c7f53292e24e569e870fa4e1c3767fbf85e1acf29d950004bf92bea98daf33b7`
- iss-00813/requirement.cue `03a23342928492feb84a6a83508367fa9f8204ee35ed2c73d288ec8bd3c4d604`
- iss-00813/design.cue `1408181b79678b30e4c2c4303a00d75bf997baaa252ca30794d5f7ac1f4ccb38`
- iss-00813/plan.cue `2a916d12375d9a5a28b377004806657e9cae0801811c0d3ebb34cbb83031ce87`
- gemini-packet.json `192fb5e0f1b383b829f95358c2104be30e20b0b5933ecc361ae3448b6901f394`

### 第2回の固定値（SHA-256）

Gemini の確認記録 `gemini/previews/122f9a72854667c2e437ddff128a8e1b/manifest.json`。

- packet-2.json `e3627f157f3953601a4f6dc4153e213cb0cbadf18e9770fdfe3d252ef0280541`
- init-00749/discussions/owner-answers-22.md `e645373b818dcf947aef14d6c03806bf56ccdd8f0fc397f206ddf6fb03ce4c22`
- init-00749/discussions/owner-decision-23.md `25686cbbff243e4ed81dc6c6fac5d3601979afdf158b10ad4d96eacc6ae1ef6d`
- iss-00813/explanation.html `52584c0b3a7d0897080f6eb9c38e93053a1020645a5b97563ab13cc93f1e58d0`
- iss-00814/explanation.html `dcbb6f17bc659423dabcf4ca709e7f0ece9574ee8ce2a0486b90160904defd8d`
- iss-00814/requirement.cue `9dbf3ed0b1433e0766297c94f133cf9e7cbfbe372c42b7496490df7186f2a6af`
- iss-00814/design.cue `f7d461a6dff04d2731295c0409933d722dc74c24382e318e8ca3769fff9c956f`
- iss-00814/plan.cue `550bdb3b0dcb0266b5fd3137b555354891748c731874d8f0a8d72c2b526a6626`
- iss-00813/requirement.cue `03a23342928492feb84a6a83508367fa9f8204ee35ed2c73d288ec8bd3c4d604`
- iss-00813/design.cue `478c5abe5d6fe14a4e2270f932311de247e29fb6d5aa27e8cdf224675ae1c319`
- iss-00813/plan.cue `9e5e9c3c79a1141797b5580bbe90fe67b34d4529e76021a4b53c9b189fe7ad30`
- gemini-packet-2.json `568dd58f1222dbc8a6bbe53428fae51b2149730c5a8123bdf56ddb5436345132`

## Residual Risks / Follow-ups

813の点の色は第9版の本人確認と原本の照合が実装条件。GPTのP2は旧凡例の説明が計画の検査対象に含まれていない点で、情報として引き継ぐ。実ブラウザーでの人工例の検証、最終品質ゲート、PR、統合は後続担当。

## Phase B 実装記録

基点 chemitaro/iss-00814、c3aa33a098df1ed450f3fc6c41183b95ac5971ac、clean。active show、scope show で親と位置を確認。第2回の3点の SHA-256 と impl の gpt-6.3-astra medium が一致。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。起動前に .workbench/guard の launchctl・systemctl・loginctl の代替と PATH 先頭を確認。初回 require_escalated はホストの approval policy Never で実行前拒否。danger-full-access のサンドボックス外で実施。Chrome の MacAppCodeSignClone 無効化と CDP Browser.close は既存ハーネスを使用。

- 基点 make lint exit 0、uv run pytest tests/ exit 0（6757 passed、7 skipped）、wheel exit 0（.workbench/gantt.CVtOLz）。.workbench/implement/iss-00814/start.md にログ位置。
- 以下の「対象」は uv run pytest tests/unit/presentation/test_dashboard_gantt_view.py tests/integration/test_dashboard_gantt.py、「単体」はその第1ファイルのみ。「wheel」は plan.cue の set -eu からの4コマンドを .workbench/wheel.sh で実行。毎回 mktemp -d、uv build --wheel、uv venv --python 3.11、uv pip install で wheel・pytest・playwright を入れ、その環境の python -m tests.browser.gantt を実行。各出力先に PNG・状態・計測 JSON。

### S-01

直下の completed から全範囲の配下 Issue の done に変更。#10 は0/2→2/2。#41 は取りやめと理由不明の終了も state=done なので1/4→3/4。13pxの単色輪を12pxの実比の円に変更。列分布は表示範囲の葉の段で集約。開閉時は同じ集計を再利用。末列の操作を保つため指揮線の計測先変更もこの手順に含めた。

- 対象 exit 1（#10）、単体 exit 1（#41の観測を照合し期待値を訂正）→0。異常な全件の受理で単体 exit 1→0。輪の寸法で単体 exit 1→0。96/1/1/1/1、親異常、範囲外と空の追加後も単体 exit 0。
- wheel exit 1（旧1/4）、exit 1（固定列に隠れた追跡端点）。末列の scroll-margin を修正。対象22件 exit 0、wheel exit 0（.workbench/gantt.jgsjak、s1-check-{uv,sh}.log）。明暗・1440/390、透明枠、帯の内高14px・混色72%、円、実端・代理、模擬通知、537件を検証。

S-01 コミット 03562e4fdaaf7fc11d512228b229e4bfcec06b58。

### S-02

コミット 3a80f293549e3668e11419440306269c2601c51c。固定列上限を440pxに変更。狭幅と手動縮小時は分数と札などを省き、読み上げと説明に残す。ポインターは帯上の段を記憶、キーは末列。凡例も変更。813は data-row・owners・各ノードの col・axis.center、.gt-band の上辺を利用できる。依存の .gt-end、.gt-anchor と専用操作は維持。

- 単体 exit 1（可変幅の第2列を押して第4列）→0。対象22件 exit 0。wheel exit 1（旧既定320px）。追加ブラウザー試験で初期描画待ち、詳細内のフォーカス、タッチ時の専用ボタンと固定見出し、描画をまたいだ矩形取得を順に修正（s2-check-sh.log、s2-wheel2〜6.log 各 exit 1）。折り畳み中は第1列を押し、末列は展開して配置ボタンを子行に移してから押す。390×844 の tap と1440×900の click、Enter、Space、名前で詳細、Esc 後のフォーカスを検査。s2-wheel7.log exit 0。
- 3等分の累積が14.001pxになる反例で単体 exit 1→0。空列の前後補完と縁幅の検査を加え、単体 exit 1→0。SVGの縁は Initiative 1.5px、Epic 1px。内部14px。3件の人工例で残っていた focus の参照を除去（対象 exit 1→0）。終了と取りやめを含む2/3、実HTTPの#41で全体4件からこれから1件、円は3/4不変を確認。
- 最終の対象22件 exit 0、wheel exit 0（.workbench/s2-final2-{uv,sh}.log、.workbench/gantt.GPZglw）。band-{1440,390}-{light,dark}.png、progress-*.json、density.json、large-*.json ほか。明暗・5状態18%・固定列440/216・行22・列48・幅可変・代理位置・開閉・詳細・実辺数が合格。既定幅は残り幅で完全表示できる全列を確認し、旧23列の比較は手動312pxで維持。画面例外・検査対象のはみ出し・増高なし。HTTPの試験ログにはページ遷移時のサーバー側 BrokenPipeError がある。画面側の検査は合格。
- make lint exit 0（.workbench/final-lint.log）。CUE、配布文書、dogfood、APIは変更なし。改名・移動なし。iss-00812 との統合時は gantt.css、gantt.js、gantt/commands.js とブラウザー試験を再照合する。Phase C、PR、マージは統括担当。
- 最終 HEAD 3a80f293549e3668e11419440306269c2601c51c で uv run pytest tests/ exit 0、6757 passed、7 skipped、7787.64秒（.workbench/final-pytest.log）。基点と同数。手順ごとの wheel は各コミット直前の変更内容を配布して確認した。最終 SHA での品質ゲートは別途実施。
