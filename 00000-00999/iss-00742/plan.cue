package spec

phase_a_base: "442f9dfba4769d97d8cbbdc4f1e2e07e0b147853"
goal: "FQG-005 の再現例と同種の違反を、公開 CLI と一括結果の両方で区別する。"
steps: {
	"S-01": {title: "ラベル部分取得時の拒否と不明を一括・単件で揃える", realizes: ["R-01","R-02","F-01","F-02"], status: "todo", after: [], session: "impl", text: "AC1〜AC4 を一つの判定変更として扱う。T-01〜03 の失敗を先に記録し、D-01・02 を適用。全行の期待値と既存回帰、lint の合格で完了。途中レビューなし。", observation: "tests/cli_runtime/test_pr_gate.py の github、page、gate と evaluate_batch の結果", command: "uv run pytest tests/cli_runtime/test_pr_gate.py && make lint"}
}
tests: {
	"T-01": {title: "両モードで拒否される組合せ（AC1・AC3）", verifies: ["R-01","R-02","F-01"], text: """
			既定宛て iss-00003、本文 Fixes #7、M=C={7}。完全な空ラベルは close/WRONG_LINK、例外付きは no-close/NO_CLOSE_LINK（ともに target=iss-00003）、labels=null は mode・target が null で WRONG_LINK。全て exit 3。未確定では本文だけ、手動だけ、正誤混在 {3,7}、M 欠落で本文 #7、C 欠落で手動 #7 も WRONG_LINK。
			複数 ID（iss-00003-iss-00007）と非正規 iss-3 はリンク有無とも INVALID_BRANCH。ID なし・epic-00003・init-00003 で L 非空なら INVALID_BRANCH。非既定宛て iss-00003 で L={3} または {7} は NON_DEFAULT_BASE。個別の共通拒否・競合なしで比較する。
			"""}
	"T-02": {title: "片方が通り得る場合と部分ページ（AC2・AC3）", verifies: ["R-01","R-02","F-02"], text: """
			未確定、競合なしで、既定宛て iss-00003 に正しい #3 の本文のみ・手動のみ（各 C={3}）、またはリンクなしは exit 5。ID なし・epic・init・非既定宛ての各リンクなしも 5。B=M=空、C={7} だけでも 5。labels キー欠落、null、件数不一致、途中ページ失敗で例外未観測の各形で #7 の誤リンクと #3 の正リンクを比較し 3 と 5 を区別する。断片に例外があれば #3 でも NO_CLOSE_LINK で 3、リンクなしなら 5。完全取得の正常な通常・例外は既存の安定確認後に 0。
			"""}
	"T-03": {title: "独立の違反と PR 間の競合（AC3・AC4）", verifies: ["R-02","R-01","F-01","F-02"], text: """
			未確定の誤リンクに fork、独自の題名指示、曖昧な指示、別 repo を個別に重ね D-01 の共通理由を確認。未確定で C のみ #3 を持つ PR と通常で #3 を閉じる別 PR は双方 CONFLICT。片方に個別の WRONG_LINK がある競合ではそれを保ち相手は CONFLICT。競合しない未確定の別 PR は READ_FAILED。同じ fake 入力で一括の各 Verdict と各番号を指定した CLI を比較する。
			"""}
}
verification: "外部通信なし。全行で終了値と verdict、拒否・不明では reason と error.code、mode、target、head/base を照合する。部分取得時は待ちなし、Batch.complete=false、書込なし、effects=[]、生の題名・本文の出力なし。既存の test_partial_connection_facts、収束試験も含めて実行し、Red と Green の件数・結果を report.md に残す。"
rollback: "問題があれば引渡しを止め、当該変更を戻す。GitHub データの復元は不要。"
exit: "全条件と最終品質ゲートを満たし、統括が PR の CI とマージを確認して iss-00736 へ渡す。"
execution: sessions: {
	spec: {provider: "codex", task: "Phase A 仕様化", model: "gpt-6.3-astra", effort: "high", rationale: "統括が ctx_d497b7383ac2 で起動した値の記録。policy.md §2"}
	impl: {provider: "codex", task: "Phase B S-01 の実装と試験", model: "gpt-6.3-astra", effort: "medium", rationale: "統括指定。fake で判定表を検証できる"}
	gate: {provider: "codex", task: "Phase C 最終品質ゲートと PR 作成", model: "gpt-6.3-astra", effort: "medium", rationale: "policy.md §2 に従い実装と同じ選択基準"}
}
gates: {
	checkpoints: "なし"
	scope: "phase_a_base から S-01 完了までの全差分。候補の同一 SHA で合否レビュー合格と統合試験を含む全コマンドの exit 0 を要求する。仕様と報告は自動保存。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","security-baseline","api-contract"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	second_opinion: "none"
	merge: "agent"
	merge_permission: "2026-12-14 本人（iss-00735/plan.cue、統括依頼 ctx_3622239ae857）「うん、引き続きあなたの方で統括を引き継ぎ、そしてうん、お願いします。あなたの方で、うんですね、まあワーカーにタスクのですね、実装など割り振りする。そしてマージをしながら進めてください。このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。統括だけが closure.md の合格 SHA と PR HEAD の一致、github-pr-checks の合格（CI 実績あり）を確認してマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
reviewers: {
	specification: {primary: "anthropic claude-opus-5-5 high", additional: "なし", substitute: "なし"}
	checkpoint: "なし"
	final: {primary: "anthropic claude-opus-5-5 medium", additional: "なし", substitute: "なし"}
}
