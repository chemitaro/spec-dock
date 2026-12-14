package spec

goal: "依存の変更を維持したまま再検査を要求する。epic-00733 の D-05 を適用する。"
steps: {
	"S-01": {title: "実変更の成功から一度だけ通知する", realizes: ["R-01","F-01"], status: "todo", after: [], session: "impl", text: "T-01 で R-01 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "mutation と dispatch の fake 呼出順・回数", command: "uv run pytest -k 'dependency'"}
	"S-02": {title: "通知の部分成功を復旧できるようにする", realizes: ["R-02","F-01"], status: "todo", after: ["S-01"], session: "impl", text: "T-02 で R-02 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "JSON envelope とテキスト、API 操作履歴", command: "uv run pytest -k 'dependency'"}
}
tests: {
	"T-01": {title: "実変更の成功から一度だけ通知する際の正常系と失敗時の観測", verifies: ["R-01","F-01"], text: "mutation と dispatch の fake 呼出順・回数。導入済みの追加・解除は既定 ref に各一回。未導入・dry-run・不変・変更失敗・不明の送信はゼロ。 既定 develop、祖先変更と複数 PR で1回、ツリー欠落・改変・不明は送信ゼロで partial。"}
	"T-02": {title: "通知の部分成功を復旧できるようにする際の正常系と失敗時の観測", verifies: ["R-02","F-01"], text: "JSON envelope とテキスト、API 操作履歴。権限拒否、判別不能な 404、無効化、応答喪失で changed=true と辺の成功が残り、通知の失敗・不明と exit 6 がわかる。 受付後に巡回なし・集約・検査失敗・時間切れでも完了を表示せず、実行履歴と最新 HEAD 照合を案内。自動再送ゼロ。"}
}
verification: "全手順を impl が順に担当する。各手順は該当テストを新設・選択して失敗を先に確認し、修正後に選択件数と合格を記録する。新設名は指定の -k または統合テストの範囲に含める。外部操作は統括が確認した実装段階の範囲のみ。"
rollback: "partial と変更済みの辺を表示し、巡回だけ起動する。"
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
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","security-baseline","compatibility-regression"]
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
