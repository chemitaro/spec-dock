package spec

goal: "同期後に選択と異常を安全に照合する。epic-00733 の D-06 を適用する。"
steps: {
	"S-01": {title: "本人が操作していない間の完了を反映する", realizes: ["R-01","F-01"], status: "todo", after: [], session: "impl", text: "T-01 で R-01 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "一時 clone と偽時計、選択の競合差込み、同期診断", command: "uv run pytest -k 'canonical_sync or todo'"}
	"S-02": {title: "人が確認すべき異常を区別する", realizes: ["R-02","F-01"], status: "todo", after: ["S-01"], session: "impl", text: "T-02 で R-02 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "合成履歴、既存 todo の読取結果とカタログ差分", command: "uv run pytest -k 'canonical_sync or todo'"}
}
tests: {
	"T-01": {title: "本人が操作していない間の完了を反映する際の正常系と失敗時の観測", verifies: ["R-01","F-01"], text: "一時 clone と偽時計、選択の競合差込み、同期診断。同期済み completed の捕捉 token だけ解除する。未保存、再開、別選択、停止、実験、未導入では解除ゼロ。"}
	"T-02": {title: "人が確認すべき異常を区別する際の正常系と失敗時の観測", verifies: ["R-02","F-01"], text: "合成履歴、既存 todo の読取結果とカタログ差分。通常マージ後の open と作業中の未解消依存が todo list に別々に出る。例外・未マージは誤登録なし。反復、再発、複数端末、再起動で記録を失わない。"}
}
verification: "各手順は該当テストを新設・選択して失敗を先に確認し、修正後に選択件数と合格を記録する。新設名は指定の -k または統合テストの範囲に含める。外部操作は統括が確認した実装段階の範囲のみ。"
rollback: "元の選択と記録を維持し、別の診断を残して新鮮な次回に再試行する。"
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
