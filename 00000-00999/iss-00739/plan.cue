package spec

goal: "最後に caller を配布し、利用者の経路で受け入れる。epic-00733 の D-01〜D-07 を適用する。"
steps: {
	"S-01": {title: "指定した一ファイルを新規・更新で配布する", realizes: ["R-01","F-01"], status: "todo", after: [], session: "impl", text: "T-01 で R-01 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "新規と旧版の隔離 consumer、wheel 内容、適用前後のハッシュ", command: "uv run pytest -k 'installation or static or distribution'"}
	"S-02": {title: "通常・途中・依存変更から後処理まで通す", realizes: ["R-02","F-01"], status: "todo", after: ["S-01"], session: "impl", text: "T-02 で R-02 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "配布物での結合試験、iss-00734 の API・画面の再観測、復旧手順の実演", command: "uv run pytest tests/integration"}
}
tests: {
	"T-01": {title: "指定した一ファイルを新規・更新で配布する際の正常系と失敗時の観測", verifies: ["R-01","F-01"], text: "新規と旧版の隔離 consumer、wheel 内容、適用前後のハッシュ。固定公開 SHA の caller だけを .github に追加し、show、dry-run、既知旧版、未知変更、リンク、保全、再更新、uninstall と他 worktree 不変を確認する。"}
	"T-02": {title: "通常・途中・依存変更から後処理まで通す際の正常系と失敗時の観測", verifies: ["R-02","F-01"], text: "配布物での結合試験、iss-00734 の API・画面の再観測、復旧手順の実演。Epic の全行を新規・更新で照合。初回ラベル、Dependabot 相当、手動リンク、依存の追加・完了・再開・解除、既定宛てと途中、表示失敗と回復、選択と todo、所要分数を報告する。"}
}
verification: "各手順は該当テストを新設・選択して失敗を先に確認し、修正後に選択件数と合格を記録する。新設名は指定の -k または統合テストの範囲に含める。外部操作は統括が確認した実装段階の範囲のみ。"
rollback: "リリースとマージを保留し、保全先から戻す。失敗箇所を担当へ返す。"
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
