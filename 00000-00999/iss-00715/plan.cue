package spec

// 計画（Issue）。型 specdock/v1。
// 各手順の title に、振る舞い・受入条件・確かめの継ぎ目・確かめのコマンド・終わりの条件・区切りのレビューの有無を書く。

goal: "実験の印のあるcheckoutで、SpecDockのリンクの張り直し・書込・誤った案内・通常の削除が起きず、印のないcheckoutの動作が変わらない。"

steps: {
	"S-01": {title: "印の読み取りとエラー（D-01・D-02）。振る舞い：印の有無と中身から `ExperimentMarker` を返し、`experiment_error`・`protected_error` が決まった番号・exit 3・案内・details を持つ。受入：R-01の3つ目、F-01。継ぎ目：`read_experiment_marker` と `refuse_experiment` の単体テスト（`tests/unit/infra/test_experiment_marker.py`、`tests/unit/application/test_canonical_experiment.py`）。確かめ：`uv run --python 3.12 pytest tests/unit/infra/test_experiment_marker.py tests/unit/application/test_canonical_experiment.py`。終わり：T-01・T-02が通る。区切りのレビューなし", realizes: ["R-01", "F-01"], status: "todo", session: "impl"}
	"S-02": {title: "入口の拒否（D-03）。振る舞い：`MUTATING_LEAF_PATHS` のコマンドを、cwdの根・`--project` の根・`installation` の対象の根のどれかが実験なら、副作用の前に `CANONICAL_EXPERIMENT_CHECKOUT` で止める。受入：R-01の1つ目・R-03の1・2・4・5つ目、F-03、F-04。継ぎ目：一時のGitとworktree、テストの `gh` の代役で、CLIの入口（`spec_dock.cli` の `main`、既存の `tests/cli_runtime` の作法）を呼ぶ。確かめ：`uv run --python 3.12 pytest tests/cli_runtime/test_issue715_experiment_writes.py`。終わり：T-03・T-04・T-05が通る。区切りのレビューなし", realizes: ["R-01", "R-03", "F-03", "F-04"], status: "todo", after: ["S-01"], session: "impl"}
	"S-03": {title: "書込の共通入口の拒否（D-04）。振る舞い：`open_write_session` が `link` の値によらず、実験の `context.root` で、構造の読み込みの前に止まる。受入：R-03の3つ目、F-05。継ぎ目：`open_write_session` に `service_factory` の代役を渡す単体テスト。確かめ：`uv run --python 3.12 pytest tests/unit/application/test_canonical_experiment.py -k open_write_session`。終わり：T-06が通る。区切りのレビューなし", realizes: ["R-03", "F-04", "F-05"], status: "todo", after: ["S-01"], session: "impl"}
	"S-04": {title: "リンクの張り直しの拒否（D-05）。振る舞い：`link_checkout` が対象のcheckoutの印で、観測の前に止まり、`link_after_command` が `canonical link` を案内しない `skipped` を返す。mainと別のworktreeからの `canonical link`・`worktree create`・`work start` は実験のリンクを変えない。受入：R-02の3つ全部、F-02。継ぎ目：実験の `spec-dock/initiatives` の `readlink` の前後と、`info/exclude`・登録簿の前後の一致。確かめ：`uv run --python 3.12 pytest tests/cli_runtime/test_issue715_experiment_link.py`。終わり：T-07・T-08・T-09が通る。区切りのレビューなし", realizes: ["R-02", "F-02"], status: "todo", after: ["S-01"], session: "impl"}
	"S-05": {title: "案内の修正（D-06・D-07）。振る舞い：実験の中の `require_linked` がリンクの状態によらず実験のエラーを返し、`canonical status` が `link.experiment` と警告を足して `canonical link` を案内せず、`active show`・`scope show`・`work finish`・`workspace doctor` も案内しない。受入：R-04の4つ全部。継ぎ目：CLIの出力のJSONの全文の文字列検索と、`data.link.experiment`・`findings` の値。確かめ：`uv run --python 3.12 pytest tests/cli_runtime/test_issue715_experiment_guidance.py`。終わり：T-10・T-11が通る。区切りのレビューなし", realizes: ["R-04"], status: "todo", after: ["S-01"], session: "impl"}
	"S-06": {title: "worktreeの保護（D-08）。振る舞い：`worktree remove`・`worktree bootstrap` の対象が実験なら、どのオプションでも `CANONICAL_EXPERIMENT_PROTECTED` で止まり何も変えない。受入：R-05の3つ全部。継ぎ目：対象のディレクトリ・ブランチ・印・`git worktree list` の前後の一致。確かめ：`uv run --python 3.12 pytest tests/cli_runtime/test_issue715_experiment_worktree.py tests/cli_runtime/test_issue440_g3_worktree_remove.py tests/cli_runtime/test_issue440_g3_worktree_bootstrap.py tests/cli_runtime/test_issue508_worktree_remove_ignored.py`。終わり：T-12と既存のworktreeのテストが通る。区切りのレビューなし", realizes: ["R-05", "F-04"], status: "todo", after: ["S-01"], session: "impl"}
	"S-07": {title: "非実験の不変の固定（D-09）。振る舞い：印のないworktreeとmainで、`canonical status --json`・`workspace doctor --json` の `data` のキーの集合が変わらず、全テストとlintが通る。受入：R-06の2つ。継ぎ目：キーの集合を固定するテストと、全テスト。確かめ：`uv run --python 3.12 pytest tests/cli_runtime/test_issue715_experiment_guidance.py -k unmarked`、`make lint`、`uv run --python 3.12 pytest`。終わり：T-13・T-14が通る。区切りのレビューなし", realizes: ["R-06"], status: "todo", after: ["S-02", "S-03", "S-04", "S-05", "S-06"], session: "impl"}
	"S-08": {title: "配る文書とskill（D-10）。振る舞い：`canonical.md` と `spec-dock` skillが、2つのエラーの意味・印の場所と最小の中身・統括に返す手順を説明し、inventoryが一致する。受入：R-07。継ぎ目：文書の該当の節と、inventoryの検査のテスト。確かめ：`uv run --python 3.12 pytest tests/unit/infra`、`make lint`。終わり：T-15が通る。区切りのレビューなし", realizes: ["R-07"], status: "todo", after: ["S-07"], session: "docs"}
}

tests: {
	"T-01": {title: "単体：印なし→`None`、正しいJSON→`valid` と3つのキー（文字列だけ）、ディレクトリ・壊れたリンク・JSONでない・配列・64 KiB超・読めない→`unreadable`（例外を出さない）、印のあるworktreeでも `WorkTargetStore.read` の結果が同じ", verifies: ["R-01", "F-01"]}
	"T-02": {title: "単体：`experiment_error`・`protected_error` の番号・exit 3・`recovery`・`details`（`checkout`・`marker`・`marker_state`・`next_step`）、2つの案内の定数が `spec-dock canonical link` を含まない、`refuse_experiment` が `None` と重複を飛ばして最初の印で止まる", verifies: ["R-01", "R-03", "F-01"]}
	"T-03": {title: "CLI：実験の中で、R-03の1つ目の16のコマンドを `--json` で実行し、exit 3・`CANONICAL_EXPERIMENT_CHECKOUT`・`effects` 空。前後で `gh` の代役の変更の要求の記録・`work-target/`・`spec-dock/active`・カタログの作業ツリー（`git status --porcelain` と `HEAD`）・実験のリンクが同じ", verifies: ["R-01", "R-03", "F-04"]}
	"T-04": {title: "CLI：`MUTATING_LEAF_PATHS` の全要素を引数を最小に補って実験の中で実行（`--dry-run` を付けたものも）し、すべて `CANONICAL_EXPERIMENT_CHECKOUT`。一覧に要素を足すとこのテストの対象が増える", verifies: ["R-03"]}
	"T-05": {title: "CLI：実験の中から `--project <main>` で、mainから `--project <実験>` で `scope close` を実行し、どちらも止まる。cwdがGitの外で `--project <実験>` のときも止まる", verifies: ["R-03", "F-03"]}
	"T-06": {title: "単体：実験の `ProjectContext` に `open_write_session(link=False)`・`(link=True)` を呼び、どちらも `CANONICAL_EXPERIMENT_CHECKOUT` で、`service_factory` の代役が呼ばれない。入口の検査の後に印を置いた場合を模して直接呼んでも止まる", verifies: ["R-03", "F-04", "F-05"]}
	"T-07": {title: "CLI：実験の中の `canonical link --json`（`--dry-run` あり・なし、リンクが `wrong_link`・`absent`）が exit 3・`effects` 空で、`readlink`・`info/exclude`・カタログのworktree・登録簿が前後で同じ", verifies: ["R-02"]}
	"T-08": {title: "結合：`link_after_command(<実験の根>)` が `effects` 空・`link.state == skipped`・警告の文と `next_step` に `spec-dock canonical link` がない。mainに印を置くと、別のworktreeからの `canonical link` も止まり、mainのリンクが変わらない", verifies: ["R-02", "F-02"]}
	"T-09": {title: "回帰：mainと別のworktreeで `canonical link`、`worktree create`、別のworktreeで `work start` を実行し、実験の `spec-dock/initiatives` の `readlink` が前後で同じ", verifies: ["R-02"]}
	"T-10": {title: "CLI：実験の中（リンクが `wrong_link`・`absent`・`correct`）の `canonical status --json` が exit 0・`data.link.experiment.marker` が印・警告 `CANONICAL_EXPERIMENT_CHECKOUT`。`--structure` を付けても、出力の全文に `spec-dock canonical link` がない", verifies: ["R-04"]}
	"T-11": {title: "CLI：実験の中（同じ3通り）の `active show`・`scope show <ID>`・`work finish <ID> --yes`・`workspace doctor` の `--json` が、期待の番号（前3つはexit 3の `CANONICAL_EXPERIMENT_CHECKOUT`、doctorは所見）を返し、出力の全文に `spec-dock canonical link` がない", verifies: ["R-04"]}
	"T-12": {title: "CLI：mainから実験を対象に `worktree remove --yes --discard-ignored`・`--unlock`・`--dry-run` と `worktree bootstrap` を実行し、すべて exit 3・`CANONICAL_EXPERIMENT_PROTECTED`・`effects` 空で、ディレクトリ・ブランチ・印・`git worktree list` が同じ", verifies: ["R-05", "F-04"]}
	"T-13": {title: "回帰：印のないworktreeとmainで `canonical status --json` と `workspace doctor --json` の `data` のキーの集合（`link` の項目の中を含む）が、固定した集合と一致する", verifies: ["R-06"]}
	"T-14": {title: "全体：`make lint` と `uv run --python 3.12 pytest` が通る（既存のテストの期待値を変えない）", verifies: ["R-06"]}
	"T-15": {title: "文書：`canonical.md` とskillに2つの番号・印のパス・統括に返す手順があり、`tests/unit/infra` の inventory の検査が通る", verifies: ["R-07"]}
}

verification: """
	最終品質ゲートで `make lint` と `uv run --python 3.12 pytest` を同じコミットで通す（手元の既定の Python 3.15.2 では、変更と関係のない
	`test_os_support_retirement.py` の9件が落ちることがある。`iss-00711` の記録。CIは3.11）。
	テストは一時のGitと一時の `HOME`・`XDG_STATE_HOME`・`XDG_CONFIG_HOME` で行い、本物のGitHub・state root・登録簿に触れない。
	"""

rollback: "PRを戻せば、印は無視される（印は `spec-dock/.agent/` の下でGitに無視されるので、残っても害がない）。道具の環境に入れた後なら、前の版のwheelを入れ直す。"

exit: "PRが最終品質ゲートに合格し、マージできる状態で本人に渡る（マージは本人）。"

gates: {
	checkpoints: {}
	final_quality_gate: {
		scope:          "phase_a_base `a7d90989ad22ea9e81fbe541eedc2b3029fc827f` から S-08 の終わりまで"
		perspectives:   ["requirements-closure", "test-adequacy", "fail-closed-safety", "backward-compatibility"]
		test_commands:  ["make lint", "uv run --python 3.12 pytest"]
		record_paths:   ["spec-dock/initiatives/00000-00999/iss-00715/report.md"]
		second_opinion: "chatgpt"
		reviewer:       "quality-gate-reviewer opus / high"
	}
	merge: "owner"
}

execution: {
	sessions: {
		spec: {task: "仕様化（起動した側が選んだ値の記録）", model: "claude-opus-5-5", effort: "high", rationale: "Company OSの統括がOrcaのworkerとして起動（依頼書の指定。policy.md §2「仕様作成」の strict の行）"}
		impl: {task: "S-01〜S-07（Pythonのコードとテスト）", model: "gpt-6.2-sol", effort: "medium", rationale: "codex。policy.md §2「実装担当（テストで確かめられる実装）」の strict の行。テストで確かめる実装で、ロジック・数学が中心ではない"}
		docs: {task: "S-08（配る文書とskill）", model: "claude-opus-5-5", effort: "medium", rationale: "claude。policy.md §2「実装担当（指示・skill・方針などの文書）」の行。統括が impl に含めてもよい（小さな文書の変更）"}
	}
	reviews: {
		spec:            {role: "仕様のレビュー（spec-reviewer、review-runの主レーン）", after: "S-01", provider: "openai", model: "gpt-6.2-sol", effort: "high"}
		spec_secondary:  {role: "仕様のレビューの2人目（review-runの副レーン）", after: "S-01", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		quality_gate:    {role: "最終品質ゲートの主レーン（quality-gate-reviewer）", after: "S-08", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		quality_gate_2nd: {role: "最終品質ゲートの2人目（ChatGPT、最新 / Extra High。取れないとき review-run 経由で GPT-6.2 Astra / high）", after: "S-08", provider: "chatgpt", model: "latest", effort: "extra-high"}
	}
}
