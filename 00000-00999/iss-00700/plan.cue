package spec

goal: "マージできる 0.9.12 のリリースの PR（CI 合格、最終品質ゲートの closure.md あり）。"

steps: {
	"S-01": {title: "migration.md に 0.9.12 の節を足す（提供側と dogfood、タスク担当）", realizes: ["R-02"], status: "done", session: "owner"}
	"S-02": {title: "版を 0.9.12 にし、0.9.11 の版固定のテストを外す", realizes: ["R-01"], status: "todo", after: ["S-01"], session: "impl"}
	"S-03": {title: "static-inventory.json の2行、0.9.11 の fixture（3つ）、統合テストを足す", realizes: ["R-03", "R-01", "R-02"], status: "todo", after: ["S-02"], session: "impl"}
	"S-04": {title: "wheel を隔離した venv で確かめ、マージの後の手順を report.md に書く（タスク担当）", realizes: ["R-01", "R-03", "R-04"], status: "todo", after: ["S-03"], session: "owner2"}
}

tests: {
	"T-01": {title: "版が 0.9.12 の4つの場所でそろう（統合テスト）、隔離した venv の wheel の `spec-dock --version` が 0.9.12", verifies: ["R-01"]}
	"T-02": {title: "migration.md の 0.9.12 の節が 0.9.11 の直後にあり、主な語があり、それより前の部分が v0.9.11 のバイトと同じで、dogfood の写しと一致する（統合テスト）", verifies: ["R-02"]}
	"T-03": {title: "inventory が 0.9.11 のバイトを知り、0.9.11 の consumer が installation update で3つのファイルだけ変わって上がる。0.9.10〜0.9.0 の consumer のテストも通る（統合テスト）。隔離した venv の wheel で canonical check が3つ以上のチェックアウトで valid", verifies: ["R-03"]}
	"T-04": {title: "`git diff --stat 2d0b70f55 HEAD` に範囲外のファイルがなく、タグがない。report.md にマージの後の手順がある", verifies: ["R-04"]}
}

verification: """
	S-03 の後：`uv run pytest tests/integration/test_issue700_release_0_9_12.py tests/integration/test_issue688_release_0_9_11.py tests/integration/test_issue675_release_0_9_10.py tests/integration/test_issue670_release_0_9_9.py tests/integration/test_issue663_release_0_9_8.py tests/integration/test_issue645_release_0_9_7.py tests/integration/test_issue634_release_0_9_6.py tests/integration/test_issue623_release_0_9_5.py tests/integration/test_issue609_release_0_9_4.py tests/integration/test_issue599_release_0_9_3.py tests/integration/test_issue594_release_0_9_2.py tests/integration/test_issue585_release_0_9_1.py tests/integration/test_issue580_release_0_9_0.py`、`uv run pytest -k release`、`uv lock --check`。
	最後に `make lint`、`uv run pytest`（全体）。wheel：`git archive` を新しい /private/tmp の道に展開、`uv build --wheel --out-dir <新しい /private/tmp の道>`、`uv venv --python 3.12 <新しい道>`、`uv pip install --python <venv>/bin/python <wheel>`、`<venv>/bin/spec-dock --version`、`<venv>/bin/spec-dock canonical check --dry-run --offline --project <チェックアウト> --json`。道具の環境（uv tool）と常駐のサービスには触れない。
	"""

rollback: "PR を戻す（版、文書、inventory、テストだけの変更）。配布の後なら、パッケージを 0.9.11 の wheel に戻す。"

exit: "PR がマージできる状態で、CI が通り、最終品質ゲートの closure.md があり、report.md にマージの後の手順がある。マージ、タグ、導入、ダッシュボードの再起動、実画面の確かめは統括が行う。"

gates: {
	checkpoints: {}
	checkpoints_note: "なし。手本のある機械的な変更で、最終品質ゲートで足りる"
	final_quality_gate: {
		scope:          "この Issue の変更：開始のコミット 2d0b70f55 から S-03 の終わりまで（S-04 は記録だけ）"
		perspectives:   ["requirements-closure", "test-adequacy"]
		test_commands:  ["make lint", "uv run pytest"]
		record_paths:   []
		second_opinion: "none"
		reviewer:       "quality-gate-reviewer opus / medium"
	}
	merge:      "agent"
	merge_note: "統括がマージする（本人の言葉「スペックドック自体、あなたの方でマージしながら進めてください」2026-11-14、依頼書）。タスク担当はマージしない"
}

execution: {
	sessions: {
		owner:  {task: "仕様化と migration.md の節（S-01）", model: "opus", effort: "medium", rationale: "統括が方針の「タスク担当 × standard」から選んだ（依頼書）。文書は依頼書でタスク担当が書く"}
		impl:   {task: "実装（S-02、S-03）", model: "gpt-6.2-sol", effort: "medium", rationale: "codex。テストで確かめられる機械的な変更（依頼書、方針の表）。確認の画面で止まったら、coding-task の手順でタスク担当が引き継ぐ"}
		owner2: {task: "wheel の確かめと手順の記録（S-04）", model: "opus", effort: "medium", rationale: "タスク担当。記録と確かめだけで実装ではない"}
	}
	reviews: {
		spec: {role: "仕様のレビュー", after: "S-01", model: "opus", effort: "high"}
		gate: {role: "最終品質ゲート", after: "S-03", model: "opus", effort: "medium"}
	}
}
