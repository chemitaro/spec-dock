package spec

// 計画（Issue）。型 specdock/v1。

goal: "時刻だけが違う要約で指揮の線を作り直さず、ページが重い間は点の層を減らして、構造の図と横断の構造を軽くする。"

steps: {
	"S-01": {title: "summaryKey を足し、commandKey と crossKey で使う（D-01）", realizes: ["R-01"], status: "done", session: "impl", text: "完了：node のテスト（tests/js/dashboard_graph_command.mjs と tests/js/dashboard_allgraph_command.mjs の key の検査を広げる）で、時刻だけが違う別オブジェクトの要約で鍵が同じ、parent・mark・since・branch が違えば鍵が違う、null・形の誤りで今と同じ扱い、ほかの階層の generatedAt・checkedAt は除かない、を確かめる。画面のテスト（偽の DOM。test_dashboard_graph_command_screen.py と test_dashboard_allgraph_command_screen.py）で、時刻だけが違う新しい要約を知らせても線の層が作り直されないことを確かめる。検証：`uv run pytest tests/unit/presentation -k \"command\"`"}
	"S-02": {title: "createMotion に長いタスクの見張りと is-busy を足し、graph.css に規則を足す（D-02、D-03）", realizes: ["R-02", "F-01", "F-02", "F-03"], status: "done", after: ["S-01"], session: "impl", text: "完了：偽の observe・時計で、上限を超えると is-busy が付く、窓の外の古いタスクは数えない、静かな時間で外れる、外れるまでは付いたまま、observe がない・投げるときは付かない、stop で外れて時計と見張りが止まる、class の変化で draw・paintCommand が呼ばれない、を確かめる（createMotion の既存のテストの場所に足す）。graph.css の is-busy の規則を CSS のテストで確かめる。既存の線の画面のテストが通る。検証：`uv run pytest tests/unit/presentation -k \"command or motion\"`"}
	"S-03": {title: "実ブラウザーで、負荷のないときとCPUを絞ったときの is-busy と層の数を測る", realizes: ["R-01", "R-02"], status: "doing", after: ["S-02"], session: "impl", text: "完了：このブランチから作った wheel を一時の venv に入れ、空いた番号で `dashboard serve` を起動する（本番のサービスの番号 47800・記録・利用者の環境の spec-dock は使わない・上げない）。Orca の線は、iss-00721 の S-04 と同じく、確かめ用の要約に差し替えて出してよい。headless の Chrome（--disable-features=MacAppCodeSignClone、終わりは CDP Browser.close）で横断の構造を開き、(a) 負荷のない状態で30秒、is-busy が付かない（付くなら既定の値を要件の範囲で調整し、その値と理由を report.md に書く）、(b) CDP の Emulation.setCPUThrottlingRate（例 6）で is-busy が付き、LayerTree の層の数が減る（前後の数）、絞りを戻すと外れる、(c) 時刻だけが違う要約を知らせても線の層の要素が作り直されない（MutationObserver）、を確かめる。数と画面の写しを report.md と artifacts/ に残す。"}
}

tests: {
	"T-01": {title: "summaryKey、commandKey、crossKey（node）：時刻だけの違いで同じ、ほかの項目の違いで違う、null・形の誤り", verifies: ["R-01"]}
	"T-02": {title: "構造の図と横断の構造（偽の DOM）：時刻だけが違う要約で線の層を作り直さない", verifies: ["R-01"]}
	"T-03": {title: "createMotion（node・偽の DOM）：is-busy の付け外し、窓、静かな時間、F-01、F-02、作り直しを起こさない", verifies: ["R-02", "F-01", "F-02"]}
	"T-04": {title: "graph.css：is-busy の規則と、減らす設定との重なり", verifies: ["R-02", "F-03"]}
	"T-05": {title: "実ブラウザー（S-03 の (a)〜(c)）", verifies: ["R-01", "R-02"]}
}

verification: """
- 区切りのコードレビュー：なし（light の既定）。
- 最終品質ゲート：S-03 の後、ブランチ全体（開始コミットから）。quality-gate-reviewer（Opus 5.5 / low。light の方針の値）。追加の観点：iss-00646 の方針（合成スレッドだけで動く）を崩していないこと、鍵から読まれる項目が漏れて古い表示が残らないこと。second_opinion: none（light）。
- test_commands：`make lint`、`uv run pytest`（全体。node の検査を含む）。手元の .venv が Python 3.15 のときに tests/cli_runtime/test_os_support_retirement.py の9件が失敗するのは、iss-00721 の FQG で確かめた環境による既存の失敗（開始コミットでも失敗し、Python 3.11 では合格）。同じなら同じ扱いで記録し、CI（Python 3.11）を確かめの証拠にする。
- record_paths：この Scope の `report.md`、`artifacts/`。
- merge：agent。merge_permission：利用者「私が については再度のツールであるため、ユーザーの権限は必要なく、あなたの方で判断し、あなたの方でマージすることが可能です」（2026-12-12、会話。spec-dock は社内のツールなので、検証済みの PR はエージェントがマージしてよい）。マージは対話の進行担当（このセッション）が、FQG の合格と CI の後に行う。
"""

rollback: "PR を戻す。静的な資産だけの変更で、データや設定に残るものはない。"

exit: "S-01〜S-03 が done、最終品質ゲートが合格、PR がマージされ、`spec-dock work finish iss-00724` で閉じる。"

execution: {
	sessions: {
		spec: {task: "仕様化（対話の進行担当）", model: "claude-opus-5-5", effort: "利用者の会話の値", rationale: "利用者が会話で起動した Claude Code のセッション（Opus 5.5）の記録"}
		impl: {task: "画面の実装と実ブラウザーの確かめ（S-01〜S-03）", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "方針の表：フロントエンドの設計と実装 × light は Opus 5.5 / medium（iss-00721 と同じ）"}
	}
	reviews: {
		gate: {role: "最終品質ゲート（quality-gate-reviewer）", after: "S-03", model: "opus", effort: "low"}
	}
}
