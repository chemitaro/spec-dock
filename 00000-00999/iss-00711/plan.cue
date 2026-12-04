package spec

// 計画（Issue）。型 specdock/v1。

goal: "SpecDock 0.9.14 が出て、この環境の道具と常駐のダッシュボードで「VS Code で開く」が動く。"

steps: {
	"S-01": {title: "版・migration.md・inventory・fixture・統合テスト（D-01〜D-03）。確かめ：T-01〜T-03。`uv run --python 3.12 pytest tests/integration -k release`、`uv lock --check`、`make lint`。区切りのレビューなし", realizes: ["R-01", "R-02", "R-03"], status: "todo", session: "impl"}
	"S-02": {title: "マージの後の配布と実画面の確かめ（D-04）：タグ、wheel、uv tool install、常駐の確かめ、47800 の実画面で押して VS Code が開く。確かめ：T-04", realizes: ["R-04", "F-01", "F-02"], status: "todo", after: ["S-01"], session: "impl"}
}

tests: {
	"T-01": {title: "統合テスト：版の4か所が 0.9.14", verifies: ["R-01"]}
	"T-02": {title: "統合テスト：migration.md の見出しの並び、0.9.14 の節の語、v0.9.13 の前置きの一致、提供側と dogfood の一致", verifies: ["R-02"]}
	"T-03": {title: "統合テスト：inventory の3行、v0.9.13 の consumer の installation update で3つだけ変わる、前の版の更新の試験が通る", verifies: ["R-03"]}
	"T-04": {title: "マージの後：タグがマージのコミット、`spec-dock --version` と常駐の版が 0.9.14、47800（127.0.0.1 と Tailscale の IP）の実画面でボタンが出て href が vscode://file、押すと VS Code の窓が開く（画像と窓の題名）", verifies: ["R-01", "R-04"]}
}

verification: "最終品質ゲートの試験は `make lint` と、CI に近い Python 3.12 の一時の環境での `uv run pytest`（手元の既定の Python 3.15.2 では変更と関係のない test_os_support_retirement.py の 9 件が失敗するため。CI は 3.11）。"
rollback: "タグ前なら PR を revert。導入の後なら `uv tool install --force` で v0.9.13 の wheel に戻す（常駐は版の変化で起動し直す）。"
exit: "PR がマージされ、タグ・道具の環境・常駐が 0.9.14 で、実画面で「VS Code で開く」を押すと VS Code で worktree が開く。"

gates: {
	checkpoints: {}
	final_quality_gate: {
		scope:          "開始のコミットから S-01 の終わりまで"
		perspectives:   ["requirements-closure", "test-adequacy", "release-rollback"]
		test_commands:  ["make lint", "uv run --python 3.12 pytest"]
		record_paths:   []
		second_opinion: "none"
		reviewer:       "quality-gate-reviewer opus / medium"
	}
	merge:            "agent"
	merge_permission: "本人の言葉「スペックドック自体、あなたの方でマージしながら進めてください」（2026-11-14、会話）と「この環境のスペックドックに対して VS Codeで開くをの機能を追加してください。動作確認までしてほしいです」（2026-12-05、会話）"
}

execution: {
	sessions: {
		spec: {task: "仕様化（タスク担当）", model: "opus", effort: "利用者の会話の値", rationale: "利用者が会話で起動した Claude Code のセッション（Opus 5.5）の記録"}
		impl: {task: "S-01・S-02", model: "opus", effort: "利用者の会話の値", rationale: "claude。同じセッションの例外：手順が2つで、版の文書と配布の手順が中心のため、タスク担当が implement に従う（iss-00706 と同じ）"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（spec-reviewer）", after: "S-01", model: "opus", effort: "medium"}
		gate: {role: "最終品質ゲート（quality-gate-reviewer）", after: "S-01", model: "opus", effort: "medium"}
	}
}
