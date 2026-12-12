package spec

// 計画（Issue）。型 specdock/v1。
// 各手順の title に、振る舞い・受入条件・確かめの継ぎ目・確かめのコマンド・終わりの条件・区切りのレビューの有無を書く。

goal: "実験の印のあるcheckoutで、SpecDockのリンクの張り直し・書込・誤った案内・通常の削除が起きず、印のないcheckoutの動作が変わらない。"

steps: {
	"S-01": {title: "印の読み取りとエラー（D-01・D-02）。振る舞い：印の有無と中身から `ExperimentMarker` を返し（探索の権限がないときは `unknown` の印あり）、`experiment_error`・`protected_error` が決まった番号・exit 3・案内・details を持ち、`redirect_link_guidance` が `spec-dock canonical link` を含む文字列を置き換える。受入：R-01の3・4つ目、F-01。継ぎ目：`read_experiment_marker`・`find_experiment`・`redirect_link_guidance` の単体テスト（`tests/unit/infra/test_experiment_marker.py`、`tests/unit/application/test_canonical_experiment.py`）。確かめ：`uv run --python 3.12 pytest tests/unit/infra/test_experiment_marker.py tests/unit/application/test_canonical_experiment.py`。終わり：T-01・T-02が通る。区切りのレビューなし", realizes: ["R-01", "F-01"], status: "done", session: "impl"}
	"S-02": {title: "入口の拒否（D-03）。振る舞い：cwdのGitの根・`--project`・`installation` の明示の根・解決した根のどれかが実験なら、許可の一覧以外のコマンドと、対象の根に印のない許可のコマンド（実験の中からの `--project <印のないcheckout>`）を、`gh`・snapshot・lock・`resolve_context` の前に `CANONICAL_EXPERIMENT_CHECKOUT` で止める。受入：R-01の1・2つ目・R-03の1・2・3・5・6つ目、F-03、F-04。継ぎ目：一時のGitとworktree、呼び出しを記録する `gh` の代役で、CLIの入口（`spec_dock.cli.main`、既存の `tests/cli_runtime` の作法）を呼ぶ。入口の単体テストでは、呼ばれたら失敗する代役（`resolve_context`・`dispatch_repository_independent`・`StartLock`・`CatalogLock`・構造の取得）を差し込む。確かめ：`uv run --python 3.12 pytest tests/cli_runtime/test_issue715_experiment_writes.py tests/unit/application/test_canonical_experiment.py -k dispatch`。終わり：T-03・T-04・T-05・T-16が通る。区切りのレビューなし", realizes: ["R-01", "R-03", "F-03", "F-04"], status: "done", after: ["S-01"], session: "impl"}
	"S-03": {title: "書込の共通入口の拒否（D-04）。振る舞い：`open_write_session` が `link` の値によらず、実験の `context.root` で、構造の読み込みの前に止まる。受入：R-03の4つ目、F-05。継ぎ目：`open_write_session` に `service_factory` の代役を渡す単体テスト。確かめ：`uv run --python 3.12 pytest tests/unit/application/test_canonical_experiment.py -k open_write_session`。終わり：T-06が通る。区切りのレビューなし", realizes: ["R-03", "F-04", "F-05"], status: "done", after: ["S-01"], session: "impl"}
	"S-04": {title: "リンクの張り直しの拒否（D-05）。振る舞い：`link_checkout` が対象のcheckoutの印で、観測の前に止まり、`link_after_command` が `canonical link` を案内しない `skipped` を返す。mainと別のworktreeからの `canonical link`・`worktree create`・`work start` は実験のリンクを変えない。受入：R-02の3つ全部、F-02。宣言のない実験も含む。継ぎ目：実験の `spec-dock/initiatives` の `readlink` の前後と、`info/exclude`・登録簿の前後の一致。確かめ：`uv run --python 3.12 pytest tests/cli_runtime/test_issue715_experiment_link.py`。終わり：T-07・T-08・T-09が通る。区切りのレビューなし", realizes: ["R-02", "F-02"], status: "done", after: ["S-01"], session: "impl"}
	"S-05": {title: "案内の修正（D-06・D-07）。振る舞い：実験の中の `require_linked` がリンクの状態によらず実験のエラーを返し、`canonical status` が `link.experiment` と警告を足し、許可した4つのコマンドの結果から `spec-dock canonical link` が消え、拒否された `active show`・`scope show`・`work finish` も案内しない。受入：R-04の6つ全部。継ぎ目：CLIの出力（JSONと文字）の全文の文字列検索と、`data.link.experiment`・`findings` の値。確かめ：`uv run --python 3.12 pytest tests/cli_runtime/test_issue715_experiment_guidance.py`。終わり：T-10・T-11・T-17が通る。区切りのレビューなし", realizes: ["R-04"], status: "done", after: ["S-02"], session: "impl"}
	"S-06": {title: "worktreeの保護（D-08）。振る舞い：実験でないcheckoutからの `worktree remove`・`worktree bootstrap` の対象が実験なら、どのオプションでも `CANONICAL_EXPERIMENT_PROTECTED` で止まり何も変えない。実行したcheckoutも実験なら `CANONICAL_EXPERIMENT_CHECKOUT`。受入：R-05の4つ全部。継ぎ目：対象のディレクトリ・ブランチ・印・`git worktree list` の前後の一致。確かめ：`uv run --python 3.12 pytest tests/cli_runtime/test_issue715_experiment_worktree.py tests/cli_runtime/test_issue440_g3_worktree_remove.py tests/cli_runtime/test_issue440_g3_worktree_bootstrap.py tests/cli_runtime/test_issue508_worktree_remove_ignored.py`。終わり：T-12と既存のworktreeのテストが通る。区切りのレビューなし", realizes: ["R-05", "F-04"], status: "done", after: ["S-02"], session: "impl"}
	"S-07": {title: "非実験の不変の固定（D-09）。振る舞い：印のないworktreeとmainで、`canonical status --json`・`workspace doctor --json` の `data` のキーの集合が変わらず、全テストとlintが通る。受入：R-06の2つ。継ぎ目：キーの集合を固定するテストと、全テスト。確かめ：`uv run --python 3.12 pytest tests/cli_runtime/test_issue715_experiment_guidance.py -k unmarked`、`make lint`、`uv run --python 3.12 pytest`。終わり：T-13・T-14が通る。区切りのレビューなし", realizes: ["R-06"], status: "done", after: ["S-02", "S-03", "S-04", "S-05", "S-06"], session: "impl"}
	"S-08": {title: "配る文書とskill（D-10）。振る舞い：`canonical.md` と `spec-dock` skillが、2つのエラーの意味・印の場所と最小の中身・統括に返す手順・`help` の一般の復旧の手順に実験の中では従わないことを説明し、inventoryが一致する。受入：R-07。継ぎ目：文書の該当の節と、inventoryの検査のテスト。確かめ：`uv run --python 3.12 pytest tests/unit/infra`、`make lint`。終わり：T-15が通る。区切りのレビューなし", realizes: ["R-07"], status: "done", after: ["S-07"], session: "docs"}
	"S-09": {title: "Gitの根の調べの失敗の扱い（D-02・D-03・D-07・D-09、F-06）。最終品質ゲート `iss-00715-c01` の `FQG-715-001` の是正と、見直しで明確にした2点（`~` の展開に失敗する明示の値を印の検査から外す。拒否の結果にも案内の置き換えをかける）。振る舞い：`git_checkout_root` は `git rev-parse --show-toplevel` の失敗で（理由によらず）`None` を返し、`.git` から根を推測しない（attempt 1 の代替を取り除く）。そのとき入口は、作業ディレクトリと明示した値の全祖先の印を `find_experiment_in_ancestors` で調べ、印（`unreadable`・`unknown` を含む）があれば許可の一覧のコマンドも `CANONICAL_EXPERIMENT_CHECKOUT` で止め、印がなければ今までどおり進む。受入：R-03の7つ目、R-06の3つ目と失敗の経路での不変、R-01・R-04（印の値の置き換え）、F-03、F-06。継ぎ目：`project_context._git` の代役で失敗を起こし、`dispatch_repository_independent`・`resolve_context` を呼ばれたら記録する代役に替えて `runtime_dispatch.dispatch` を呼ぶ単体テストと、実際のGitでの空の入れ子の `.git`。確かめ：`uv run --python 3.12 pytest tests/unit/application/test_canonical_experiment.py tests/unit/infra/test_experiment_marker.py`、`make lint`、`uv run --python 3.12 pytest`。終わり：T-18・T-19 と全テスト・lintが通り、`project_context.py` に `.git` の有無から根を選ぶ処理が残っていない。区切りのレビューなし", realizes: ["R-01", "R-03", "R-04", "R-06", "F-03", "F-06"], status: "todo", after: ["S-08"], session: "fix"}
}

tests: {
	"T-01": {title: "単体：印なし（`spec-dock/` なし・`.agent/` なし・ファイルなし）→`None`、`.agent/` の探索の権限なし→印あり `unknown`、正しいJSON→`valid` と3つのキー（文字列だけ）、ディレクトリ・壊れたリンク・JSONでない・配列・64 KiB超・読めない→`unreadable`（例外を出さない）、印のあるworktreeでも `WorkTargetStore.read` の結果が同じ", verifies: ["R-01", "F-01"]}
	"T-02": {title: "単体：`experiment_error`・`protected_error` の番号・exit 3・`recovery`・`details`、2つの案内の定数が `spec-dock canonical link` を含まない、`find_experiment` が `None` と重複を飛ばして最初の印を返す、`redirect_link_guidance` が `; next: ` の後ろか全体を置き換え、dataclassと入れ子の `dict`・`list` の中も置き換え、`recovery` の重複を除く", verifies: ["R-01", "R-04", "F-01"]}
	"T-03": {title: "CLI：実験の中で、R-03の1つ目の18のコマンドを `--json` で実行し、exit 3・`CANONICAL_EXPERIMENT_CHECKOUT`・`effects` 空。`gh` の代役の呼び出しの記録が空。state root・`<common>`・カタログ・実験のworktreeのファイルの一覧と各ディレクトリの更新時刻、`work-target/`・`spec-dock/active`・実験のリンクが前後で同じ", verifies: ["R-01", "R-03", "F-04"]}
	"T-04": {title: "CLI：`LEAF_PATHS` から `help`・`completion`・許可の4つを除く全要素を、引数を最小に補って実験の中で実行（`accepts_common_option(path, \"--dry-run\")` が真のものは `--dry-run` 付きも）し、すべて `CANONICAL_EXPERIMENT_CHECKOUT`。`LEAF_PATHS` に要素を足すとこのテストの対象が増える", verifies: ["R-03"]}
	"T-05": {title: "CLI：実験の中から `--project <main>` で `scope close`・`canonical status`・`workspace doctor` を、mainから `--project <実験>` で `scope close` を実行し、どれも止まり、`gh` の代役の呼び出しの記録が空。mainから `canonical sync --registered --project <実験>`、cwdがGitの外で `--project <実験>`、宣言を外した（版の古い）実験の根を `--project` で指した `scope list`、`installation update --target <実験>` も同じエラーで止まる", verifies: ["R-03", "F-03"]}
	"T-06": {title: "単体：実験の `ProjectContext` に `open_write_session(link=False)`・`(link=True)` を呼び、どちらも `CANONICAL_EXPERIMENT_CHECKOUT` で、`service_factory` の代役が呼ばれない。入口の検査の後に印を置いた場合を模して直接呼んでも止まる", verifies: ["R-03", "F-04", "F-05"]}
	"T-07": {title: "CLI：実験の中の `canonical link --json`（`--dry-run` あり・なし、リンクが `wrong_link`・`absent`）が exit 3・`effects` 空で、`readlink`・`info/exclude`・カタログのworktree・登録簿が前後で同じ", verifies: ["R-02"]}
	"T-08": {title: "結合：`link_after_command(<実験の根>)`（宣言が版4の実験と、宣言のない実験の両方）が `effects` 空・`link.state == skipped`・警告の文と `next_step` に `spec-dock canonical link` がない。mainに印を置くと、別のworktreeからの `canonical link` も止まり、mainのリンクが変わらない", verifies: ["R-02", "F-02"]}
	"T-09": {title: "回帰：mainと別のworktreeで `canonical link`、`worktree create`、別のworktreeで `work start` を実行し、実験の `spec-dock/initiatives` の `readlink` が前後で同じ", verifies: ["R-02"]}
	"T-10": {title: "CLI：実験の中（リンクが `wrong_link`・`absent`・`correct`）の `canonical status --json`（`--structure` あり・なし）が exit 0・`data.link.experiment.marker` が印・警告 `CANONICAL_EXPERIMENT_CHECKOUT` で、出力の全文に `spec-dock canonical link` がない", verifies: ["R-04"]}
	"T-11": {title: "CLI：実験の中（同じ3通り）の `active show`・`scope show <ID>`・`work finish <ID> --yes` が exit 3 の `CANONICAL_EXPERIMENT_CHECKOUT`・`recovery` が `EXPERIMENT_RECOVERY` だけ、`workspace doctor`（`--raw` あり・なし）の `warnings` に同じ番号（宣言が版4で `resolve_context` が受理する実験での `--raw` なしは `findings` にも）。どれも、`--json` の出力と文字の出力の全文に `spec-dock canonical link` がない", verifies: ["R-04"]}
	"T-12": {title: "CLI：mainから実験を対象に `worktree remove --yes --discard-ignored`・`--unlock`・`--dry-run` と `worktree bootstrap --yes` を実行し、すべて exit 3・`CANONICAL_EXPERIMENT_PROTECTED`・`effects` 空で、ディレクトリ・ブランチ・印・`git worktree list` が同じ。実験の中から別の実験を対象にすると `CANONICAL_EXPERIMENT_CHECKOUT`", verifies: ["R-05", "F-04"]}
	"T-13": {title: "回帰：印のないworktreeとmainで `canonical status --json` と `workspace doctor --json` の `data` のキーの集合（`link` の項目の中を含む）が、固定した集合と一致する", verifies: ["R-06"]}
	"T-14": {title: "全体：`make lint` と `uv run --python 3.12 pytest` が通る（配る資産の inventory と内容の期待値を除き、既存のテストの期待値を変えない）", verifies: ["R-06"]}
	"T-15": {title: "文書：`canonical.md` とskillに2つの番号・印のパス・統括に返す手順と、`help` の一般の復旧の手順に実験の中では従わないことがあり、`tests/unit/infra` の inventory の検査が通る", verifies: ["R-07"]}
	"T-16": {title: "単体：入口に、呼ばれたら失敗する代役（`resolve_context`・`dispatch_repository_independent`・`installation_context`・`StartLock`・`CatalogLock`・構造の取得のサービス）を差し込み、実験の中の `work start`・`canonical sync --registered`・`dashboard summary`・`installation update` が代役を呼ばずに拒否を返す", verifies: ["R-03", "F-04"]}
	"T-17": {title: "CLI：実験の中の `worktree list --json`・`worktree show <実験の根> --json` が exit 0・警告 `CANONICAL_EXPERIMENT_CHECKOUT`。宣言のない実験での `workspace doctor --raw` の `warnings` にも同じ警告。許可した4つの前後で、カタログの作業ツリー・`gh` の変更の要求・`work-target/`・`spec-dock/active`・リンクが同じ。どれも出力の全文に `spec-dock canonical link` がない", verifies: ["R-04"]}
	"T-18": {title: "単体と結合（F-06）：(a) 実際のGitで、印のある根の下に空の `sub/.git` ディレクトリを作り、`sub/deeper` からの `git_checkout_root` が根を返す（Gitは無効なgitdirを飛ばす）。(b) 同じ配置で `project_context._git` の代役が時間切れ（`returncode=None`）・`dubious ownership`（exit 128）・`not a git repository`（exit 128）を送出するとき、`sub/deeper` から `dashboard hide <名前>`・`dashboard service install`・`canonical status` を `dispatch` すると、exit 3・`CANONICAL_EXPERIMENT_CHECKOUT`・`details.checkout` が印のある根で、`dispatch_repository_independent`・`resolve_context` の代役が呼ばれない。(c) 同じ失敗で、印が `unreadable`（ディレクトリ）・`unknown`（`.agent/` の探索の権限なし）でも止まる。(d) 同じ失敗で、どの祖先にも印がなければ `dispatch_repository_independent` が今までどおり呼ばれる。(e) Gitの外の一時ディレクトリでは `git_checkout_root` が `None` で、祖先に印がなければ今までどおり進み、祖先に印があれば止まる。(f) 同じ失敗で、`--project` に印のある根の下のディレクトリを指したときも止まる。(g) 作業ディレクトリをsymlinkを通るパスで渡し、実体の祖先にだけ印があるときも止まる", verifies: ["R-03", "R-06", "F-06"]}
	"T-19": {title: "単体：(a) 印のない環境で `canonical sync --registered --project '~<存在しない利用者>/x'` を `dispatch` すると、`dispatch_repository_independent` の代役が呼ばれる（基準と同じ）。印のあるcwdから同じ値を渡すと `CANONICAL_EXPERIMENT_CHECKOUT`（`LOCAL_IO_FAILED` にならない）。根の調べの失敗の経路でも同じ。(b) `sidecar` に `spec-dock canonical link` を含む印で、拒否（`scope close`）と `canonical status` の出力の全文にその文字列がなく、`experiment_id`・`base` は写したまま。checkout のディレクトリ名がその文字列を含む実験でも、拒否（`scope close`）と `canonical status`（警告の本文を含む）の出力の全文にその文字列がない", verifies: ["R-01", "R-04", "R-06", "F-03"]}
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
		scope:          "phase_a_base `a7d90989ad22ea9e81fbe541eedc2b3029fc827f` から S-09 の終わりまで"
		perspectives:   ["requirements-closure", "test-adequacy", "fail-closed-safety", "backward-compatibility"]
		test_commands:  ["make lint", "uv run --python 3.12 pytest"]
		record_paths:   ["spec-dock/initiatives/00000-00999/iss-00715/report.md"]
		second_opinion: "chatgpt"
		reviewer:       "quality-gate-reviewer opus / high"
	}
	merge: "owner"
}

// 仕様のレビューは実装の前に行うので、手順の後を指す execution.reviews に書かない（記録だけ）。
spec_review: {
	primary:   {role: "spec-reviewer（review-runの主レーン）", provider: "openai", model: "gpt-6.2-sol", effort: "high"}
	secondary: {role: "仕様のレビューの2人目（review-runの副レーン）", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
}

execution: {
	sessions: {
		spec: {task: "仕様化（起動した側が選んだ値の記録）", model: "claude-opus-5-5", effort: "high", rationale: "Company OSの統括がOrcaのworkerとして起動（依頼書の指定。policy.md §2「仕様作成」の strict の行）"}
		impl: {task: "S-01〜S-07（Pythonのコードとテスト）", model: "gpt-6.2-sol", effort: "medium", rationale: "codex。policy.md §2「実装担当（テストで確かめられる実装）」の strict の行。テストで確かめる実装で、ロジック・数学が中心ではない"}
		docs: {task: "S-08（配る文書とskill）", model: "claude-opus-5-5", effort: "medium", rationale: "claude。policy.md §2「実装担当（指示・skill・方針などの文書）」の行。統括が impl に含めてもよい（小さな文書の変更）"}
		fix: {task: "S-09（Gitの根の調べの失敗の扱い。`FQG-715-001` の是正）", model: "gpt-6.2-sol", effort: "medium", rationale: "codex。policy.md §2「実装担当（テストで確かめられる実装）」の strict の行。S-01〜S-07 と同じ層（`project_context`・`runtime_dispatch`・`canonical_experiment`）の小さなコードとテストの変更で、テストで確かめられ、ロジック・数学が中心ではない。統括が impl のセッションを再開して担当させてもよい"}
	}
	reviews: {
		quality_gate:    {role: "最終品質ゲートの主レーン（quality-gate-reviewer）", after: "S-09", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		quality_gate_2nd: {role: "最終品質ゲートの2人目（ChatGPT、最新 / Extra High。取れないとき review-run 経由で GPT-6.2 Astra / high）", after: "S-09", provider: "chatgpt", model: "latest", effort: "extra-high"}
	}
}
