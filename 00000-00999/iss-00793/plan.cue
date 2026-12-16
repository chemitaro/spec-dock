package spec

steps: {
	"S-01": {title: "メモだけの更新を親と子の履歴に残し、予定表示と配布説明をそろえる", realizes: ["R-01","R-02","F-01"], status: "todo", session: "impl"}
}
tests: {
	"T-01": {title: "親と子で時刻を進めてメモだけを保存。出力、ファイル、履歴全体、時刻、他欄を比較し、同秒の同文再実行、同値併記、空文字、空白、実際の改題併記、未指定無変更も確認", verifies: ["R-01"]}
	"T-02": {title: "親と子の dry-run の予定と保存前後のバイト列・changeset を比較。子の禁止欄と不完全な decide の同値指定をメモ付きで通常・予定とも拒否", verifies: ["R-02","F-01"]}
	"T-03": {title: "help と新規の隔離先のスキル・C65 で説明を照合し、配布元と一致することを検査", verifies: ["R-02"]}
}
verification: """
	一時 clone・人工データの WriteWorld と Clock で T-01〜03 を先に追加。uv run pytest tests/cli_runtime/test_issue549_todo.py tests/unit/infra/test_provider_distribution.py で欠落による失敗を確認し、修正・整理後に同じ試験と make lint が成功したら S-01 完了。合流時は iss-00782 の回答制約の試験も再確認。pytest は tests/ 配下だけ。実データ、launchctl、常駐 Dashboard、実カタログの同期は使わない。
	"""
exit: "Phase A は scope check と仕様審査の合格を記録して引き渡す。実装後は最終品質ゲートと PR の CI 合格を統括が確認してマージする。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様化", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "統括が ctx_f74948c961ae で起動した値"}
		impl: {task: "Phase B S-01", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "policy.md §2。主作業は自動検証できる履歴の修正で、付随する説明も同じ一人が扱う"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "実装と同じ選択基準で別担当"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}
gates: {
	checkpoints: "なし。既存形式を使う1手順の修正。"
	scope: "phase_a_base 6b8c9b46be4fe8dc368d1b5c300b8dfced3d6440 から最終候補までの全差分。同じ clean SHA で全検査が終了0、主審合格、追加の全 P0/P1 を修正または証拠で反論。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest tests/"]
	record_paths: []
	second_opinion: "review-run"
	route: "統括指定。仕様と最終の各回で主審と GPT-6.3 Astra high に加え、別枠の Gemini 4 Neon（google、gemini-web、neon、effort と billing なし）を review-run で並行実行。Gemini の未取得理由も記録。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_f74948c961ae）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
