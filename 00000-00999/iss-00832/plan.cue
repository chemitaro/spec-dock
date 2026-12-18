package spec

goal: "132c1013d24f5dc09d2b324e9b73e1cfbe84440d の保存契約を維持して 明示設定した送信元から通知する。"
steps: {
	"S-01": {title: "送信元 CLI・設定保存と読取、宛先判定と Orca アダプタを T-01、T-07 で作る", realizes: ["R-02", "R-03", "R-05"], status: "todo", session: "impl"}
	"S-02": {title: "版別記録、POST 成功後の通知と詳細 GET を T-02〜04 で結ぶ", realizes: ["R-01", "R-02", "R-03", "R-04", "F-01", "F-02", "R-05"], status: "todo", after: ["S-01"], session: "impl"}
	"S-03": {title: "保存と通知の表示を分け T-05 と配布 CLI ガイドに設定・解除・未設定時の扱いを反映する", realizes: ["R-03", "R-04", "R-05"], status: "todo", after: ["S-02"], session: "ui"}
	"S-04": {title: "版を変えず配布物の回帰を T-06 で確認する", realizes: ["R-01", "R-04"], status: "todo", after: ["S-03"], session: "impl"}
}
tests: {
	"T-07": {title: "隔離した HOME/XDG で set、上書き、dry-run、clear、引数不正、破損、リンク、読取不能を検査。端末環境を仕込み未設定時の起動0回と理由、設定直後の --from 一致、拒否後も省略再送なしを POST・記録・GET・DOM で確認", verifies: ["R-05", "R-04"]}
	"T-01": {title: "session・bot の許可境界、65文字、改行、空白、群、未指定を表で検査。stub の argv 全体、本文に秘密の目印なし、終了0/非0・未発見・権限・2秒超と子の回収を検査", verifies: ["R-02", "R-03"]}
	"T-02": {title: "隔離 HTTP で保存、同文訂正、回収、追記を行い履歴・呼出数・起動時の保存内容と別プロセスでの排他取得を照合。旧版の競合、Origin 拒否、余分なキー、部分失敗、GET では0件増", verifies: ["R-01", "R-02"]}
	"T-03": {title: "全失敗を注入し HTTP 200、todo show --json と collect --expect-revision の終了0を確認。応答喪失と再起動で再送なし", verifies: ["R-03", "F-01"]}
	"T-04": {title: "記録の内容・権限、別版・別 repo、リンク・破損・書込不能、通知順逆転を詳細 GET と突合。回答の版は不変", verifies: ["R-04", "F-02"]}
	"T-05": {title: "DOM で全結果の保存直後・再表示、記録不能、旧応答、通信切断、二度押し、回収状態の独立を確認", verifies: ["R-03", "R-04"]}
	"T-06": {title: "新規 wheel を隔離環境に入れ sender の help と配布 JS、親の保存から stub 受理と再表示までを確認", verifies: ["R-01", "R-04"]}
}
verification: "送信を期待する試験は合成の専用送信元を設定。各手順で対象 pytest の Red→Green を記録。既存の回答試験を含め、送信経路を既定で fake に固定。実プロセス試験は一時 PATH の stub だけに限定。合成 catalog、専用 state_root、一時ポートを使い実 Orca・実 todo・47800 に触れない。provider 資産の inventory と既存試験も照合し consumer は更新しない。"
rollback:     "dashboard sender --clear で通知を停止できる。既存回答をそのまま回収し、ローカル記録は残して無視する。"
exit:         "全テストと同一 SHA の関門が合格し report.md に結果を残す。実機の有効化・確認は統括の後続運用。版更新は別 Issue。"
// モデルと推論
execution: {
	sessions: {
		spec: {task: "仕様化", model: "gpt-6.3-astra", effort: "medium", rationale: "統括の起動値"}
		impl: {task: "バックエンドと配布", model: "gpt-6.3-astra", effort: "low", rationale: "policy §2 の試験可能な実装"}
		ui: {task: "画面と案内", model: "claude-opus-5-5", effort: "medium", rationale: "policy §2 のフロントエンド"}
		gate: {task: "最終品質ゲート", model: "gpt-6.3-astra", effort: "low", rationale: "4手順中3手順が OpenAI"}
	}
	reviews: {
		spec_primary: {role: "仕様合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終合否", after: "S-04", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終追加", after: "S-04", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}
gates: {
	checkpoints: "途中のコード審査なし。既存保存形式は不変。"
	scope:       "基点から S-04 まで全差分。統括指定の high を優先。両審査で review-run に google gemini-web neon を並行追加し effort と billing は省略。未取得理由を記録。主審合格、追加の P0/P1 は修正か証拠で反論。"
	test_commands: ["make lint", "uv run pytest"]
	record_paths: []
	second_opinion:   "review-run"
	route:            "openai gpt-6.3-astra high"
	merge:            "agent"
	merge_permission: "2026-12-14 本人「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。同一候補の最終品質ゲートと PR CI の合格後に統括がマージする。"
}
test_commands:    gates.test_commands
record_paths:     gates.record_paths
second_opinion:   gates.second_opinion
merge:            gates.merge
merge_permission: gates.merge_permission
