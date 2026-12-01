package spec

// 計画（Issue）。型 specdock/v1。

goal: "構造の図の Unscoped の行が図の幅で折り返し、行のせいで図が小さくならない。"

steps: {
	"S-01": {title: "段に分ける関数と行の位置（D-01・D-02）と試験（D-04）。対象：src/spec_dock/assets/dashboard/views/graph/command.js、tests/js/dashboard_graph_command.mjs、その pytest の包み（tests/unit/presentation/ の該当のファイル）。確かめ：T-01〜T-04。`uv run pytest tests/unit/presentation -k \"graph_command or graph_unscoped or allgraph_command\"`。終わり：試験が通り、幅なしの呼び方は今と同じ値。区切りのレビューなし", realizes: ["R-01", "R-02", "R-04", "F-01", "F-02", "F-03"], status: "todo", session: "impl"}
	"S-02": {title: "構造の図での使い方（D-03）と実ブラウザーの確かめ（D-05）。対象：src/spec_dock/assets/dashboard/views/graph.js。確かめ：T-05・T-06。`make lint`、`uv run pytest`。終わり：全体の試験が通り、実ブラウザーの画像で行が折り返して図の右端を越えない。区切りのレビューなし", realizes: ["R-01", "R-02", "R-03", "R-04"], status: "todo", after: ["S-01"], session: "impl"}
}

tests: {
	"T-01": {title: "bandLines：幅に収まれば1段、収まらなければ段に分かれ、各段の2つ目からの項目の右の端が幅の内。1つが幅より広ければその項目だけの段。幅なし・0 以下は1段。lead の幅を各段の左に空ける。項目の順は変わらない", verifies: ["R-01", "F-01", "F-02"]}
	"T-02": {title: "bandRowHeight・bandRowExtent：幅ありは段の高さの合計と (段の数-1)×rowGap と最も広い段の幅、幅なしは今と同じ（いちばん高い項目、項目なしは BAND.h）", verifies: ["R-02", "F-01"]}
	"T-03": {title: "bandModel（commandModel の band）：幅のある行で、段の y が row.top から高さと rowGap ずつ下がり、各項目の h がその段の高さで、2段目の左の端が1段目の最初の項目と同じ、エージェントの印の y が段の y を起点にする、right がいちばん右の端。幅のない行は今と同じ位置。項目のない行は出さない", verifies: ["R-01", "R-02", "F-03"]}
	"T-04": {title: "commandModel：幅のある行の2段目の項目のエージェントから Scope の箱への線の端が、その印の位置と一致する。今の Unscoped・指揮の線・横断の構造の行の試験が変えずに通る", verifies: ["R-04"]}
	"T-05": {title: "graph.js：paintCommand の折り返しの幅が `V.EG.layout.width - BAND.left - SIZE.margin` で行に渡り、top が折り返した高さで決まる。measureAt が候補の幅ごとに bandRowExtent で行の右の端と高さを測る（コードを読んで確かめ、実ブラウザーで V.cmd.right が図のレイアウトの幅以下であること、「整えて収める」で行が図の右端を越えないことを見る）", verifies: ["R-01", "R-02", "R-03"]}
	"T-06": {title: "実ブラウザー：worktree のソースのダッシュボードを別のポートで立て、taikyohiyou_project の構造の図を幅 1600px・1280px で撮り、直す前（常駐 47800）と比べる。行が折り返して図の右端を越えない、収めた倍率が上がる、線が項目から出る", verifies: ["R-03", "R-04"]}
}

verification: """
	最後に `make lint`、`uv run pytest`（全体）。
	実ブラウザー（S-02）：D-05 のとおり。立てるもの（venv など）は worktree の `.workbench/coding-task/iss-00702/` に置き、別のポート（例 47820）で立てる。道具の環境と常駐のダッシュボード（47800）は変えない。終わったら立てたサーバーを止める。report にはリポジトリ名を書かない（taikyohiyou_project は「Unscoped の項目の多いリポジトリ」と書く）。
	"""

rollback: "PR を戻す（ダッシュボードの静的な資産とテストだけの変更）。"

exit: "PR がマージされ、CI が通り、最終品質ゲートの closure.md があり、report.md に実ブラウザーの確かめがある。常駐への反映は SpecDock の版の更新（リリースと道具の環境の更新）が要るので、利用者に確かめる。"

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
		impl: {task: "実装（S-01・S-02）と実ブラウザーの確かめ", model: "opus", effort: "利用者の会話の値", rationale: "claude。同じセッションの例外：実装の手順が2つで、実装担当の値（方針の表のフロントエンド × standard は Opus 5.5 / medium）がタスク担当と同じモデルのため。タスク担当がこのセッションで implement に従う"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（spec-reviewer）", after: "S-01", model: "opus", effort: "high"}
		gate: {role: "最終品質ゲート（quality-gate-reviewer）", after: "S-02", model: "opus", effort: "medium"}
	}
}
