package spec

phase_a_base: "215e5cb7a70f16643d09f99b3d612aa3e6dd44fc"
method: "sdd。現行 v1 と CLI の入出力から期待値を確定できる。"
steps: {
	"S-01": {title: "判断材料の不足を保存前に返す", realizes: ["R-01","R-02","F-01"], status: "todo", session: "impl", text: "D-01。T-01、02 で AC1〜4 と F-01 を CLI と保存先の両方で確認。", command: "uv run pytest tests/unit/domain/test_todo_record.py tests/cli_runtime/test_issue549_todo.py"}
	"S-02": {title: "旧記録を検査して補い方を知らせ、配布する説明に反映する", realizes: ["R-03","R-04"], status: "todo", after: ["S-01"], session: "impl", text: "D-02、03。T-03、04 で AC5〜7 を確認。", command: "uv run pytest tests/cli_runtime/test_issue549_todo.py tests/unit/cue/test_todo_type_parity.py tests/unit/infra/test_issue551_todo_rules.py tests/unit/infra/test_issue613_repository_nesting_docs.py tests/unit/infra/test_provider_distribution.py"}
}
tests: {
	"T-01": {title: "登録と拒否", verifies: ["R-01","F-01"], text: "人（既定と明示）と agent。全不足、単独不足（空ファイル、空白本文、0/1択、推奨の片方ずつ、空理由）、重複・未知キーを検査。本文の両経路と2・3択の成功、人の題だけ、agent 固有の不足一覧と子の制約も照合。"}
	"T-02": {title: "更新後の値で判定", verifies: ["R-02","F-01"], text: "AC3 の各拒否と同値指定、充足する種類変更・既存推奨を保つ置換、旧 decide の一括補完と AC4 を確認。失敗は通常・dry-run とも元ファイルのバイト列、ファイル一覧、changesets が不変。"}
	"T-03": {title: "警告とエラーの共存", verifies: ["R-03"], text: "旧 v1 の人工例で全状態、本文 null・空・空白、本文ありの1択や推奨なし、題だけの通常 todo と decide、子、充足例を混在。CUE あり・なし、別の壊れた記録や agent 制約違反を加えた場合も件数・両 JSON 配列・標準出力と標準エラー・終了値・保存不変を照合。"}
	"T-04": {title: "隔離した新規利用先で配布物を読む", verifies: ["R-04"], text: "配布物テストに AC7 の語句・用例とハッシュを追加。新規 wheel の非 editable 環境と一時 consumer で3コマンドの help と配置ファイルを確認。その後 D-03 の3点のみ開発ブランチに反映し、配布元・隔離先・追跡ファイルのバイト一致と #551・#613 の既存検査合格を S-02 の完了条件とする。"}
}
verification: "既存の WriteWorld と固定時計を使い、実データ・実通信なし。各手順で該当 T の Red、最小実装、Green、整理後の指定コマンドと make lint の成功を確認。必要例の skip なし。status と report.md に結果・終了値・コミットを記録し scope check で確認。"
rollback: "配布元と実装を一緒に戻す。保存形式の移行なし。"
execution: {
	sessions: {
		spec: {task: "Phase A 仕様のみ", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "統括がこの値で起動"}
		impl: {task: "Phase B S-01、02", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "policy.md §2。CLI と保存結果を自動検証でき、配布文も同じ契約に従う"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "実装と同じ選定基準の別担当"}
	}
	reviews: {
		primary: {role: "仕様・最終の合否（統括指定）", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		secondary: {role: "仕様・最終の追加（統括指定）", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
	gemini: {role: "仕様・最終の並行追加", provider: "google", backend: "gemini-web", model: "neon", arguments: "effort と billing は渡さない"}
}
gates: {
	checkpoints: "なし。両手順とも自動検証でき、移行はない。"
	scope: "phase_a_base から S-02 完了候補までの全差分と正本3点。仕様と最終は review-run で各回3者を並行実行。主審合格、未審査範囲なし、全 P0/P1 を修正または証拠で反論。追加未取得は理由を記録。最終は同じ clean SHA で全試験終了0。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	records: "正本 report.md は Git 外で自動保存。"
	second_opinion: "review-run"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_fe73e496e4fd）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。最終品質ゲートと同一候補の PR CI 合格後に統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: gates.merge
merge_permission: gates.merge_permission
exit: "Phase A は scope check と仕様審査の合格記録まで。実装後は最終品質ゲート、PR CI と統括のマージまで。収録版は統括が別途決定。"
