package spec

steps: {
	"S-01": {title: "依存の予行で変更予定を判別できるようにする", realizes: ["R-01","R-02","F-01"], status: "todo", session: "impl", text: "D-01、D-02。T-01〜03 で AC1〜4 と F-01 を確認。途中のコードレビューなし。", command: "uv run pytest tests/cli_runtime/test_issue440_g2_dependency.py tests/cli_runtime/test_issue761_dependency.py tests/unit/infra/test_provider_distribution.py tests/integration/test_issue440_release_0_5_0.py::test_the_migration_notes_describe_0_5_0_and_the_dogfood_copy_matches"}
}
tests: {
	"T-01": {title: "4通りの予行と保存内容", verifies: ["R-01"], text: "test_issue440_g2_dependency.py の WriteWorld で直接辺の有無×add/remove（欠落許可）を用意。JSON 予行を各2回、通常表示も main と capsys で確認。AC1〜3 を各回 fake の blocked_by、writes()、list、catalog の digest と照合。既存循環内の重複 add と、継承のみから許可される直接追加も確認。"}
	"T-02": {title: "実行と拒否の回帰", verifies: ["R-02","F-01"], text: "独立の人工例で AC4 と F-01 の終了値、JSON、保存された辺、変更回数を照合。既存の循環・再読失敗の検査を残す。"}
	"T-03": {title: "両 leaf の help と配布物", verifies: ["R-01"], text: "両 help に would_change があり、別の leaf に広がらない。隔離した新規導入先の reference_cli.md と配布元が一致し、inventory の新旧ハッシュと当 worktree の同名文書のバイト一致を検証する。"}
}
verification: "T-01 の項目欠落と remove の終了3を Red として確認し、最小変更後に全 T、S-01 の command、make lint、scope check を通して結果を記録する。pytest は tests/ 内のみ。実 GitHub、実データ、launchctl、常駐 Dashboard、本物の canonical 同期は使わない。"
exit: "上記が成功し実装を記録して S-01 完了。最終品質ゲートと PR の CI 合格後、統括がマージ。"
execution: {
	sessions: {
		spec: {task: "Phase A 仕様のみ", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "統括が ctx_fe94f4098f00 で起動した値"}
		impl: {task: "Phase B S-01", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "方針§2。CLI と人工データで自動検証できる変更を1人で担当"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "方針§2。実装と同じ検証基準"}
	}
	reviews: {
		spec_primary: {role: "仕様合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "統括指定の仕様追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "統括指定の最終合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "統括指定の最終追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "仕様と最終の並行追加（Gemini 4 Neon、gemini-web、推論指定なし）", provider: "google", model: "neon", effort: "指定なし"}
	}
}
gates: {
	checkpoints: "なし。1手順で検証する。"
	scope: "6b8c9b46be4fe8dc368d1b5c300b8dfced3d6440 から候補までの全差分。各審査は review-run で同じ対象を並行審査。主審合格、未確認範囲なし、追加の全 P0/P1 は修正か証拠で反論。Gemini は共通 FIFO、effort と billing を渡さず、未取得時は理由を記録。最終は同一 clean SHA で全テスト終了0。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","security-baseline"]
	test_commands: ["make lint","uv run pytest tests/"]
	record_paths: []
	records: "report.md は Git 管理外の正本。"
	second_opinion: "review-run"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_fe94f4098f00）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: gates.merge
merge_permission: gates.merge_permission
