package spec

goal: "関連付けの生成と読み取り専用の検査を共通化する。epic-00733 の D-02・D-03 を適用する。"
steps: {
	"S-01": {title: "対応先を一意に定める", realizes: ["R-01","F-01"], status: "todo", after: [], session: "impl", text: "T-01 で R-01 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "CLI、GraphQL 全ページとコミット一覧の fake", command: "uv run pytest -k 'pr_gate or pr_link or canonical_readiness or finish'"}
	"S-02": {title: "依存と完了前の条件を再使用する", realizes: ["R-02","F-01"], status: "todo", after: ["S-01"], session: "impl", text: "T-02 で R-02 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "合成構造と隔離 catalog、既存 readiness テスト、作業ツリーなしの installed CLI", command: "uv run pytest -k 'pr_gate or pr_link or canonical_readiness or finish'"}
}
tests: {
	"T-01": {title: "対応先を一意に定める際の正常系と失敗時の観測", verifies: ["R-01","F-01"], text: "CLI、GraphQL 全ページとコミット一覧の fake。pr link の出力と pr gate の判定が D-02 の全行で一致する範囲を確認し、後者だけが必要とする GitHub の事実も区別する。例外では iss・epic・init の各種で既定と非既定、接尾辞あり・なしを組み合わせ、ready だけ合格、未解消・未知・種別違いは赤。通常の epic・init は赤。 全9語×大小・コロン・改行・#N・同一／他 owner/repo#N・URL・列挙を本文、題名、中間／最終コミットとスカッシュ候補に投入。#15（C 空、Fixes #5）、同一番号の独自指示、連結時の新規指示、例外の各経路と競合相手だけの指示は赤。本文の同一対象の転記、手動のみ、Refs の例外は他条件成立時に緑。最終ページ欠落・上限超過・全文欠損は不明。 偽時計で #11 の [1]→[6]→空→[1] を各遷移ごとに再現し、初回一致後の反転、手動との重複、4秒で一致し6秒で安定、最後の一回だけ一致、永続不一致を照合。初回の緑ゼロ、読取最大4回、未収束の合格ゼロ。単件と一括で比較。"}
	"T-02": {title: "依存と完了前の条件を再使用する際の正常系と失敗時の観測", verifies: ["R-02","F-01"], text: "合成構造と隔離 catalog、既存 readiness テスト、作業ツリーなしの installed CLI。作業中かつ blocked、祖先、取りやめ、外部、未知と READY が既存 ready と一致。通常は子孫不明、形式衝突、未同期、CUE エラーで非0。旧形式と警告は設計どおり。"}
}
verification: "全手順を impl が順に担当する。各手順は該当テストを新設・選択して失敗を先に確認し、修正後に選択件数と合格を記録する。新設名は指定の -k または統合テストの範囲に含める。外部操作は統括が確認した実装段階の範囲のみ。"
rollback: "非0と理由を返して停止し、入力修正後に再取得。書込なし。"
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
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","security-baseline","api-contract"]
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
