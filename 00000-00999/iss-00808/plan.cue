package spec

phase_a_base: "e0e8c16e312ed89c5efdaa1ea2cf3b62286b2eb7"
steps: {
	"S-01": {title: "#798 取込後の起点を記録し、失敗する試験を先に追加してから D-01〜03 の文言・inventory・写しを一人で揃える", realizes: ["R-01", "R-02", "R-03", "F-01"], status: "todo", session: "impl"}
}
tests: {
	"T-01": {title: "tests/unit/infra/test_issue767_docs.py で5点の該当節ごとに不在2種と進行、凍結・異常・確認不能と停止の対応、旧文の除去を検査。両スキル・移行手順は空配列、他だけ、対象の最終状態2種、読取不能、未同期、追記不要、照合先も確認し、Zero-write との整合を見る", verifies: ["R-01", "R-02", "F-01"]}
	"T-02": {title: "tests/integration/test_issue767_distribution.py で新規 wheel の4コマンドの help と --help、tests/unit/application/test_issue765_guidance.py で checkout_older 両枝の message と next_step を検査。不在2種の進行と停止条件を文単位で確かめ、既存の版・改変・承認・秘匿の検査を保つ", verifies: ["R-01", "R-02", "F-01"]}
	"T-03": {title: "T-01・02 の資産試験で5点のバイト一致、直前値を独立に固定した履歴の保持・一意性と現値を検査。隔離した一時 consumer で直前の5点を復元し installation show が known-old、update 後は current、退避は旧内容、未知編集は拒否・原状保持を確認。従来の旧版 fixture も残す", verifies: ["R-03"]}
}
verification: "実装では上記3ファイルを uv run pytest に明示し Red→Green を記録。最終は tests/ 内だけを収集する。実在の todo、launchctl、常駐 Dashboard、本物の canonical 同期に触れない。"
rollback: "この変更の文言・写し・inventory・試験を一緒に戻し、並行変更が残ることを確認する。"
exit: "全試験と最終品質ゲートに同じ候補で合格し、report.md に証跡を記録する。"
execution: {
	sessions: {
		spec: {task: "仕様化", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "統括の起動値"}
		impl: {task: "S-01", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "文言と配布物を自動検査できるため統括指定の値を使う"}
		gate: {task: "最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "同じ試験を別担当が確認する"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_primary: {role: "最終の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "medium"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_secondary: {role: "最終の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}
gates: {
	checkpoints: "なし。文言と対応する試験を1手順で扱う。"
	scope: "仕様と最終（#798 取込後に記録した実装起点から候補までの全差分）は review-run で主審・追加と Gemini 4 Neon（google、gemini-web、neon、effort と billing なし）を並行実行。主審合格、未審査なし、追加の P0/P1 は修正または証拠で反論。未取得理由を記録。最終は同じ clean SHA で検査成功。"
	perspectives: ["functional-correctness", "requirements-closure", "test-adequacy", "compatibility-regression", "reliability-recovery", "integration-boundaries", "performance-capacity", "security-baseline"]
	test_commands: ["make lint", "uv run pytest tests/"]
	record_paths: []
	second_opinion: "review-run"
	merge: "agent"
	merge_permission: "本人の発言（2026-12-14）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。このリポジトリの統括が最終品質ゲートと PR の CI 合格後にマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
