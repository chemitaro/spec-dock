package spec

goal: "マージできる PR（CI 合格、最終品質ゲートの closure.md あり）。パッケージの置き換え方に依らず、常駐のダッシュボードが決まった時間のうちに終了コード75で終わる。"

steps: {
	"S-01": {title: "serve の版の確認で、読めない版を確かめの後に変化として扱い、間隔の定数と前面の知らせを足す（D-01、D-02）。ランタイムのテスト T-01〜T-04 を先に書く", realizes: ["R-01", "R-02", "R-03", "R-04", "R-05", "F-02"], status: "todo", session: "impl"}
	"S-02": {title: "実際の importlib.metadata で別のプロセスの serve --service を動かす統合テスト T-05 を足し、終わり方の import の失敗があれば直す（D-03、D-04）", realizes: ["R-01", "R-03", "F-01"], status: "todo", after: ["S-01"], session: "impl"}
	"S-03": {title: "reference_cli.md の『版の更新』（提供側と dogfood）と static-inventory.json の行を直す（D-05）。T-06", realizes: ["R-04"], status: "todo", after: ["S-02"], session: "impl"}
}

tests: {
	"T-01": {title: "版を読む関数が \"0.9.10\"、None、None… → serve(--service) が SystemExit(75)、在りかの記録が消える（tests/cli_runtime/test_issue691_serve_version_missing.py）", verifies: ["R-01"]}
	"T-02": {title: "\"1\"、None、\"1\"… → 止めの合図まで動き終了コード0。None の直後に別の版 → 75", verifies: ["R-02", "R-03"]}
	"T-03": {title: "前面の serve：\"0.5.0\"、None、None… → 動き続け、標準エラーの知らせが1回、API の installed_version が null、restart_required が true。started_version が None のときは終わらない", verifies: ["R-05", "F-02"]}
	"T-04": {title: "VERSION_CHECK_SECONDS == 15.0、VERSION_CONFIRM_SECONDS == 5.0、ServeTiming の既定がこれら（tests/unit/domain/test_dashboard_service.py に足す）", verifies: ["R-04"]}
	"T-05": {title: "統合テスト：写した site/ を丸ごと移すと別のプロセスの serve --service が15秒のうちに終了コード75で終わり記録が消える。dist-info を 1.0.1 にすると 75（tests/integration/test_issue691_service_version_missing.py）", verifies: ["R-01", "R-03", "F-01"]}
	"T-06": {title: "reference_cli.md の提供側と dogfood がバイト一致し、『版の更新』に 15秒と見つからない場合がある。inventory の行が今のハッシュで、0.9.11 のバイトを known_old に持ち、installation update のテストが通る", verifies: ["R-04"]}
}

verification: """
	各手順：その手順のテストのファイルを `uv run pytest <ファイル>` で、既存の `tests/cli_runtime/test_issue530_serve_service.py` と `tests/unit/domain/test_dashboard_service.py` も。S-03 の後：`uv run pytest tests/integration tests/unit/infra`。
	最後に `make lint`、`uv run pytest`（全体）。
	"""

rollback: "PR を戻す。導入の後なら、前の版の wheel に戻し、常駐は `launchctl kickstart -k` で起動し直す（統括・利用者）。"

exit: "PR がマージできる状態で、CI が通り、最終品質ゲートの closure.md があり、report.md に原因と根拠がある。マージは統括役が行う。"

gates: {
	checkpoints: {}
	checkpoints_note: "なし。3手順の小さな変更で、テストで確かめられる。最終品質ゲートで足りる"
	final_quality_gate: {
		scope:          "この Issue の変更：開始のコミットから S-03 の終わりまで"
		perspectives:   ["requirements-closure", "test-adequacy", "correctness"]
		test_commands:  ["make lint", "uv run pytest"]
		record_paths:   []
		second_opinion: "none"
		reviewer:       "quality-gate-reviewer opus / medium"
	}
	merge:            "agent"
	merge_permission: "本人の言葉「スペックドック自体、あなたの方でマージしながら進めてください」（2026-11-14、owner-log の SpecDock のスレッド。統括役の依頼書 2026-11-29）"
	merge_note:       "統括役がマージする。タスク担当はマージしない"
}

execution: {
	sessions: {
		owner: {task: "原因の調べ、仕様化、レビュー、最終品質ゲート、PR", model: "opus", effort: "medium", rationale: "統括役が方針の「タスク担当 × standard」から選んだ（依頼書 2026-11-29）。起動した側の値の記録"}
		impl:  {task: "実装（S-01〜S-03）", model: "gpt-6.2-sol", effort: "medium", rationale: "codex。テストで確かめられる Python のランタイムの変更。依頼書と方針の表（GPT-6.2 Sol / medium）。確認の画面で止まったら、coding-task の手順でタスク担当が引き取る"}
	}
	reviews: {
		spec: {role: "仕様のレビュー", after: "S-01", model: "opus", effort: "high"}
		gate: {role: "最終品質ゲート", after: "S-03", model: "opus", effort: "medium"}
	}
}
