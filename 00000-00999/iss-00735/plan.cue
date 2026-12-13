package spec

goal: "関連付けの生成と読み取り専用の検査を共通化する。epic-00733 の D-02・D-03 を適用する。"
steps: {
	"S-01": {title: "対応先を一意に定める", realizes: ["R-01","F-01"], status: "todo", after: [], session: "impl", text: "T-01 で R-01 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "CLI、GraphQL 全ページとコミット一覧の fake", command: "uv run pytest -k 'pr_gate or pr_link or canonical_readiness or finish'"}
	"S-02": {title: "依存と完了前の条件を再使用する", realizes: ["R-02","F-01"], status: "todo", after: ["S-01"], session: "impl", text: "T-02 で R-02 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "合成構造と隔離 catalog、既存 readiness テスト、作業ツリーなしの installed CLI", command: "uv run pytest -k 'pr_gate or pr_link or canonical_readiness or finish'"}
}
tests: {
	"T-01": {title: "対応先を一意に定める際の正常系と失敗時の観測", verifies: ["R-01","F-01"], text: "CLI、GraphQL 全ページとコミット一覧の fake。pr link の出力と pr gate の判定が D-02 の全行で一致する範囲を確認し、後者だけが必要とする GitHub の事実も区別する。例外では iss・epic・init の各種で既定と非既定、接尾辞あり・なしを組み合わせ、ready だけ合格、未解消・未知・種別違いは赤。通常の epic・init は赤。"}
	"T-02": {title: "依存と完了前の条件を再使用する際の正常系と失敗時の観測", verifies: ["R-02","F-01"], text: "合成構造と隔離 catalog、既存 readiness テスト、作業ツリーなしの installed CLI。作業中かつ blocked、祖先、取りやめ、外部、未知と READY が既存 ready と一致。通常は子孫不明、形式衝突、未同期、CUE エラーで非0。旧形式と警告は設計どおり。"}
}
verification: "各手順は該当テストを新設・選択して失敗を先に確認し、修正後に選択件数と合格を記録する。新設名は指定の -k または統合テストの範囲に含める。外部操作は統括が確認した実装段階の範囲のみ。"
rollback: "非0と理由を返して停止し、入力修正後に再取得。書込なし。"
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
