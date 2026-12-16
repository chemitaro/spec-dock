package spec

goal: "0.9.19 の一つの Epic で、本人の判断が回収・反映されたことを説明可能にする。"
slices: {
	"epic-00781": {
		covers: ["R-01", "R-02", "R-03", "R-04", "R-05", "R-06", "R-07", "F-01", "F-02"]
		session: "coord"
		text:    "読む・答える・回収するの一連の結果を同一 ID で検証する。A（iss-00782）と B（iss-00783）の独立検証後に C（iss-00784）で統合し、D（iss-00785）で配布と通し検証。手順と試験は Epic の割当を各子で具体化。"
	}
}
verification: "人工の2リポジトリで、図入りの六項目の判断シートと旧来の題だけの表示、本人の訂正、担当による回収、追記、再回収、古い受取 ID での完了拒否、反映と完了までを DOM・CLI・保存履歴で突合。描画失敗、版競合、通信断、拒否時も調べる。仮置きの幅は390px。mac 採用時は R-06 とその割当・幅の検証だけ外し、関連する仕様と説明を同期し再審査。"
rollback:     "新規の回答を止め、既存の回答は履歴を読める版で保全・回収する。記録を削除せず、Epic の復旧手順に従う。"
exit:         "Phase A は両 Scope の check と仕様審査を記録して統括へ。製品の達成は後日、Epic の通し試験・配布検証・マージと CTO 向け手順の引渡しを確認した時点。版の公開・実環境導入は別管理。"

// モデルと推論。統括依頼、model-effort/policy.md §2
execution: {
	sessions: {
		spec: {task: "この Initiative・Epic の Phase A のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_49696f13345a で起動した事実"}
		coord: {task: "子の割当、統合、版の分離とマージ判断", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "方針の統括枠"}
		child: {task: "子 Issue ごとの仕様作成", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "方針の仕様枠。実装しない"}
		a: {task: "A の記録・CLI", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "記録と入出力を自動比較できる"}
		b: {task: "B の描画", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "既存 DS を使い DOM と通信を自動検査。実装と主審の会社を分ける"}
		c: {task: "C の回答経路と画面", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "状態と HTTP・DOM の結合を自動検査。指定の主審と別会社"}
		d: {task: "D の通し試験と配布検証", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "隔離環境の自動検査が中心"}
		docs: {task: "D の配布文書と skill", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "方針の文書担当"}
		gate: {task: "各 Issue の Phase C と PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "各実装と別セッションで同一候補を再現し検査"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終品質ゲートの合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終品質ゲートの追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "仕様・コード・最終の全回に並行追加", provider: "google", backend: "gemini-web", model: "neon", effort: "指定なし"}
	}
}
// 関門
gates: {
	checkpoints: "途中のコードレビューはなし。各 Issue の全差分を最終品質ゲートで審査。D は文書1手順、通し試験と配布検証の2手順なので実装多数は Codex。"
	scope:       "親の Phase A は base 215e5cb7a70f16643d09f99b3d612aa3e6dd44fc で両 Scope の CUE 一式と決定を固定。各子は開始時の base から clean な最終候補まで。0.9.18 の取り込み後も共通部の差分を照合。最終統合は D で A〜D の組合せを通す。"
	perspectives: ["functional-correctness", "requirements-closure", "test-adequacy", "compatibility-regression", "reliability-recovery", "integration-boundaries", "performance-capacity", "security-baseline"]
	test_commands: ["make lint", "uv run pytest"]
	record_paths: []
	records:          "各 Scope の canonical report.md に証跡を残す。Git の報告専用変更なし。"
	second_opinion:   "review-run"
	route:            "統括指定で仕様・最終とも Opus 5.5 high 主審、GPT-6.3 Astra high 追加。別途 Gemini 4 Neon 並行（effort・billing 引数なし）。review-execution §1 の予約・preview 全件照合・承認・recover を守り、未取得は理由を記録。ChatGPT・Oracle・Deep Research は使わない。"
	pass:             "review-run の同じ対象で主審の検証済み合格、追加の全 P0/P1 を修正または証拠で反論、未確認範囲なし。2回で残れば統括へ。最終は同じ SHA で全試験 exit 0 と PR CI 合格を確認する。"
	merge:            "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_49696f13345a に引用）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。このリポジトリで最終品質ゲートと PR CI 合格を確認した統括がマージする。Phase A では行わない。"
}
test_commands:    gates.test_commands
record_paths:     gates.record_paths
second_opinion:   gates.second_opinion
merge:            "agent"
merge_permission: gates.merge_permission
