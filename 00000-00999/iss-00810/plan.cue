package spec

phase_a_base: "e0e8c16e312ed89c5efdaa1ea2cf3b62286b2eb7"
steps: {
	"S-01": {title: "実ブラウザーで帯のはみ出しを再現し、選択線を収めて幅の境界を検証する", realizes: ["R-01","R-02","F-01"], status: "todo", session: "impl", text: "T-01 の修正前の失敗を確認し D-01 を実施。T-01・02 と既存の結合試験が通り、幅別の実測と写しを記録したら完了。途中のコード審査なし。"}
}
tests: {
	"T-01": {title: "帯の寸法と選択線", verifies: ["R-01","F-01"], text: "Chrome と Playwright WebKit で工程表から app 幅1440→901→900→641→640→390→320→1440px。各幅でフォントと描画を待ち、表示中の帯で scrollHeight == clientHeight、縦溝0、項目の自然幅合計（間隔込み）が入るとき scrollWidth == clientWidth かつ横溝0。溝は offset と client の差から境界線を除く。選択線の全厚と文字の上下を矩形・計算値と写しで確認。Chrome は --hide-scrollbars を既定引数から除き、別の試験用 overflow: scroll 要素で溝が正の環境も必ず1回確認する。"}
	"T-02": {title: "全項目への到達と往復", verifies: ["R-02","R-01","F-01"], text: "両ブラウザーで単独と横断、T-01 の幅で表示する nav が一つであることを確認。641px と独立行（320pxで足りれば280pxも試す）で実際に横不足の例をそれぞれ作る。横ホイールまたはタッチで末尾へ進み先頭に戻る。各リンクを表示領域内に収めて実クリックし、遷移先URL・画面・aria-selected と T-01 を確認。再描画後は必要なら横移動して選択線を確認。自動スクロール付きクリックだけでは合格にしない。"}
}
verification: """
	新規 tests/browser/topbar.py をリポジトリ直下から下記の専用コマンドで実行。tests/browser/gantt.py の起動・終了と tests/integration/test_dashboard_gantt.py の isolate_user_state、人工登録・snapshot、Probe、固定時計、DashboardServer(port=0) を参考に、src の実アプリを一時 HOME と loopback で開く。外部通信を遮断し実在の todo、常駐47800、実カタログ、サービス管理には触れない。Chrome は一時プロファイルと --disable-features=MacAppCodeSignClone、finally で CDP Browser.close。対応する WebKit を備えた環境で実行。欠測・skip は成功に含めない。
	手順の確認は下記ブラウザー試験と uv run pytest tests/integration/test_dashboard_gantt.py tests/integration/test_dashboard_todo_body.py tests/unit/infra/test_dashboard_shell_polish.py。変更前後のブラウザー版・幅・寸法・写し・終了値を記録。戻すときは帯の CSS 差分を戻す。
	"""
execution: {
	sessions: {
		spec: {task: "Phase A 仕様のみ", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "統括が ctx_b69f72d394a1 で起動した値"}
		impl: {task: "Phase B S-01", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "統括指定。既存の帯の寸法と操作を一人で試験できる"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "統括指定。実装と同じ基準の別担当"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終の合否", after: "S-01", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終の追加", after: "S-01", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "両審査で毎回並行する追加 Gemini 4 Neon。effort と billing の指定なし", provider: "google", backend: "gemini-web", model: "neon"}
	}
}
gates: {
	checkpoints: "なし。帯だけの可逆な一手順。"
	scope: "phase_a_base から S-01 完了候補までの全差分。各審査は review-run で主審合格と追加の全 P0/P1 の修正または証拠による反論が必要。追加未取得は理由を記録。最終は同一 clean SHA で全コマンド終了0、PR の CI 合格後に統括がマージ。"
	perspectives: ["狭幅の横移動と選択線の視認性","共通帯の横断表示と人のタスクへの遷移"]
	test_commands: ["make lint","uv run pytest tests/","uv run --with playwright --with pytest python -m tests.browser.topbar"]
	record_paths: []
	records: "正本 report.md は Git 外で自動保存。"
	second_opinion: "review-run"
	merge: "agent"
	merge_permission: "本人 2026-12-14（統括依頼 ctx_b69f72d394a1、iss-00757/plan.cue）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
