package spec

// 計画（Issue）。型 specdock/v1。

goal: "SpecDock 0.9.15 が出て、この環境の道具と常駐のダッシュボードに #722 と #725 の直しが届く。"

steps: {
	"S-01": {title: "版・migration.md・inventory・fixture・統合テスト（D-01〜D-03）", realizes: ["R-01", "R-02", "R-03"], status: "done", session: "impl", text: "完了：T-01〜T-03 が通る。検証：`uv run --python 3.12 pytest tests/integration -k release`、`uv lock --check`、`make lint`。区切りのレビューなし。"}
	"S-02": {title: "マージの後の配布と確かめ（D-04）：タグ、wheel、uv tool install、常駐の版、47800 の資産", realizes: ["R-04", "F-01", "F-02"], status: "done", after: ["S-01"], session: "spec", text: "完了：T-04。マージの後に対話の進行担当（このセッション）が行う。"}
}

tests: {
	"T-01": {title: "統合テスト：版の4か所が 0.9.15", verifies: ["R-01"]}
	"T-02": {title: "統合テスト：migration.md の見出しの並び、0.9.15 の節の語、v0.9.14 の前置きの一致、提供側と dogfood の一致", verifies: ["R-02"]}
	"T-03": {title: "統合テスト：inventory の2行、v0.9.14 の consumer の installation update で2つだけ変わる、前の版の更新の試験が通る", verifies: ["R-03"]}
	"T-04": {title: "マージの後：タグがマージのコミット、`spec-dock --version` と常駐の版が 0.9.15、47800 の資産に新しい語がある", verifies: ["R-01", "R-04"]}
}

verification: """
- 区切りのコードレビュー：なし。
- 最終品質ゲート：S-01 の後、開始のコミットから S-01 の終わりまで。quality-gate-reviewer（Opus 5.5 / medium。standard の方針の値）。追加の観点：requirements-closure、test-adequacy、release-rollback。second_opinion: none。
- test_commands：`make lint`、`uv run --python 3.12 pytest`（手元の既定の Python 3.15 では変更と関係のない test_os_support_retirement.py の9件が失敗するため、CI に近い 3.12 で全体を回す。iss-00711 と同じ）。
- record_paths：なし（仕様と report.md は Git の外）。
- merge：agent。merge_permission：このリポジトリの AGENTS.md は「Keep the repository's human PR merge gate」「a human performs the merge」と書くが、リポジトリの持ち主である利用者が 2026-12-12 の会話で、spec-dock についてはこのゲートを外し、エージェントの判断でのマージを明示に許した（下の言葉）。利用者の明示の指示はリポジトリの指示より優先する（利用者の全体の指示 ~/.claude/CLAUDE.md の冒頭）。この許可で #722・#725 をマージ済み。AGENTS.md の文言を今の運用に合わせる直しは、この Issue の範囲の外（report.md の Follow-ups に記録する）。利用者の言葉：利用者「私が については再度のツールであるため、ユーザーの権限は必要なく、あなたの方で判断し、あなたの方でマージすることが可能です」（2026-12-12、会話）と「もしアップデートの対応が必要なのであれば、アップデートを実施してほしいです」（2026-12-12、会話）。
"""

rollback: "タグ前なら PR を revert。導入の後なら、(1) この PR を main で `git revert` する PR を作ってマージし、dogfood の `spec-dock/system/spec-dock-version` と `spec-dock/docs/migration.md` を 0.9.14 のバイトに戻す（0.9.14 の inventory は 0.9.15 のバイトを知らず、`canonical check` が `STATIC_ASSET_INVALID` で止まるため。iss-00711 の migration.md の戻し方と同じ）、(2) `uv tool install --force` で v0.9.14 の wheel に戻す（常駐は版の変化で起動し直す）。ほかのリポジトリで 0.9.15 の `installation update` をした後なら、その更新の PR を同じく revert する。"
exit: "PR がマージされ、タグ・道具の環境・常駐が 0.9.15 で、47800 が新しい資産を配る。`spec-dock work finish iss-726` で閉じる。"

execution: {
	sessions: {
		spec: {task: "仕様化と S-02（対話の進行担当）", model: "claude-opus-5-5", effort: "利用者の会話の値", rationale: "利用者が会話で起動した Claude Code のセッション（Opus 5.5）の記録。S-02 はマージの後の導入で、利用者の道具の環境を変えるため、進行担当が行う"}
		impl: {task: "S-01", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "方針の表：版の文書と試験の小さな変更 × standard は Opus 5.5 / medium"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（spec-reviewer）", model: "opus", effort: "medium"}
		gate: {role: "最終品質ゲート（quality-gate-reviewer）", after: "S-01", model: "opus", effort: "medium"}
	}
}
