package spec

// 計画（Issue）。型 specdock/v1。

goal: "高負荷でも、構造の図と横断の構造の指揮の線が消えない。"

steps: {
	"S-01": {title: "流れる線の止まった SVG に実線（.cl-base）を描き、CSS を足す（D-01）", realizes: ["R-01"], status: "done", session: "impl", text: "完了：flow の body・ends に .cl-base があり、wait・done と12枚の絵は今と同じことを node のテストで確かめる（tests/js/dashboard_graph_command_motion.mjs と tests/unit/presentation/test_dashboard_graph_command_motion.py を更新）。graph.css の .cl-base の規則を CSS のテストか既存の CSS のテストの形で確かめる。既存の線の画面のテストが通る。検証：`uv run pytest tests/unit/presentation/test_dashboard_graph_command_motion.py tests/unit/presentation/test_dashboard_graph_command_screen.py tests/unit/presentation/test_dashboard_allgraph_command_screen.py tests/unit/presentation/test_dashboard_next_command_screen.py`"}
	"S-02": {title: "createOrca に commandSummary と保つ時間を足す（D-02）", realizes: ["R-02", "R-03", "F-01", "F-02", "F-03"], status: "done", after: ["S-01"], session: "impl", text: "完了：偽の時計と setTimer で、ok の後の onError・starting・unreachable・形の誤りで commandSummary が保つ、新しい ok で替わる、期限で null になり1回知らせる、期限の前に ok に戻れば知らせない、stop で予約を消す、off と一度も ok でないときは null、を確かめる（tests/unit/infra/test_dashboard_orca_js.py）。今の status・summary・forScope の確かめは変えずに通る。検証：`uv run pytest tests/unit/infra/test_dashboard_orca_js.py`"}
	"S-03": {title: "graph.js と allgraph.js の summaryNow を commandSummary にする（D-03）", realizes: ["R-02", "R-03", "F-04"], status: "done", after: ["S-02"], session: "impl", text: "完了：画面のテスト（偽の DOM）で、線のある状態から orca の status を ok でなくし commandSummary が要約を返す間は線と帯の層が残り、commandSummary が null になって知らせが来ると層が外れることを、構造の図と横断の構造の両方で確かめる。commandSummary のない偽の orca では今の動きのまま。検証：`uv run pytest tests/unit/presentation -k \"command\" tests/unit/infra -k \"orca\"`"}
	"S-04": {title: "実ブラウザーで見え方を確かめる", realizes: ["R-01", "R-02"], status: "doing", after: ["S-03"], session: "impl", text: "完了：このブランチから作った wheel を一時の venv に入れ、空いた番号で `dashboard serve` を起動し（本番のサービスの番号・記録・利用者の環境の spec-dock は使わない・上げない）、Chrome の横断の構造で (a) 流れる線が実線の上を点が流れて見える（ライト・ダーク）、(b) DevTools の Animations を止める・ページの JS から .cl-ph をすべて opacity 0 にしても実線が残る、(c) orca-web の summary を読めなくした（ページの orca の originに届かない状態を作れなければ、ページの JS で createOrca の onError に当たる経路を呼ぶか、ネットワークを遮る DevTools の機能を使う）ときに線が残る、を確かめ、画面の写しと結果を report.md に書く。orca-web が別の番号を許さず線が出ないときは、(a)(b) をテスト用の要約で出した線で確かめ、その旨を記録する。"}
}

tests: {
	"T-01": {title: "command_motion（node）：flow の body と ends の .cl-base、stubs なしで足さない、wait・done と12枚の絵は不変", verifies: ["R-01"]}
	"T-02": {title: "graph.css：.cl-base の規則（stroke var(--sd-cmd)、dasharray なし、アニメーションなし、is-cmd-hl で太く）", verifies: ["R-01"]}
	"T-03": {title: "createOrca（node）：commandSummary の保持・置き換え・期限・取り消し・stop・off・未受信", verifies: ["R-02", "R-03", "F-01", "F-02", "F-03"]}
	"T-04": {title: "構造の図と横断の構造（偽の DOM）：ok でない間も保つ間は線と帯が残り、期限で外れる。commandSummary なしの orca は今のまま", verifies: ["R-02", "R-03", "F-04"]}
	"T-05": {title: "実ブラウザー（S-04 の (a)〜(c)）", verifies: ["R-01", "R-02"]}
}

verification: """
- 区切りのコードレビュー：なし（light の既定）。
- 最終品質ゲート：S-04 の後、ブランチ全体（開始コミットから）。quality-gate-reviewer（Opus 5.5 / low。light の方針の値）。追加の観点：既存の線の画面のテストとの整合、Orca の状態の部品の他の利用者への影響。second_opinion: none（light）。
- test_commands：`make lint`、`uv run pytest`（全体。node の検査を含む）。
- record_paths：この Scope の `report.md`、`artifacts/`（実ブラウザーの写し）。
- merge：agent（light の既定）。merge_permission：利用者「スペックドック自体、あなたの方でマージしながら進めてください」（2026-11-14、会話。iss-00709 の plan.cue に記録）と、この作業での「あなたの方で判断できることは判断し進めてください」（2026-12-12、会話）。マージは対話の進行担当（このセッション）が、FQG の合格と CI の後に行う。
"""

rollback: "PR を戻す。静的な資産だけの変更で、データや設定に残るものはない。"

exit: "S-01〜S-04 が done、最終品質ゲートが合格、PR がマージされ、`spec-dock work finish iss-00721` で閉じる。"

execution: {
	sessions: {
		spec: {task: "仕様化（対話の進行担当）", model: "claude-opus-5-5", effort: "利用者の会話の値", rationale: "利用者が会話で起動した Claude Code のセッション（Opus 5.5）の記録"}
		impl: {task: "画面の実装と実ブラウザーの確かめ（S-01〜S-04）", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "方針の表：フロントエンドの設計と実装 × light は Opus 5.5 / medium"}
	}
	reviews: {
		gate: {role: "最終品質ゲート（quality-gate-reviewer）", after: "S-04", model: "opus", effort: "low"}
	}
}
