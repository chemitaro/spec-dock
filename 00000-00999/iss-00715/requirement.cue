package spec

// 要件（Issue）。型 specdock/v1。書き方は spec-dock/docs/authoring/ のガイドにある。

// 型の版。消さない。
schema: "specdock/v1"

assurance: {
	level:  "strict"
	reason: "実験のworktreeの中で実行した `canonical link`・`work start` は、実験のリンクを黙って正本へ張り直し、`link=False` の書込のコマンドは本物のGitHubの状態を変える（`iss-00718` の実測）。ここを誤ると実験の編集と状態の変更が正本とGitHubへ漏れ、気づかずに保存・pushされると戻しにくい。公開のCLIの出力と書込の入口も変える"
}

purpose: """
	実験のworktreeを印で識別し、その中で実行したSpecDockのコマンドが、実験のリンクを張り直すこと、正本・GitHub・選択の記録を変えること、
	利用者を「`spec-dock canonical link` を実行せよ」と誤って案内することを、CLIで止める。実験がない限り、今の動作は変えない。
	`iss-00719`（手運用）と `iss-00716`（置き場とCLI）の土台になる、漏れ止めの最小の修正である。
	"""

background: """
	根拠は `iss-00718` の報告書（`report.md` の「判定の表」「禁止する操作」「Residual Risks / Follow-ups」の「CLIの修正（iss-00715 へ）」）と、
	証拠のArtifact `iss-00718/artifacts/20261211t164250z--evidence-iss-00718.md`。基準のコードは `chemitaro/spec-dock`
	`a7d90989ad22ea9e81fbe541eedc2b3029fc827f`（0.9.14）。

	- `canonical link` が張り直すのは、mainと実行したcheckoutの2つだけ（`domain/canonical_layout.py` 59〜60行の `CatalogLayout.checkouts`）。
	  mainや別のworktreeでの実行、`worktree create` は、実験のリンクを変えない（実測）。危ないのは、**実行したcheckoutが実験のとき**である。
	  Company OSの審議 §2の3の「同じcloneの全worktreeを張り直す」は誤りで、§4.3の「どのcheckoutからでも」はこの意味に読み替える。
	- 実験の中の `canonical link` は、`link_checkout` → `_local_steps`（`application/canonical_link.py` 541〜547行）で黙って張り直す（実測）。
	- 実験の中の `work start` は、`open_write_session(link=False)`（`canonical_work.py` 270行）でGitHubのラベル・担当者と選択の記録を変え、
	  `link_after_command`（同601行）で実験のリンクを正本へ張り直す（実測）。
	- `open_write_session` は、`link=False` のとき `require_linked` の失敗を握りつぶす（`canonical_writes.py` 320〜327行）。
	  そのため `scope close/reopen/edit`・`dependency add` が実験の中からGitHubを変えた（実測）。
	- `canonical status`・`active show`・`work finish` は、実験の中で「`spec-dock canonical link`」を案内する（実測）。
	  案内に従うと、実験のリンクが正本へ張り直される。
	- 本人の採用済みの決定（Company OS `content/governance/decisions/20261212-adaptive-sdd-pstack-initial-decisions.md`）の3：
	  CLIで通常の誤操作を止め、正本への直接の書込とGitHubの直接の操作はハーネスの権限で確かめる。4：`iss-00718` と `iss-00715` を先に進め、
	  置き場とCLIの仕様（`iss-00716`）は手運用（`iss-00719`）の後に確定する。
	- 最終品質ゲートは3キャンペーン（`iss-00715-c01`〜`c03`）続けて上限で止まった（実装のHEAD `57be69ae3c10156b1428e2c9aa29df7010f4dd2e`）。
	  c02とc03の残りの指摘は、同じ1つの原因から出ている：対象の根の印の検査（`R-03` の (4)）が、`resolve_context` が宣言を読んだ**後**にあり、
	  宣言の読み取りの失敗のたびに個別のやり直し（`_recheck_unresolved`・`find_resolved_experiment`・`todo settings` の再解決）と、
	  許可の比較の物理パスでの補い（`_marked_target`）を足して、例外の取りこぼし（`FQG-715-C03-01`）・終了コードの違い（`C03-03`）・
	  余分なパスの解決（`C03-04`）を生んだ（`iss-00715-c03` の `review-response.md` の「Common root cause」と、ChatGPT Use Strict の分析の §1）。
	  本人が todo `t-75j5` で「仕様で閉じる」を採用した（2026-12-12。`decisions` の8〜12）。
	- 実験の中の許可したコマンドは、宣言が版3のとき `CANONICAL_NOT_MIGRATED` と「SpecDock 0.4.2 を入れ直す」案内（`NOT_MIGRATED_RECOVERY`）を返す。
	  `57be69ae` の実装で、実験の中（宣言が版3）の `canonical status`・`workspace doctor`（`--raw` あり・なし）・`worktree list`・`worktree show` の
	  4つ全部で、警告 `CANONICAL_EXPERIMENT_CHECKOUT` と並んでこの案内が出ることを実測した（2026-12-12、仕様担当。一時のGitと一時の `HOME`・`XDG_*`、
	  失敗する `gh` の代役）。0.4.2 には実験の防御がないので、案内に従うと防御を失う（ChatGPTの分析の §6.1）。
	"""

includes: [
	"実験の印（`spec-dock/.agent/experiment.json`）による、checkoutの識別",
	"実験の中（実行したcheckout・明示した対象のどれかが実験）では、許可の一覧（`canonical status`・`workspace doctor`・`worktree list`・`worktree show`）以外のSpecDockのコマンドを拒むこと。状態を変えるコマンド（`work start/finish`、`scope`・`dependency`・`active`・`artifact`・`todo` の書込、`canonical link/sync/accept/restore/resume/remove`、`branch create/switch`、`worktree create/remove/bootstrap`、`installation`、`dashboard service install/uninstall` など）と、正本を読むコマンド（`active show`・`scope show`・`dashboard summary` など）の両方を含む",
	"`link_checkout`（`canonical link`）と `link_after_command`（`work start`・`worktree create` の後追い）が、実験のリンクを変えないこと",
	"書込の共通入口 `open_write_session` と、リンクの検査 `require_linked` が、実験の中で拒むこと（多重の防御）",
	"許可の一覧のコマンドが、実験の中で `spec-dock canonical link` を案内しないこと",
	"`worktree remove`・`worktree bootstrap` による実験のworktreeの保護",
	"配る文書（`canonical.md`）と導入する `spec-dock` skillへの、実験の拒否の説明の追記",
]

excludes: [
	"実験の作成・削除・一覧のコマンド、印を書くコマンド、印の完全な型の確定（`iss-00716`）",
	"sidecarの置き場の決定と、実験の中からsidecarの仕様をCLIで読む・検査する機能（`iss-00716`）",
	"三方向の比較と還元（`iss-00717`）",
	"`work start --dry-run` に後追いの効果（`canonical.link`・`active.link`・GitHubのラベル・担当者）を出す修正（別のIssue。`decisions` の2）",
	"正本のカタログへの直接の書込、`gh` によるGitHubの直接の操作、リンクの手での付け替えを止めること（CLIを通らないので、ハーネスの権限と統括の事後の確かめで扱う。`iss-00718`）",
	"`worktree list/show` の出力に実験の印を出すこと",
	"このrepositoryの `AGENTS.md`、Company OSの文書、global設定の変更",
	"Gitの内部の個々の異常（gitfileの中身、`core.worktree`、Gitの環境変数、無効なgitdir、入れ子のrepositoryなど）を1つずつ見分けて守ること。Gitが根を答えたときはその根を使い、答えられないときは、異常の種類によらず `F-06` で一律に fail closed にする",
	"UTF-8で表せないcheckoutのパス（Linuxで成立しうる）でも、拒否のJSONを正しい UTF-8 で出すこと。パスを含むすべての診断（基準 `a7d90989` の `inside_catalog_error` など）に共通の、描画の層の既存の制約で、別のIssueで扱う。この場合も拒否は副作用の前に起き、`effects` は起きない（`FQG-715-010`）",
	"変わった書き方の明示のパス（`存在しない/../実験`、`ファイル/../実験` など、字面のパスとOS・Pythonの解決が食い違いうるもの）が、PythonやOSの違いによらず同じ根に解決されること、そのときに許可の一覧のコマンドが成功すること。印を検出して拒むときは exit 3 の `CANONICAL_EXPERIMENT_CHECKOUT`、印を検出せず対象の解決そのものが失敗したときは、既存のエラーの扱い（`LOCAL_TARGET_NOT_FOUND` exit 4、`LOCAL_IO_FAILED` exit 5 など）に従い、どちらになるかは環境によってよい。印を検出しなかったときは、印のない環境の扱い（`R-06`）がそのまま適用され、値を解決できないときに `--project` をないものとして続く既存のリポジトリによらない処理（`dashboard` の `stop_on_schema_three` の「checkoutの外」としての続行、`todo settings` の利用者の層への切り替え）も、基準と同じく続く。どちらでも、実験のcheckoutの中身・リンク・印・宣言・選択の記録には触れず、実験の宣言を読まず、実験を通して正本のカタログ・GitHubを変えない（実行したのは実験でないcheckoutで、対象は解決されていない）。正しい書き方で実験を指したときの専用のエラー（`R-03`）と、印のない環境での従来の終了コード（`R-06`）は、この除外に含めない（`decisions` の8）",
]

requirements: {
	"R-01": {
		title: "checkoutの `spec-dock/.agent/experiment.json` の有無で、実験のworktreeを識別する"
		text: """
			checkoutの根の下の `spec-dock/.agent/experiment.json` が（リンクを含めて）存在すれば、そのcheckoutを実験とみなす。
			中身の正しさは識別に使わない（`F-01`）。中身がJSONのオブジェクトなら、文字列の値の `experiment_id`・`base`・`sidecar` だけを、
			拒否のエラーと `canonical status` に表示のため写す。それ以外のキーは読まない。
			写した値と、checkout・印のパスも、`R-04` の置き換えを受ける：`spec-dock canonical link` を含む文字列は `EXPERIMENT_RECOVERY` に置き換わって表示される（`R-04` を優先する。識別と拒否は変わらない）。印は `spec-dock/.agent/work-target/` に置かない。
			この Issue のコマンドは印を書かない（作るのは手運用の統括か、`iss-00716` のコマンド）。
			"""
		acceptance: [
			"印のあるworktreeで実行した、`R-03` の一覧のコマンドが、`CANONICAL_EXPERIMENT_CHECKOUT` で止まる",
			"印のないworktree・mainで実行した同じコマンドは、この Issue の前と同じ結果になる（`R-06`）",
			"中身が `{\"experiment_id\": \"exp-a\", \"base\": \"<40桁>\", \"sidecar\": \"/abs/path\"}` の印では、エラーの `details` に `marker`（印の絶対パス）・`marker_state: \"valid\"`・`experiment_id`・`base`・`sidecar` が出る",
			"印を置いても、同じworktreeの `spec-dock/.agent/work-target/` の選択の記録の読み取り（`WorkTargetStore.read`）は、印のないときと同じ結果を返す",
		]
	}
	"R-02": {
		title: "実験の中の `canonical link` と後追いの張り直しが、実験のリンクを変えない"
		text: """
			`link_checkout` は、張り直す対象のcheckout（`CatalogLayout.checkouts`。mainと実行したcheckout）のどれかが実験なら、
			観測・計画・書込のどれよりも前に `CANONICAL_EXPERIMENT_CHECKOUT`（exit 3）で止まる。`--dry-run` でも同じ。
			`link_after_command` は、対象のcheckoutの存在と宣言（版4）を確かめるより前に印を調べ、印があれば、`spec-dock canonical link` を含まない警告を返し、
			リンクの状態を `skipped` にする（宣言のない・古い実験でも同じ）。
			mainや別のworktreeで実行した `canonical link`、`worktree create`、`work start` は、今までどおり実験のリンクに触れない。
			"""
		acceptance: [
			"実験の中の `spec-dock canonical link --json`（`--dry-run` あり・なし）が `failed`、exit 3、`error.code` が `CANONICAL_EXPERIMENT_CHECKOUT`、`effects` が空で、実験の `spec-dock/initiatives` の `readlink`、`<common>/info/exclude`、カタログのworktree、state rootの登録簿が前後で同じ",
			"実験のcheckout（宣言が版4のものと、宣言のない・古いもの）を指して `link_after_command` を呼ぶと、`effects` が空、`link.state` が `skipped`、警告の番号が `CANONICAL_EXPERIMENT_CHECKOUT` で、警告の文と `next_step` に `spec-dock canonical link` が含まれない",
			"mainと別のworktreeで `canonical link` を実行し、`worktree create` で新しいworktreeを作り、別のworktreeで `work start` を実行しても、実験の `spec-dock/initiatives` の `readlink` が前後で同じ（回帰のテスト）",
		]
	}
	"R-03": {
		title: "実験の中では、許可の一覧以外のSpecDockのコマンドを、副作用と正本の読み取りの前に、専用のエラーで拒む"
		text: """
			「実験の中」とは、次のどれかのcheckoutに印があること：(1) 作業ディレクトリのGitの根、(2) `--project` で明示した根、
			(3) `installation init` の `path`・ほかの `installation` の `--target` で明示した根、(4) コマンドが確定した対象のGitの根
			（`resolve_context`・`resolve_git_context`・`installation_context` が `git rev-parse --show-toplevel` の答えから確定する根。`context.root` と同じ）。
			(1) を求める `git rev-parse --show-toplevel` が失敗したとき（Gitの外での実行、時間切れ、所有者の疑い、無効なgitdirなど、理由によらない）は、
			(1) の代わりに、作業ディレクトリと (2)(3) の値のそれぞれから `/` までのすべての祖先の印を調べ、どれかに印があれば、許可の一覧のコマンドも含めて拒む（`F-06`）。
			実験の中では、`help`・`completion`（CLIの入口が先に処理する）と、許可の一覧 `EXPERIMENT_ALLOWED_PATHS`
			（`canonical status`・`workspace doctor`・`worktree list`・`worktree show`）を除く、`cli/catalog.py` の `LEAF_PATHS` の
			すべてのコマンド（`--dry-run` を含む）を、`CANONICAL_EXPERIMENT_CHECKOUT`（exit 3、`status: failed`、`effects` は空）で拒む。
			許可の一覧のコマンドも、印が実行の対象の根（(2)〜(4)。明示がなければcwdのGitの根）にないとき、すなわち実験の中から `--project` で印のないcheckoutを指したときは、同じく拒む
			（実験の中から別のcheckout経由で正本を読ませないため）。
			また、入口（(1)〜(3)。明示の値は字面、明示がなければcwdのGitの根）で印が見えず、(4) の確定した根にだけ印があるとき（例：印のない main からの `--project <親>/<ファイル>/../<実験の名前>` が、その環境では実験の根に解決されたとき）は、
			許可の一覧のコマンドも、(4) の検査の位置（宣言の読み取りの前）で `CANONICAL_EXPERIMENT_CHECKOUT` で拒む。許可の一覧のコマンドが実験について進むのは、入口が印を見て、(4) の確定した根にも印があるときだけである（統括の決定、2026-12-13。`decisions` の13）。
			このとき明示した値は、展開して絶対にしたパスの**字面のまま** `F-01` の規則で印を調べ、印あり（`unreadable`・`unknown` を含む）と判定できなければ、
			物理パスの解決（`..` を畳む、symlinkの実体を求めるなど）で許可を補わず拒む。`~` の展開に失敗した明示の値も、実験の中では、対象を確かめられない値として拒む
			（印のない環境での扱いは `F-03`・`R-06` のとおり変えない）。
			(1)〜(3) の拒否は、`gh` の呼び出し（読み取りを含む）、構造のsnapshotの読み書き、Start lock・カタログのlockの取得、`resolve_context`、
			ファイル・Git・GitHubへの書込のどれよりも前に行う。
			(4) の検査は、コマンドが対象のGitの根を確定した**直後**に行う：`--project` が根と一致するかの検査、Gitの共通ディレクトリの解決、宣言の読み取り、
			残りのGitの情報（HEAD・ブランチ・識別）の読み取り、リポジトリによらない処理への切り替え（「checkoutの外」としての続行や利用者の層への切り替え）のどれよりも前。
			その後の処理のどの失敗（宣言がない・版3・JSONでない・読めない、共通ディレクトリの解決の失敗を含む）よりも、印による拒否を優先し、
			拒否を宣言の読み取りの失敗や、リポジトリによらない処理への切り替えの理由として扱わない。対象の宣言が古い・壊れているときも、印があれば専用のエラーになる。
			さらに、書込の共通入口 `open_write_session` は、`link` の値にかかわらず、`context.root` が実験なら同じエラーで止まる（多重の防御）。
			"""
		acceptance: [
			"実験の中で、`work start`・`work finish`・`scope close`・`scope reopen`・`scope edit`・`scope move`・`scope create issue`・`dependency add`・`dependency remove`・`active set`・`active clear`・`artifact create`・`todo add`・`branch create`・`canonical sync`・`installation update`・`dashboard service install`・`dashboard summary` を `--json` で実行すると、それぞれ exit 3、`error.code` が `CANONICAL_EXPERIMENT_CHECKOUT`、`effects` が空",
			"上の実行で、`gh` の代役の呼び出しの記録が空（読み取りの要求もない）。state root・`<common>`・カタログ・実験のworktreeの、ファイルの一覧と各ディレクトリの更新時刻が前後で同じ（lockのファイルを作って消すことも起きない）",
			"入口の拒否の単体テストで、`resolve_context`・`dispatch_repository_independent`・`StartLock`・`CatalogLock`・構造の取得のサービスを呼ばれたら失敗する代役に替えても、拒否が返る",
			"`open_write_session` を `link=False` と `link=True` で、実験のcheckoutの `ProjectContext` に呼ぶと、どちらも `CANONICAL_EXPERIMENT_CHECKOUT` を送出し、渡した `service_factory` は呼ばれない",
			"実験の中から `--project <mainの根>` で `scope close`・`canonical status`・`workspace doctor` を実行しても、mainから `--project <実験の根>` で `scope close` を実行しても止まる。mainから `canonical sync --registered --project <実験の根>` と、宣言のない（版の古い）実験の根を `--project` で指したコマンドも、同じエラーで止まる",
			"`LEAF_PATHS` から `help`・`completion`・`EXPERIMENT_ALLOWED_PATHS` を除いたすべての要素について、実験の中での実行（`--dry-run` を受け付けるコマンドは、付けた実行も。受け付けるかは既存の `accepts_common_option(path, \"--dry-run\")` で決める）が `CANONICAL_EXPERIMENT_CHECKOUT` で止まることを、一覧から生成したテストで確かめる",
			"`git rev-parse --show-toplevel` が失敗するとき（時間切れ、`dubious ownership` の exit 128、`not a git repository` の exit 128 を代役で起こす）、印のある根と作業ディレクトリの間に空の `.git` ディレクトリがあっても、`dashboard hide <名前>`・`dashboard service install`・`canonical status` が `CANONICAL_EXPERIMENT_CHECKOUT`（`details.checkout` が印のある根）で止まり、`dispatch_repository_independent`・`resolve_context` が呼ばれない。どの祖先にも印がなければ、この Issue の前と同じく処理が進む",
			"mainから、実験の根の下の既存のサブディレクトリを `--project` で指して（入口の字面の検査では印が見えない）`scope close iss-1`・`active show`・`todo settings`・`canonical check`・`dashboard service status` と、許可の一覧の `canonical status`・`workspace doctor`（`--raw` あり・なし）を実行すると、exit 3 の `CANONICAL_EXPERIMENT_CHECKOUT`（`details.checkout` が実験の根）で止まる。宣言を読む関数（`read_workspace_declaration`・`require_migrated`・`declares_schema_4`）を、呼ばれたら即座に失敗する代役に替えても同じで、その代役と `git rev-parse --git-common-dir` は呼ばれない",
			"同じ配置で、`git rev-parse --git-common-dir` だけが失敗する（代役）とき、`scope close iss-1`・`dashboard service install` が exit 3 の `CANONICAL_EXPERIMENT_CHECKOUT` で止まり、`dashboard` が「checkoutの外」として続行しない（サービスの定義のファイルが作られない）",
			"実験の中で、許可の一覧の `canonical status --json` に `--project <実験の根>`（正しい書き方）を付けると exit 0。`--project <実験の根の親>/<ファイル>/../<実験の根の名前>`・`--project <実験の根の親>/<存在しない名前>/../<実験の根の名前>`・`--project '~<存在しない利用者>/x'` を付けると、Pythonの版（3.10〜3.13）によらず exit 3 の `CANONICAL_EXPERIMENT_CHECKOUT` で、`Path.resolve` を入口で呼ばない",
		]
	}
	"R-04": {
		title: "実験の中で許可したコマンドは、`canonical link` を案内せず、実験であることと統括に返すことを示す。拒否のエラーも同じ"
		text: """
			実験の中では、`dispatch` を通るどのコマンドの出力（`error`・`warnings`・`recovery`・`data` の中の文字列）にも `spec-dock canonical link` を含めない。
			代わりに、印のパスと、統括に返す手順（`EXPERIMENT_RECOVERY`）を示す。
			`help`・`completion` は対象外とする：CLIの入口が `dispatch` より前に、checkoutを読まずに静的な参照の文（各コマンドの一般の復旧の説明を含む）を返すもので、
			実験かどうかで変えない。実験の中での読み方は `R-07` の文書が説明する。
			許可したコマンドを実験の中で実行したとき（`workspace doctor --raw` の早い戻りを含む）は、
			`dispatch` が、入口で見つけた印から警告 `CANONICAL_EXPERIMENT_CHECKOUT` を `warnings` に足す（`warnings` に同じ番号が既にあれば足さない）。
			実行元だけが実験で `--project` が印のないcheckoutを指すときは、`R-03` で拒む。
			- `canonical status`：今までどおり `succeeded`・exit 0 で全項目を返す。`link` の項目に `experiment`（印の情報）を足し、
			  警告 `CANONICAL_EXPERIMENT_CHECKOUT` を出す。
			- `workspace doctor`（`--raw` を含む）：警告に `CANONICAL_EXPERIMENT_CHECKOUT` を出す（宣言が版4で `resolve_context` が受理する実験では、`require_linked` の失敗による同じ番号の所見も `findings` に出る。宣言のない・古い・壊れた実験では `resolve_context` で止まるので、`findings` は求めない）。
			- `worktree list`・`worktree show`：今の出力のまま（案内を含む文字列があれば置き換える）。
			- 許可した4つのコマンドの結果と、`CANONICAL_EXPERIMENT_CHECKOUT` の拒否の結果は、描画の直前に一度、`spec-dock canonical link` を含む文字列を置き換える（`D-07`）。
			  印から写した値とパスも置き換えの対象で、この規則は `R-01` の表示より優先する。
			- `active show`・`work finish`・`scope show` などは `R-03` で止まり、案内は `EXPERIMENT_RECOVERY` だけ。
			- 実験と分かった後（入口が印を見て、`R-03` の (4) で確定した根にも印があり、許可したコマンドが進んだ後）の許可したコマンドの出力では、
			  成功・失敗によらず、**復旧の案内は `EXPERIMENT_RECOVERY` だけ**にする（不変条件）。すなわち、結果（`error`・`warnings`・`recovery`・`data`）の中で
			  キーまたはフィールドの名前が `next_step` の値（`None` を除く。各項目・所見・警告・`error` の `details` の中を含む）は、すべて `EXPERIMENT_RECOVERY` にし、
			  `details` に `next_step` を持つ診断（`error`・警告・所見）の本文が `"; next: "` とその `next_step` の値（置き換えの前の値）で**終わる**とき（`problem()` などが作る形）は、その末尾を `"; next: "` と `EXPERIMENT_RECOVERY` にし、
			  それ以外の文字列（パス、印から写した値、その形で終わらない本文）は、`"; next: "` を含んでいても変えない（実験のパスが `"; next: "` を含んでも、印とcheckoutの絶対パスを返す）、
			  `recovery` があれば `instructions` を `EXPERIMENT_RECOVERY` の1つだけにし、`error` のある結果で `recovery` がなければ、そのように作る。
			  診断の情報（`status`・終了コード・`error` と警告・所見の番号、上の末尾より前の本文、`next_step` 以外の値。例：宣言が版3の `CANONICAL_NOT_MIGRATED`・exit 3）は残す。
			  例：宣言が版3の実験の中の許可のコマンドは、`CANONICAL_NOT_MIGRATED` のまま、`NOT_MIGRATED_RECOVERY`（SpecDock 0.4.2 を入れ直す）を案内しない。
			  警告 `CANONICAL_EXPERIMENT_CHECKOUT` は上と同じく足す。印のないときは何も変えない（`R-06`）。
			- 実験の中では、`canonical status`・`workspace doctor` が使う状態の項目のうち、道具の設定の項目（`tools`）と、カタログへの読み書きの可否の項目（`access`）を判定しない。
			  どちらも案内を本文や値（Codex の `writable_roots` の1行、Claude Code の `permissions.additionalDirectories`、Antigravity の設定、「Codex の設定に1行を足す」「カタログの権限を確かめる」）に埋め、
			  実験の中から正本のカタログへの読み書きの権限を広げるよう促す。正本への直接の書込はハーネスの権限で止める前提（`iss-00718`、`background` の本人の採用済みの決定の3）なので、
			  これは危険な案内である。2つの項目は `status: "skipped"`・`next_step: EXPERIMENT_RECOVERY` になり、`CANONICAL_TOOL_SETTING_MISSING`・`CANONICAL_TOOL_SETTING_UNKNOWN`・`OS_ACCESS_DENIED`（`access` の項目の）の警告は出ない。
			"""
		acceptance: [
			"実験の中（リンクが `wrong_link`・`absent`・`correct` の3通り）で `canonical status --json`（`--structure` あり・なし）が exit 0、`data.link.experiment.marker` が印の絶対パス、警告に `CANONICAL_EXPERIMENT_CHECKOUT` があり、出力の全文に `spec-dock canonical link` が現れない",
			"実験の中（同じ3通り）で `active show --json`・`scope show <ID> --json`・`work finish <ID> --yes --json` が exit 3、`error.code` が `CANONICAL_EXPERIMENT_CHECKOUT`、`recovery.instructions` が `EXPERIMENT_RECOVERY` だけで、出力の全文に `spec-dock canonical link` が現れない",
			"実験の中で `workspace doctor --json`（`--raw` あり・なし）の `warnings` に `CANONICAL_EXPERIMENT_CHECKOUT` があり、宣言が版4で `resolve_context` が受理する実験での `--raw` なしでは `findings` にも同じ番号があり、出力の全文に `spec-dock canonical link` が現れない。同じことを、`--json` のない文字の出力でも確かめる",
			"実験の中で `worktree list --json`・`worktree show <実験の根> --json` が exit 0、警告に `CANONICAL_EXPERIMENT_CHECKOUT` があり、出力の全文に `spec-dock canonical link` が現れない",
			"宣言のない実験の中で `workspace doctor --raw --json` を実行すると、`warnings` に `CANONICAL_EXPERIMENT_CHECKOUT`（`details.marker` が入口で見つけた印）があり、出力の全文に `spec-dock canonical link` が現れない。実験の中から `--project <印のないmainの根>` を付けた `canonical status`・`workspace doctor` は、exit 3 の `CANONICAL_EXPERIMENT_CHECKOUT` で拒まれ、`gh` の代役の呼び出しの記録が空",
			"許可した4つのコマンドを実験の中で実行した前後で、カタログの作業ツリー（`git status --porcelain` と `HEAD`）、`gh` の代役の変更の要求の記録、`work-target/`・`spec-dock/active`、実験と main のリンクが同じ（state rootの構造のsnapshotの読み取りのcacheの更新は許す）",
			"宣言が版4・版3・なしの3通りの実験の中で、許可の4つのコマンド（`canonical status`（`--structure` あり・なし）、`workspace doctor`（`--raw` あり・なし）、`worktree list`、`worktree show <実験の根>`）を `--json` で実行し、出力のJSONを再帰的にたどると、名前が `next_step` の値はすべて `null` か `EXPERIMENT_RECOVERY`、`recovery` があれば `instructions` は `[EXPERIMENT_RECOVERY]`、`details.next_step` を持つ診断の本文は、`\"; next: \"` を含むなら `\"; next: \"` と `EXPERIMENT_RECOVERY` で終わる（実験のパスが `\"; next: \"` を含まない配置で）。実験のcheckoutのパスが `\"; next: \"` を含む配置（例 `<一時>/trial; next: archive`）では、`canonical status --json` の `data.link.experiment.marker`・警告 `CANONICAL_EXPERIMENT_CHECKOUT` の `details.checkout`・`details.marker` と、`scope close iss-1 --json` の拒否の `error.details.checkout`・`error.details.marker` が実際の絶対パスのままで、警告の本文が `<実際の根> is an experiment worktree; next: ` と `EXPERIMENT_RECOVERY` をつないだ文字列になる。宣言が版3では `error.code` が `CANONICAL_NOT_MIGRATED`・exit 3（この Issue の前と同じ診断）で、`--json` の出力と文字の出力の全文に `reinstall SpecDock 0.4.2` と `spec-dock canonical link` が現れない",
			"Codex のサンドボックス（環境変数 `CODEX_SANDBOX` の有無による既存の判定）で正本のカタログに書き込めず、Claude Code の設定にもカタログがない環境で、印のある linked worktree の `canonical status --json` の `data.link.experiment`・`data.tools`・`data.access` と、`workspace doctor --json` の `data.canonical.link.experiment`・`data.canonical.tools`・`data.canonical.access` について、印の情報があり、`tools`・`access` の `status` が `skipped`・`next_step` が `EXPERIMENT_RECOVERY` で、`CANONICAL_TOOL_SETTING_MISSING`・`CANONICAL_TOOL_SETTING_UNKNOWN`・`OS_ACCESS_DENIED` の警告がなく、出力の全文に `writable_roots`・`additionalDirectories`・`Codex configuration`・`Check the permissions of` が現れない。印のない同じ環境では、今までどおりこれらの案内が出る",
			"印のない checkout で宣言が版3のとき、同じ4つのコマンドの出力（`recovery` の `NOT_MIGRATED_RECOVERY` を含む）は、この Issue の前と同じ。印のない checkout での `canonical status --json` の各項目の `next_step` も、この Issue の前と同じ（`R-06`）",
		]
	}
	"R-05": {
		title: "`worktree remove`・`worktree bootstrap` が、実験のworktreeを通常の手順で消さない・書き換えない"
		text: """
			実験でないcheckoutから実行し、対象のworktreeに印があれば、`--yes`・`--discard-ignored`・`--unlock`・`--dry-run` の有無にかかわらず、
			`CANONICAL_EXPERIMENT_PROTECTED`（exit 3）で止まり、ディレクトリ・ブランチ・印・リンクを変えない。
			実行したcheckoutも実験のとき（実験の中から別の実験を対象にしたときを含む）は、入口の `R-03` が先に効き、`CANONICAL_EXPERIMENT_CHECKOUT` になる。
			対象の印の検査は、既存の対象の解決（`_refuse_catalog` が使う `resolve_native_target` の結果）を使い、Gitの呼び出しを増やさない。
			実験のworktreeの片付けは、統括の手運用（`iss-00719`）か、`iss-00716` のコマンドで行う。
			"""
		acceptance: [
			"mainから `worktree remove <実験の絶対パス> --yes --discard-ignored --json` を実行すると exit 3、`error.code` が `CANONICAL_EXPERIMENT_PROTECTED`、`effects` が空で、ディレクトリ・ブランチ・印・`git worktree list` が前後で同じ",
			"mainから `worktree bootstrap <実験の絶対パス> --yes --json` を実行すると、同じエラーで止まり、対象のworktreeの中身が変わらない",
			"実験の中から別の実験を対象に `worktree remove --yes` を実行すると、exit 3、`CANONICAL_EXPERIMENT_CHECKOUT`（`R-03` が優先）",
			"印のないworktreeの `worktree remove`・`worktree bootstrap` は、今までどおり動く（既存のテスト）",
		]
	}
	"R-06": {
		title: "実験がない限り、コマンドの動作と出力を変えない"
		text: """
			印のないcheckoutでは、どのコマンドも、この Issue の前と同じ結果・JSON（キーの追加もない）・副作用を返す。
			新しいキー（`link.experiment`）とエラー・警告の番号は、実験のときにだけ現れる。
			例外は、`R-07` で配る文書とskillの中身が変わることだけである。これは配る資産の版の違いとして、今までの資産の更新と同じく
			`installation show` の分類（導入済みの古い資産が `current` でなくなる）と `installation update` に現れる。
			印の検査で増える処理は、コマンドごとに、印のパスの `lstat` 数回と `git rev-parse --show-toplevel` 1回に限る。
			その調べが失敗したとき（Gitの外での実行を含む）だけ、作業ディレクトリと明示した値のパスの解決と、祖先ごとの印のパスの `lstat` 1回が加わる（`F-06`）。
			印の検査のために、既存の処理が解決する対象のパスを再解決しない：`R-03` の (4) は、既存の処理が確定したGitの根をそのまま使い、加えるのは印のパスの `lstat` だけである。
			Gitの呼び出しの回数・引数・順序、宣言の読み取りの失敗の扱い（`todo settings` の利用者の層への切り替え、`dashboard` の「checkoutの外」としての続行、
			`CANONICAL_NOT_MIGRATED`・`PRECONDITION_FAILED`・`LOCAL_IO_FAILED` などの番号と終了コード）を、印のない環境では変えない。
			"""
		acceptance: [
			"`uv run --python 3.12 pytest` の全テストと `make lint` が通る（配る資産の変更に伴う inventory と資産の期待値の更新を除き、基準 `a7d90989` にある既存のテストの期待値を変えない。この Issue のブランチで足したテストは、仕様の変更に合わせて変えてよい）",
			"印のない環境で、`scope list`・`canonical status`・`todo settings` の `git` の呼び出しの列（引数と順序）と `Path.resolve` の呼び出しの回数が、基準 `a7d90989` と同じ（入口の `git rev-parse --show-toplevel` の1回を除く）",
			"印のない環境で、宣言がない・版3・読めない（`spec-dock/workspace.json` のファイルだけ読む権限を外す。`spec-dock/` と `.agent/` は探索できる）checkoutを指した `todo settings`・`dashboard service status`・`scope close iss-1` の `status`・終了コード・`error.code`・`recovery` が、基準 `a7d90989` と同じ",
			"印のないworktreeとmainでの `canonical status --json` と `workspace doctor --json` の `data` のキーの集合が、この Issue の前と同じ（キーを固定するテスト）",
			"印のない環境で、`~` の展開に失敗する値を渡した `canonical sync --registered --project '~<存在しない利用者>/x'` が、この Issue の前と同じく `dispatch_repository_independent` に進む",
		]
	}
	"R-07": {
		title: "配る文書と `spec-dock` skillが、実験の拒否の意味と、`canonical link` で直さないことを説明する"
		text: """
			`src/spec_dock/assets/spec_dock/docs/canonical.md` と `src/spec_dock/assets/install_root/.agents/skills/spec-dock/SKILL.md` に、
			`CANONICAL_EXPERIMENT_CHECKOUT`・`CANONICAL_EXPERIMENT_PROTECTED` を受けたら、リンクを直さず、SpecDockの書込を試さず、
			実験の統括に返すことを書く。印の場所と、印の最小の中身（`R-01`）、`help` の一般の復旧の文（`canonical link` を含むもの）に実験の中では従わないことも書く。skillを変えたら `static-inventory.json` の該当の項目を更新する。
			"""
		acceptance: [
			"2つの文書に、2つのエラーの番号と「統括に返す」手順と印のパスがあり、`static-inventory.json` の検査のテスト（`tests/unit/infra/` の既存のもの）が通る",
		]
	}
}

failures: {
	"F-01": {
		title: "印の有無を確かめられない・印が読めない・JSONでない・ディレクトリ・壊れたリンクのときも、実験とみなす（fail closed）"
		text: "印のパスに `os.lstat` をかけ、`FileNotFoundError`・`NotADirectoryError` のときだけ印なしとする。それ以外の `OSError`（`spec-dock/` や `.agent/` の探索の権限がないなど）は印ありで `marker_state: \"unknown\"`。中身を読めないとき（権限・大きさ・形式）は `marker_state: \"unreadable\"`。どちらも `experiment_id`・`base`・`sidecar` を出さない。"
		impact:   "中身の誤りで実験を普通のworktreeと誤認すると、`R-02`・`R-03` の防御が外れ、正本とGitHubへ漏れる"
		recovery: "利用者（統括）が、エラーの `details.marker` のパスを確かめ、実験でなければその1つのファイルを手で消す。実験なら印を直す"
	}
	"F-02": {
		title: "mainのcheckoutに印があるときは、mainも実験とみなし、どのcheckoutからの `canonical link` もmainのリンクを張り直さない"
		text: "`CatalogLayout.checkouts` はmainを含むので、`link_checkout` はmainの印も調べる。mainで実行したコマンドも `R-03` で止まる。"
		impact:   "誤ってmainに印を置くと、mainでのSpecDockのコマンド（許可の一覧を除く）と、どのcheckoutからの `canonical link`・後追いの張り直しが止まる。印のない別のworktreeでの書込のコマンドは、そのworktreeのリンクが正しい限り続けられ、正本とGitHubを通常どおり変える（印の置き違いが、正本を守る手段にはならない）"
		recovery: "エラーの `details.checkout` がmainであることを見て、統括が印を消す"
	}
	"F-03": {
		title: "実行したcheckoutとコマンドの対象のcheckoutが違うときは、どちらかが実験なら拒む"
		text: "作業ディレクトリのGitの根、`--project` の値、`installation` の `path`・`--target` の値、解決した `context.root` のすべてを調べる。明示した値は、`resolve_context` より前に、その値のパスの印で調べる（宣言の古い対象でも専用のエラーにするため）。実行元が実験で、明示した対象に印がなければ、許可の一覧のコマンドも拒む。作業ディレクトリのGitの根を調べられないとき（Gitの外を含む）は、`F-06` に従う。`~` の展開に失敗する明示の値（存在しない利用者の `~name/...`）は、どのcheckoutも指さないので印の検査（`F-06` の祖先の検査を含む）から外し、印がどこにもなければ、その値の扱いはこの Issue の前と同じ処理に任せる（`R-06`）。ただし、ほかの調べ（cwdのGitの根、ほかの明示の値、`F-06` の祖先）で印が見つかったとき（実験の中）は、その値を、対象を確かめられない値として、許可の一覧のコマンドも拒む（`R-03`）。許可の一覧のコマンドの対象の印は明示の値の字面で調べ、物理パスの解決で許可を補わない。明示の値の字面とGitの答えの根が違うときは、`R-03` の (4) が確定した根で調べる。"
		impact:   "`--project` で印の検査を迂回できると、実験の中の誤操作が正本を変える"
		recovery: "拒否されたら、統括が普通のcheckoutから対象を明示して実行する"
	}
	"F-04": {
		title: "拒否は副作用の前に起き、拒否の後に何も書かない"
		text: "入口の拒否は `gh` の呼び出し（読み取りを含む）、構造のsnapshotの読み書き、Start lock、カタログのlock、`resolve_context`、state rootへの書込より前。確定した根での拒否（`R-03` の (4)）は、Gitの共通ディレクトリの解決と宣言の読み取りより前（それより後の処理は、どれも呼ばれない）。`open_write_session` の検査は、構造のsnapshotの読み込みより前。"
		impact:   "拒否の前に一部が書かれると、`partial` の状態から人が回復しなければならない"
		recovery: "拒否の結果は `effects` が空で、回復は要らない。テストが、呼ばれたら失敗する代役と、前後のファイルの一覧・更新時刻の一致で確かめる"
	}
	"F-05": {
		title: "印の検査が入口とコマンドの途中の間で変わる競合は、`open_write_session`・`link_checkout`・`require_linked` での再検査で狭め、残りは許容する"
		text: "入口の検査の後に統括が印を置いたとき、その後の `open_write_session`・`link_checkout`・`require_linked` が止める。それより後（書込の最中）に置かれた印は見ない。"
		impact:   "実験を作る操作と、同じworktreeでの書込のコマンドが重なると、その1回の書込は通りうる"
		recovery: "実験の作成は、統括がそのworktreeでSpecDockのコマンドが動いていないときに行う（手運用の手順。`iss-00719`）"
	}
	"F-06": {
		title: "作業ディレクトリのGitの根を調べられないときは、すべての祖先の印を調べ、どれかに印があれば止める（fail closed）"
		text: """
			`git rev-parse --show-toplevel` の失敗（終了コードとstderrによらない。Gitの外の `not a git repository`、時間切れ、所有者の疑い、無効なgitdirを含む）では、
			根を推測しない（`.git` の有無や中身から根を選ばない）。代わりに、作業ディレクトリと明示した値（`--project`、`installation` の `path`・`--target`）の
			それぞれについて、そのパス自身から `/` までのすべての祖先の印を `F-01` の規則で調べる（`unreadable`・`unknown` も印あり）。
			どれかに印があれば、許可の一覧のコマンドも含めて、`CANONICAL_EXPERIMENT_CHECKOUT` で、`R-03` と同じ位置（副作用と正本の読み取りの前）で止まる。
			どこにも印がなければ、この Issue の前と同じ処理に進む（`R-06`）。
			Gitの内部の異常で根が取り違えられる場合は、Gitが根を答えられない限り、すべてこの経路で扱い、異常の種類ごとの判定を作らない。
			"""
		impact:   "失敗の経路で近くの `.git` を根とみなすと、Gitが飛ばす無効な（空の）`.git` が本当の根の印を隠し、`dashboard hide` などのリポジトリによらない書込が実験の中から進む（`FQG-715-001`）。この規則では、実験の中で一時的な時間切れが起きる間、許可の一覧のコマンドも止まる"
		recovery: "エラーの `details.checkout` と `details.marker` を見る。実験の中なら統括に返す。実験でなければ、Gitの失敗の原因（時間切れ、所有者の設定）を直して再実行するか、誤った印を消す"
	}
}

constraints: [
	"Python 3.10以上。層の構成（`cli`・`commands`・`application`・`domain`・`infra`・`presentation`）に従い、新しい判定を既存のコマンドの関数に埋め込まない",
	"新しいsubcommandとオプションを足さない。`LEAF_PATHS`・`MUTATING_LEAF_PATHS` の中身を変えない",
	"JSONの `schema_version`（`specdock.cli/v2`）を変えない。新しいキーとエラーの番号は、実験のときにだけ現れる",
	"印の読み取りは、印の場所の外のファイルを読まず、印を書き換えない。秘密を読まない",
	"テストは一時のGitと一時の `HOME`・`XDG_STATE_HOME`・`XDG_CONFIG_HOME`、テストの `gh` の代役で行い、本物のGitHubとstate rootに触れない",
	"`iss-00716` が印の完全な型を決めるときに、ここで読むキー（`experiment_id`・`base`・`sidecar`、いずれも文字列）と、「存在すれば実験」という意味を保つ",
]

decisions: [
	"1. 印は `spec-dock/.agent/experiment.json` に置く。`.agent/` は配る `.gitignore` で無視され、`work-target/` は `target-<32桁>.json` 以外を無効とする（`infra/work_target_store.py`）ので、その外の直下に置く。識別は存在だけで決め、中身は表示だけに使う。印の完全な型と、印を書くコマンドは `iss-00716` に任せる（`iss-00718` の推奨と、統括の依頼書「`iss-00716` と食い違わない最小」。2026-12-12、仕様担当が決定）",
	"2. `work start --dry-run` に後追いの効果を出す修正は、この Issue に入れず、別のIssueにする。理由：(a) 実験の中では `work start` 自体を `R-03` で拒むので、この Issue の漏れ止めには要らない。(b) dry-runの出力は普通のworktreeでも変わり、`R-06`（実験がない限り変えない）と食い違う。(c) `link_after_command(dry_run=True)` と、選択・GitHubの予定の効果を足す設計が別に要る。統括に別のIssueの作成を頼む（2026-12-12、仕様担当が判断。統括の依頼書が設計での判断を許した）",
	"3. 実験の中で拒むコマンドの集合は、許可の一覧 `EXPERIMENT_ALLOWED_PATHS`（`canonical status`・`workspace doctor`・`worktree list`・`worktree show`）以外の全部とする（許可の一覧の方式）。`iss-00718` の禁止の一覧を含み、`MUTATING_LEAF_PATHS` にない状態を変えるコマンド（`dashboard service install/uninstall`、`dashboard hide/show`）と、正本を読むコマンド（`active show`・`scope show`・`dashboard summary` など。失敗を握りつぶして登録簿の正本を読む経路を含む）も止める。新しいコマンドは、許可の一覧に足さない限り拒否の対象になる（fail closed）。許可の4つは、正本のカタログ・GitHub・選択の記録・リンク・worktreeを変えず、実験の状態を調べるのに要るもの（統括の事前・事後の確かめを含む）。ただし、今の実装どおり、state rootのGitHubの構造のsnapshot（GitHubの読み取りのcache）を更新しうる。これはGitHubの読み取りの写しで、実験の内容を含まず、どのcheckoutからの読み取りでも起きるので許す。`help`・`completion` はCLIの入口が先に処理し、対象外（2026-12-12、仕様担当。仕様レビューの1回目の指摘で、書込の一覧の方式から改めた）",
	"4. リンクを要する読み取り（`require_linked`）も、実験の中ではリンクが正しくても拒む（入口の拒否に加えた多重の防御）。実験の中から正本を読めると、実験の仕様と取り違える（`iss-00718` の「読むときも、実験の仕様と取り違えない」）。sidecarの仕様をCLIで読む機能は `iss-00716`",
	"5. エラーの番号は2つ：`CANONICAL_EXPERIMENT_CHECKOUT`（実験の中での拒否と、`canonical status` の警告）と `CANONICAL_EXPERIMENT_PROTECTED`（`worktree remove/bootstrap` の対象が実験）。どちらもexit 3（`CANONICAL_NOT_LINKED`・`CANONICAL_CATALOG_PROTECTED` と同じ前提条件の失敗）",
	"6. 案内の文（`EXPERIMENT_RECOVERY`）は、`spec-dock canonical link` の文字列を含めない（禁止を書くときも、コマンドの名前を出さない）。エージェントが文字列で検索して実行することを避ける",
	"7. 作業ディレクトリのGitの根の調べが失敗したときは、根を推測せず、作業ディレクトリと明示した値の全祖先の印を調べ、どれかに印があれば止める（`F-06`）。最終品質ゲート `iss-00715-c01` の `FQG-715-001`（attempt 1 の「`.git` のある最も近い祖先を根とする」代替は、Gitが飛ばす無効なgitdirで本当の根の印を見落とす）を受けた、統括の方針（2026-12-12、統括の依頼書「Phase A の見直し」）。Gitの内部の個々の異常は列挙して守らない",
	"8. 範囲の外にするのは狭く：変わった書き方の明示のパスが、PythonやOSの違いによらず同じ根に解決されること・そのときに診断のコマンドが成功することの保証だけを外す（`excludes`）。印を検出して拒むときは exit 3、印を検出せず対象の解決そのものが失敗したときは既存のエラーの扱いに従う。正しい書き方で実験を指したときの専用のエラーと、印のない環境の従来の終了コードの約束は保つ（本人、todo `t-75j5`「仕様で閉じる」、2026-12-12。統括の依頼書「Phase A の見直し2」で伝達。ChatGPT Use Strict の分析 §4.1・§4.2 を照合して採用）",
	"9. `iss-00715-c03` で足した物理的な比較での許可（`_marked_target` の `resolve(strict=False)`、`FQG-715-C03-02` の是正）をやめる。実験の中の許可の一覧のコマンドの明示の値は字面のまま印を調べ、`F-01` で印ありと判定できなければ拒む。`~` の展開に失敗した値も、実験の中では拒む。印のない環境の従来の動作は保つ（本人、todo `t-75j5`、2026-12-12）",
	"10. 構造：対象のGitの根を確定した直後に印を確かめる（`R-03` の (4)、`D-03`）。`resolve_context` を「対象のGitの根を確定する」と「共通ディレクトリ・宣言・残りのGitの情報を読む」に分け、その間で共通の判定を行う。拒否の例外を、宣言の読み取りの失敗やリポジトリによらない処理への代替として扱わない。印のない環境の処理の順序とGitの呼び出しの回数は保つ（既存の `resolve_git_context` をそのまま前に移さない）。これで `_recheck_unresolved`・`find_resolved_experiment`・`todo settings` の個別のやり直し・`_marked_target` の物理解決を取り除き、`open_write_session`・`require_linked`・`link_checkout` の多重の防御（`F-05`）は残す（本人、todo `t-75j5`、2026-12-12。ChatGPTの §4.3）",
	"11. 実験と分かった後に後続の処理が失敗したときは、診断の情報を残し、復旧の案内を `EXPERIMENT_RECOVERY` に置き換える（`R-04`）。spec-review の round 9 の後、統括が、成功の結果を含めて許可したコマンドの出力のすべての `next_step`・`recovery.instructions` を `EXPERIMENT_RECOVERY` だけにする不変条件と、実験の中で `tools`・`access` の項目を判定しないことを承認した（2026-12-12、Orcaのメール msg_c0ddcfa6792b。本人の方針「実験の中では安全側の案内だけを出す」の範囲内との判断）。経路の実在は、`57be69ae` の実装で、宣言が版3の実験の中の許可の4つのコマンドが `NOT_MIGRATED_RECOVERY`（SpecDock 0.4.2 を入れ直す）を案内することで確かめた（`background`。本人、todo `t-75j5`、2026-12-12。ChatGPTの §6.1）",
	"12. 最終品質ゲートは、指摘を3つに分けて扱う：(a) 保護の突破（実験のリンクの変更、GitHub・正本・選択の記録への書込、正本の読み取り）と危険な案内（実験の中でリンクの修復、保護のない版への入れ替え、保護の迂回を促す）は必ず直す。(b) 明示の約束（要件・受入条件・失敗の条件・`R-06` の制約）への違反は、直すか、本人の承認で仕様を変える。(c) 範囲の外（`excludes`）の挙動は、安全（副作用と正本の読み取りがないこと）を確かめて記録し、直さない。レビュアーの付けた重さ（P1など）だけで (a)〜(c) を決めない（本人、todo `t-75j5`、2026-12-12。ChatGPTの §5.1。`plan.cue` の `gates.final_quality_gate.triage`）",
	"13. 入口で印が見えず、確定した根にだけ印があるときは、許可の一覧のコマンドも宣言を読む前に拒む（`R-03`、`D-11` の `check_root`）。実装の担当が、印のない main からの `canonical status --project <親>/<ファイル>/../<実験の名前>` で、確定した根が実験になる環境では、合格版の `check_root` が許可のコマンドの宣言の読み取りを進め、T-22 (c) と `excludes` の安全の条件（宣言を読まずに拒むか、解決の失敗だけ）と食い違うことを見つけた。統括が T-22 (c) を守る側で決めた（2026-12-13、統括の依頼 task_b0cc665dac7e）。実験の中からの正しい書き方（入口が印を見る）と、mainからの正しい書き方の `--project <実験の根>`（入口が字面で印を見る）の許可のコマンドは、今までどおり進む",
]

questions: [
	"`work start --dry-run` の後追いの効果の修正（`decisions` の2）を、別のIssueとして統括が作るか。持ち主：統括（Company OS・spec-dockの `init-00713`）",
]
