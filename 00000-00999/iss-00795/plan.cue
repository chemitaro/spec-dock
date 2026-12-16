package spec

goal: "選択中と active clear 後のどちらからでも、安全に休止し再開できる。"
phase_a_base: "6b8c9b46be4fe8dc368d1b5c300b8dfced3d6440"
method: "sdd。人工例で残存ラベルを再現済み。共有ラベルと直接記録の一連の操作を一人で検証する。"
steps: {
	"S-01": {title: "work pause を CLI と配布文書に追加する", realizes: ["R-01","R-02","R-03","F-01","F-02"], status: "todo", session: "impl", text: "D-01〜03。T-01〜04 を Red → Green で実装し、v2 出力・終了値・実際の保存内容・表示・配布物が一致したら完了。途中審査なし。", command: "uv run pytest tests/cli_runtime/test_issue795_work_pause.py tests/cli_runtime/test_issue431_dependency_active.py tests/cli_runtime/test_issue432_work_start.py tests/cli_runtime/test_issue432_work_finish.py tests/unit/infra/test_provider_distribution.py"}
}
tests: {
	"T-01": {title: "3種で選択あり・empty と印あり・なしの組合せ、dry-run、再実行を比較。対象以外、担当者、HEAD、branch、仕様、未保存の変更を保ち、同期要求なし", verifies: ["R-01"]}
	"T-02": {title: "Start → active clear で印残存 → pause → 同じ branch で Start。JSON・直接記録・リンク・fake GitHub・snapshot・Dashboard の ready/blocked/doing と親集計を照合", verifies: ["R-01","R-02"]}
	"T-03": {title: "拒否条件全件、壊れた記録、他 worktree、版と期待値、ロック内競合、削除拒否・応答喪失・反映失敗・記録差替え・リンク警告を注入し出口、効果、復旧と新記録保護を確認", verifies: ["R-03","F-01","F-02"]}
	"T-04": {title: "help、テキスト、配布スキルと CLI 表、inventory と隔離導入後の内容、Clear・Start・Finish の回帰を確認", verifies: ["R-02"]}
}
verification: "tests/ 配下だけを pytest で実行。tests/conftest.py の保護下で tmp_path、WriteWorld、fake gh と人工 snapshot を使う。実データ、実同期、launchctl、常駐 Dashboard を使わない。"
execution: {
	sessions: {
		spec: {task: "Phase A 仕様化", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "統括が ctx_9812177486c2 で起動した値"}
		impl: {task: "Phase B S-01", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "policy §2 の自動検証できる CLI 実装。付随する説明も同じ担当が揃える"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "実装と同じ選定基準の別担当"}
	}
	reviews: {
		spec_primary: {role: "仕様合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終合否", provider: "anthropic", model: "claude-opus-5-5", effort: "medium"}
		final_secondary: {role: "最終追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
	gemini: "仕様と最終の各回に別枠で Gemini 4 Neon（google、gemini-web、neon、推論指定なし）。review-run の共通 queue と review-execution §1 に従い、結果又は未取得理由を記録する。"
}
gates: {
	checkpoints: "なし。単一手順の全差分を最終で審査する。"
	scope: "phase_a_base から S-01 完了候補まで。仕様・最終とも review-run で並行審査。主審合格、追加の P0/P1 は修正又は証拠で反論。最終は同じ clean SHA で全テスト終了0。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","security-baseline"]
	test_commands: ["make lint","uv run pytest tests/"]
	record_paths: []
	second_opinion: "review-run"
	route: "統括指定で仕様・最終とも追加は openai gpt-6.3-astra high。"
	merge: "agent"
	merge_permission: "2026-12-14 本人「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」（統括依頼 ctx_9812177486c2、iss-00757 plan.cue）。最終品質ゲートと PR の CI 合格後に統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
