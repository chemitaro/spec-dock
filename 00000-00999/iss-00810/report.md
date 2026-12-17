---
種別: レポート（Issue）
ID: "iss-00810"
関連GitHub: ["#810"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

2026-12-17 Phase A。基点 e0e8c16e312ed89c5efdaa1ea2cf3b62286b2eb7、chemitaro/iss-00810。本人の A1 に限定。選択線を帯内に置き、収まらないときの横移動を残す。S-01 を一人で担当。実装・版変更・Git 操作による保存・外部公開は行っていない。

## Verification

scope check iss-00810 は valid=true、errors=0、warnings=0。git status は clean、基点からの Git 差分なし。自動保存された3仕様と説明のカタログ commit は e7339527d54e9287a33df76796f5922b430058e7。同期操作なし。

人工の github.com/o/r で現行の index.html・app.css・renderTop を使い、app.js の起動を省いた。macOS、headless、Chrome 159.0.8154.108 は --hide-scrollbars を既定から除外、WebKit 27.2 は Playwright。Chrome の起動時は --disable-features=MacAppCodeSignClone、終了は CDP Browser.close。初回の昇格指定はホストの never で拒否され、既存の full access で実施。以下は CSS px。右と下の溝は境界線を除外。

| app 幅 | Chrome 縦 scroll/client | Chrome 右・下 | WebKit 縦 scroll/client | WebKit 右・下 |
|---|---|---|---|---|
|1440・1024・901|41/40|15・15|56/55|0・0|
|900|56/55|15・0|56/55|0・0|
|768・641|41/40|15・15|56/55|0・0|
|640・390|43/42|15・0|43/42|0・0|
|320|57/57|0・0|43/42|0・0|
|280|43/42|15・15|43/42|0・0|

Firefox 159 は測定ページの #top を確認できず判定外。本人の環境と同一とは断定しない。修正後の実アプリでの検証は Phase B。

## レビュー記録

review-run 0.5.0、spec 第1回。基準ディレクトリは `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00810/.workbench/spec-review/iss-00810`。SHA-256 は次のとおり。

- packet.json `02b2e717506864aeebeb9666625ce02f4beb2a94627f435b08ef968c1c09c508`
- gemini-packet.json `3214cdaf4602e95420e8db76f75cd1cf51d758e0491fe1b797e78b65499dadae`
- requirement.cue `1050055b6d675d5920eb26da45759b118c9850ce1aed17a28b4a0f437c4f4b2c`
- design.cue `3fbb5b9e614d1601159050e20aa47fe968adb36f10dbbd96c53c0d6ab67f3715`
- plan.cue `1b82a9dc6df412458180948185f1883d6f0d03c17fcb2eaf8cb44af8bb22fc8b`
- explanation.html `ac6d763683bfc526ebbb22697e6bf138a023624582763d88e5ad3f8968609504`

審査対象は正本3件。説明資料、報告、原文・画像は除外し、本人の決定を要件に収録。両通常担当とも review-run が subscription へ自動切替。判定と SHA は validate-review.py で再確認済み。

- 主審 anthropic claude-opus-5-5 high は `round-1.json`、exit 0、pass。P0/P1/P3 各0、P2 1件。5秒周期の再描画が横移動とクリックの間に入ると横位置が戻り、試験が不安定になる懸念。情報として記録。
- 追加 openai gpt-6.3-astra high は `secondary/round-1.json`、exit 0、pass。指摘0。
- 追加 google neon は同時登録、専用 Chrome Beta の状態・doctor と preview の manifest、prompt、全3写し、canonical_head、blob、SHA-256 を照合して承認。現行契約の共通 FIFO を使用。初回は混雑の間に canonical_head が変わり stale_preview（exit 20、queue gate は stale、未送信、pending なし）。3件の blob と内容の同一性を確認し、canonical_head 0b7541f0e6494244eb24bc7ae76aec611360f1ce で再固定。gemini-packet-b.json の SHA-256 は f139ab2d0b85705dcccd5c9d6cbf3d7520a3eb9b9cc000c3888eb755b5d0e68e。新しい manifest・全写し・prompt も照合済み。
- 11:32 JST の予約 707b1870-f6d5-4b20-a4a2-bf111188341d は waiting。承認と queue gate は起動済み、期限 12:01:11 JST。結果予定先は `gemini/spec-1b.json`。再送せず既存処理を回収し、中断時は同じ review-dir で review-run recover のみ。

## Residual Risks / Follow-ups

Orca のレビュー待ち引継ぎ指示により主審合格と全体確定を区別。Gemini の結果または未取得理由の確定と、指摘があれば P0/P1 の処置が残る。本人への未決の問いなし。

## Phase B 実装 S-01

基点 e0e8c16e312ed89c5efdaa1ea2cf3b62286b2eb7。開始時に3件の CUE の SHA-256 と上記の審査記録が一致。指定の gpt-6.3-astra medium で実施。app.css の選択線を bottom: -1px から 0 に変更し、太さ3px、左右10px、横移動と画面遷移は維持。tests/browser/topbar.py を追加。仕様の変更なし。

### 実アプリでの確認

UV_PYTHON=3.11、UV_PROJECT_ENVIRONMENT=.venv-py311。証跡の基準は当 worktree の `.workbench/implement/iss-00810/`。ブラウザー試験は `PLAYWRIGHT_BROWSERS_PATH="$PWD/.workbench/implement/iss-00810/browsers"` を export。共有キャッシュは WebKit 2388 で初回は要求版2405がなく exit 1。作業用に `uv run --with playwright --with pytest playwright install webkit` で用意（exit 0）。Chrome 起動の初回昇格指定は approval never のため拒否、既存の full access で実行。Chrome は一時プロファイル、MacAppCodeSignClone 無効、CDP Browser.close。両エンジンで人工の o/r、一時 HOME と port=0 を使用。ページの通信は試験サーバーだけ許可し、主審 P2 に対し試験ページの5秒周期の更新を止めた。遷移時の再描画は有効。

- `uv run --with playwright --with pytest python -m tests.browser.topbar` は T-01 修正前 exit 1（before.log、写し before/）、修正後 exit 0（green.log）。T-02 追加後も exit 0（navigation.log、横断210pxを追加した最終版は after.log、写し results/）。Chrome 159.0.8154.108、WebKit 27.2。独立した overflow:scroll 要素の溝は順に15、0px。
- 下表は工程表の CSS px。縦は scrollHeight/clientHeight、横は修正後の scrollWidth/clientWidth。右溝は Chrome が全幅で15→0、WebKit は常に0。下溝は WebKit が常に0。各行の写しは両ディレクトリの `{chrome,webkit}-行番号-幅.png`（0始まり）。横断と単独の各遷移は results/ の `エンジン-{cross,repo}-幅-画面.png`。

|幅|Chrome 縦 前→後|下溝 前→後|Chrome 横|WebKit 縦 前→後|WebKit 横|
|---|---|---|---|---|---|
|1440|41/40→55/55|15→0|516/516|56/55→55/55|495/495|
|901|41/40→40/40|15→15|516/366|56/55→55/55|495/360|
|900|41/40→40/40|15→15|406/349|56/55→55/55|385/342|
|641|41/40→40/40|15→15|406/224|56/55→55/55|385/219|
|640|43/42→42/42|0→0|640/640|43/42→42/42|640/640|
|390|43/42→42/42|0→0|390/390|43/42→42/42|390/390|
|320|43/27→42/42|15→0|320/320|43/42→42/42|320/320|
|280|43/42→42/42|15→15|319/280|43/42→42/42|300/280|
|1440|41/40→55/55|15→0|516/516|56/55→55/55|495/495|

単独641・280px、横断210pxで両ブラウザーに横不足を作り、横ホイールで末尾と先頭を往復。横断641・280pxも含め、全リンクが収まった位置で座標クリックし、URL、表示画面、aria-selected、再描画後の選択線と文字の上下を確認。写しでも1440pxの修正前後、641・280・210pxの端の表示を確認。WebKit の横断641pxは全項目が入った。実環境での定期更新をまたぐ横位置の維持は保証対象外。

- `uv run pytest tests/integration/test_dashboard_gantt.py tests/integration/test_dashboard_todo_body.py tests/unit/infra/test_dashboard_shell_polish.py` は exit 0、39 passed（focused.log）。
- `make lint` は exit 0、ruff check、ruff format --check、mypy が合格（lint.log）。
- `uv run pytest tests/` は指定の Python 3.11 で exit 0、6732 passed、7 skipped、3727.29秒（full.log）。専用ブラウザー試験の欠測・skip はなし。
- 記録時にシェルのコマンド置換で同じ pytest が既定の Python 3.15 でも誤起動したため、当該プロセスを中断。これは試験結果に含めていない。

実装 commit 1eb48148c5d343fe409a27f1edae4b4ddce6247e。Git 差分は上記2ファイル、作業ツリー clean。レビュー、最終品質ゲート、PR、マージは統括の担当。
