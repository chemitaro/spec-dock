package spec

goal: "マージできる PR（CI 合格、最終品質ゲートの closure.md、実ブラウザーの数と写し）。マージは統括。"

steps: {
	"S-01": {title: "compose の拡張（plan の outer・limits・breaks、返り値の rows）と、幅を選ぶ部品 views/allgraph/arrange.js の planArrange、node のテスト（D-01、D-02）", realizes: ["R-02", "R-03", "R-04", "R-09", "F-02"], status: "doing", session: "impl_calc"}
	"S-02": {title: "ページの計画の状態、arrange()（動きなし・即時）、fitCamera、基準の Scope、busy と無効、大きさ・データ・文脈の規則、道具の列、specdockArrangeAudit とページのテスト（D-03、D-04、D-05、D-07）", realizes: ["R-01", "R-02", "R-03", "R-05", "R-06", "R-07", "R-09", "F-01", "F-02"], status: "todo", after: ["S-01"], session: "impl_page"}
	"S-03": {title: "動きの部品 views/graph/move.js の切り出し（graph.js の振る舞いは変えない）、横断の構造の並べ直しの動き、reduced motion、動いている間の測り直しの停止、allgraph.css とページのテスト（D-06）", realizes: ["R-08", "R-10", "F-01"], status: "todo", after: ["S-02"], session: "impl_page"}
	"S-04": {title: "実ブラウザーの確かめ（本人の環境の横断の構造、1440 × 900 と 390 × 844、明・暗）と report の数", realizes: ["R-03", "R-05", "R-09"], status: "todo", after: ["S-03"], session: "impl_page"}
}

tests: {
	"T-01": {title: "compose（node）：plan なしの結果が今と同じ（今のテストと、代表の入力での深い比較）。plan.outer と plan.limits が折返しの幅として効く。rows の ids と starts。記録した breaks で項目が広くなっても行が変わらない。ids が違う枠は plan の幅で折り返す（tests/js/dashboard_allgraph_compose.mjs と test_dashboard_allgraph_compose.py を足す）", verifies: ["R-02", "R-04"]}
	"T-02": {title: "planArrange（node、実の layout と合成の measure）：図なしの親に画面の比率に近い図の子が3つの例で、子の枠が2つ以上並ぶ行があり、倍率が既定の配置より大きい。図ごとの measure が24回以下、枠ごと・一番外の compose の評価が24回以下。決定的。枠の順・親子・項目の順が既定と同じ。図のないとき（範囲に見せる Scope なし）は並べ幅だけ。prev の幅を current に使う（tests/js/dashboard_allgraph_arrange.mjs と test_dashboard_allgraph_arrange.py）", verifies: ["R-03", "R-09", "F-02"]}
	"T-03": {title: "ページ（fake DOM）：押すと plan が入り、routes の増えが、幅の変わった図のリポジトリの数と同じ（図のあるリポジトリの数以下）で、measures が 24 × その数以下、world の書き換えは1回。その後のズーム・パン・100%・fit・0 キー・選択で frames・rows・wraps・routes・measures が変わらない。新しい revision で plan の幅と rows が保たれ measures が増えない。高さだけの変化で選び直す。配置の待ちの間に大きさが落ち着いたら、待ちがなくなってから選び直す。動いている間に画面を離れて戻っても、印の測り直しが働き animating が false。範囲を変えると plan が消え既定の幅に戻る。読み込みの途中は disabled で押しても plan ができない。同じ予測の再押下で routes が増えない。安全策で前の routing の結果に戻る。押す→動かす→大きさの変化で倍率と基準の位置を保つ。図がない・領域が 0 のときは何もしない（tests/js/dashboard_allgraph_arrange_screen.mjs と test_dashboard_allgraph_arrange_screen.py）", verifies: ["R-02", "R-03", "R-05", "R-06", "R-07", "R-09", "F-02"]}
	"T-04": {title: "道具の列：arrange と fit のボタンの順・名前・title・ラベル・tool-group、onClick と 0 キーのつながり、mount の aria-label（今の allgraph の道具の列のテストを直す）", verifies: ["R-01"]}
	"T-05": {title: "動き（fake DOM と fake の時計）：動いている間の枠と箱の transform と is-arranging、200ms の後に消える、reduced motion で即時、動いている間は checkRows の再配置がない、終わってから1回測る、途中の操作（ズーム・再押下・新しい revision）で終わりの状態になる、フォーカスが同じ (repo, id) に戻る", verifies: ["R-08", "F-01"]}
	"T-06": {title: "構造の図の今のテスト（test_dashboard_graph_*.py、とくに arrange・arrange_screen・motion）が通る。move.js の切り出しで直すのは import の確かめだけ", verifies: ["R-10"]}
	"T-07": {title: "実ブラウザー：押す前後の倍率（配置を変えずに収めると比べる）、全体が領域に収まる、兄弟が横に並ぶ行の数（side）、予測と実際の倍率、specdockEdgeAudit の合計と specdockCmdAudit が悪くならない、lastArrange の ms、ズーム後に配置が変わらない、高さだけの変化で選び直す、ブラウザーのエラー 0、横のスクロールなし、写し", verifies: ["R-03", "R-05", "R-06", "R-09"]}
}

verification: """
	各手順の後：`uv run pytest tests/unit/presentation/ -k "allgraph or graph_arrange or graph_motion or graph_js or graph_toolbar or view_input"`（足したテストのファイルを含む）。
	最後に `make lint`、`uv run pytest`（全体）。worktree の `.venv` は Python 3.12（3.14 では tests/cli_runtime/test_os_support_retirement.py の9件が既存の理由で失敗する）。
	実ブラウザー（S-04）：`uv build --wheel` の wheel を新しい一時の venv に入れ、状態の置き場の写しと別のポートで `spec-dock dashboard serve` を立てる（iss-00682 の S-04 と同じ立て方。道具の環境と常駐のダッシュボードは変えない）。Chrome は `--disable-features=MacAppCodeSignClone` で起動し、CDP の `Browser.close` で閉じる。写しとスクリプトは worktree の `.workbench/browser/`（Git の外）。report には個人のリポジトリ名を書かない（数と、匿名の記号だけ）。
	"""

rollback: "PR を戻す（ダッシュボードの静的な資産とテストだけの変更）。"

exit: "PR がマージできる状態で、CI が通り、最終品質ゲートの closure.md があり、report.md に実ブラウザーの数と写しの道、残る無駄（beam search の要否の材料）がある。マージは統括。"

gates: {
	checkpoints: {
		"CP-1": {
			last_step: "S-01"
			range:     "開始のコミット（ae3b522f3）から S-01 の終わりのコミットまで"
			reviewers: ["code-reviewer opus / medium"]
			reason:    "実装の担当が Codex から Claude に替わる。S-02 以降が compose と planArrange の契約に乗るので、先に確かめる"
		}
	}
	final_quality_gate: {
		scope:          "この Issue の変更：開始のコミット（ae3b522f3）から S-04 の終わりまで"
		perspectives:   ["requirements-closure", "test-adequacy", "e2e-user-flow"]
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
		spec:      {task: "仕様化（タスク担当）", model: "opus", effort: "medium", rationale: "統括が方針 §2 のタスク担当 × standard の行から選んだ（依頼書。Opus 5.5 / medium）"}
		impl_calc: {task: "実装（S-01）", model: "gpt-6.2-sol", effort: "medium", rationale: "codex。テストで確かめられる純粋な計算（方針の表「実装担当（テストで確かめられる実装）」× standard）。依頼書が Codex を優先とした。確認の画面や入れ子の起動の拒否で止まったら、タスク担当が引き継ぐ（coding-task 手順5）"}
		impl_page: {task: "実装（S-02、S-03）と実ブラウザーの確かめ（S-04）", model: "claude-opus-5-5", effort: "medium", rationale: "claude。画面の JS・CSS は方針の表「フロントエンド」× standard で Opus 5.5 / medium（依頼書が `--agent claude --model claude-opus-5-5` と指定）。タスク担当と同じモデルだが、手順が3つで、allgraph.js（1500行）の読み込みを別の文脈に分けるため、別のセッションにする（同じセッションの例外は使わない）"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（S-01 を始める前に合格させる。after は型の都合で最初の手順を指す）", after: "S-01", model: "opus", effort: "high"}
		code: {role: "区切りのレビュー CP-1", after: "S-01", model: "opus", effort: "medium"}
		gate: {role: "最終品質ゲート", after: "S-04", model: "opus", effort: "medium"}
	}
}
