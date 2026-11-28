package spec

goal: "マージできる PR（CI 合格、最終品質ゲートの closure.md、実ブラウザーの写し）。マージは統括。"

steps: {
	"S-01": {title: "探索の部品 views/graph/arrange.js と node のテスト（D-01）", realizes: ["R-02", "R-05"], status: "done", session: "impl"}
	"S-02": {title: "ページの幅の状態、arrange()（動きなし）、fitCamera、道具の列、大きさ・データ・文脈の規則、specdockArrangeAudit とページのテスト（D-02、D-03、D-05、D-06）", realizes: ["R-01", "R-02", "R-03", "R-04", "R-05", "R-07"], status: "done", after: ["S-01"], session: "owner"}
	"S-03": {title: "並べ直しの動き、reduced motion、動いている間の測り直しの停止、フォーカスの戻し、graph.css とページのテスト（D-04）", realizes: ["R-06"], status: "done", after: ["S-02"], session: "owner"}
	"S-04": {title: "実ブラウザーの確かめ（この repo の構造の図、1440 × 900 と 390 × 844、明・暗）と report", realizes: ["R-02", "R-05"], status: "todo", after: ["S-03"], session: "owner"}
}

tests: {
	"T-01": {title: "arrange.js：評価の回数が budget 以下、決定的、評価した中で倍率が最大、順位の同点の決め方、単調でない例、keepCurrent の判定（node、tests/js/dashboard_graph_arrange.mjs と tests/unit/presentation/test_dashboard_graph_arrange.py）", verifies: ["R-02", "R-05"]}
	"T-02": {title: "実の layout で：独立した 120 Scope・表示 1200 × 600 の選んだ倍率が W=1200 の倍率より大きい。選んだ W の配置が layout(…, {width: W}) と同じ。依存のあるまとまりを含む文書でも評価は24回以下（node）", verifies: ["R-02", "R-05"]}
	"T-03": {title: "ページ（fake DOM）：押すと measures ≤ 24・routes +1・plan が入る。その後のズーム・パン・100%・fit・0 キー・選択で routes・measures・座標・wraps が変わらない。新しい revision で layoutWidth が保たれ measures が増えない。高さだけの変化で選び直す。範囲・木・focus の変更で plan が消える。木では measures・routes が増えず上限 200%。図がないときは何もしない。command band があるとき、広い W を選んだ後に領域を狭めると、今の配置の幅より狭い W を選べる。押す→動かす→大きさを2回変えても倍率と基準の位置を保つ（安全策に入ったときも）。同じ折返しの resize の後に元の大きさへ戻すと、もう一度選び直す", verifies: ["R-02", "R-03", "R-04", "R-07"]}
	"T-04": {title: "道具の列：arrange と fit のボタンの順・名前・title・ラベル、onClick と 0 キーのつながり（今の toolbar のテストを直す）。golden の写し tests/fixtures/issue614/graph_dom_golden.json の各ショットの tools を、新しい道具の列に作り直す（tools 以外の値は変えない）", verifies: ["R-01"]}
	"T-05": {title: "動き（fake DOM と fake の時計）：動いている間の transform と is-arranging、200ms の後に消える、reduced motion で即時、動いている間は checkRows の再配置がない、終わってから1回測る、途中の操作で終わりの状態になる、フォーカスが同じ Scope に戻る", verifies: ["R-06"]}
	"T-06": {title: "実ブラウザー：押す前後の倍率（配置を変えずに収めると比べる）、全体が領域に収まる、specdockEdgeAudit と specdockCmdAudit が悪くならない、lastArrange の ms、ズーム後に配置が変わらない、ブラウザーのエラー 0、横のスクロールなし、写し", verifies: ["R-02", "R-03", "R-05"]}
}

verification: """
	各手順の後：`uv run pytest tests/unit/presentation/test_dashboard_graph_arrange.py tests/unit/presentation/test_dashboard_graph_toolbar.py tests/unit/presentation/test_dashboard_graph_js.py tests/unit/presentation/test_dashboard_graph_fit.py tests/unit/presentation/test_dashboard_graph_golden.py tests/unit/presentation/test_dashboard_graph_command_screen.py tests/unit/presentation/test_dashboard_graph_command_motion.py tests/unit/presentation/test_dashboard_view_input.py`（S-02 以降は、足したページのテストのファイルも）。
	最後に `make lint`、`uv run pytest`（全体）。
	実ブラウザー（S-04）：`uv build --wheel` の wheel を新しい一時の venv に入れ、状態の置き場の写しと別のポートで `spec-dock dashboard serve` を立てる（iss-00676 の D-05 と同じ立て方。道具の環境と常駐のダッシュボードは変えない）。Chrome は `--disable-features=MacAppCodeSignClone` で起動し、CDP の `Browser.close` で閉じる。
	"""

rollback: "PR を戻す（ダッシュボードの静的な資産とテストだけの変更）。"

exit: "PR がマージできる状態で、CI が通り、最終品質ゲートの closure.md があり、report.md に実ブラウザーの数と写しの道がある。マージは統括。"

gates: {
	checkpoints: {
		"CP-1": {
			last_step: "S-01"
			range:     "開始のコミットから S-01 の終わりのコミットまで"
			reviewers: ["code-reviewer opus / medium"]
			reason:    "実装の担当が Codex からタスク担当に替わる。S-02 以降が arrange.js の契約に乗るので、先に確かめる"
		}
	}
	final_quality_gate: {
		scope:          "この Issue の変更：開始のコミットから S-04 の終わりまで"
		perspectives:   ["requirements-closure", "test-adequacy", "ui-behavior"]
		test_commands:  ["make lint", "uv run pytest"]
		record_paths:   []
		second_opinion: "none"
		reviewer:       "quality-gate-reviewer opus / medium"
	}
	merge:            "agent"
	merge_permission: "本人の言葉「スペックドック自体、あなたの方でマージしながら進めてください」（2026-11-14、owner-log の SpecDock のスレッド。統括の依頼書 2026-11-28 の引用）。マージは統括が行い、タスク担当はマージしない"
}

execution: {
	sessions: {
		spec:  {task: "仕様化（タスク担当）", model: "opus", effort: "medium", rationale: "統括が方針 §2 のタスク担当 × standard の行から選んだ（依頼書）"}
		impl:  {task: "実装（S-01）", model: "gpt-6.2-sol", effort: "medium", rationale: "codex。テストで確かめられる純粋な計算（方針の表「実装担当（テストで確かめられる実装）」× standard）。依頼書が Codex を可とした。確認の画面や入れ子の起動の拒否で止まったら、タスク担当が引き継ぐ（coding-task 手順5）"}
		owner: {task: "実装（S-02、S-03）と実ブラウザーの確かめ（S-04）", model: "opus", effort: "medium", rationale: "画面の JS・CSS は方針の表「フロントエンド」× standard で Opus 5.5 / medium。実装担当がタスク担当と同じモデルになるので、coding-task の規則で同じセッションの例外にする（別のセッションの利点がない）。S-04 は確かめと記録"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（S-01 を始める前に合格させる。after は型の都合で最初の手順を指す）", after: "S-01", model: "opus", effort: "high"}
		code: {role: "区切りのレビュー CP-1", after: "S-01", model: "opus", effort: "medium"}
		gate: {role: "最終品質ゲート", after: "S-04", model: "opus", effort: "medium"}
	}
}
