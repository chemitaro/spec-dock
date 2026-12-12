package spec

// 設計（Issue）。型 specdock/v1。

goals: [
	"実験の判定を1か所（印の読み取り）にまとめ、入口・書込の共通入口・リンクの張り直し・リンクの検査・状態の表示が同じ判定を使う",
	"入口で、許可の一覧以外を一度に拒み（fail closed）、内側の共通入口でも拒む（多重の防御）。どちらも副作用と正本の読み取りの前",
	"印のないcheckoutでは、分岐に入らず、出力も副作用も今と同じ",
]

current: """
	基準 `a7d90989ad22ea9e81fbe541eedc2b3029fc827f`。実験という概念はCLIにない。
	- `commands/runtime_dispatch.py` の `dispatch` は、`dispatch_repository_independent`（`canonical sync --registered` など）→
	  `installation` → `resolve_context` → `dispatch_canonical` の順に振り分ける。書込のコマンドの一覧は `cli/catalog.py` の `MUTATING_LEAF_PATHS`。
	- `application/canonical_link.py`：`link_checkout`（150行〜）が `resolve_layout` → `observe_catalog` → `_local_steps` で、
	  `CatalogLayout.checkouts`（mainと実行したcheckout）のリンクを期待値と違えば張り直す（541〜547行）。
	  `link_after_command`（808行〜）は `link_checkout(follow_up=True)` を呼び、失敗の案内に `spec-dock canonical link` を足す（825〜829行）。
	- `application/canonical_writes.py`：`open_write_session`（304行〜）は `link=False` のとき `require_linked` の失敗を握りつぶす（320〜327行）。
	- `application/canonical_catalog.py`：`require_linked`（364行〜）は `CANONICAL_NOT_LINKED` と `CANONICAL_NOT_LINKED_RECOVERY`（`spec-dock canonical link`）を返す。
	- `application/canonical_status.py`：`status_of` の `problem()` が各項目の `next_step` と警告を作り、`_link_item` は `CANONICAL_NOT_LINKED_RECOVERY` を案内する。
	- `application/canonical_workspace.py`：`diagnose_workspace` は `require_linked` の失敗を所見にし、`status_of` の結果を `canonical` に入れる。
	- `application/canonical_worktrees.py`：`remove_worktree`・`bootstrap_worktree` は `_refuse_catalog` でカタログのworktreeだけを守る。
	- `application/canonical_remove.py` の `_steps` は、`correct` のリンクだけを消すので、sidecarを指す実験のリンクには触れない（変更しない）。
	"""

target: """
	`infra/experiment_marker.py` が印を読み、`application/canonical_experiment.py` がエラー・許可の一覧・案内の置き換えを持つ。
	入口（`dispatch`）が実験の中で許可の一覧以外を拒み、`open_write_session`、`link_checkout`、`link_after_command`、`require_linked` が多重に拒む。
	`status_of` が実験を示し、`worktree remove/bootstrap` が実験を対象にしない。
	"""

design: {
	"D-01": {
		title: "印の読み取り（`infra/experiment_marker.py`）"
		text: """
			- 定数 `EXPERIMENT_MARKER_RELATIVE = PurePosixPath("spec-dock/.agent/experiment.json")`。
			- `@dataclass(frozen=True) class ExperimentMarker`：`checkout: Path`、`path: Path`、`state: Literal["valid", "unreadable", "unknown"]`、
			  `experiment_id: str | None`、`base: str | None`、`sidecar: str | None`。`details()` は
			  `{"checkout", "marker", "marker_state"}` と、`None` でない `experiment_id`・`base`・`sidecar` を返す。
			- `read_experiment_marker(checkout: Path) -> ExperimentMarker | None`：
			  1. `os.lstat(checkout / EXPERIMENT_MARKER_RELATIVE)`。`FileNotFoundError`・`NotADirectoryError` なら `None`（印なし）。
			     それ以外の `OSError`（`spec-dock/`・`.agent/` の探索の権限がないなど）は、印ありで `state="unknown"`（F-01）。
			  2. 通常のファイル（`S_ISREG`）で64 KiB以下、UTF-8のJSONのオブジェクトのときだけ `valid` とし、3つのキーのうち文字列の値だけを写す。
			     それ以外（ディレクトリ、リンク（壊れたものを含む）、読めない、大きすぎる、JSONでない、オブジェクトでない）は `unreadable` で、3つは `None`。
			  例外を外に出さない。
			- 印を書く関数は作らない（`iss-00716`）。テストは印をファイルとして直接置く。
			"""
		satisfies: ["R-01", "F-01"]
	}
	"D-02": {
		title: "エラーと案内（`application/canonical_experiment.py`、`canonical_errors.py` の定数）"
		text: """
			- `canonical_errors.py` に定数を足す：`CANONICAL_EXPERIMENT_CHECKOUT`、`CANONICAL_EXPERIMENT_PROTECTED`、
			  `EXPERIMENT_RECOVERY = "This checkout is a SpecDock experiment worktree (marked by spec-dock/.agent/experiment.json). Do not repair its links or write through SpecDock here; stop and report to the coordinator that owns the experiment, who works from a normal checkout."`、
			  `EXPERIMENT_PROTECTED_RECOVERY = "This worktree is a SpecDock experiment; its coordinator removes it with the experiment procedure, not with worktree remove or bootstrap."`。
			  どちらの文も `spec-dock canonical link` を含めない（`decisions` の6）。
			- `canonical_experiment.py`：
			  - `EXPERIMENT_ALLOWED_PATHS: Final = frozenset({"canonical status", "workspace doctor", "worktree list", "worktree show"})`。
			  - `experiment_error(marker) -> CanonicalCommandError`：`CANONICAL_EXPERIMENT_CHECKOUT`、exit 3、`recovery=(EXPERIMENT_RECOVERY,)`、
			    `details={**marker.details(), "next_step": EXPERIMENT_RECOVERY}`、メッセージ `"<checkout> is an experiment worktree; SpecDock does not link it, read the shared catalog from it or write from it"`。
			  - `protected_error(marker)`：`CANONICAL_EXPERIMENT_PROTECTED`、exit 3、`recovery=(EXPERIMENT_PROTECTED_RECOVERY,)`、同じ `details`。
			  - `find_experiment(*checkouts: Path | None) -> ExperimentMarker | None`：重複と `None` を除いた順に `read_experiment_marker` を呼び、最初の印を返す。
			  - `find_experiment_in_ancestors(*paths: Path | None) -> ExperimentMarker | None`（F-06）：`None` を除いた各パス `p` について、
			    `Path(os.path.abspath(p))` と `p.resolve(strict=False)` の、それぞれ自身から `/` までのすべての祖先を（重複を除き、渡した順・近い順に）
			    `read_experiment_marker` にかけ、最初の印を返す。`resolve` が `OSError`・`RuntimeError` を送出したら、`checkout=Path(os.path.abspath(p))`・
			    `state="unknown"` の印を返す（fail closed）。Gitも宣言も読まない。
			  - `refuse_experiment(*checkouts)`：`find_experiment` が印を返せば `experiment_error` を送出する。
			  - `redirect_link_guidance(result: OperationResult) -> OperationResult`（D-07）。
			  - `ExperimentAdmission` と `check_root`（D-11）、`redirect_experiment_guidance(result)`（D-12）。
			  - 確定した根を別に解決し直す関数（実装 `57be69ae` の `find_resolved_experiment`）は置かない（D-11 で取り除く）。
			- `CanonicalCommandError` は今の `dispatch` で `error.result(command)` になり、`status: failed`・`effects` 空・`recovery.instructions` を返す。
			"""
		satisfies: ["R-01", "R-03", "R-04", "R-05", "F-01", "F-06"]
	}
	"D-03": {
		title: "入口の拒否（`commands/runtime_dispatch.py` の `dispatch`）"
		text: """
			`dispatch` の始め（プラットフォームの検査の直後、`dispatch_repository_independent`・`installation`・`workspace doctor --raw`・`resolve_context` のどれよりも前）に、
			`marker = find_experiment(cwdのGitの根, 明示した根...)` を求める。
			- cwdのGitの根：`project_context.git_checkout_root(cwd, *, timeout) -> Path | None`。`git rev-parse --show-toplevel` を `cwd` で1回
			  （`project_context` の既存の手段を使う）。成功すればその根、`GitProcessError` なら終了コード・stderrによらず `None`
			  （Gitの外と、調べの失敗を区別しない）。`.git` の有無・中身から根を推測しない（基準にはない新しい関数。実装のブランチ `chemitaro/iss-00715-impl` `39b9cf33c` で、最終品質ゲート `iss-00715-c01` の attempt 1 が入れた
			  「`.git` のある最も近い祖先を根とする」代替は取り除く。Gitは無効なgitdirを飛ばすので、近くの空の `.git` が本当の根の印を隠す。`FQG-715-001`）。
			- 根の調べの失敗の経路（F-06）：cwdのGitの根が `None` のときは、`find_experiment(...)` の代わりに
			  `marker = find_experiment_in_ancestors(cwd, 明示した根...)`（D-02）を求め、`marker` があれば、許可の一覧のコマンドも含めて `experiment_error(marker)` を送出する。
			  印がなければ `marker = None` で、この後の処理は今と同じ（Gitの外の `--project` などは、既存の検査が今までどおり失敗を返す）。
			- 明示した根：`namespace.project`、`installation init` の `namespace.path`、ほかの `installation` の `namespace.target` のうち値のあるもの。
			  `Path(value).expanduser()` を（相対なら `cwd` から）絶対にしたパスにそのまま `read_experiment_marker` をかける（Gitも宣言も読まない）。
			  存在しないパスは `None` になり、その後の既存の検査が今までどおり失敗を返す。
			  `expanduser()` が `RuntimeError` を送出する値（存在しない利用者の `~name/...`）は、どのcheckoutも指さないので、明示した根から外す
			  （ここでの印の検査にも、F-06 の祖先の検査にも使わない）。印がどこにもなければ、その値は、その後の既存の処理が基準と同じく扱う（`R-06`。`run_registered_sync` は `--project` を読まない）。
			  外した値があり、ほかの調べ（cwdのGitの根、ほかの明示の値、F-06 の祖先）で `marker` が見つかったときは、許可の一覧のコマンドも含めて `experiment_error(marker)` を送出する（対象を確かめられない。`decisions` の9）。
			`marker` があり、`command not in EXPERIMENT_ALLOWED_PATHS` なら、`experiment_error(marker)` を送出する。
			`marker` があり、許可の一覧のコマンドでも、実行の対象の根（明示した値があればそのパス、なければcwdのGitの根）に印がなければ、同じく送出する
			（実験の中から `--project <印のないcheckout>` で正本を読ませない。`decisions` の4）
			（既存の `except CanonicalCommandError` が `failed`・exit 3・`effects` 空にする）。
			対象の根の印は、明示した値を展開して絶対にしたパスの字面に `read_experiment_marker` をかけた結果（`None` でなければ印あり。`unreadable`・`unknown` を含む）だけで決め、
			`Path.resolve`・`os.path.realpath` などの物理パスの解決で許可を補わない（`decisions` の9。実装 `57be69ae` の `_marked_target` の `resolve(strict=False)` は取り除く）。
			`ファイル/../実験`・`存在しない/../実験` のように字面で印が見えない値は、実験の中では許可の一覧のコマンドも拒む（`lstat` の結果はOSが決め、Pythonの版によらない）。
			さらに、コマンドが対象のGitの根を確定した直後に、その根で同じ判定を行う（D-11。明示の値の字面とGitの答えの根が違う場合の補い）。
			入口で印が見えず、確定した根にだけ印があるときは、許可の一覧のコマンドも、そこで宣言を読む前に拒む（D-11 の `check_root`、`decisions` の13）。
			`marker`（D-11 の `admission.marker`。確定した根で見つかった印を含む）があり、許可の一覧のコマンドのときは、処理を続け、`_render_result` の直前（`workspace doctor --raw` の早い戻りを含む、すべての戻りの経路）で、
			(a) 結果の `warnings` に番号 `CANONICAL_EXPERIMENT_CHECKOUT` がなければ、入口で見つけた `marker` から
			`Diagnostic(CANONICAL_EXPERIMENT_CHECKOUT, "<checkout> is an experiment worktree; next: " + EXPERIMENT_RECOVERY, {**marker.details(), "next_step": EXPERIMENT_RECOVERY})` を `warnings` に足し、
			(b) `redirect_link_guidance` をかけ（D-07）、(c) `redirect_experiment_guidance` をかける（D-12）。`CANONICAL_EXPERIMENT_CHECKOUT` の拒否の結果にも、描画の直前に同じく `redirect_link_guidance` をかける
			（印から写した値やパスが `spec-dock canonical link` を含むとき、R-04 を R-01 の表示より優先する）。許可したコマンドは対象の根に印があるときだけ実行するので、`canonical status` の `data.link.experiment` と
			`require_linked` の拒否（D-06）は、いつも実行の対象の実験について働く。
			印がなければ、判定のほかに何もしない。
			根の取り違えの範囲：Gitが根を答えたときは、その根を (1) とし、祖先を調べない。`resolve_context`・`resolve_git_context`・`installation_context` も
			同じGitの答えから根を決め、その根で D-11 の判定を行う。Gitの内部の個々の異常（gitfileの中身、`core.worktree`、Gitの環境変数、
			無効なgitdir、入れ子のrepository）を1つずつ見分ける処理は作らない。それらでGitが根を答えられないときは、異常の種類によらず上の失敗の経路で一律に止まる。
			"""
		satisfies: ["R-03", "R-06", "F-03", "F-04", "F-06"]
	}
	"D-04": {
		title: "書込の共通入口（`application/canonical_writes.py` の `open_write_session`）"
		text: """
			最初の文（`namespace.offline` の検査の前）で `refuse_experiment(context.root)` を呼ぶ。`link` の値によらず、
			`require_linked`・`repository_for_checkout`・`service_factory`・`ensure_fresh` のどれよりも前に止まる。
			入口（D-03）を通らない呼び出し（テスト、将来の内部の呼び出し）と、入口の後に置かれた印（F-05）への多重の防御。
			"""
		satisfies: ["R-03", "F-04", "F-05"]
	}
	"D-05": {
		title: "リンクの張り直し（`application/canonical_link.py`）"
		text: """
			- `link_checkout`：`require_git` と `resolve_layout` の直後、`observe_catalog` の前に `refuse_experiment(*layout.checkouts)` を呼ぶ。
			  mainと実行したcheckoutのどちらかに印があれば、`dry_run` でも観測・計画・書込をせずに送出する（F-02）。
			  mainや別のworktreeで実行したとき、`layout.checkouts` は実験を含まないので、今の動作のまま（回帰のテストで固定）。
			- `link_after_command`：最初の文（`os.path.lexists(checkout)` と `declares_schema_4` の検査の前）で `read_experiment_marker(checkout)` を呼び、
			  印があれば `failed()` を通さず、
			  `LinkFollowUp((), (Diagnostic(CANONICAL_EXPERIMENT_CHECKOUT, "<checkout> is an experiment worktree; next: " + EXPERIMENT_RECOVERY, {**marker.details(), "next_step": EXPERIMENT_RECOVERY}),), {"path": str(link_path), "state": "skipped"})`
			  を返す。宣言のない実験で `CHECKOUT_NOT_MIGRATED_NEXT_STEP`（`spec-dock canonical link` を含む）を返すことと、`failed()` が `Then run spec-dock canonical link in ...` を足すことを避ける。
			  さらに、`link_checkout` が（mainの印などで）`CANONICAL_EXPERIMENT_CHECKOUT` を送出したときも、`except CanonicalCommandError` の中で同じ形の `skipped` を返す。
			  呼び出し側（`worktree create`・`work start`）の結果は変えない（R-B4）。
			"""
		satisfies: ["R-02", "F-02", "F-05"]
	}
	"D-06": {
		title: "リンクの検査（`application/canonical_catalog.py` の `require_linked`）"
		text: """
			`resolve_layout(context)` の直後、`observe_catalog` の前に `refuse_experiment(layout.checkout)` を呼ぶ。リンクの状態によらず止まる（`decisions` の4）。
			入口（D-03）が許可の一覧以外を先に止めるので、これは多重の防御である。許可した `workspace doctor` では、この失敗が所見
			`CANONICAL_EXPERIMENT_CHECKOUT` になり、`canonical status --structure` の `structure` 項目（`structure_item`）は `error.recovery[0]`、
			すなわち `EXPERIMENT_RECOVERY` を `next_step` にする。
			`link=False` で失敗を握りつぶす呼び出し（`load_canonical_scopes(link=False)`、`dashboard_summary.summarize_checkout`）は変えない。
			実験の中では入口で止まるか（`dashboard summary`）、許可した `workspace doctor` の読み取りだけで、正本のファイルを読まない（`catalog=None`）。
			"""
		satisfies: ["R-04", "F-05"]
	}
	"D-07": {
		title: "状態の表示（`canonical status`）と、許可したコマンドの案内の置き換え"
		text: """
			- `status_of`（`application/canonical_status.py`）の始めに `marker = read_experiment_marker(layout.checkout)`。`None` なら今と同じ処理。
			  印があるとき：最初に警告 `Diagnostic(CANONICAL_EXPERIMENT_CHECKOUT, "<checkout> is an experiment worktree; next: " + EXPERIMENT_RECOVERY, {"item": "link", **marker.details(), "next_step": EXPERIMENT_RECOVERY})` を足し、
			  `link` の項目に `experiment: marker.details()` を足し、`status` を `problem`、`next_step` を `EXPERIMENT_RECOVERY` にする。
			  `CanonicalStatusData` の型は変えない（`link` は `dict`）。印がないときは `experiment` のキーを作らない（`R-06`）。
			  印があるときは `canonical_tools_check.tool_findings` を呼ばず、`tools` の項目を `{"status": "skipped", "next_step": EXPERIMENT_RECOVERY, "experiment": True}` にし、
			  道具の設定の警告（`CANONICAL_TOOL_SETTING_MISSING`・`CANONICAL_TOOL_SETTING_UNKNOWN`）を足さない。
			  同じく `_access_item` と、カタログの観測の `OSError`（`inspect_error`）による `access` の上書きを行わず、`access` の項目を
			  `{"status": "skipped", "next_step": EXPERIMENT_RECOVERY, "readable": None, "writable": None, "experiment": True}` にし、`access` の `OS_ACCESS_DENIED` の警告を足さない
			  （R-04。正本への読み書きの権限を広げる案内（設定の1行、「Codex の設定に1行を足す」「カタログの権限を確かめる」）を出さない）。
			  `workspace doctor` の `canonical` は `status_of` の結果を使うので（`data.canonical`）、同じく案内しない。`tool_findings` のもう1つの呼び出し元 `link_checkout` は、実験では D-05 で観測の前に止まる。
			- `redirect_link_guidance(result)`（D-02）：結果の `error`・`warnings`・`recovery`・`data` の中の文字列を再帰的にたどり
			  （`dict`・`list`・`tuple`・dataclass。dataclassは `dataclasses.replace` で作り直す）、`spec-dock canonical link` を含む文字列を、
			  `"; next: "` を含めばその後ろを、含まなければ全体を `EXPERIMENT_RECOVERY` に置き換える。印から写した値（`experiment_id`・`base`・`sidecar`）と
			  `checkout`・`marker` のパスも区別せず置き換える（R-04 を R-01 の表示より優先。識別と拒否は変わらない）。
			  `"; next: "` の後ろを置き換えた後も、文字列に `spec-dock canonical link` が残れば（`checkout` のパスを埋めた本文の前半など）、文字列の全体を `EXPERIMENT_RECOVERY` に置き換える。`recovery.instructions` は置き換えの後で重複を除く。
			  `dispatch` が、実験の中の許可したコマンド（`workspace doctor --raw` の早い戻りを含む）の結果に、`_render_result` の直前で一度だけかける。
			  JSONと文字の出力の両方が、この結果から描かれる。
			- `workspace doctor`（`diagnose_workspace`）は変えない：`require_linked`（D-06）の失敗が所見になり、`canonical` は `status_of` の結果を使う。
			  `require_linked` を通らない `--raw` の早い戻りでは、D-03 の (a) が `warnings` に警告を足す（`findings` には足さない）。
			- 許可した4つのコマンドは、今の実装どおり `load_canonical_scopes(link=False)` で構造のsnapshotを表示の新しさに保ち、state rootのcacheを書きうる。
			  正本のカタログ・GitHub・選択・リンク・worktreeは変えない（`decisions` の3）。この Issue では変えない。
			- `help`・`completion` の出力は変えない（`R-04` の対象外）。
			- `work finish`・`active show`・`scope show` は入口（D-03）で止まり、案内は `EXPERIMENT_RECOVERY` だけ。
			"""
		satisfies: ["R-04", "R-06"]
	}
	"D-08": {
		title: "実験のworktreeの保護（`application/canonical_worktrees.py`）"
		text: """
			`_refuse_catalog` を、解決済みの `entry`（`resolve_native_target` の結果。今もこの関数が1回呼ぶ）で、カタログの検査の後に
			`read_experiment_marker(entry.path)` をかけ、印があれば `protected_error` を送出するように広げる（Gitの呼び出しを増やさない）。
			`remove_worktree` と `bootstrap_worktree` は、今と同じく最初にこの関数を呼ぶので、`require_writer`・選択の取得・`--yes` の検査の前に止まる。
			`--dry-run`・`--discard-ignored`・`--unlock` でも止まる。実行したcheckoutが実験なら、その前に入口（D-03）で `CANONICAL_EXPERIMENT_CHECKOUT` になる（`R-05` の優先順）。
			"""
		satisfies: ["R-05", "F-04"]
	}
	"D-09": {
		title: "非実験の不変の固定"
		text: """
			- 印のないとき、D-03〜D-08の追加の処理は、印のパスの `lstat`（`None`）と、D-03のcwdの `git rev-parse --show-toplevel` 1回だけで、出力・効果を変えない。
			  その調べが失敗したとき（Gitの外を含む）だけ、D-02 の `find_experiment_in_ancestors` のパスの解決と祖先ごとの `lstat` が加わり、印がなければ出力・効果を変えない。
			  D-11 の `admit_root` が加えるのは、確定した根の印のパスの `lstat` だけで、パスの再解決・Gitの呼び出し・宣言の読み取りの失敗の扱いを変えない。
			- 印のない環境の `scope list`・`canonical status`・`todo settings` で、`git` の呼び出しの列と `Path.resolve` の回数を基準と比べるテスト（T-23）と、
			  宣言がない・版3・読めないときの結果を基準と比べるテスト（T-23）を足す。
			- `canonical status --json` と `workspace doctor --json` の `data` のキーの集合を、印のないworktreeとmainで固定するテストを足す（`link` の項目のキーを含む）。
			- `uv run --python 3.12 pytest` の全テストと `make lint` を通す。既存のテストの期待値は、配る資産（D-10）の inventory と内容の期待値を除き変えない
			  （変える必要が出たら、仕様の変更として統括に返す）。
			"""
		satisfies: ["R-06"]
	}
	"D-10": {
		title: "配る文書とskill"
		text: """
			- `src/spec_dock/assets/spec_dock/docs/canonical.md`：「エラーと次の1手」の表に2つの番号の行を足し、「同期が止まったとき」の後に節「実験のworktree」を足す。印の場所と最小の中身（`R-01`）、
			  拒むコマンド（許可の一覧の4つ以外の全部）と許可の一覧、2つのエラーの番号、受けたらリンクを直さず統括に返すこと、
			  `help` が示す一般の復旧の手順（`canonical link` を含むもの）に実験の中では従わないこと、
			  `worktree remove` では消さないこと、印は手運用の統括が置くこと（CLIのコマンドは後のIssue）を書く。
			- `src/spec_dock/assets/install_root/.agents/skills/spec-dock/SKILL.md`：リンクの異常の扱いの所に、
			  「`CANONICAL_EXPERIMENT_CHECKOUT`・`CANONICAL_EXPERIMENT_PROTECTED` はリンクの異常ではない。リンクを直さず、書込を試さず、`help` の一般の復旧の手順にも従わず、統括に返す」を1〜2文で足す。
			- `src/spec_dock/assets/static-inventory.json` の該当の項目を、既存の手順で更新する。
			- このrepositoryの `AGENTS.md` の「仕様の扱い」はskillと同じ文を手で持つが、この Issue では変えない（統括への申し送り）。
			- 日本語の書き方は既存の文書に合わせる。このrepositoryの `spec-dock/`（dogfooding）の写しは、承認された導入の手順で更新し、ここでは手で直さない。
			"""
		satisfies: ["R-07"]
	}
	"D-11": {
		title: "確定した根での判定（`application/project_context.py`・`commands/runtime_dispatch.py`・対象を解決するリポジトリによらない処理）"
		text: """
			`decisions` の10。判定の位置を、判定に要る情報（対象のGitの根）が確定する位置に置き、宣言の読み取りより前にする。新しい層は作らない。
			- `project_context._resolve_git_paths(project, cwd, *, timeout, admit_root: Callable[[Path], None] | None = None)`：今の順序
			  （明示の値の `resolve(strict=True)` → `git rev-parse --show-toplevel` → 根の `resolve(strict=True)`）で根を確定した**直後**、
			  `--project` が根と一致するかの検査（`ValueError`）と `git rev-parse --git-common-dir` の前に、`admit_root` があれば `admit_root(root)` を呼ぶ。
			- `resolve_context`・`resolve_git_context` に keyword-only の `admit_root`（既定 `None`）を足し、`_resolve_git_paths` に渡す。
			  `direct_installation.installation_context(namespace, cwd, *, admit_root=None)` も、2つの `resolve_git_context` の呼び出しに渡す。
			  `resolve_observed_context` には足さない（`worktree list/show`・`work start` が別のworktreeを観測するときは判定しない。今の動作）。
			  既定値 `None` の呼び出し（`work_start`・`branch_operations`・`direct_*` の内側の再解決 `fresh = resolve_context(...)` など）は変えない。
			- 既存の `resolve_git_context` を宣言の読み取りの前に呼び足すことはしない（ChatGPTの §4.3 の注意）：`resolve_context` は今と同じく
			  「根と共通ディレクトリの解決 → 宣言の読み取り → HEAD・ブランチ・識別の読み取り」の順で、根の確定と `--project` の一致の検査の間に判定が入るだけである。
			  Gitの呼び出しの回数・引数・順序と `Path.resolve` の回数は変わらず、加わるのは `admit_root` の中の印のパスの `lstat` だけ（`R-06`）。
			- `canonical_experiment.ExperimentAdmission`：`command: str` と `marker: ExperimentMarker | None`（入口の結果）を持つ小さな可変のobject。
			  `check_root(root: Path) -> None`：`target = read_experiment_marker(root)`、`observed = self.marker or target`。
			  `observed` があり、`command not in EXPERIMENT_ALLOWED_PATHS` か、`target is None` か、`self.marker is None`（入口で印が見えず、確定した根にだけ印がある）なら、
			  `experiment_error(observed)` を送出する。そうでなければ（許可のコマンドで、入口の印と確定した根の印の両方がある）`self.marker = observed`。
			  すなわち許可のコマンドが実験について進むのは、入口が印を見て、確定した根にも印があるときだけで、どちらかだけなら宣言を読む前に拒む（`decisions` の13）。
			- `dispatch`：入口（D-03）の後に `admission = ExperimentAdmission(command, marker)` を作り、`installation_context`・`workspace doctor --raw` の
			  `resolve_git_context`・`resolve_context` に `admit_root=admission.check_root` を渡す。描画（D-03 の (a)〜(c)）は `admission.marker` を使う
			  （入口で見えず確定した根にだけ印がある場合は `check_root` で拒むので、許可のコマンドが進むときの `admission.marker` は入口の印である）。
			  実装 `57be69ae` の、解決の後の `_recheck_experiment` の呼び出し、`_recheck_unresolved`、`except WorkspaceNotMigrated`・`except ValueError` の中のやり直しは取り除く
			  （`except ValueError` の中の `inside_catalog` の案内は今のまま）。
			- 対象を解決するリポジトリによらない処理（`canonical check` の `check_canonical_commit`、`dashboard` の `stop_on_schema_three`、`todo settings` の `show_settings`）は
			  `admit_root=refuse_experiment` を渡す。どれも許可の一覧にないので、確定した根に印があれば拒む。解決の後の `refuse_experiment(...)` の呼び出しと、
			  `show_settings` の失敗の後のやり直し（`find_resolved_experiment`）は取り除き、`find_resolved_experiment` を消す。
			- 拒否の例外は `CanonicalCommandError`（`Exception` の直接の子で、`ValueError`・`OSError`・`GitProcessError` の子でない）なので、
			  `stop_on_schema_three` の `except (OSError, ValueError, GitProcessError)`（「checkoutの外」としての続行）、`show_settings` の `except`（利用者の層への切り替え）、
			  `dispatch` の `except WorkspaceNotMigrated`・`except ValueError` に捕まらず、`dispatch` の `except CanonicalCommandError` で `failed`・exit 3・`effects` 空になる。
			- ほかのリポジトリによらない処理（`canonical sync --registered`、名前を指す `dashboard summary/hide/show`、`todo list/show`）は対象の `--project` を解決しないので変えない。
			  実験の中では入口（D-03）で止まり、印のない環境では今までどおり `--project` を解決しない（`R-06`）。
			- 多重の防御（`open_write_session`・`require_linked`・`link_checkout`、D-04〜D-06）は残す（`F-05`）。
			"""
		satisfies: ["R-03", "R-06", "F-03", "F-04"]
	}
	"D-12": {
		title: "実験の中の許可したコマンドの案内の不変条件（`application/canonical_experiment.py`・`commands/runtime_dispatch.py`）"
		text: """
			`decisions` の11（統括の承認、2026-12-12）。項目ごとに案内を塞がず、描画の直前の1か所で不変条件を作る。
			- `redirect_experiment_guidance(result: OperationResult) -> OperationResult`：結果の `error`・`warnings`・`recovery`・`data` を再帰的にたどり
			  （`dict`・`list`・`tuple`・dataclass。`redirect_link_guidance` と同じたどり方）、
			  (1) `dict` のキーか dataclass のフィールドの名前が `next_step` で、値が `None` でないものを `EXPERIMENT_RECOVERY` にする。
			  (2) `Diagnostic`（`error`・`warnings` と、`data` の中の所見）で、`details` の `next_step` が文字列 `s` で、`message` が `"; next: " + s` で**終わる**ときだけ、
			  その末尾を `"; next: " + EXPERIMENT_RECOVERY` にする（`s` は (1) で置き換える前の値。前の本文、すなわち診断の事実は残す）。
			  ほかの文字列（`checkout`・`marker` などのパス、印から写した値、その形で終わらない本文）は、`"; next: "` を含んでいても (2) で変えない。
			  基準 `a7d90989` で本文に `"; next: "` を埋める箇所（`canonical_status.status_of` の `problem()`、`canonical_link.py` の772・829・841行、
			  `canonical_schedule.py` の387〜429行、`canonical_scope_change.py` の252行）は、どれも同じ値を `details.next_step` に持つので、この形で漏れなく扱える。
			  入口の警告（`experiment_warning`）も同じ形である。(1)・(2) は1つの `Diagnostic` について、(2) の照合を先に、(1) の置き換えを後に行う。
			  (3) `recovery` があれば `RecoveryInstructions((EXPERIMENT_RECOVERY,))` にし、`error` があって `recovery` がなければ、それを作る（`can_resume`・`can_rollback` は型どおり `False`）。
			  `status`・`exit_code`・`effects`・`error`・警告・所見の番号、ほかの値は変えない（診断の情報を残す）。成功・失敗によらずかける。
			- `dispatch` の `render` は、`admission.marker` があるとき、警告の追加（D-03 の (a)）→ `redirect_link_guidance`（(b)）→ `redirect_experiment_guidance`（(c)）の順にかける。
			  (b) の後に (c) をかけるので、`spec-dock canonical link` を含む本文の前半の置き換え（D-07）も保たれる。
			  `CANONICAL_EXPERIMENT_CHECKOUT` の拒否（`marker` のない経路を含む）にも (c) をかける（案内は既に `EXPERIMENT_RECOVERY` なので、結果は変わらない）。
			- 印のないときは何もしない（`R-06`）。
			- `tools`・`access` の項目は `status_of` で判定しない（D-07）。案内が本文や値（設定の1行）に埋まり、(1)〜(3) では消せないためである。
			- 例：宣言が版3の実験の中の許可の4つのコマンドは、`CANONICAL_NOT_MIGRATED`・exit 3 のまま、`recovery.instructions` が `EXPERIMENT_RECOVERY` だけになる
			  （`57be69ae` での実測では `NOT_MIGRATED_RECOVERY` が残っていた）。
			"""
		satisfies: ["R-04", "R-06"]
	}
}

compatibility: """
	- 印のないcheckoutでは、出力・終了コード・副作用が変わらない（D-09）。新しいエラーの番号とキーは、印があるときだけ現れる。
	- 既存の実験（`iss-00719` の手運用で作るworktree）に印を置くと、その時点からこの防御が効く。印を消せば元の動作に戻る。
	- 戻し方：このIssueのPRを戻せば、印は無視される（印は `.agent/` の下でGitに無視されるので、残っても害がない）。
	"""

risks: [
	"許可の一覧に、状態を変えるコマンドを誤って足すと、入口の拒否を通る。許可の一覧は4つに固定し、足すときは仕様の変更として扱う。`R-03` の `LEAF_PATHS` から生成するテストが、それ以外のすべてを守る",
	"`status_of` の置き換えは文字列 `spec-dock canonical link` の検出に頼る。将来、別の言い回しで `canonical link` を案内する文が足されると漏れる。テストは、実験の中の出力の全文に `spec-dock canonical link` が現れないことで確かめ、同じ文字列を含む案内の定数を足すときに落ちる",
	"実験の中でGitの根の調べが一時的に失敗する（時間切れ）と、許可の一覧のコマンド（`canonical status` など）も止まる。fail closed を優先し（`F-06`）、再実行で戻る",
	"CLIを通らない操作（正本への直接の書込、`gh`、リンクの手での付け替え）は止まらない。ハーネスの権限と統括の事後の確かめに残る（`iss-00718`）",
	"将来、対象の根を解決する新しい経路が `admit_root` を渡し忘れると、その経路は入口の字面の検査と多重の防御（D-04〜D-06）だけになる。T-20 は今の経路（`resolve_context`・`resolve_git_context`・`installation_context` を通る dispatch と、対象を解決するリポジトリによらない3つ）を固定する",
	"変わった書き方の明示のパスでは、実験の中の許可のコマンドが拒まれ、mainからの実行は環境によって exit 3 か既存の解決の失敗になる（`excludes`、`decisions` の8）。どちらでも副作用と正本の読み取りはない（T-22）",
]
