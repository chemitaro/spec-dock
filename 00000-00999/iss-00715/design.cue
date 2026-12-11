package spec

// 設計（Issue）。型 specdock/v1。

goals: [
	"実験の判定を1か所（印の読み取り）にまとめ、入口・書込の共通入口・リンクの張り直し・リンクの検査・状態の表示が同じ判定を使う",
	"入口で一度に拒み、内側の共通入口でも拒む（多重の防御）。どちらも副作用の前",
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
	`infra/experiment_marker.py` が印を読み、`application/canonical_experiment.py` がエラーを作る。入口（`dispatch`）、
	`open_write_session`、`link_checkout`、`link_after_command`、`require_linked`、`status_of`、`worktree remove/bootstrap` が、それを使う。
	"""

design: {
	"D-01": {
		title: "印の読み取り（`infra/experiment_marker.py`）"
		text: """
			- 定数 `EXPERIMENT_MARKER_RELATIVE = PurePosixPath("spec-dock/.agent/experiment.json")`。
			- `@dataclass(frozen=True) class ExperimentMarker`：`checkout: Path`、`path: Path`、`state: Literal["valid", "unreadable"]`、
			  `experiment_id: str | None`、`base: str | None`、`sidecar: str | None`。`details()` は
			  `{"checkout", "marker", "marker_state"}` と、`None` でない `experiment_id`・`base`・`sidecar` を返す。
			- `read_experiment_marker(checkout: Path) -> ExperimentMarker | None`：`os.path.lexists(checkout / EXPERIMENT_MARKER_RELATIVE)` が偽なら `None`。
			  真なら、通常のファイルで64 KiB以下、UTF-8のJSONのオブジェクトのときだけ `valid` とし、3つのキーのうち文字列の値だけを写す。
			  それ以外（ディレクトリ、壊れたリンク、読めない、大きすぎる、JSONでない、オブジェクトでない）は `unreadable` で、3つは `None`。
			  例外を外に出さない（`OSError`・`UnicodeDecodeError`・`ValueError` を `unreadable` にする）。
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
			- `experiment_error(marker) -> CanonicalCommandError`：`CANONICAL_EXPERIMENT_CHECKOUT`、exit 3、`recovery=(EXPERIMENT_RECOVERY,)`、
			  `details={**marker.details(), "next_step": EXPERIMENT_RECOVERY}`、メッセージ `"<checkout> is an experiment worktree; SpecDock does not link it or write from it"`。
			- `protected_error(marker)`：`CANONICAL_EXPERIMENT_PROTECTED`、exit 3、`recovery=(EXPERIMENT_PROTECTED_RECOVERY,)`、同じ `details`。
			- `refuse_experiment(*checkouts: Path | None) -> None`：重複と `None` を除いた順に `read_experiment_marker` を呼び、最初に見つかった印で `experiment_error` を送出する。
			- `CanonicalCommandError` は今の `dispatch` で `error.result(command)` になり、`status: failed`・`effects` 空・`recovery.instructions` を返す。
			"""
		satisfies: ["R-01", "R-03", "R-04", "R-05", "F-01"]
	}
	"D-03": {
		title: "入口の拒否（`commands/runtime_dispatch.py` の `dispatch`）"
		text: """
			`command in MUTATING_LEAF_PATHS` のときだけ、次を行う（それ以外のコマンドは何も足さない）。
			1. `dispatch_repository_independent` より前：作業ディレクトリ `cwd` のGitの根（`git rev-parse --show-toplevel`、`project_context` の
			   既存の手段で解決。Gitの中でなければ飛ばす）に `refuse_experiment` をかける。
			2. `installation` の分岐：`installation_context` で解決した対象の根に `refuse_experiment` をかけてから、導入の処理へ進む。
			3. `resolve_context` の後、`dispatch_canonical` の前：`context.root` に `refuse_experiment` をかける。
			1は、書込のコマンドごとに `git rev-parse --show-toplevel` を1回だけ足す（`canonical sync --registered` のように `resolve_context` を通らないコマンドも守るため）。
			`--project` がないとき、1と3は同じ根になり、3はファイルの存在の確かめだけになる。読み取りのコマンドには何も足さない。
			送出は既存の `except CanonicalCommandError` が受け、`effects` 空の `failed`・exit 3 になる。
			"""
		satisfies: ["R-03", "F-03", "F-04"]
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
			- `link_after_command`：`resolve_context`・`link_checkout` を囲む `except CanonicalCommandError` の中で、
			  `error.code == CANONICAL_EXPERIMENT_CHECKOUT` のときは `failed()` を通さず、
			  `LinkFollowUp((), (Diagnostic(CANONICAL_EXPERIMENT_CHECKOUT, "<message>; next: " + EXPERIMENT_RECOVERY, error.details),), {"path": str(link_path), "state": "skipped"})`
			  を返す。`failed()` が `Then run spec-dock canonical link in ...` を足すのを避ける。呼び出し側（`worktree create`・`work start`）の結果は変えない（R-B4）。
			"""
		satisfies: ["R-02", "F-02", "F-05"]
	}
	"D-06": {
		title: "リンクの検査（`application/canonical_catalog.py` の `require_linked`）"
		text: """
			`resolve_layout(context)` の直後、`observe_catalog` の前に `refuse_experiment(layout.checkout)` を呼ぶ。
			リンクの状態によらず `CANONICAL_EXPERIMENT_CHECKOUT` で止まる（`decisions` の4）。これで `active show`・`scope show`・`todo`・
			`canonical sync`（checkoutの）・`canonical accept/restore/resume`・`dashboard summary`（checkoutの）・`workspace sync` のリンクの検査と、
			`canonical status --structure` の `structure` 項目（`structure_item` が `error.recovery[0]` を `next_step` にする）が、同じ案内になる。
			`link=False` で失敗を握りつぶす読み取り（`load_canonical_scopes(link=False)`）は、今の `CANONICAL_NOT_LINKED` と同じく `catalog=None` で続く（読み取りだけ）。
			"""
		satisfies: ["R-04", "F-05"]
	}
	"D-07": {
		title: "状態の表示（`application/canonical_status.py` の `status_of`）と `workspace doctor`"
		text: """
			- `status_of` の始めに `marker = read_experiment_marker(layout.checkout)`。`None` なら今と同じ処理（分岐に入らない）。
			- 印があるとき：
			  1. `problem()` の内側で、渡された `next_step` が `spec-dock canonical link` を含めば `EXPERIMENT_RECOVERY` に置き換えてから、
			     警告のメッセージ（`; next: ...`）と `details.next_step` と戻り値を作る。カタログ・リンク・除外・同期など全項目に効く。
			  2. 最初に警告 `Diagnostic(CANONICAL_EXPERIMENT_CHECKOUT, "<checkout> is an experiment worktree; next: " + EXPERIMENT_RECOVERY, {"item": "link", **marker.details(), "next_step": EXPERIMENT_RECOVERY})` を足す。
			  3. `link` の項目に `experiment: marker.details()` を足し、`status` を `problem` にし、`next_step` を `EXPERIMENT_RECOVERY` にする。
			  4. `problem()` を通らない `next_step`（`_changes_item` の `_CONFLICT_NEXT_STEP`・`_JUNK_NEXT_STEP`、`structure` 項目）にも、
			     同じ置き換え（`spec-dock canonical link` を含むときだけ）を最後に一度かける。
			- `CanonicalStatusData` の型は変えない（`link` は `dict`）。印がないときは `experiment` のキーを作らない（`R-06`）。
			- `workspace doctor`（`diagnose_workspace`）は変えない：`require_linked`（D-06）の失敗が所見 `CANONICAL_EXPERIMENT_CHECKOUT` になり、
			  `canonical` は `status_of` の結果をそのまま使う。所見の `details.next_step` は `EXPERIMENT_RECOVERY`。
			- `work finish` は入口（D-03）と `open_write_session`（D-04）で止まり、案内は `EXPERIMENT_RECOVERY`。
			"""
		satisfies: ["R-04", "R-06"]
	}
	"D-08": {
		title: "実験のworktreeの保護（`application/canonical_worktrees.py`）"
		text: """
			`_refuse_catalog` の隣に `_refuse_experiment_target(namespace, context)` を足す：`resolve_native_target(namespace.worktree_ref, ...)` の
			`entry.path` に `read_experiment_marker` をかけ、印があれば `protected_error` を送出する。
			`remove_worktree` と `bootstrap_worktree` の最初（`_refuse_catalog` の直後、`require_writer`・選択の取得・`--yes` の検査の前）で呼ぶ。
			`--dry-run`・`--discard-ignored`・`--unlock` でも止まる。実行したcheckoutが実験なら、その前に入口（D-03）で止まる。
			"""
		satisfies: ["R-05", "F-04"]
	}
	"D-09": {
		title: "非実験の不変の固定"
		text: """
			- 印のないとき、D-03〜D-08の追加の処理は `read_experiment_marker` の `None`（`lexists` の偽）だけで、出力・効果を変えない。
			- `canonical status --json` と `workspace doctor --json` の `data` のキーの集合を、印のないworktreeとmainで固定するテストを足す（`link` の項目のキーを含む）。
			- `uv run pytest` の全テストと `make lint` を通す。既存のテストの期待値は変えない（変える必要が出たら、仕様の変更として統括に返す）。
			"""
		satisfies: ["R-06"]
	}
	"D-10": {
		title: "配る文書とskill"
		text: """
			- `src/spec_dock/assets/spec_dock/docs/canonical.md`：「エラーと次の1手」の表に2つの番号の行を足し、「同期が止まったとき」の後に節「実験のworktree」を足す。印の場所と最小の中身（`R-01`）、
			  拒むコマンド（`MUTATING_LEAF_PATHS` 全部とリンクを要する読み取り）、2つのエラーの番号、受けたらリンクを直さず統括に返すこと、
			  `worktree remove` では消さないこと、印は手運用の統括が置くこと（CLIのコマンドは後のIssue）を書く。
			- `src/spec_dock/assets/install_root/.agents/skills/spec-dock/SKILL.md`：リンクの異常の扱いの所に、
			  「`CANONICAL_EXPERIMENT_CHECKOUT`・`CANONICAL_EXPERIMENT_PROTECTED` はリンクの異常ではない。リンクを直さず、書込を試さず、統括に返す」を1〜2文で足す。
			- `src/spec_dock/assets/static-inventory.json` の該当の項目を、既存の手順で更新する。
			- このrepositoryの `AGENTS.md` の「仕様の扱い」はskillと同じ文を手で持つが、この Issue では変えない（統括への申し送り）。
			- 日本語の書き方は既存の文書に合わせる。このrepositoryの `spec-dock/`（dogfooding）の写しは、承認された導入の手順で更新し、ここでは手で直さない。
			"""
		satisfies: ["R-07"]
	}
}

compatibility: """
	- 印のないcheckoutでは、出力・終了コード・副作用が変わらない（D-09）。新しいエラーの番号とキーは、印があるときだけ現れる。
	- 既存の実験（`iss-00719` の手運用で作るworktree）に印を置くと、その時点からこの防御が効く。印を消せば元の動作に戻る。
	- 戻し方：このIssueのPRを戻せば、印は無視される（印は `.agent/` の下でGitに無視されるので、残っても害がない）。
	"""

risks: [
	"書込のコマンドが `MUTATING_LEAF_PATHS` に入らずに足されると、入口の拒否を通る。`open_write_session`（D-04）と `require_linked`（D-06）が多くを止めるが、完全ではない。`R-03` の一覧から生成するテストが、一覧の中のものを守る",
	"`status_of` の置き換えは文字列 `spec-dock canonical link` の検出に頼る。将来、別の言い回しで `canonical link` を案内する文が足されると漏れる。テストは、実験の中の出力の全文に `spec-dock canonical link` が現れないことで確かめ、同じ文字列を含む案内の定数を足すときに落ちる",
	"CLIを通らない操作（正本への直接の書込、`gh`、リンクの手での付け替え）は止まらない。ハーネスの権限と統括の事後の確かめに残る（`iss-00718`）",
]
