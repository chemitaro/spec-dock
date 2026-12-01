package spec

// 計画（Issue）。型 specdock/v1。

goal: "SpecDock 0.9.13 が出て、道具の環境と常駐のダッシュボードで Unscoped の行の折り返しが見える。"

steps: {
	"S-01": {title: "版・migration.md・inventory・fixture・統合テスト（D-01〜D-03）。確かめ：T-01〜T-03。`uv run pytest tests/integration -k release`、`uv lock --check`、`make lint`。区切りのレビューなし", realizes: ["R-01", "R-02", "R-03"], status: "todo", session: "impl"}
	"S-02": {title: "マージの後の配布（D-04）：タグ、wheel、uv tool install、常駐の確かめ、実画面。確かめ：T-04", realizes: ["R-04", "F-01", "F-02"], status: "todo", after: ["S-01"], session: "impl"}
}

tests: {
	"T-01": {title: "統合テスト：版の4か所が 0.9.13", verifies: ["R-01"]}
	"T-02": {title: "統合テスト：migration.md の見出しの並び、0.9.13 の節の語、v0.9.12 の前置きの一致、提供側と dogfood の一致", verifies: ["R-02"]}
	"T-03": {title: "統合テスト：inventory の2行、v0.9.12 の consumer の installation update で2つだけ変わる、前の版の更新の試験が通る", verifies: ["R-03"]}
	"T-04": {title: "マージの後：タグがマージのコミット、`spec-dock --version` と常駐の版が 0.9.13、47800 の構造の図と『横断の構造』で行が折り返す画像", verifies: ["R-01", "R-04"]}
}

verification: "最終品質ゲートの試験は CI と同じ Python 3.11 の環境で `make lint`、`uv run pytest`。"

exit: "PR がマージされ、タグ・道具の環境・常駐が 0.9.13 で、実画面で直しが見える。"

gates: {
	checkpoints: {}
	final_quality_gate: {
		scope:          "開始のコミットから S-01 の終わりまで"
		perspectives:   ["requirements-closure", "test-adequacy", "release-rollback"]
		test_commands:  ["make lint", "uv run pytest"]
		record_paths:   []
		second_opinion: "none"
		reviewer:       "quality-gate-reviewer opus / medium"
	}
	merge:            "agent"
	merge_permission: "本人の言葉「スペックドック自体、あなたの方でマージしながら進めてください」（2026-11-14、owner-log の SpecDock のスレッド。iss-00692 の計画に記録）と「最後まで作業を完了させてください」（2026-12-01、会話）"
}

execution: {
	sessions: {
		spec: {task: "仕様化（タスク担当）", model: "opus", effort: "利用者の会話の値", rationale: "利用者が会話で起動した Claude Code のセッション（Opus 5.5）の記録"}
		impl: {task: "S-01・S-02", model: "opus", effort: "利用者の会話の値", rationale: "claude。同じセッションの例外：手順が2つで、版の文書と配布の手順が中心のため、タスク担当が implement に従う"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（spec-reviewer）", after: "S-01", model: "opus", effort: "high"}
		gate: {role: "最終品質ゲート（quality-gate-reviewer）", after: "S-01", model: "opus", effort: "medium"}
	}
}
