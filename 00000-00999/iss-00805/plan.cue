package spec

goal: "0.9.18 の公開候補を検証し、統括へ引き渡す。"
steps: {
	"S-01": {title: "版、移行案内、inventory と旧版からの更新試験", realizes: ["R-01", "R-02", "R-03"], status: "doing", session: "impl", text: "T-01〜03 と指定の4コマンドの成功を確認し、コミットして push する。"}
}
tests: {
	"T-01": {title: "版4か所と末尾改行を検査", verifies: ["R-01"]}
	"T-02": {title: "旧版の前置き、見出し順、新節の語、写しのバイトを照合", verifies: ["R-02"]}
	"T-03": {title: "9件の新旧ハッシュ、隔離 consumer の変更集合と退避、旧版試験を確認", verifies: ["R-03"]}
}
verification: "仕様は自己点検。区切りのレビューなし。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 で検証。統括が別途手配する最終品質ゲートは 9612f8f0eab41d13c3fe18d7149705e35a722732..S-01 の先端で requirements-closure、test-adequacy、release-rollback を確認する。"
test_commands: ["make lint", "uv lock --check", "uv run pytest tests/integration -k release", "uv run pytest tests/"]
record_paths: []
second_opinion: "none"
merge:          "agent"
rollback:       "公開前は候補を取り下げる。導入後は展開を停止し、配布資産を更新した場合は9件を元に戻して 0.9.17 の wheel を再導入する。"
exit:           "S-01 の push と統括への報告まで。最終品質ゲートと PR は後続担当に引き渡す。"
execution: {
	sessions: {
		spec: {task: "仕様化", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "統括が light の仕様化に指定"}
		impl: {task: "S-01", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "統括が試験で検証できる版更新を同じセッションに指定"}
	}
	reviews: gate: {role: "最終品質ゲート review-run", after: "S-01", provider: "anthropic", model: "claude-opus-5-5", effort: "low"}
}
