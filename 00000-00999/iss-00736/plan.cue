package spec

goal: "公開 workflow から最新の検査と後処理を実行する。epic-00733 の D-04・D-07 を適用する。"
steps: {
	"S-01": {title: "信頼した入力だけで実行する", realizes: ["R-01","F-01"], status: "todo", after: [], session: "impl", text: "T-01 で R-01 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "workflow 構造、fake GitHub と未信頼文字列、fork、権限制限", command: "uv run pytest -k 'pr_gate or pr_workflow'"}
	"S-02": {title: "再走査で現在の HEAD とラベルを更新する", realizes: ["R-02","F-01"], status: "todo", after: ["S-01"], session: "impl", text: "T-02 で R-02 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "イベント列の fake、投稿先とログ、権限差分、公開 SHA の照合", command: "uv run pytest -k 'pr_gate or pr_workflow'"}
}
tests: {
	"T-01": {title: "信頼した入力だけで実行する際の正常系と失敗時の観測", verifies: ["R-01","F-01"], text: "workflow 構造、fake GitHub と未信頼文字列、fork、権限制限。workflow_call で呼出元だけを対象とし、固定済み CLI・ツール以外を実行しない。初回の例外ラベル確保に成功し、既存定義は不変。"}
	"T-02": {title: "再走査で現在の HEAD とラベルを更新する際の正常系と失敗時の観測", verifies: ["R-02","F-01"], text: "イベント列の fake、投稿先とログ、権限差分、公開 SHA の照合。全起動経路で pending と最終 status が当該 SHA に出る。完了の確認後だけ作業中ラベルが外れる。再開、イベントの逆順、重複、書込拒否、PR 競合解消を再現する。"}
}
verification: "各手順は該当テストを新設・選択して失敗を先に確認し、修正後に選択件数と合格を記録する。新設名は指定の -k または統合テストの範囲に含める。外部操作は統括が確認した実装段階の範囲のみ。"
rollback: "巡回失敗を明示し、原因除去後に手動で全件再走査する。"
exit: "全手順と最終品質ゲートに合格し、受入証跡を report.md に記録する。未確認なら後続に引き渡さない。"
execution: sessions: {
	spec: {provider: "codex", task: "仕様化の記録", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が起動。2026-12-13 policy §2 と dispatch ctx_07d63ca0a261 の effective を照合"}
	impl: {provider: "codex", task: "Phase B の実装と試験", model: "gpt-6.3-astra", effort: "medium", rationale: "policy §2 のテストで確かめる実装担当。仕様作成とは別セッション"}
}
gates: {
	checkpoints: "なし。各手順の観測後、全てを最終品質ゲートで扱う"
	scope: "各製品 Issue の開始コミットから最終手順までの全差分。同じ SHA で全検査とレビューを通す。報告はカタログで自動保存"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	second_opinion: "chatgpt"
	merge: "agent"
	basis: "リポジトリ AGENTS.md の本人指示（2026-12-12）を既定より優先する統括回答 msg_4b17e4a0f1b2。検証と CI 合格後の統括に限定。Phase A と実装 worker はマージしない"
}
reviewers: {
	specification: {primary: "anthropic claude-opus-5-5 high", additional: "openai gpt-6.3-astra high", substitute: "なし"}
	checkpoint: "なし"
	final: {primary: "anthropic claude-opus-5-5 high", additional: "ChatGPT Latest Extra High", substitute: "openai gpt-6.3-astra high"}
}
