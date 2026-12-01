package spec

// 計画（Issue）。型 specdock/v1。

goal: "横断の構造の Unscoped の行と「ほかの場所」の行が枠・図の幅で折り返し、行のせいで枠と図が横に伸びない。"

steps: {
	"S-01": {title: "測り方（D-01〜D-04）。対象：src/spec_dock/assets/dashboard/views/graph/command.js、allgraph/command.js（bandShape）、allgraph/compose.js、allgraph/arrange.js と、tests/js の graph_command・allgraph_compose・allgraph_arrange・allgraph_command とその pytest。確かめ：T-01〜T-04。`uv run pytest tests/unit/presentation -k \"graph_command or allgraph\"`。終わり：試験が通り、wrap のない band は今と同じ。区切りのレビューなし", realizes: ["R-01", "R-02", "R-03", "F-01", "F-02", "F-03"], status: "done", session: "impl"}
	"S-02": {title: "描く側（D-05）と実ブラウザー（D-06）。対象：allgraph/command.js（crossModel）と試験。確かめ：T-05・T-06。`make lint`、`uv run pytest`（CI と同じ Python 3.11 の環境）。終わり：全体の試験が通り、実ブラウザーで行が折り返して枠・図が横に伸びない。区切りのレビューなし", realizes: ["R-01", "R-02", "R-04"], status: "done", after: ["S-01"], session: "impl"}
}

tests: {
	"T-01": {title: "wrapSizes・bandSizes：段の数・幅・高さ、幅なし・0 以下は1段、1つが広いときはその項目だけの段、1段の高さは今の bandRowHeight と同じ。bandLines・bandRowHeight・bandRowExtent の今の試験が通る", verifies: ["R-01", "R-02", "F-02", "F-03"]}
	"T-02": {title: "compose・frameBox：wrap のある band の枠の幅が中身の幅、bandH と bodyY と枠の高さが段の分だけ増える、bandWidth が中身の幅、収まるときは今と同じ、1つが広いと枠がその幅、wrap のない band・数の band は今と同じ", verifies: ["R-01", "F-01", "F-02"]}
	"T-03": {title: "worldBox・compose の other：wrap のある other が棚の幅で折り返し、図の幅が棚で決まり、枠の y が other の高さだけ下がる、wrapWidth が記録される。wrap がなければ今と同じ", verifies: ["R-02", "F-01"]}
	"T-04": {title: "arrange：同じ候補で outerShelf の frameBox・worldBox の大きさが compose の枠・図の大きさと一致する。今の arrange の試験が通る", verifies: ["R-03"]}
	"T-05": {title: "crossModel：bandShape の band に wrap があり、行に f.bandWidth・comp.other.wrapWidth が渡り、描いた項目の最後の段の下の端が f.band（other）の中にある", verifies: ["R-04"]}
	"T-06": {title: "実ブラウザー：worktree のソースのダッシュボードを別のポートで立て、横断の構造を幅 1600px で撮り、直す前（常駐 47800）と比べる。行が折り返し、枠・図が行で横に伸びない、線が項目から出る", verifies: ["R-01", "R-02", "R-04"]}
}

verification: """
	最後に `make lint`、`uv run pytest`（全体）。全体の試験は CI と同じ Python 3.11 の環境（`UV_PROJECT_ENVIRONMENT` を worktree の `.workbench/coding-task/iss-00704/venv311` に）で走らせる（worktree の .venv が Python 3.15 だと OS サポートの試験が環境の版で落ちる。iss-00702 の記録）。
	実ブラウザー（S-02）：iss-00702 と同じく、状態の写しから別のポート（例 47821）で立て、Playwright で撮る（orca-web の要約は確かめのためだけ常駐のオリジンに差し替える）。立てたサーバーは止める。道具の環境と常駐のダッシュボードは変えない。report にはリポジトリ名を書かない。
	"""

rollback: "PR を戻す（ダッシュボードの静的な資産とテストだけの変更）。"

exit: "PR がマージされ、CI が通り、最終品質ゲートの closure.md があり、report.md に実ブラウザーの確かめがある。常駐への反映は SpecDock の版の更新が要るので、利用者に確かめる。"

gates: {
	checkpoints: {}
	final_quality_gate: {
		scope:          "この Issue の変更：開始のコミットから S-02 の終わりまで"
		perspectives:   ["requirements-closure", "test-adequacy", "compatibility-regression"]
		test_commands:  ["make lint", "uv run pytest"]
		record_paths:   []
		second_opinion: "none"
		reviewer:       "quality-gate-reviewer opus / medium"
	}
	merge:            "agent"
	merge_permission: "本人の言葉「スペックドック自体、あなたの方でマージしながら進めてください」（2026-11-14、owner-log の SpecDock のスレッド。iss-00692 の計画に記録）。対話の使い方なのでタスク担当がマージする"
}

execution: {
	sessions: {
		spec: {task: "仕様化（タスク担当）", model: "opus", effort: "利用者の会話の値", rationale: "利用者が会話で起動した Claude Code のセッション（Opus 5.5）の記録"}
		impl: {task: "実装（S-01・S-02）と実ブラウザーの確かめ", model: "opus", effort: "利用者の会話の値", rationale: "claude。同じセッションの例外：実装の手順が2つで、実装担当の値（方針の表のフロントエンド × standard は Opus 5.5 / medium）がタスク担当と同じモデルのため"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（spec-reviewer）", after: "S-01", model: "opus", effort: "high"}
		gate: {role: "最終品質ゲート（quality-gate-reviewer）", after: "S-02", model: "opus", effort: "medium"}
	}
}
