---
種別: レポート（Issue）
ID: "iss-00813"
関連GitHub: ["#813"]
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

## Phase B 実装（2026-12-18）

基点 3a3e748d7c0bd8d2eca0ac9c939ae5705f1dc2ce、PR #831 取り込み済み。active、作業場所、契約3件の第2回 SHA-256、impl のモデル・推論一致。旧基点では統括判断で未着手。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。各 wheel は plan.cue の mktemp → uv build --wheel → uv venv --python 3.11 → uv pip install（wheel pytest playwright）→ env/bin/python -m tests.browser.gantt の順。依頼書どおり通常呼び出し。隔離 HOME、人工 HTTP・模擬通知、CDP 終了。ログは .workbench/implement/iss-00813/。基点は下記対象25件・wheel（.workbench/gantt.wUyWDf）とも exit 0（start.md）。lint・全件は依頼書指定により最後に1回。

### S-01

- 814と重なる rows.js では軸と元ノード参照、左欄と点の入れ物、gantt.css は固定行と詳細、gantt.js は操作と通知、commands.js はトレイ撤去に伴う測定先のみ変更。814の帯の集計は維持。旧試験の「展開で印を出して行高を増やす」「同じ帯の線を省く」を常設印・点・固定高に変更。共通パネルの実所属は別に確認。
- uv run pytest tests/unit/presentation/test_dashboard_gantt_view.py -q は点0/6、一覧0/1、先行4/2を順次確認（各 exit 1 → 0）。外部の終了は lifecycle=closed。部品例外と復帰の追加後も1件合格。uv run pytest tests/unit/presentation/test_dashboard_gantt_view.py tests/integration/test_dashboard_gantt.py は25件 exit 0（f1.log）。ruff check はテストの辞書生成を修正、format --check 合格。
- 初回 wheel は390pxにもPCの+4を期待して exit 1、実測+6に合わせて幅別に検査。再試験 .workbench/gantt.bwj9Sr exit 0（s1b.log）。staff-1440.png / staff-390.png、commands-*.json、density.json 等。11体のID、4+1、12体の密集、詳細と復帰、範囲と再接続を確認。537 Scope、591行の本体13002px、印6、画面例外なし。

S-01 コミット bf0241dee4080fbce08c9bf7e9a559b341ac16b3。作者 chemitaro、親 3a3e748d7。

### S-02

- discussions/origin.md の本人承認 t-2csh all-a、第9版、orca-web 730dc8c の web/embed/agent-marks-view.js・agent-marks.js・agent-marks.css を照合。左は部品既定、点は working（監視含む）・blocked・waiting・done・sleeping・unknown に順に --sd-doing・blocked・ready・done・track・unknown を対応。明暗の地と文字の1pxずつ。凡例の依存線も本体の灰色と一致。
- uv run pytest tests/unit/presentation/test_dashboard_gantt_view.py -q で凡例0/6と制御点の負値（-1.8、-8.8）を別々に確認し、各 exit 1 → 0。ID順で同列の曲線を分離。812の所属による絞り込みと代替端点は維持。通常詳細で一覧がパネルの下に隠れないようレイアウトを調整。root の幅変更を監視。
- uv run pytest tests/unit/presentation/test_dashboard_gantt_view.py tests/integration/test_dashboard_gantt.py は25件 exit 0（f2.log）。wheel は .workbench/gantt.GwCw8B、SHA-256 7df8215ebef84eb6f2e794e0e428db8cd308bff28c1b71452a752a7bda5349c3、exit 0（s2.log）。各手順ともコミット前の作業ファイルと wheel 内の JS/CSS をバイト照合。run.json の head は手順の親を指す。
- palette-{1440,390}-{light,dark}.json と PNG で6色と監視、経過と状態語を照合。入力待ちは rgb(36,87,197) / rgb(111,157,255)。縁は #ffffff / #111318、輪は #1c2230 / #e6e9ef。模擬部品は実ロゴの代わりに種類の文字を使用。vertical-*.png は同列2本の両端1px未満、内点が左右に分離。commands-*.json は初期0、58選択2、4選択3、閉じても3、切断中は前回1、復帰後3。実HTTPの依存と選択、キーボード・タッチ、幅変更、スクロール、履歴、例外なしを確認。make lint exit 0（lint.log、ruff check・format・mypy）。

S-02 コミット af2ae7785a73d4d399dee09109d281c96d3b72c5。作者 chemitaro、親 bf0241dee。配布文書、metadata、CUE、共通の画面は変更なし。移動・改名による参照変更なし。

全件 uv run pytest tests/ は Orca 再起動で中断（full.log、6815件収集、12%、PID 57117 消失、終了値なし）。再開時に旧プロセスとログの書き手がいないこと、配布 JS/CSS が合格済みの wheel と一致することを確認。対象25件・lint・wheelは再送せず、未完の全件試験のみ復旧（full-recovery.log、full-recovery.exit）。試験開始後の Git 操作は検証対象と同じ内容のコミット。

### 全件試験と修正

- 復旧した `uv run pytest tests/` は exit 1、6815件中6807合格・7スキップ・1失敗（5351.67秒）。失敗は tests/unit/infra/test_dashboard_orca_views_js.py の test_slot_styles_stay_shared_and_leave_the_marks_to_orca_web。gantt.css の .orca-mark-time を隠す指定が既存の部品の境界に違反した。
- b1fd959e9db3b2bd0010445f2c8b08ccee037e67 で既存検査を保ち、左の印に渡す写しだけ elapsedFrom を null に変更して CSS 指定を削除。自動生成された件名の「有効化」は詳細欄に限り、左では非表示を維持する。元の観測・詳細・順序には影響なし。
- `uv run pytest tests/unit/infra/test_dashboard_orca_views_js.py tests/unit/presentation/test_dashboard_gantt_view.py tests/integration/test_dashboard_gantt.py` は46件合格、exit 0（fix.log）。修正版の plan.cue wheel も exit 0（fix-wheel.log、.workbench/gantt.Xibv8x、SHA-256 61c5cb2256ac18a57cf7444b2c469a706aec34a7400aba8975dfd2382a758e32）。左欄で時間がなく詳細に3m、明暗と2幅で確認。loopback HTTP の応答書き込みで BrokenPipeError が1件記録された。ブラウザー側の画面例外なし。git diff --check 3a3e748d7..HEAD は exit 0、clean。
- 依頼書の全件1回の指定に従い、修正後は対象試験とwheelのみ再確認。最終SHAでの全件合格は未確認。仕様変更なし。最終品質ゲート・レビュー・PR・マージは統括。
