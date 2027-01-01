package spec

goal: "保護専用の復旧手順を保ったまま印から写したリンク案内を除く。"
steps: {
	"S-01": {title: "通常の checkout からの remove と bootstrap の CLI 結果で R-01 を再現し、表示処理を修正する。T-01 の Red → Green と下記の全検査成功で完了。途中レビューなし。", realizes: ["R-01"], status: "done", session: "impl"}
}
tests: {
	"T-01": {title: "一時リポジトリの両コマンドで sidecar の置換、experiment_id の保存、拒否コード、空の effects、保護専用の復旧手順を確認し、既存回帰で対象の不変と印なしの場合を確認する。", verifies: ["R-01"]}
}
gates: {
	checkpoints: {}
	final_quality_gate: {
		scope: "e9d1ee239a68319e19f3eefd9ccca9fb684becfe から S-01 完了まで"
		perspectives: ["requirements-closure", "test-adequacy", "backward-compatibility"]
		test_commands: ["make lint", "uv run --python 3.12 pytest tests/cli_runtime/test_issue715_*.py tests/unit/application/test_canonical_experiment.py", "uv run --python 3.12 pytest"]
		record_paths: ["spec-dock/initiatives/00000-00999/iss-00729/report.md"]
		second_opinion: "none"
	}
	merge: "agent"
	merge_permission: {
		words:  "スペックドック、そしてエージェント…のリポジトリ、これらは開発ツールでありプロダクトではないため、私の方でレビューせず、あなたの方で管理、ファイナルゲート通ったものについてはレビューしながら進めてください。レビューしてマージしながら進めてください"
		date:   "2026-12-13 JST"
		source: "Company OSの統括のsessionでの本人の発言（owner-log）"
		scope:  "spec-dockとchemitaro/agentsの、最終品質ゲートに合格したPR。統括がレビューしてマージする"
	}
}
execution: sessions: {
	spec: {task: "仕様化", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "統括の起動指定と方針 §2"}
	impl: {task: "S-01", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "依頼書により同じ担当が実装する。Phase C は統括が別途起動する。仕様レビュー・コードレビュー・最終品質ゲートでは毎回Geminiを使う（review-execution.md）。"}
}
