package spec

goal: "0.9.16 の公開候補を検証し、承認後の配布まで担当を分けて進める。"
steps: {
	"S-01": {title: "版、移行案内、inventory と旧版からの更新試験をまとめて検証し push", realizes: ["R-01", "R-02", "R-03"], status: "done", session: "impl", text: "T-01〜03 と全コマンド成功後に push して統括へ返す。PR は作らない。"}
	"S-02": {title: "統括がマージ後に本人の承認を得てからタグ、wheel、uv tool install、常駐と47800の資産を確認", realizes: ["R-04"], status: "done", after: ["S-01"], session: "owner", text: "この Mac の環境を変えるため S-01 の担当は実行しない。T-04 成功で完了。"}
}
tests: {
	"T-01": {title: "4か所の版と改行を確認", verifies: ["R-01"]}
	"T-02": {title: "旧版の前置き、見出し順、節の語と写しを比較", verifies: ["R-02"]}
	"T-03": {title: "4件の新旧ハッシュと隔離 consumer の更新・退避結果を照合し旧版試験も通す", verifies: ["R-03"]}
	"T-04": {title: "D-04 のタグ、導入版、常駐と配信内容の照合", verifies: ["R-04"]}
}
verification: "light。仕様は自己点検。区切りのレビューなし。統括が S-01 後に別起動する最終品質ゲートは b8f279b0b7acc7112f5917fcb161ddcc7af7d277..S-01 の先端。requirements-closure、test-adequacy、release-rollback を確認し同一 SHA の試験成功後に PR。仕様レビュー・コードレビュー・最終品質ゲートでは毎回Geminiを使う（review-execution.md）。"
test_commands: ["make lint", "uv lock --check", "uv run --python 3.12 pytest tests/integration -k release", "uv run --python 3.12 pytest"]
record_paths: []
second_opinion:   "none"
merge:            "agent"
merge_permission: "「スペックドック、そしてエージェント.mdファイルです。エージェンツのリポジトリ、これらは開発ツールでありプロダクトではないため、私の方でレビューせず、あなたの方で管理、ファイナルゲート通ったものについてはレビューしながら進めてください。レビューしてマージしながら進めてください」2026-12-13 JST、Company OS の統括との会話"
rollback:         "公開前は候補を取り下げる。導入後は実験を停止し、更新した4資産を v0.9.15 のバイトに戻して旧 wheel を再導入する。dogfood では #728 の2資産も対象。"
exit:             "S-01 の push で Phase A+B を引き渡す。統括が最終品質ゲート、PR、マージと承認後の S-02 を終えたら work finish。"
execution: {
	sessions: {
		spec: {task: "仕様化", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "統括が policy §2 の light で起動"}
		impl: {task: "S-01", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "統括の依頼により試験で確認できる小変更を仕様化と同じセッションで担当"}
		owner: {task: "S-02", model: "統括の既存セッション", effort: "統括の設定", rationale: "本人承認後に統括が実施"}
	}
	reviews: gate: {role: "最終品質ゲート review-run", after: "S-01", provider: "anthropic", model: "claude-opus-5-5", effort: "low"}
}
