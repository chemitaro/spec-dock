package spec

goal: "マージできる PR（CI 合格、最終品質ゲートの closure.md、直す前後の測定）。マージは統括。"

steps: {
	"S-01": {title: "動きの終わりの順（transform・opacity を消す → world.offsetWidth を1回読む → is-arranging を外す）と、その順を確かめる node のテスト（D-01）", realizes: ["R-01", "F-01"], status: "done", session: "impl"}
	"S-02": {title: "keepsPlan と ARRANGE.heightSlack（graph/arrange.js）、構造の図と横断の構造の relayout の小さな高さの変化の枝（refit）、node とページのテスト（D-02、D-03、D-04）", realizes: ["R-02", "R-03", "F-02"], status: "done", after: ["S-01"], session: "impl"}
	"S-03": {title: "直した後の測定（wheel を一時の venv に入れ、写した状態と別のポートで、WebKit の iPhone の模擬と Chromium のモバイルの模擬で、構造の図と横断の構造の全ての範囲）と report の前後の表（D-05）", realizes: ["R-01", "R-04"], status: "doing", after: ["S-02"], session: "impl"}
}

tests: {
	"T-01": {title: "moveItems（node、fake の world と fake の時計）：時間で終わる場合と finish() で途中で終わる場合の両方で、最後の item の style の書き換え → world.offsetWidth の読み取り（1回）→ is-arranging を外す → apply(to) → onEnd の順。cancel は読み取りも onEnd もしない。今の動きのテスト（200ms で終わる、reduced motion、途中の操作）が通る", verifies: ["R-01", "F-01"]}
	"T-02": {title: "keepsPlan（node）：幅が同じで差が 0%・25% ちょうど・25% を少し超える、幅が 1px 違う、view.h が 0・NaN・undefined、高くなる方向と低くなる方向", verifies: ["R-02", "F-02"]}
	"T-03": {title: "構造の図のページ（fake DOM、tests/js/dashboard_graph_arrange_screen.mjs と test_dashboard_graph_arrange_screen.py）：押した後に高さだけ 800→740 で measures・routes が増えず、plan の幅と wraps が同じで、倍率が fitScale。ズームの後の 800→740 で倍率と位置が同じ。800→720→660→580 と続けて（seenHeight は 784→704→644→564、ずれは 10%・18%・28%）、580 で初めて measures が増える。800→740→800 の往復で、どちらでも measures が増えず、倍率がいまの領域の fitScale になる（戻ったときも収め直す）。今の 800→500、幅の変化、戻る（back）、範囲・形・焦点のテストが通る", verifies: ["R-02", "R-03"]}
	"T-04": {title: "横断の構造のページ（fake DOM、tests/js/dashboard_allgraph_arrange_screen.mjs と test_dashboard_allgraph_arrange_screen.py）：押した後に高さだけ 900→800 で measures・routes・composes が増えず、plan と frames・rows・wraps が同じで、倍率が fitScale。ズームの後で倍率と位置が同じ。続けた変化で 25% を超えたら選び直す。900→800→900 の往復で、どちらでも measures が増えず、倍率がいまの領域の fitScale になる。読み込みの途中の大きさの変化の今のテスト、900→600、幅の変化のテストが通る", verifies: ["R-02", "R-03"]}
	"T-05": {title: "全体：`make lint`、`uv run pytest`（今の構造の図・横断の構造・表示メニュー・道具の列のテストを含む）", verifies: ["R-03"]}
	"T-06": {title: "実ブラウザーの測定（S-03）：WebKit の iPhone 13 の模擬で、構造の図と横断の構造 × 次・今・全体で、範囲の変更、「整えて収める」3回、高さの変化 10 回（390×664 ⇄ 390×740、差は約 11%）。動かした要素（.gx-box、.gx-frame、.gx-clean、.ax-repo）を対象とする transition が動きの間も後も 0（線の層の opacity の戻りと、押す前からの無限の印の animation は数えない）、高さの変化で measures・routes が増えない、メモリーが増え続けない、crash がない。Chromium のモバイルの模擬で長いタスクの合計。直す前の数と並べる", verifies: ["R-01", "R-04"]}
}

verification: """
	各手順の後：`uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu or motion"`（足したテストのファイルを含む）。
	最後に `make lint`、`uv run pytest`（全体）。worktree の `.venv` は Python 3.12。
	実ブラウザー（S-03）：`uv build --wheel --out-dir <worktree>/.workbench/coding-task/iss-00690/dist` の wheel を、新しい一時の venv（`.workbench/coding-task/iss-00690/venv-fix`）に入れ、`.workbench/coding-task/iss-00690/` の写した状態の置き場（`state11` を新たに写したもの。server.lock と server.json は消す）と別のポート（例 47812）で `spec-dock dashboard serve --offline` を立てる。道具の環境と常駐のダッシュボード（47800）は変えない。0.9.10（47810）と直す前（47811）のサーバーは、タスク担当が立てたものが動いていれば比べに使ってよい。スクリプトは `.workbench/coding-task/iss-00690/repro/`（Playwright 1.49.1、WebKit と Chromium は入っている）。測定のファイルは `.workbench/coding-task/iss-00690/measure-after.md`。report にはリポジトリ名を書かない（画面と範囲と数だけ）。
	"""

rollback: "PR を戻す（ダッシュボードの静的な資産とテストだけの変更）。"

exit: "PR がマージできる状態で、CI が通り、最終品質ゲートの closure.md があり、report.md に原因の根拠と直す前後の測定がある。マージは統括。"

gates: {
	checkpoints: {}
	final_quality_gate: {
		scope:          "この Issue の変更：開始のコミット（6630d8b84）から S-03 の終わりまで"
		perspectives:   ["requirements-closure", "test-adequacy", "regression"]
		test_commands:  ["make lint", "uv run pytest"]
		record_paths:   []
		second_opinion: "none"
		reviewer:       "quality-gate-reviewer opus / medium"
	}
	merge:            "agent"
	merge_permission: "本人の言葉「スペックドック自体、あなたの方でマージしながら進めてください」（2026-11-14、owner-log の SpecDock のスレッド。統括の依頼書 2026-11-29 の引用）。マージは統括が行い、タスク担当はマージしない"
}

execution: {
	sessions: {
		spec: {task: "仕様化（タスク担当）", model: "opus", effort: "medium", rationale: "統括が方針 §2 のタスク担当 × standard の行から選んだ（依頼書。Opus 5.5 / medium）"}
		impl: {task: "実装（S-01〜S-03）と測定", model: "claude-opus-5-5", effort: "medium", rationale: "claude。画面の JS は方針の表「フロントエンド」× standard で Opus 5.5 / medium（依頼書が `--agent claude --model claude-opus-5-5` と指定）。タスク担当と同じモデルだが、依頼書が実装担当の起動を求め、graph.js・allgraph.js（各 1300〜1800 行）の読み込みと測定を別の文脈に分けるため、別のセッションにする"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（S-01 を始める前に合格させる。after は型の都合で最初の手順を指す）", after: "S-01", model: "opus", effort: "high"}
		gate: {role: "最終品質ゲート", after: "S-03", model: "opus", effort: "medium"}
	}
}
