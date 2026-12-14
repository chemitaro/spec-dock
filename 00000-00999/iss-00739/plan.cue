package spec

goal: "最後に caller を配布し、利用者の経路で受け入れる。epic-00733 の D-01〜D-07 を適用する。"
steps: {
	"S-01": {title: "指定した一ファイルを新規・更新で配布する", realizes: ["R-01","F-01"], status: "todo", after: [], session: "impl", text: "T-01 で R-01 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "新規と旧版の隔離 consumer、wheel 内容、適用前後のハッシュ", command: "uv run pytest -k 'installation or static or distribution'"}
	"S-02": {title: "通常・途中・依存変更から後処理まで通す", realizes: ["R-02","F-01"], status: "todo", after: ["S-01"], session: "impl", text: "T-02 の統合試験と統括確認後の製品実測で R-02 の全条件と F-01 の安全な停止を確認して完了。実測なしでは保留。途中レビューなし。", observation: "配布物での結合試験、iss-00734 の API・画面の再観測、復旧手順の実演", command: "uv run pytest tests/integration"}
}
tests: {
	"T-01": {title: "指定した一ファイルを新規・更新で配布する際の正常系と失敗時の観測", verifies: ["R-01","F-01"], text: "新規と旧版の隔離 consumer、wheel 内容、適用前後のハッシュ。固定公開 SHA の caller だけを .github に追加し、show、dry-run、既知旧版、未知変更、リンク、保全、再更新、uninstall と他 worktree 不変を確認する。 配布実物から edited、日次の回数、権限、固定 SHA、dispatch の互換性を検査。"}
	"T-02": {title: "通常・途中・依存変更から後処理まで通す際の正常系と失敗時の観測", verifies: ["R-02","F-01"], text: "配布物での結合試験、iss-00734 の API・画面の再観測、復旧手順の実演。Epic の全行を新規・更新で照合。初回ラベル、Dependabot 相当、手動リンク、依存の追加・完了・再開・解除、既定宛てと途中、表示失敗と回復、選択と todo、所要分数を報告する。 製品版の実測は統括確認後に gh run view RUN_ID --json jobs,conclusion,url と各 HEAD の statuses・画面を照合。D-02 の実行別明細と月換算を report.md に残す。60秒と61秒、複数 job、既存690分と691分、残枠不明の計算・導入保留を照合。"}
}
verification: "全手順を impl が順に担当する。各手順は該当テストを新設・選択して失敗を先に確認し、修正後に選択件数と合格を記録する。新設名は指定の -k または統合テストの範囲に含める。外部操作は統括が確認した実装段階の範囲のみ。"
rollback: "リリースとマージを保留し、保全先から戻す。失敗箇所を担当へ返す。"
exit: "全手順と最終品質ゲートに合格し、受入証跡を report.md に記録する。未確認なら後続に引き渡さない。"
execution: sessions: {
	spec: {provider: "codex", task: "仕様化の記録", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が起動。初版 ctx_07d63ca0a261 と同じ値で2026-12-14 改訂（ctx_3622239ae857、policy §2）。Phase A のみ"}
	impl: {provider: "codex", task: "Phase B の実装と試験", model: "gpt-6.3-astra", effort: "medium", rationale: "policy §2 のテストで確かめる実装担当。仕様作成とは別セッション"}
	gate: {provider: "codex", task: "Phase C の最終品質ゲート実行と PR 作成", model: "gpt-6.3-astra", effort: "medium", rationale: "policy §2 のテスト可能な実装と同じ基準。独立した合否レビューは実装と逆の会社"}
}
// 関門
gates: {
	checkpoints: "なし。各手順の観測後、全てを最終品質ゲートで扱う"
	scope: "各製品 Issue の開始コミットから最終手順までの全差分。同じ SHA で全検査の exit 0 と合否レビューの合格を確認し、追加担当の P0/P1 は修正または根拠付きで反論する。報告はカタログで自動保存"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","security-baseline","release-rollback"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	second_opinion: "chatgpt"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_3622239ae857）「うん、引き続きあなたの方で統括を引き継ぎ、そしてうん、お願いします。あなたの方で、うんですね、まあワーカーにタスクのですね、実装など割り振りする。そしてマージをしながら進めてください。このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。2026-12-13 本人（Company OS 統括との会話、iss-00740/plan.cue）「スペックドック、そしてエージェント.mdファイルです。エージェンツのリポジトリ、これらは開発ツールでありプロダクトではないため、私の方でレビューせず、あなたの方で管理、ファイナルゲート通ったものについてはレビューしながら進めてください。レビューしてマージしながら進めてください」。2026-12-12 本人指示（本リポジトリ AGENTS.md、統括回答 msg_4b17e4a0f1b2）により検証後は本人確認なしでエージェントがマージする。本件では本人の明示指示を strict の一般規則より優先し、同一 SHA の最終品質ゲートと PR の CI 合格を確認した統括だけがマージする。仕様・実装担当はマージしない。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
// モデルと推論。実装は OpenAI、合否レビューは Anthropic。
reviewers: {
	specification: {primary: "anthropic claude-opus-5-5 high", additional: "openai gpt-6.3-astra high", substitute: "なし"}
	checkpoint: "なし"
	final: {primary: "anthropic claude-opus-5-5 high", additional: "ChatGPT Latest Extra High", substitute: "openai gpt-6.3-astra high"}
}
