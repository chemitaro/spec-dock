---
種別: レポート（Issue）
ID: "iss-00812"
関連GitHub: ["#812"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

2026-12-17 Phase A は spec-review 第1回合格。本人の C1〜C4、回答1・2と第8版に合わせ、畳んだ相手と子が同列でも表内を通す条件、選択中だけの灰色の依存矢印と黄色い統括線を定義した。812 は指揮ペアの選択、813 は点への接続と曲線を担当する。実装は811のマージ後に1人で2手順。版更新は含まない。

## Verification

- 統括指定の phase_a_base と審査対象は `8fa924ce41fea3faaa64f200ae96da312c14591a`、ブランチ `chemitaro/iss-00812`。811 待ちで work start なし。作業側 active show は CANONICAL_NOT_LINKED。指定の main checkout を --project に scope show で親と対象を確認し、scope check iss-00812 は standard、valid、エラー・警告0。手動の CLI はサービス管理3種の身代わりを PATH 先頭で確認した。
- 作業ツリーは審査前後 clean、基点からの Git 差分なし。実装・pytest・実ブラウザー受け入れ・最終審査は未実施。本人判断の未決事項なし。

## レビュー記録

審査記録の基準ディレクトリは `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00812/.workbench/spec-review/iss-00812`。review-run 0.5.0。各 packet は出力先だけを分け、CUE 3件を固定した。説明 HTML は scope check で検査。元の discussions、見本、説明 HTML、報告は送付対象外。

| ファイル | SHA-256 |
| --- | --- |
| `requirement.cue` | `17ebe61e893e7306caf36f3119195d4e5314a11f496644b525b1b8a80ffdd6f1` |
| `design.cue` | `c1750250beb9719f6523317ce428078059f0958dd3eb3305be8148c66c12c586` |
| `plan.cue` | `697bc4a63a3ec7c86be20e74f381596f9c37a82e85c204efebde1eb7133e8103` |
| `explanation.html` | `a877416a89f87c30e792237e7dbcecba98065acb2fe62d97dd2b80d1bf22a3a1` |
| `packet.json` | `8d7548234e227754e400e4031b28d1b0213ebea707a30fdff69c581db9655333` |
| `secondary/packet.json` | `4ff05c5287b777eb946c17738fe5173a61fad3a2b8bfe1a4d88f8f19dc0f26ea` |
| `gemini-packet.json` | `1bb6305cb5346e0d9a4002f596c47ae0dd1ce5779a814c1bc23ab770bbac9005` |

- anthropic claude-opus-5-5 high は `round-1.json`、openai gpt-6.3-astra high は `secondary/round-1.json`。ともに自動で subscription に切替、exit 0。各 meta と latest が一致し、validate-review.py で再検証して pass。
- Google Gemini 4 Neon は未取得。専用 Chrome Beta、ログイン、Neon、Desktop Commander のブリッジを確認。初回 preview は plan の保存前に停止し予約を取消。自動保存後の再準備で canonical_head `25c2d501fecf74cffb5f800518183f7901d8e200`、全3件の git_blob と SHA-256、manifest、prompt、全コピーを照合し承認1回。下位 CLI の試行は sent / STALLED、Desktop Commander のチップを確認。依頼 `rr-2fe09f525175417bb068e2094217c31a-spec-r1-google` の `gemini/state.json` と `gemini/failed-runs/` を引き継ぐ。共有カタログの HEAD は進んだが対象3件の blob と作業側 digest は不変。停止原因は断定しない。

主審と通常追加の P0・P1 は各0件。主審の P2 は凡例の色と説明、T-04 の 813 合流後の確認時期、P3 は見本の所在。通常追加の P2 は凡例の色（重複）。情報として記録し審査対象は変更していない。
Gemini は late=true、follow_up=[]。検証済み回答なし。予約の gate は stalled、run と recover はともに exit 20、worktree_changed、sent unknown。再送なし。台帳を残し、後着した重大指摘候補は当初の対象と照合して統括へ引き継ぐ。

## Residual Risks / Follow-ups

見本の基準位置は `/Volumes/990p2t/workspace/company-os/tools/spec-dock/.workbench/coordinate/gantt-layout`。T-04 の閉じた帯の点どうしの再確認は 813 合流後。812 単体では対象ペアと現行で接続可能な線を確認する。実装時は 811 合流後の選択処理と試験を照合する。

## Phase B 実装

基点 chemitaro/iss-00812、c3aa33a098df1ed450f3fc6c41183b95ac5971ac clean。active、3 CUE の SHA-256、impl gpt-6.3-astra medium は指定どおり。811 と重なるのは gantt.js、tests/js/dashboard_gantt.mjs、tests/browser/gantt.py・gantt.mjs。移動や改名なし。初回 require_escalated はホストの approval policy Never で起動前拒否。統括回答 msg_fb03cf41be52 により danger-full-access の通常呼び出しで実行。サービス管理3種を身代わりにして launchctl の解決を確認。Chrome 起動は MacAppCodeSignClone 無効、CDP Browser.close。390px はタッチ相当の試験を含む。実機ではない。

以下 UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。関連は uv run pytest tests/unit/presentation/test_dashboard_gantt_view.py tests/integration/test_dashboard_gantt.py、単体は uv run pytest -q tests/unit/presentation/test_dashboard_gantt_view.py。wheel は plan.cue の mktemp、uv build、uv venv、uv pip install、隔離環境の python -m tests.browser.gantt "$d" を順に実行。出力は .workbench/gantt.<末尾> の log、PNG・JSON。基点の関連22件と wheel 40y1Aw は exit 0。依頼により全 pytest と make lint は最後のみ。

### S-01

単体 exit 1（別欄2対期待0）→ 親と同列の代理は親の .gt-end を共有して exit 0。wheel IxmGci exit 1（青 rgb(26, 86, 196)）→ 工程表の --ln を light-dark で指定。関連 -k crossing_repositories 3件、関連25件、wheel N96SND は exit 0。T-01〜03 は2登録と3範囲、B と A の分岐、Epic・Initiative の開閉、同一行の別欄、追跡時の待ち・終了、明暗の stroke/fill と幾何を確認。既存の全辺照合、循環、可変幅、537件計測を維持。390px 暗色の折り畳み PNG では旧統括線が重なるため S-02 で再確認。対象 Python の uv run ruff check、uv run mypy は exit 0、uv run ruff format --check は改行1か所で exit 1、uv run ruff format tests/browser/gantt.py で整形。

S-01 commit 35a97ce728a7a778cbb4882f8480d838f44e0bf0。

### S-02

単体は未選択の線あり、模擬統括の初期4対期待0で各 exit 1。paint が selected?.id を渡し、全体の配置後に同じ観測の byScope から本人の ID だけを取り、placed.pairs の親か子が一致するペアを commandModel に渡して exit 0。さらに描画失敗から復帰後0対期待3で exit 1。失敗時に配置と lastLayers を破棄して exit 0。関連25件、対象 Python の uv run ruff check と uv run mypy は exit 0。

wheel Jhhu6W exit 0。専用の通知例を追加した b33Q5Z は初期表示より先に操作して exit 1。表の準備を待ち NfysqR exit 0。中継点の両側と解除操作を追加した最終 9FXJUq exit 0。T-04・05 は commands-1440.json と commands-390.json、T-01〜03 は cross-*、twin-*、endpoints-*、crowd-*、large-* 等。#58 は p→a,b、#4 は p→a,b,c、#220 は0。折り畳んだ #4 の個別印ありで3、前回観測で個別印なしなら p→c の1、復帰で3。遅着・詳細・タップ・Enter と選択解除を検査。537件計測3回、選択の中央値88.8ms、最大91.7ms。390px 画像で灰色の矢印と黄色い線を見分けられる。印の近くでは線が一部重なる。

813 への引き継ぎは gantt/commands.js の selectedPairs。選択者に直接属する ID を親か子に持つ実ペアを1度だけ渡す。所属に assigned は使わず、同じ帯で現在省略される接続も入力に残す。閉じた帯の点からの3本と曲線は 813 合流後に再検証。配布文書・dogfood・版・仕様に変更なし。

S-02 commit 9a729b4212c38c70c520303b324bb06859a3389b。自動生成された件名の「依存線」はこの手順では黄色の統括線を指す。make lint exit 0（ruff check、ruff format --check、mypy 合格）。uv run pytest tests/ は1回、exit 0、6760 passed, 7 skipped in 5835.93s。ログは .workbench/implement/iss-00812/{lint,pytest}.log。Phase B の試験はコミット前の対象差分で開始し、最終審査用の clean SHA での再検証は統括担当。git diff --check c3aa33a09 HEAD は exit 0。
