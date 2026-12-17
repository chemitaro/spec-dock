package spec

goal: "安全に描けるラベルを増やし、入力拒否と表示失敗を別々に検証する。"
steps: {
	"S-01": {title: "T-01・02 の許可拒否表を先に追加し prohibited のみを修正", realizes: ["R-01", "R-02", "F-01"], status: "todo", session: "impl"}
	"S-02": {title: "T-03・04 で実際の隔離描画と失敗時の防御を検証", realizes: ["R-01", "R-02", "R-03", "F-02"], status: "todo", after: ["S-01"], session: "impl"}
}
tests: {
	"T-01": {title: "実 iframe で R-01 全例・D-01 の関係・既存 % 表を両フェンスで検査。名前変更、同一行反復と複数行を含む", verifies: ["R-01"]}
	"T-02": {title: "D-02 の全拒否分類、別図種、先頭タブ、CRLF、語 ! include x、metadata: の後の data:、x@endnote の次の @startgantt、別行の命令、例外外の裸の include を拒否し呼出し0を計測", verifies: ["R-02", "F-01"]}
	"T-03": {title: "同梱 1.2026.6 で R-01 各ラベルの SVG 内文字・寸法・線・矢印と原文を確認。正常・禁止・構文不正・正常を並べ状態順、前後の文と選択肢、拒否のみの vendor 要求0を検査", verifies: ["R-01", "R-02", "F-02"]}
	"T-04": {title: "783 の全回帰、部品欠落と期限超過、偽の SVG で onload・onerror 時の解析0、script・href・診断時の公開0、CSP・要求・遷移・保存前後を照合", verifies: ["R-03", "F-02"]}
}
verification: "tests/browser/todo-body.mjs と tests/integration/test_dashboard_todo_body.py で Red→Green、uv run pytest tests/integration/test_dashboard_todo_body.py を skip なしで実行。人工カタログ、loopback port 0、専用 Chrome、外部要求を遮断して試行も数える。既存の同梱 plantuml.js の style-src-attr inline 以外の違反0。47800・launchd・実データに触れず CDP Browser.close とサーバー終了。"
rollback:     "検査変更を戻し、旧版の誤検知時も原文を残す。保存移行なし。"
exit:         "全表・実ブラウザ・scope check と関門が合格。report.md に SHA・コマンド・件数・既知の限界を記録。"
phase_a_base: "66b22984d8db2db85a841d8227c30865e5843c80"
// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様化", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "統括の起動指定 ctx_8900f947db92"}
		impl: {task: "Phase B 全手順", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "model-effort/policy.md §2。自動試験で判定できる既存処理の変更。画面設計は変えない。"}
		gate: {task: "Phase C 最終品質ゲート・PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "同方針で実装とは独立に再検証"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終品質ゲートの合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終品質ゲートの追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "各回並行追加", provider: "google", backend: "gemini-web", model: "neon", effort: "指定なし"}
	}
}
// 関門
gates: {
	checkpoints: "中間審査なし。小さな互換修正を手順別に試験し全差分を最終審査。"
	scope:       "仕様は phase_a_base と正本3点。最終は実装開始時に統括と確定した基点から最終候補までの全差分と更新後の正本。基点が動いたら差分・契約を照合して記録し、仕様に影響すれば統括に戻す。"
	perspectives: ["functional-correctness", "requirements-closure", "test-adequacy", "compatibility-regression", "reliability-recovery", "integration-boundaries", "performance-capacity", "security-baseline"]
	test_commands: ["make lint", "uv run pytest"]
	record_paths: []
	records:          "canonical report.md に記録。Git の記録専用パスなし。"
	second_opinion:   "review-run"
	route:            "統括指定で仕様・最終とも主審 Opus 5.5 high、追加 GPT-6.3 Astra high。別途 Gemini 4 Neon を review-execution §1 に従い並行追加。予約、preview の全件照合と承認、recover のみの復旧、未取得理由の記録。effort・billing は Gemini に渡さない。"
	pass:             "同一対象で主審の検証済み合格、未確認範囲なし、追加の全 P0/P1 を修正または証拠付きで反論。2回で残れば統括へ。最終は同じ clean SHA で全試験と lint が exit 0。"
	merge:            "agent"
	merge_permission: "2026-12-14 本人「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。当リポジトリで同一候補の最終品質ゲートと PR CI 合格を確認した統括がマージする。Phase A では行わない。"
}
test_commands:    gates.test_commands
record_paths:     gates.record_paths
second_opinion:   gates.second_opinion
merge:            "agent"
merge_permission: gates.merge_permission
