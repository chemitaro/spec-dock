package spec

goals: ["一つの受付で、今回使う root の観測と既存の結果を一度だけ合流させる。変更を判別する表は iss-00766 も使える形にする。"]
current: """
	936abe701cc6e0ad4ca4cea5398ddf5f1d2004ca。src/spec_dock/__init__.py はインストール済み spec-dock の metadata を読み、未取得なら 0.0.0+unknown。cli.py がこの __version__ を runtime/cli/options.py に渡し、版・ヘルプ・補完は業務処理より先に完結する。以下の相対パスは src/spec_dock/runtime/ 起点。
	iss-00764 の application/direct_installation.py は show で版印の観測と全資産分類を返す。infra/static_assets.py は assets/static-inventory.json の現行・過去の SHA-256 により current / known-old を識別する。提供側の版印は 0.9.17、0.9.16 と LF のバイト列は既知旧版。application/direct_static_update.py の逆更新防止・保全・公開順はこの Issue では変えない。
	commands/runtime_dispatch.py の dispatch は先行経路を試し、通常経路は resolve_context 後に dispatch_canonical を呼ぶ。例外の変換後も内側の render を通る。todo settings は先行処理の中でだけ ProjectContext を得る。
	"""
target: "引数の解釈は既存ハンドラに任せる。入口と確定した経路で分類し、通常閲覧と解決済み設定だけに iss-00764 の観測を適用する。"
design: {
	"D-01": {
		title: "実際に応答する経路を分類する（親 D-02・03）"
		satisfies: ["R-01","R-02","R-04","R-05","F-02","F-04","F-05"]
		text: """
			commands 層で (経路, command_path) から方針を一意に引ける内部表を持つ。通常の閲覧 / 変更、独立、コミット、設定、導入・調査・更新・撤去、早期診断、ユーティリティを区別する。既存の表や集合を利用し、未登録の名前を暗黙に閲覧扱いしない。分類は版通知のためだけに使い、引数受付・実行・例外処理は置き換えない。
			基点の cli/catalog.py は LEAF_PATHS 84件。commands/canonical_dispatch.py の通常68、先行16、重複6、ほかに installation 4、help と completion 2。次の表の / は同じ先頭語の選択肢。追加なしは今回の版観測・通知がない意味で、既存の出力・拒否は残る。

			| 経路 | leaf・条件 | 方針 |
			|---|---|---|
			| 受付前 | help、completion、別形式の -h / --help / -V / --version、構文エラー | 追加なし |
			| 先行 | canonical check | D-06 のみ |
			| 先行 | pr link / gate、canonical unregister、dashboard list / serve / service install / service status / service uninstall | 独立。追加なし |
			| 先行 | canonical sync --registered（--loop と --detach の許可形を含む） | 独立。追加なし。単独は通常の変更 |
			| 先行 | dashboard summary / hide / show で repository が真 | 独立。追加なし。省略時は通常閲覧 |
			| 先行 | todo list の --all-repositories または --repository、todo show の id に / がある場合（不正参照も含む） | 独立。追加なし。それ以外は通常閲覧 |
			| 先行 | todo settings | D-02 の内部解決成功時だけ閲覧 |
			| installation | init / show / update / uninstall | 追加なし。show と update は A のまま。uninstall は後続の変更停止対象 |
			| 早期診断 | workspace doctor --raw で require_migrated 通過後 declares_schema_4 が偽 | diagnose_raw_workspace のまま。真なら通常経路へ |
			| 通常閲覧27 | scope list / show / check / render、active show、branch show、dependency list / check、artifact list / show、experiment list / show / compare / diff / history、worktree list / show、workspace sync / validate / doctor、canonical status、dashboard summary / hide / show、todo list / show / check | D-02〜04 |
			| 通常変更41 | 通常表と MUTATING_LEAF_PATHS の積集合 | B では追加なし。C にこの区分を渡す |

			通常変更の内訳は scope create・import github 各3種と edit / move / close / reopen / delete、active set / clear、work start / finish、branch create / switch、dependency add / remove、artifact create / import file、experiment create / adopt / remove / request / record、worktree create / bootstrap / remove、canonical link / sync / accept / restore / resume / remove、todo add / update / done / snooze / cancel / reopen。dry-run も同じ区分。表示設定の hide / show は checkout の開発変更に含めない。
			先行ハンドラが結果を返すか例外になれば通常へ進まない。未登録または None でのみ後続へ進む。6件の分岐をフラグから再実装しない。T-01・02 ではこの一覧を独立した期待値とし、集合差・交差と両経路を照合する。
			"""
	}
	"D-02": {
		title: "観測する root を確定し例外変換の外まで保持する"
		satisfies: ["R-01","R-02","R-03","F-01","F-02","F-03"]
		text: """
			dispatch 一回に閉じた任意の Diagnostic を初期値なしで持つ。構文、OS、_entry_experiment、各経路の実験検査、移行・宣言、Git の解決順を維持する。通常閲覧は resolve_context 成功直後、dispatch_canonical の前に context.root で D-03 を一度呼ぶ。--project の相対解決、厳密な root 検査は既存のまま。inside_catalog の拒否経路、解決前の例外には足さない。admission.marker があるときは観測せず、許可された canonical status、workspace doctor、worktree list / show を含め既存の実験案内だけを優先する。
			設定は application/todo_settings.py の show_settings が refuse_experiment 付きで解決した同じ context.root を、open_repository より前に dispatch の観測関数へ一度渡す。例えば dispatch_repository_independent から設定に限ってキーワード引数 on_resolved: Callable[[Path], None] を渡す。ほかの二引数ハンドラは変えず、設定の登録と呼出しを同じ型で扱える専用アダプタを使う。グローバルな変数、Namespace への残置や二度目の解決は避ける。WorkspaceNotMigrated は既存どおり再送出。ValueError / OSError / GitProcessError を解決中に扱って context=None とする枝は利用者設定だけを返し、通知なし。解決後のリンク不備や設定エラーは通知対象。
			内側の render で通常の戻り値と捕捉済み例外の OperationResult に同じ処理を行う。保留した一件があれば replace で既存 warnings タプルの末尾に加え、_render_result へ一度だけ渡す。実験印または CANONICAL_EXPERIMENT_CHECKOUT / CANONICAL_EXPERIMENT_PROTECTED の拒否なら版案内を混ぜず、従来の誘導処理を維持。通常 root で別の実験を列挙するだけなら元の root だけが対象。早期 return・例外の別々の箇所に追記しない。
			後段の期待値やリンク検査に失敗しても元の失敗を残す。_render_result による非変更の dry-run の planned、FamilyData の can_apply と blockers の計算を保つ。判定を resolve_context 自体へ入れる案は、観測だけの他の worktree や内部利用まで対象になるため採らない。T-03・05〜08 で呼出し列と出力を照合する。
			"""
	}
	"D-03": {
		title: "版印の一回の観測を安全な案内に変換する（親 D-01・04）"
		satisfies: ["R-01","R-03","F-01","F-03"]
		text: """
			application/version_guidance.py に閲覧用の入口 (root: Path) → Diagnostic | None を置く。spec_dock.__version__ と infra/version_marker.observe_marker(root) を compare_observation へ渡し、domain/installation_version.compare_versions の結果を使う。Git、PATH、他 root、inventory、台帳を追加照会しない。結果を保存しない。
			対象は spec-dock/system/spec-dock-version。リンクを追わず単一リンクの通常ファイル、親と実体の前後照合、LF 込み64バイトまで（超過検出を含め最大65バイト読取）。正式版は先頭ゼロを許さない ASCII の非負整数3成分、各 0 は可。版印だけ末尾 LF 一つが必須。文字列完全一致を先に見て、向きは整数の組で判定する。既存の失敗値を例外に戻さない。
			match は None。checkout_older / package_older は SPEC_DOCK_VERSION_MISMATCH、reason=null。undetermined は SPEC_DOCK_VERSION_UNVERIFIED、reason は package_invalid（同時異常でも優先）/ missing / invalid / unsafe / unreadable / changed。details は target（絶対 root）、path（版印の相対パス）、expected（本体）、actual（配布）、relation、reason、next_step。未検証の版は null、人向けは不明。生の版印、例外文字列を転記しない。コミット項目は付けない。
			既存 version_diagnostic の引用と案内を共有する。checkout_older は閲覧用の分岐を明示し、資産を監査済みとみなす can_update を推定しない。例は「spec-dock installation show --target /p --json で照合。凍結・未確認・改変を除き更新可能と確認した対象だけ spec-dock installation update --target /p --dry-run で計画し、承認後は --dry-run を --backup-dir "$BACKUP" --yes に変更」。BACKUP は全 worktree・Git 管理領域・パッケージ領域外の物理親の未使用絶対パスと明示する。手順を実行しない。
			package_older または package_invalid は現物と対象を環境担当が照合し検証済みの対応 wheel を設定した場合のみ uv tool install --reinstall "$WHEEL" と spec-dock --version。配布側を下げない。その他の未確認は実体・権限の確認と installation show --target /p --json に限り、未知の変更を置換しない。A の show / update の既存分岐と出力は保つ。T-03・04・09 で観測量と全キーを照合する。
			"""
	}
	"D-04": {
		title: "一行の案内を機械出力と分離する"
		satisfies: ["R-02","R-03","F-02","F-03"]
		text: """
			通常の版行は warning [コード] target=対象 package=本体 checkout=配布 方向または理由。次手 の形。対象は shlex.quote。非表示文字、改行、行区切り、秘匿対象または引用後のコマンド文脈で redact_text が書き換える引数は実行例に展開せず、確認した対象を ROOT に別途設定するよう記し "$ROOT" を使う。未検証値から引数・URLを作らない。details も render_json_v2 の既存の再帰的秘匿処理を通す。
			presentation/envelope.py の render_text は通常の _text_escape では引用符・逆斜線を JSON 用に変えてしまう。A の印字可能文字を保つ秘匿処理を、作業ツリーの版診断（版2コードかつ relation を持つもの）に局所化して共有し、scope render 成功時の早期 return でも同じ処理を使う。HTML 本体だけを stdout に返し、警告は stderr。planned 時などは元の表示形式を保つ。既存エラー、native Git の stderr、recovery、他の警告と canonical check の同名コードを巻き込まない。
			--json は従来の外枠に warnings だけ追加して stdout へ一度、stderr 空。直接 print しない。共通ファイルはこの表示分岐に限定し、循環や工程表の診断・データを上書きしない。T-04〜06・09 で既存行と版行を分け、JSON の構造と引数の復元を検証する。
			"""
	}
	"D-05": {
		title: "常駐と同期を版観測から外す（親 D-06）"
		satisfies: ["R-02","R-04","F-02","F-04"]
		text: """
			既存動作を試験で固定する。dashboard_commands の serve / list の schema 3 検査等は維持し、cwd や登録した main の版で DashboardSite の列挙、公開設定、snapshot、HTTP の既読 POST の可否を変えない。凍結は試験上の運用区分で、非表示設定や CLI フラグには変換しない。
			serve の clock、stop.wait、version_reader、server_factory を差し替え、起動時の本体が既知のとき、交換または消失の再確認でサービスだけが停止処理後 SystemExit(75) になることを確認。前面は通知し続行。消失一回で元に戻る例、起動時から不明なら監視による終了なしの例も分ける。配布物だけの変更ではこれらの通知・終了なし。
			canonical_sync.run_registered_sync の単発と常駐側 run_cycle_once は登録の各 catalog を従来の条件で処理する。--loop は既存の起動経路を確認し、周期は偽時計で区切る。独立処理でも既存の実験隔離や登録ごとの保護・保留は残す。単独の canonical sync は通常変更、workspace sync は閲覧。T-10〜12 で観測する。
			"""
	}
	"D-06": {
		title: "コミット検査の入力と終了値を隔離する（親 D-06）"
		satisfies: ["R-02","R-05","F-05"]
		text: """
			既存の canonical_check.check_canonical_commit は Git と実験の検査後に対象を SHA に解決し、evaluate_commit_tree はそのツリーと実行本体の資産を比較する。通常の版印観測を差し込まない。通常ファイルは UTF-8 decode と strip 後（デコード不可なら null）の値が本体と違う場合に従来の SPEC_DOCK_VERSION_MISMATCH 一件。details は path / expected / actual / next_step のまま。欠損・非通常なら version_file=null、版警告なし。
			非 init_only の資産は current と known-old を許容。unknown / missing / unsafe は STATIC_ASSET_INVALID を failures に残す。違反なしは valid=true・終了0、違反ありは valid=false・CANONICAL_CHECK_FAILED・終了7。版差自体は違反に足さない。従来の text と JSON を維持する。
			.github/workflows/spec-dock-check.yml と .github/scripts/specdock-ci-check.sh は清浄なソース HEAD と指定 SHA を照合し archive から wheel を作って隔離導入し、対象の HEAD を検査。スクリプトの SHA・wheel_sha256 行と CLI の JSON を区別する。src/spec_dock/assets/spec_dock/docs/ci/spec-dock-check.yml は checkout の版印から v タグを組み立て pipx で導入後に同じ canonical check --json。タグがなければ導入で止まり、共有本体の新旧を検査するものではない。T-13〜15 で入力と判定を照合する。
			"""
	}
}
compatibility: "追加は対象閲覧の警告だけ。永続形式・配布資産・引数・終了値は不変。常駐、CI と installation は既存契約を回帰試験する。"
risks: ["宣言だけを用意した正常系試験には欠損警告が出る。無警告が前提の見本に限り正式な版印を置き、欠損や旧版を試す見本と既存の厳密な比較は残す。", "版は受付時点の観測で、並行更新の完了や安全な適用を保証しない。次の呼出しで取り直す。"]
