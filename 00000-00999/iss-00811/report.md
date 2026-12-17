---
種別: レポート（Issue）
ID: "iss-00811"
関連GitHub: ["#811"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

2026-12-17 Phase A は **spec-review 第1回合格**。基点と審査 SHA は `e0e8c16e312ed89c5efdaa1ea2cf3b62286b2eb7`。実装、実ブラウザー受け入れ、最終品質ゲートは未実施。担当1人、工程表と両図の2手順を計画した。

### 固定資料

審査記録の基準ディレクトリは `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00811/.workbench/spec-review/iss-00811`。各 packet は出力先だけを分け、同じ CUE 3件を固定した。説明 HTML は別途検査し、審査対象に含めていない。

| ファイル | SHA-256 |
|---|---|
| `requirement.cue` | `6f6b1593f35acf925ab160c5951fe21fd1f65eed1177df2b7f139ff4f5e17449` |
| `design.cue` | `bbc06d355ec7cf2a70f78bcee75c5760b99f243417e658c360624f4a4871ad62` |
| `plan.cue` | `eebbbe4c373f41972674270b4e8c37d746aa44679879d0fb5a63cb3122459b3d` |
| `explanation.html` | `40e6f9fb1d950cb434d502f2655719c15ffee9f51c5c3e61c84611b72cb967fb` |
| `packet.json` | `f03456f53c35893f550e4012d7699d264ba7502bcc6786d5a13ad8258d2a6c4b` |
| `secondary/packet.json` | `ed39d5e464576cb5e064766e8992089f182b8badc2afc027629c4ac7ac33c9b0` |
| `gemini-packet.json` | `3c8761dbcb809e17e7ac0c82d6e3d383d2991f1699bdb1a983bfb038de62d3ab` |

### 判定と申し送り

- 主審 anthropic claude-opus-5-5 high は `round-1.json`、追加 openai gpt-6.3-astra high は `secondary/round-1.json`。review-run 0.5.0 が両者を subscription に自動切替し、ともに exit 0。各 .meta.json と latest.meta.json が一致し、validate-review.py の再検査も pass。P0・P1 はともに0。
- 主審 P3 が1件。工程表で展開した .gt-tray 内の個別印を背景と見なす余地がある。追加 P2 が1件。初回描画で .gt-info の高さが変わると、同じ座標での高速連打を locator の再取得では検出できない場合がある。記録のみで仕様は変更していない。
- 主審が直接確認できなかった本人回答5・6は、仕様担当が init-00749/discussions/owner-answers-22.md 59–64行と統括連絡 msg_8d47b35c5543 で確認した。空マス再押下は両軸を保ち、iPhone も2段階、横断は複数リポジトリ。実機の合格は主張しない。回答2の黄色い線の変更は統括合意で 812・813 に渡す。811 の未決事項なし。
- Gemini 4 Neon は未取得。共通 FIFO で登録し、専用 Chrome Beta・ログイン・Neon・Desktop Commander、preview の prompt・manifest、全コピーと canonical_head `6d4f6367b9f2461a2d676fa59f0518571db6a293` の blob・SHA-256 を確認。説明、報告、discussions は送付対象外。承認送信1回、試行は sent / STALLED、queue gate は stalled。review-run の run と recover 各1回は exit 20、worktree_changed、sent unknown、late=true、follow_up=[]。共有カタログの HEAD は進んだが対象3件の blob とハッシュ、作業ブランチと HEAD、clean の digest は同一。原因は断定しない。
- 再送なし。照合可能な回答なし。回収状態は `gemini/state.json`（recoverable=true）、記録は `gemini/failed-runs/` の `rr-d80010e8800440c9b222784058519006-spec-r1-google-*.json` 2件と `review-response.md`。統括に引き継ぐ。後着時は同じ系列の recover のみ、重大指摘は別途報告する。
- spec-dock scope check iss-00811 は valid、errors=0、warnings=0。Git status clean、基点から HEAD の変更なし。ソース・試験・版・GitHub の変更なし。

## Phase B 実装記録

基点 e0e8c16e312ed89c5efdaa1ea2cf3b62286b2eb7、clean、3件の SHA-256 と担当設定を照合。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。wheel は毎回 plan.cue の mktemp、uv build、uv venv、uv pip install、python -m tests.browser.gantt を実行。初回 require_escalated は approval policy never で起動前に拒否され、すでに danger-full-access の環境で実行。隔離 HOME、人工データ、port=0、Chrome の複製抑止と CDP Browser.close を使用。390px はエミュレーション。各 .workbench/gantt.*/test.log にコマンドと終了値を保存。

### S-01 a5d61335088628747bfae9a2213c24eb50ea4029

- 基点の対象22件と wheel gantt.UkMsfx は exit 0。依頼により全 pytest と make lint は最後のみ。
- uv run pytest -q tests/unit/presentation/test_dashboard_gantt_view.py は初回のパネル生成で Red 1、変更後にフォーカス対象の誤りを修正して Green 0。uv run pytest tests/unit/presentation/test_dashboard_gantt_view.py tests/integration/test_dashboard_gantt.py は22件 exit 0。uv run ruff check tests/browser/gantt.py は exit 0。
- wheel は試験内の frame 参照と描画待ちを直し、同一座標の高速2回で別の行を選ぶ失敗（gantt.p9ZrT4）、ドラッグで開く失敗（gantt.pHj1HI）を確認。行情報を表の下に置いて行移動を抑え、移動入力を除外。最終 gantt.PMGka8 は exit 0。#34 の8辺、親・未定の表示列、空マス連打、初回保留・再押下・再試行・閉じる操作とフォーカスを確認。黄色の指揮線は既存条件を維持。空マス再押下は両軸だけを保持する。

### S-02 678bd9616fa13e2c2b10fbfeabce34acde1441ff

- 両図の選択キーと詳細表示を分離。専用の印、作業ツリー、指揮帯、片付け、パネル内の移動は独立させた。Esc はメニュー・凡例を優先し、詳細を閉じた後も関連を維持する。再タップ、Enter、dblclick による詳細ページへの直行を廃止し、明示リンクは維持。
- uv run pytest -q tests/unit/presentation/test_dashboard_{graph_command,allgraph}_screen.py -k 'scope_panel_still or selection or select or embedded_panel' --tb=short は両図で初回にパネルが開き Red（2 failed、exit 1）。修正中に旧分岐の残存と1操作ごとの通信件数の期待を修正。uv run pytest tests/unit/presentation -k dashboard は初回 exit 1（701 passed、1 failed、22 errors）。軽量表示の詳細を開く操作を2回に、旧描画見本の解除操作を背景押下に更新。比較する見本は変更なし。uv run pytest -q tests/unit/presentation/test_dashboard_{allgraph_light_screen,graph_golden,allgraph_screen,graph_command_screen}.py --tb=short は106件 exit 0。対象の再実行は724 passed、88 deselected、exit 0。
- T-01〜05 の wheel は .workbench/gantt.A5KVw8（SHA-256 f4b074863be2153f8a51980a01a884229cd131704552dd0641be8bee022fc388、exit 0）。各工程の wheel はコミット直前の差分をビルドしたため run.json の head は親 SHA。実装ソースとインストール済みの JS・CSS は全ファイルのバイト一致を試験内で確認。Phase C の同一 clean SHA の検査とは別。
- 1440px、390px has_touch で3画面を実行。人工の A→B→C と独立 D、横断の alpha と beta の同一 ID・異なる題名、2辺と減光、パネルの占有範囲、2回目以降の表示、明示リンク、キー反復・混用、高速2回、取消・ピンチ・移動、閉じた後のフォーカス、メニュー・凡例を照合。タップは Playwright、複数指と取消は CDP、狭幅のシートを下げるドラッグはマウス。各画面で保留・失敗と閉じた後の成功、切替・解除・離脱後の遅着、同じキーの版更新、削除・再登場を試験。初回はパネルを開かず、2回目の重複取得なし。試験整備中の画面外パネル判定、アニメーション完了待ち、ページ終了時の一覧応答破棄は試験側を修正した。
- make lint は exit 0（ruff check、ruff format --check、mypy）。実装後の CUE 3件の SHA-256 は固定値と一致。iss-00810 の作業ツリーで観測した app.css と tests/browser/topbar.py は重複なし。API、版、黄色の指揮線、静的インストール、配布 CLI 文書は変更なし。レビュー・最終品質ゲート・PR・マージは統括担当。

### 全体検証と S-02 の試験追補

- 678bd9616 で uv run pytest tests/ を指定どおり1回実行。6,739件収集、6,730 passed、7 skipped、2 failed、exit 1（3985.41秒）。ログは .workbench/implement/iss-00811/pytest.log。失敗は tests/unit/infra/test_dashboard_orca_views_js.py の test_pressing_a_mark_opens_the_agents_tab_on_its_agent と test_a_mark_on_a_selected_box_opens_the_agents_tab_on_a_phone_too。旧 select 呼出しと廃止した電話の goDetail 分岐を文字列で要求していた。
- 追補コミット 2a14d34e2 は試験だけ。専用印を先に扱い、直接詳細を開いてから openAgent し、通常の選択を重ねない検査に更新。390px の両図で既に選択した箱の印を押し、Esc 後に再び印を押す DOM 試験も追加。既存の一律404の代替応答では要約しか出ないため、新規ケースに限り詳細の成功応答を用意した。
- uv run pytest -q tests/unit/infra/test_dashboard_orca_views_js.py tests/unit/presentation/test_dashboard_graph_command_screen.py tests/unit/presentation/test_dashboard_allgraph_command_screen.py は一律404時に2 failed、99 passed、exit 1。成功応答追加後に101 passed、exit 0。追補後 make lint と git diff --check は exit 0。全体を再実行しておらず、最終 SHA の全件合格の確認は統括の Phase C に残る。実物 iPhone は未検証。仕様差なし。
