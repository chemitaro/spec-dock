package spec

goal: "同期後に選択と異常を安全に照合する。epic-00733 の D-06 を適用する。"
steps: {
	"S-01": {title: "本人が操作していない間の完了を反映する", realizes: ["R-01","F-01"], status: "todo", after: [], session: "impl", text: "T-01 で R-01 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "一時 clone と偽時計、選択の競合差込み、同期診断", command: "uv run pytest -k 'canonical_sync or todo'"}
	"S-02": {title: "人が確認すべき異常を区別する", realizes: ["R-02","F-01"], status: "todo", after: ["S-01"], session: "impl", text: "T-02 で R-02 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "合成履歴、既存 todo の読取結果とカタログ差分", command: "uv run pytest -k 'canonical_sync or todo'"}
}
tests: {
	"T-01": {title: "本人が操作していない間の完了を反映する際の正常系と失敗時の観測", verifies: ["R-01","F-01"], text: "一時 clone と偽時計、選択の競合差込み、同期診断。同期済み completed の捕捉 token だけ解除する。未保存、再開、別選択、停止、実験、未導入では解除ゼロ。 自動クローズ無効と再開で MERGED かつ open を差し込み、選択・リンクが不変。"}
	"T-02": {title: "人が確認すべき異常を区別する際の正常系と失敗時の観測", verifies: ["R-02","F-01"], text: "合成履歴、既存 todo の読取結果とカタログ差分。通常マージ後の open と作業中の未解消依存が todo list に別々に出る。例外・未マージは誤登録なし。反復、再発、複数端末、再起動で記録を失わない。 #14 と #11 の履歴、PR 更新なしの完了→再開、回答済み後の再発、#15 と履歴不足、ページ断と再構築を再現。通常異常・要確認・対象外を区別し、GitHub への書込ゼロ。"}
}
verification: "全手順を impl が順に担当する。各手順は該当テストを新設・選択して失敗を先に確認し、修正後に選択件数と合格を記録する。新設名は指定の -k または統合テストの範囲に含める。外部操作は統括が確認した実装段階の範囲のみ。"
rollback: "元の選択と記録を維持し、別の診断を残して新鮮な次回に再試行する。"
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
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","security-baseline","reliability-recovery"]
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
