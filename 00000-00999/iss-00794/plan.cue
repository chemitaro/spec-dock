package spec

goal: "明示解除を既存の単一更新に統合し、履歴と回答を壊さない。"
steps: {
	"S-01": {title: "T-01〜04 を先に追加し、引数・子制限・競合・変更集合を実装", realizes: ["R-01", "R-02", "R-03", "F-01", "F-02"], status: "todo", session: "impl"}
	"S-02": {title: "T-05 で 782 の回答状態・回収契約を検証し、解除経路の不整合を修正", realizes: ["R-02", "R-03", "F-03"], status: "todo", after: ["S-01"], session: "impl"}
	"S-03": {title: "T-06 の help・配布試験と文書・inventory を揃える", realizes: ["R-04"], status: "todo", after: ["S-02"], session: "impl"}
}
tests: {
	"T-01": {title: "R-01 全例を人工の親で実行。種類だけの変更、後から解除、両指定・反復、推奨のみ、置換＋解除を JSON・show・保存値で比較", verifies: ["R-01", "R-02"]}
	"T-02": {title: "固定時計で実変更・片欄だけ差分・同値・note 併用・dry-run の status、effects、fields、時刻、履歴差分と保存有無を照合", verifies: ["R-02"]}
	"T-03": {title: "D-01 の全競合と順序逆転、子への両指定各々、既存の子 title・note 成功、空文字・片側推奨・参照先を失う全置換の従来拒否", verifies: ["R-02", "R-03", "F-01"]}
	"T-04": {title: "人・agent の decide、旧不完全な同値 decide、decide への変更、snoozed、閉状態で choice ありの解除拒否と非 decide で推奨のみ解除成功、reopen 後の過去履歴保持を照合", verifies: ["R-03", "F-02"]}
	"T-05": {title: "回答→訂正→collect→再回答・再回収を人工履歴で再現。pending 同値含む拒否、collected の実変更拒否と空欄同値・note 許可、decide 検査との優先、旧・最新 ID の done/cancel、reopen 後の保護を検査", verifies: ["R-02", "R-03", "F-03"]}
	"T-06": {title: "update と add の help 差、資料の例の実行、inventory の新旧ハッシュ、候補 wheel と新規一時 consumer の3資産の一致を確認", verifies: ["R-04"]}
}
verification: "tests/cli_runtime/test_issue549_todo.py の WriteWorld・Clock・saved_state を使い意図した Red→Green を記録。拒否表は通常・--dry-run の双方で終了値、error.code、対象欄、保存 bytes と changeset 不変を比較。uv run pytest tests/cli_runtime -k todo と uv run pytest tests/unit/infra。uv build --wheel から隔離環境に非 editable で導入し空の一時リポジトリだけで確認。実データ・常駐サービス・GitHub・installation update は使わない。"
rollback:     "CLI と配布資産を一緒に戻す。解除済みの値は自動復元できない。必要時は保全した元の選択肢・推奨を現行の更新制約内で再指定し、回答履歴を巻き戻さない。"
exit:         "全表・配布確認・scope check と関門の合格、report.md に SHA・コマンド・件数と残件を記録。"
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
