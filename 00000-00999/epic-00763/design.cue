package spec

goals: [
	"版を判断する規則を一つにして CLI の受付、修復と表示、コミット検査の適用範囲を区別する。",
	"Q1〜Q5 の推奨案に対する設計。本人が別案を選ぶ場合は acceptance・失敗例・切り分けを一緒に変更する。",
]
current: """
	main 687ea9002cc6b61d857fe0b7548c12072b165f8a、外部 CLI 0.9.17、2026-12-15 JST。
	src/spec_dock/__init__.py の __version__ はインストール済みパッケージのメタデータ由来。cli.py と runtime/cli/options.py で版・help・補完が業務処理の前に完結する。
	runtime/commands/runtime_dispatch.py の dispatch は OS と実験の検査後、独立経路、installation、doctor --raw の特例、project_context.resolve_context、dispatch_canonical の順。resolve_context は Git と宣言を確認し、版印を読まない。
	runtime/application/direct_installation.py の show は package_version と資産別分類を返すが、対象版の値を返さない。infra/static_assets.py が assets/static-inventory.json の SHA-256 と照合し、current、known-old、unknown、missing に分け、呼出側で unsafe を扱う。
	direct_static_update.py は初期導入専用を除き、既知旧版・欠損と既知の退役対象を保全後に順次変更する。版印は一資産で、現状は更新全体の完了証ではない。
	"""
survey: """
	2026-12-15 15:27 JST（15:36 JST に再集計して同じ結果）。canonical status の state_root の canonical-registry.json 全13登録を起点に、各 main_checkout を --project に指定して外部 spec-dock installation show --json を実行し、版印の実バイトを別に読んだ。全件成功。本体はすべて 0.9.17。dashboard list --json でも13行、registry_error なし。未登録・別 PC・各 linked worktree は分母に含まない。

	| 登録先 | 版印 | current | known-old |
	|---|---|---:|---:|
	| input-devices | 0.9.17 | 98 | 0 |
	| company-os | 0.9.17 | 98 | 0 |
	| housing-lifecycle | 0.9.17 | 98 | 0 |
	| taikyohiyou_project | 0.9.16 | 90 | 8 |
	| generic-mona（凍結） | 0.9.0 | 90 | 8 |
	| tenting-cradle | 0.9.0 | 90 | 8 |
	| yubisaki | 0.9.17 | 98 | 0 |
	| shipcast | 0.9.10 | 90 | 8 |
	| orca-telegram | 0.9.11 | 90 | 8 |
	| sem-refactor | 0.9.13 | 90 | 8 |
	| gemini-web-cli | 0.9.14 | 90 | 8 |
	| spec-dock | 0.9.17 | 98 | 0 |
	| orca-web | 0.9.0 | 90 | 8 |

	一致5、旧版8、逆方向0、未判定0。判明している凍結1を除く確認候補は7。unknown / missing / unsafe は各0。旧版8件はいずれも版印、.agents/skills/spec-dock/SKILL.md、spec-dock/docs/ の README.md、canonical.md、cli-redesign-guide.html、migration.md、reference_cli.md、todo.md が known-old（計64ファイル）。今回の実例では版印を除いても7資産ずつ違う。起点の11件は別観測。差の原因や更新可能性までは断定しない。
	"""
target: "通常は選ばれた root の版印だけをローカルで照合する。変更前の拒否、読み取り中の警告、対象別の復旧を共通の観測から作る。既存の正本・選択・登録簿に版を複製しない。"

design: {
	"D-01": {
		title: "何と何を比較するか（Q2）"
		satisfies: ["R-01", "R-02", "F-01", "F-02"]
		text: """
			本体は起動したプロセスの __version__。作業対象は解決した root 直下の spec-dock/system/spec-dock-version（canonical_check.CI_VERSION_FILE と同じ相対パス）。PATH の再探索、実行場所の pyproject、最新タグ、別 clone の版は参照しない。
			infra では file_publication の親ディレクトリのリンクをたどらない検査、単一リンクの通常ファイル、開いた実体・親の前後照合を保ち、版印だけを長さ制限付きで読む。64バイト上限は極端な入力を全読みしないための提案。読取り上限を1バイト超えたら不正。commit の blob にも同じ判定を使う。上限超過でも show の分類は unknown、実体や読取りが安全でなければ unsafe。通常の処理は全 inventory の展開や GitHub 照会、永続キャッシュを増やさない。
			domain は正式リリースの ASCII 数値3成分（各成分は 0 または非ゼロ始まり）を扱う。版印は配布元どおり末尾 LF 一つ。空白、複数行、先頭 v、BOM、壊れた文字、プレリリース、0.0.0+unknown は判定不能。版の完全一致を先に見て、方向は整数の組で比較する（0.9.10 > 0.9.9）。本体と同梱版印・inventory の一致は配布試験で担保する。
			比較値 relation は match / checkout_older / package_older / undetermined。判定不能の reason は package_invalid / missing / invalid / unsafe / unreadable / changed。未検証の生バイトを診断に含めない。版印が古くてもそのハッシュが既知とは限らず、unknown が新しいことも保証されない。
			代案は版印と init_only を除く全管理資産の照合。全件 current なら版差を許すが、毎回の読み取りが増え、古い本体には新規資産が見えない。known-old がゼロだけでは missing や unknown も見落とす。推奨は版番号を作業可否、全分類を復旧判断に使う。
			"""
	}
	"D-02": {
		title: "受付位置と対象の固定"
		satisfies: ["R-02", "R-03", "F-01", "F-03", "F-04"]
		text: """
			構文・プラットフォーム・実験隔離・対象解決を現行順に保つ。実験マーカーのある許可済み診断には版の補修指示を混ぜない。宣言の不正、schema 3、catalog 内での誤実行は現行の拒否を保つ。resolve_context 自体は他 worktree の観測や update でも使うため、そこで一律停止しない。
			通常の受付は runtime_dispatch.dispatch の resolve_context 成功後、dispatch_canonical の前。選択元の版が不適合なら変更ハンドラを呼ばずに返す。読み取りは観測を保持し、例外からの結果にも共通の render で警告を一度だけ加える。後段の writer・期待値・確認などは通過時も省略しない。
			--project は Git が示す厳密な root、無指定なら cwd の属する root。installation_context は init の PATH または --target と --project の競合を先に拒否。cwd の旧版で別の正しい対象を止めない。--offline でも比較は同じ。各コマンド固有の offline 制限を維持する。
			二つ目の対象があるときは、対象が確定する位置でも検査する。work start、branch switch、worktree create は既存の固定 tip の版 blob を dry-run 成功・最初の Git 変更より前に確認。通常の branch create は切り替えないので元だけ。bootstrap は確定した実行先の版を hook 前にも確認。remove は削除元の受付と従来の対象保護を使い、削除先に更新は要求しない。単なる他 worktree 観測で元を止めない。
			切替先確定までの既存の読み取りや readiness 照会はあり得る。先の不適合なら branch 作成・checkout・選択公開・hook を行わない。固定 SHA、対象 root、判定箇所を示す。切替後の既存の再確認時にも実体を検査し、変化があれば以後の公開を止め、既に行った操作を部分結果に残す。任意の並行書き換えに対する全コマンドの原子性は保証しない。
			"""
	}
	"D-03": {
		title: "コマンド別の動作（Q1）"
		satisfies: ["R-02", "R-03", "R-05", "F-03", "F-05"]
		text: """
			次の順に適用する。例外は版による停止だけを外す。cli/catalog.py の LEAF_PATHS 全体と二経路の引数の組を照合し、新しい経路の未分類は検査で落とす。

			| 経路 | ずれ・判定不能時 |
			|---|---|
			| -V、--version、-h、--help、help、completion | project を要求せず、そのまま |
			| installation init / show / update / uninstall | 初期導入は比較不要。show は D-04。update は D-05。uninstall は復旧用の例外にせず通常の変更と同じ停止 |
			| workspace doctor --raw で宣言を解釈できない既存経路 | 元の診断を返す。通常の doctor と canonical status は警告して診断 |
			| canonical check | D-06 のコミット検査のみ |
			| canonical sync --registered（loop を含む）、canonical unregister | 登録の独立処理。cwd 版を読まず既存の個別保護を維持 |
			| 単独の canonical sync | 保存を妨げないため警告して続行。link、resume、accept、restore、remove は通常の変更 |
			| pr link / gate、todo list の全件・指定 repository、todo show の完全参照 | checkout 非依存の既存経路。cwd の版で止めない |
			| todo settings | 内部で対象を解決できた場合だけ警告。対象なしの利用者設定も維持 |
			| dashboard の名前指定、list、serve、service 群 | D-06。名前省略で checkout を解決する summary / hide / show は警告して続行。表示設定は作業対象を変えない |
			| 残る MUTATING_LEAF_PATHS | 停止。work start / finish、active set / clear、Scope・依存・成果物・branch・worktree・実験・todo の変更を含む。dry-run、確認省略、計画だけの呼出しも同じ |
			| 残る閲覧 | 警告して続行。scope show / check / render、active show、workspace sync / validate など。既存の snapshot 更新条件はそのまま |

			現在の84 leaf のうち通常テーブルは68件（tests/cli_runtime/test_issue436_every_command.py）。installation は通常テーブルを通らないため、uninstall は installation_context と require_migrated の後、--expect-current の有無で分かれる前に判定する。show と update では両経路で合流する install_static_assets 以下で扱う。先行する独立ハンドラが None を返す場合だけ通常系へ進む。同じコマンド名で分岐するため接頭辞だけでは決めない。警告のみの代案では変更を誤って実行でき、全面停止では凍結先の参照や復旧判断ができない。
			"""
	}
	"D-04": {
		title: "公開診断と一行の次手"
		satisfies: ["R-01", "R-03", "R-04", "F-01", "F-02", "F-03"]
		text: """
			show は従来の data.result.target、package_version、workspace、assets 等を保ち、version_file（検証した値または null）、relation、reason（一致・方向既知なら null）を追加。版印は同じ読取りから値と SHA を得る。未導入でも調査可。宣言のない新規対象に update を案内しない。
			既存の SPEC_DOCK_VERSION_MISMATCH を版差に、提案の SPEC_DOCK_VERSION_UNVERIFIED を判定不能に使用。停止は OperationResult(status=failed, exit_code=3, effects=[]) の error、一致以外の閲覧・show は warnings[]。診断 details は target、path、expected（本体）、actual（版印）、relation、reason、next_step、対象が commit の場合は commit。利用不能な値は null。既存の canonical check の形を変えない。
			--json は render_json_v2 で一つの外枠に収める。停止時 recovery.instructions に同じ次手を1件、再開・自動復元不可。text は既存の結果要約を保ち、版の行に next_step を含め、重複する recovery 行を抑える。HTML の stdout に混入させない。引数はシェル用に引用し、制御文字・秘匿値のあるパスは実行例に展開しない。版印由来の未確認の文字列をコマンド化しない。
			一行例。/p は対象 root、BACKUP は対象外に選んだ未使用の絶対パス、WHEEL は環境担当が別途検証済みの該当版 wheel を指す変数。未設定のまま適用しない。旧版は確認と適用形を同じ行に載せる。逆方向は uv 管理の例で、手元の版印からダウンロード先やコマンドを作らない。
			- error [SPEC_DOCK_VERSION_MISMATCH] /p 本体0.9.17・配布0.9.16。更新対象なら spec-dock installation update --target /p --dry-run で確認、承認後は --dry-run を --backup-dir "$BACKUP" --yes に変更
			- error [SPEC_DOCK_VERSION_MISMATCH] /p 本体0.9.16・配布0.9.17。環境担当が検証済み0.9.17で uv tool install --reinstall "$WHEEL"、spec-dock --version で確認
			- error [SPEC_DOCK_VERSION_UNVERIFIED] /p 本体0.9.17・配布不明（missing）。spec-dock installation show --target /p --json で確認
			切替先の不一致には現在の root の更新を促さず、例「git -C /p show <固定SHA>:spec-dock/system/spec-dock-version で確認し、同版の起点を選択」。本体不明は検証済み wheel の再導入、show 自身の失敗には原因の修復、判明した unknown / unsafe には退避・照合を案内し、同じ失敗を繰り返させない。
			"""
	}
	"D-05": {
		title: "更新の向きと完了の確認"
		satisfies: ["R-03", "R-04", "R-07", "F-01", "F-02", "F-04"]
		text: """
			installation update は通常の版停止を通らない。既存の宣言・writer・入力検査の中で、本体が古い、または本体版が不明なら適用・dry-run とも D-04 のエラーで拒否。旧版・欠損・同版では既存の検査へ進む。改変、不正なリンク、未知の digest は従来どおり手動照合。判定できない版印の上書きは許さず、欠損の補充だけは可能。update が不正な実体・未知の改変・I/O 障害で止まった場合は既存の固有診断と終了値を優先する。更新中に古いというだけの警告は出さず補修を妨げない。
			先に show と update --dry-run。許可された対象で変更するときだけ、例として spec-dock installation update --target /p --backup-dir /backups/p-new --yes を使う。全 worktree 外の既存の物理親に未使用の絶対パスを選ぶ。外部保全と復元検証、入力の再照合、旧スキルの退役、既存の警告を保つ。
			版を進める更新では版印を他の変更・退役の後に公開する案。予定と実績の順序を揃え、途中の失敗と不明の effects を保つ。版印の最後の公開だけで成功とはしない。部分失敗ではバックアップと現物を残し、show と dry-run で残差を調べる。再送、自動復元、版印だけの手編集は禁止。同版でも他資産のずれがあり得るため、更新の完了は終了値・全管理資産・退役残・対象の再検査で確認する。
			"""
	}
	"D-06": {
		title: "常駐と CI が実際に使う情報（Q4）"
		satisfies: ["R-05", "R-06", "F-05"]
		text: """
			dashboard_site は複数の登録、公開設定、snapshot を扱う。配布物のずれで非表示にしたり起動を拒否したりしない。HTTP の既読 POST、非表示設定、サーバー記録の従来の境界も保持。dashboard_commands.serve の起動時と再読したパッケージの版を比較する経路は別。サービスは本体の変更・消失確認で exit 75、launchd / systemd が再起動し、前面は通知して継続。配布物だけを変更してもこれらは発火しない。同期の常駐は別の canonical_sync.run_registered_sync / run_cycle_once で、1件の旧版を理由に保存を止めない。
			.github/workflows/spec-dock-check.yml は .github/scripts/specdock-ci-check.sh で指定 SHA のソースから wheel を作る。配布見本 src/spec_dock/assets/spec_dock/docs/ci/spec-dock-check.yml は版印の v タグから導入する。いずれも canonical check --json。後者は本体を固定するためグローバル最新版との差を検出しない。タグがなければ CLI 起動前の導入失敗。既存 workflow は自動更新されない。
			canonical_check.evaluate_commit_tree は HEAD または --commit のツリーのみ。既知旧版の版印なら SPEC_DOCK_VERSION_MISMATCH 警告。unknown なら STATIC_ASSET_INVALID も生じ得る。欠損・非通常は版警告なしで資産違反。違反を集め CANONICAL_CHECK_FAILED / 7 とする。CI も止める代案は版差をこの failures に足す必要があり、タグ固定のままでは最新版の強制にならない。
			"""
	}
	"D-07": {
		title: "凍結と更新対象の決め方（Q3・Q5）"
		satisfies: ["R-07", "R-03", "F-06"]
		text: """
			推奨は CLI に免除印を持たせない。本人が凍結・解除を決め、担当 GM / PM がその時点で所管の運用台帳に repository、維持版、判断日・出典、担当、解除条件を記録。統括が切替前に更新表へ転記し、適用直前にも確認。解除は本人決定後に担当が記録し、版を合わせてから開発再開。generic-mona は 0.9.0 を維持し、閲覧では警告、通常変更は停止、更新依頼を出さない。例外の update 自体を技術的に禁止する仕組みではない。
			代案として通知も抑える印なら、凍結先の Git 追跡設定は凍結時に変更が必要で branch により食い違う。各 PC の本体設定は共有されず別 clone・別 PC で漏れる。共有が必要なら canonical カタログのリポジトリ別設定に維持版と理由を持たせ、本人決定時に担当 GM / PM が追加・解除する案。欠損・壊れ・版違いでは通常判定に戻し、変更は免除しない。未リンク時や古い同期結果に依存するので今回は推奨しない。Dashboard の非表示を凍結とは解釈しない。
			一覧は dashboard list --json の data.result.repositories[].main_checkout を使い、各 root で installation show --project ROOT --json を別々に実行する。登録エラーは母数不明、読めない行は未確認。非表示・名前不明・同一 repository の別 clone を飛ばさず、登録単位と repository 数を区別。別 worktree は別途列挙する。集計のために GitHub に接続しない。
			専用 installation show --all-repositories が必要なら、単一対象引数と排他、登録先ごとの版・分類数・失敗と未確認件数、部分失敗を明示する読み取りに限定。親の単一対象方針と照合して別途範囲を合意する。全件更新は選択肢に含めない。
			"""
	}
}
compatibility: "通常の変更とその計画が新たに失敗し得る。--offline、--yes、CI 環境変数、凍結に迂回権を与えない。導入前の CLI や他ツールからの編集は制御できない。旧版との共存期間は plan.cue の切替手順で管理する。"
risks: [
	"本体交換後に旧 checkout で work finish も止まる。事前に区切るか、検証済みの同版の独立環境を確保する。作業ツリーを勝手に更新しない。",
	"一部の既存テストは宣言だけで project を構成する。通常成功用には正式な版印を用意し、欠損・schema 3・実験隔離の反例は保持する。",
	"配布物の改変や部分失敗は版印だけでは分からない。既存のテンプレート検査・CI・保全と終了後の全分類確認を残す。",
]
