package spec

// 計画（Issue）。型 specdock/v1。

goal: "マージできる PR（CI 合格、最終品質ゲートの closure.md、PC とスマホのスクリーンショット）。マージは統括。"

steps: {
	"S-01": {title: "アイコン fitWidth（core/ui.js）と arrangeHtml の rewrap のボタン（draw.js）、両方の画面の renderBar の引数、帯のテストと golden の直し（D-01）", realizes: ["R-05"], status: "done", session: "impl"}
	"S-02": {title: "plan の kind（D-02）と構造の図の rewrap・relayout の分岐（D-03、D-05）、構造の図のページのテスト", realizes: ["R-01", "R-03", "R-04", "R-06", "F-01", "F-02"], status: "done", after: ["S-01"], session: "impl"}
	"S-03": {title: "横断の構造の plan の kind（D-02）と rewrap・relayout と stepLayout の待ちの分岐（D-04、D-05）、横断の構造のページのテスト", realizes: ["R-02", "R-03", "R-04", "R-06", "F-01", "F-02"], status: "done", after: ["S-02"], session: "impl"}
	"S-04": {title: "実ブラウザーの確かめ（PC とスマホ、構造の図と横断の構造）、スクリーンショットと数、report の記録（D-06）", realizes: ["R-05"], status: "done", after: ["S-03"], session: "impl"}
	"S-05": {title: "幅のカメラ widthCamera（D-07）を両方の画面の rewrap（same・resize を含む）に使い、ページのテスト（T-10）を足し、実ブラウザーのスクリーンショットを撮り直して report を直す（統括の確認による仕様の変更）", realizes: ["R-07", "R-01", "R-02"], status: "doing", after: ["S-04"], session: "impl"}
}

tests: {
	"T-01": {title: "帯（tests/js/dashboard_graph_toolbar.mjs と test_dashboard_graph_toolbar.py、test_dashboard_allgraph_arrange_screen.py の帯を見る所。今の data-act の並びと arrange の直後に fit を見る正規表現を、新しいボタンの分だけ直す）：収めるの組が [arrange, rewrap, fit] の順、rewrap は class `tool is-icon`、title と aria-label が「今の幅と倍率に合わせて並べ直す」、中身が svg だけ、fitWidth の path が帯のほかのアイコンと違う。構造の図の木の形と横断の構造の読み込みの途中で rewrap が disabled。golden の帯の HTML の差がこのボタンの分だけ", verifies: ["R-05"]}
	"T-02": {title: "構造の図のページ（fake DOM、tests/js/dashboard_graph_arrange_screen.mjs と test_dashboard_graph_arrange_screen.py）：plan なしで z100 の後に rewrap → 幅 = seenWidth、wraps 同じ、routes 増えない。arrange の後に rewrap → plan {kind: width, width: round(seenWidth ÷ s)}、s 同じ、layout の opts.width = その幅、見ていた Scope の画面の縦の位置が 1px 以内で同じ。zout の後に rewrap → その倍率の幅。木の形で disabled、押しても変わらない。F-01：表示領域がとても小さい（arrangeView の幅か高さが 0 以下。今の arrange の tiny-room と同じ作り）ときに押しても plan・カメラ・counts が変わらない。F-02：ビューが隠れている（hiddenView）ときに押しても変わらない", verifies: ["R-01", "F-01", "F-02"]}
	"T-03": {title: "構造の図のページ：rewrap の後のズーム・パン・0 キーで plan と wraps が同じで routes が増えない。新しいデータ（revision）で plan が同じで、layout の opts.width が plan の幅、routes は +1（今の fit の plan の test_new_data_keeps_the_chosen_width と同じ）。範囲を変えると plan が null。rewrap → arrange で kind fit、arrange → rewrap で kind width", verifies: ["R-03"]}
	"T-04": {title: "構造の図のページ：rewrap の後に高さだけ 25% 以下の変化で measures・routes が増えず s と位置が同じ。幅の変化で plan の幅が新しい round(seenWidth ÷ s)、s 同じ。今の fit の plan の resize のテスト（800→500、800→740 など）が通る", verifies: ["R-04"]}
	"T-05": {title: "構造の図のページ：rewrap の直後に箱の transform があり、200ms 進めると transform がなく終わりのカメラ。reduced motion では直後に終わりの状態", verifies: ["R-06"]}
	"T-06": {title: "横断の構造のページ（fake DOM、tests/js/dashboard_allgraph_arrange_screen.mjs と test_dashboard_allgraph_arrange_screen.py）：plan なしで z100 の後に rewrap → frames 同じ、layouts 増えない。arrange の後に rewrap → plan {kind: width, outer: W − 16, graph: bodyWidth(W, 深さ)}、s 同じ、見ていた Scope の画面の縦の位置が同じ。zout の後の rewrap でその倍率の W。読み込みの途中で disabled。F-01：表示領域の幅か高さが 0 以下で押しても plan・カメラ・stats が変わらない。F-02：ビューが隠れているときに押しても変わらない", verifies: ["R-02", "F-01", "F-02"]}
	"T-07": {title: "横断の構造のページ：rewrap の後のズーム・パン・0 キーで plan が同じで routes が増えない。新しいデータで plan が同じで、各リポジトリの図の幅が plan の graph のまま（routes は新しいデータの分の +1、今の fit の plan のテストと同じ）。範囲を変えると plan が null。rewrap ↔ arrange の種類の置き換え。高さだけの小さな変化で composes・layouts・measures が増えない。幅の変化で新しい W。読み込みの途中の幅の変化の後、終わってから width の plan のまま新しい W。動き（200ms で終わる、reduced motion）", verifies: ["R-03", "R-04", "R-06"]}
	"T-08": {title: "全体：`make lint`、`uv run pytest`（今の構造の図・横断の構造・帯・表示メニュー・動きのテストを含む）", verifies: ["R-05"]}
	"T-10": {title: "幅のカメラ（構造の図と横断の構造のページ）：arrange の後、zout の後、zin の後に rewrap → world の幅 × s が見える幅以下なら world の左端の画面の位置 ≥ 7 かつ右端 ≤ clientWidth − 7、見ていた Scope の縦の位置が 1px 以内で同じ。world が見える幅より広い場合は左端が 8（作れる場合）。same の場合も横が合う。幅の変化の resize の後も同じ規則。動きの終わり（200ms）のカメラが widthCamera", verifies: ["R-07"]}
	"T-09": {title: "実ブラウザー（S-04、D-06）：PC とスマホ × 構造の図と横断の構造で、arrange の後の rewrap の前後のスクリーンショットと、倍率・plan・全体の幅・見える幅の数。スマホの帯でボタンが見えてタップで押せる", verifies: ["R-01", "R-02", "R-05", "R-07"]}
}

verification: """
	各手順の後：`uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu or toolbar or motion"`（足したテストのファイルを含む）。
	最後に `make lint`、`uv run pytest`（全体）。worktree の `.venv` は Python 3.12。
	実ブラウザー（S-04）：D-06 のとおり。wheel・venv・写した状態は worktree の `.workbench/coding-task/iss-00692/` に置き、別のポート（例 47820）で立てる。道具の環境と常駐のダッシュボード（47800）は変えない。Playwright 1.49.1 は iss-00690 の worktree の `.workbench/coding-task/iss-00690/repro/` に入っている（node_modules を使ってよい）。終わったら立てたサーバーを止める。report にはリポジトリ名を書かない。
	"""

rollback: "PR を戻す（ダッシュボードの静的な資産とテストだけの変更）。"

exit: "PR がマージできる状態で、CI が通り、最終品質ゲートの closure.md があり、report.md に実ブラウザーの確かめ（スクリーンショットの名前と数）がある。マージは統括。"

gates: {
	checkpoints: {}
	final_quality_gate: {
		scope:          "この Issue の変更：開始のコミット（8f507427c）から S-05 の終わりまで"
		perspectives:   ["requirements-closure", "test-adequacy", "regression"]
		test_commands:  ["make lint", "uv run pytest"]
		record_paths:   ["spec-dock/initiatives/00000-00999/iss-00692/report.md"]
		second_opinion: "none"
		reviewer:       "quality-gate-reviewer opus / medium"
	}
	merge:            "agent"
	merge_permission: "本人の言葉「スペックドック自体、あなたの方でマージしながら進めてください」（2026-11-14、owner-log の SpecDock のスレッド。統括の依頼書 2026-11-29 の引用）。マージは統括が行い、タスク担当はマージしない"
}

execution: {
	sessions: {
		spec: {task: "仕様化（タスク担当）", model: "opus", effort: "medium", rationale: "統括が方針 §2 のタスク担当 × standard の行から選んだ（依頼書。Opus 5.5 / medium）"}
		impl: {task: "実装（S-01〜S-05）と実ブラウザーの確かめ", model: "claude-opus-5-5", effort: "medium", rationale: "claude。画面の JS は方針の表「フロントエンド」× standard で Opus 5.5 / medium（依頼書が `--agent claude --model claude-opus-5-5` と指定）。タスク担当と同じモデルだが、依頼書が実装担当の起動を求め、graph.js・allgraph.js（各 1500〜1900 行）の読み込みと実ブラウザーの確かめを別の文脈に分けるため、別のセッションにする"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（S-01 を始める前に合格させる。after は型の都合で最初の手順を指す）", after: "S-01", model: "opus", effort: "high"}
		gate: {role: "最終品質ゲート", after: "S-05", model: "opus", effort: "medium"}
	}
}
