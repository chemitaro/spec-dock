package spec

goal: "0.9.22 の公開候補を検証し、統括へ引き渡す。"
steps: {
	"S-01": {title: "版、移行案内、inventory と旧版からの更新試験", realizes: ["R-01", "R-02", "R-03"], status: "in_progress", session: "impl", text: "T-01〜03 と指定の3コマンドの成功を確認し、コミットして push する。"}
}
tests: {
	"T-01": {title: "版4か所と末尾改行を検査", verifies: ["R-01"]}
	"T-02": {title: "旧版の前置き、見出し順、新節の語、写しのバイトを照合", verifies: ["R-02"]}
	"T-03": {title: "3件の新旧ハッシュ、隔離 consumer の変更集合と退避、旧版試験を確認", verifies: ["R-03"]}
}
verification: "Python 3.11 で手元の検査後に PR の全件 CI を確認する。"
test_commands: ["make lint", "uv lock --check", "uv run pytest tests/integration -k release"]
record_paths: []
execution: sessions: impl: {task: "S-01", provider: "codex", model: "gpt-6.3-astra", effort: "low", rationale: "統括指定の版更新"}
