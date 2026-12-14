package spec

current: "通常の canonical remove は resolve_context が宣言を要求し、リンク・worktree・除外を外し、最後ならジョブも消す。_unregister も最後は scheduler を null にする。"
target: "登録簿から始める専用の canonical unregister を設ける。通常の remove にオプションを付け忘れて別の checkout を削除する危険を避け、登録以外の撤去処理に接続しない。"
design: {
	"D-01": {
		title: "リポジトリに依存しない入口と対象指定（AC1・2・6）"
		satisfies: ["R-01","F-01"]
		text: """
			cli/catalog.py と cli/options.py に canonical unregister --catalog PATH [--state-root ROOT] [--dry-run] [--yes] [--json] を追加。--catalog は必須、両パスとも絶対で各1回まで。--project、--expect-current、--expect-backend 併用、相対、空、制御文字、重複指定、. や .. の成分、重複区切り、末尾 / は USAGE_ERROR（2）。他の共通指定は既存の規則。ROOT は sync と同じ infra/state_root.py の resolve_state_root で決める。
			commands/canonical_dispatch.py の REPOSITORY_INDEPENDENT_HANDLERS から新設 application/canonical_unregister.py に渡す。cwd の実験保護は runtime_dispatch のまま。resolve_context、StartLock、対象の Git、ネットワーク、scheduler は使わない。引数なしで remove に流れない。
			infra/canonical_registry.py の read_registry で v1 を検査。catalog の文字列が PATH に一致する行を全件から数え、1件だけ許可。入力や登録を realpath で引き直さず、短い state_key や repository では選ばない。main_checkout は正規形の絶対パスで、catalog はそこに domain/canonical_layout.py の CATALOG_RELATIVE を連結した値に限る。同じ state_key の別行も拒否。未知フィールドなどを再シリアライズで失う場合は上書き禁止（重複 JSON キーを拒否し、元の JSON と型も含めて to_json() の内容を比較）。
			"""
	}
	"D-02": {
		title: "欠落と安全の観測（AC1・2・6）"
		satisfies: ["R-01","R-02","F-01"]
		text: """
			infra で main_checkout、spec-dock、workspace.json、.canonical の順にパスを lstat で調べる。ENOENT だけを欠落とし、親がない場合は子も欠落と記録する。残る各要素は実ディレクトリ（宣言は通常ファイル）であること。途中の symlink、壊れたリンク、型違い、EACCES、I/O エラーは拒否。宣言内容の不正や .git・initiatives の欠落だけでは外せない。三者とも存在すれば CANONICAL_REGISTRATION_ACTIVE、status と通常の remove 予行へ。残る main に実験印があれば既存の protected_error と専用案内を使う。
			状態の場所は catalog_state_dir(root, 登録文字列)。root は利用者が選んだ信頼境界（絶対パスを実体に固定）。その下の registry は通常ファイル、catalogs と key は存在すれば実ディレクトリとしリンクをたどらない。対象フォルダ内は通常ファイルの cycle.lock と state.json だけ許可し、空も可。state.json があれば read_catalog_state で解釈して catalog の一致を必須にする（JSON null、破損、別所有者を拒否）。不明な内容は人が退避・確認する。存在確認には例外を隠す exists() を使わない。
			未登録（registry 自体の欠落を含む）は CANONICAL_NOT_REGISTERED、重複・危険な配置・再検査不一致は CANONICAL_UNREGISTER_UNSAFE、registry 破損は CANONICAL_REGISTRY_UNREADABLE、状態破損は CANONICAL_STATE_UNREADABLE。これらと観測不能、排他失敗は failed/3、削除効果なし。理由と対象を示し確認を促す。
			"""
	}
	"D-03": {
		title: "予行と適用の結果（AC2〜4・7）"
		satisfies: ["R-01","R-02","F-02"]
		text: """
			specdock.cli/v2 の FamilyData(kind=canonical-unregister) の result に registry_path、entry（RegistryEntry.to_json の5項目）、missing（main_checkout、declaration、catalog のうち欠落した名前をこの順に）、state_path、state_present、notice を置く。text にも既存の秘匿処理を通して同じ情報と effects を出す。notice と help は廃止・マウント確認、残る仕様が自動同期されなくなること、基準・保留・エラー等が消えること、バックアップなしを明示。必要なら適用前に同期を静止して registry と対象状態を自分で退避する。再利用時は checkout・宣言を復旧し履歴と未保存内容を点検して canonical link で再登録できるが、以前の基準や保留を復元しない。予行はバックアップにならない。
			effects は canonical.registry（target は registry_path）、canonical.state（state_path）の順。予行では実際に除去する予定のものだけを planned とする。状態フォルダが存在する場合は両方 planned、存在しない場合は canonical.registry の planned だけを返し、state_path と state_present=false は result に残す。適用成功は両方 succeeded、元からフォルダなしなら第2効果のみ unchanged。予行は planned/0、適用成功は succeeded/0。予行は読取のみでロックを作らず、一時点の観測で適用を予約しない。--yes は別途予行済みの証明を要求しない。
			"""
	}
	"D-04": {
		title: "排他中の再判定と障害境界（AC3・4・6・7）"
		satisfies: ["R-02","F-01","F-02"]
		text: """
			適用は D-01・02 の事前観測後、既存 root に directory_lock(root) を取得。再読して対象行全体、欠落条件、安全性を再確認し、その行が消えた・変わった・復旧したら中止。canonical_schedule._move_state と同順で対象 cycle_lock を待ち時間0で取得し、競合は CANONICAL_LOCK_BUSY で解放する。通常 remove が逆順でも待ち合わない。両ロック下で直前に再度検査し、最新の registry.without(PATH) を write_registry_locked で一度公開、成功時だけ remove_catalog_state(root, PATH) を実行してから解放。_unregister や update_registry の再ロックは使わない。対象外の行・順序・scheduler は保持。
			状態有無は cycle_lock の作成直前に記録。取得が作る空のフォルダと cycle.lock は同期用の管理物で、元々状態がなくても成功時は一緒に除去する。失敗や古い登録一覧からの sync で空の管理物だけが残ることは許容。sync_catalog(registered=True) のロック内再読で未登録なら skipped とし state.json を再生しない。協調する登録更新と登録済み同期を排他の対象とする。外部からの交換、手作業、通常 remove、手動単体同期や再リンクとの同時操作は避ける旨を案内。任意の外部変更との原子性は保証しない。
			公開時の例外は replace 後の fsync 失敗もある。ロック内再読で元のままなら failed/5、効果 failed・not_attempted。変更済みまたは不明なら partial/6、永続性不明のため unknown・not_attempted。状態除去中の例外は partial/6、succeeded・unknown。いずれも CANONICAL_UNREGISTER_FAILED と両パスを返し、自動巻戻しなし。登録が残れば再予行、消えていれば再登録の有無と残存状態を人が点検し、退避してから個別対処。未登録のまま状態を消す経路は設けない。
			"""
	}
	"D-05": {
		title: "診断ごとの予行案内（AC5）"
		satisfies: ["R-03"]
		text: """
			通常の link や status の案内を先に残し「一時切断なら接続を復旧。廃止済みで登録が残る場合だけ spec-dock canonical unregister --catalog PATH --state-root ROOT --dry-run」を追加。各登録のパスと実際の状態ルートを shlex.quote する。安全に示せない値や登録不明時はプレースホルダーで説明し、--yes は出さない。権限や不正形式だけで廃止と決めない。
			application/canonical_sync.py の CANONICAL_NOT_LINKED の各 error.next_step と cycle_operation_result の recovery.instructions（最初の失敗が別でも全該当行分）に載せる。単体 sync の require_linked での同コードも呼出側で補う。共有定数の一括変更は避ける。登録同期の exit 3/6、通常の status、実験用の拒否は保持する。
			application/todo_aggregate.py は list --all-repositories と --repository の unreadable 行の problem.next_step と warnings[].details.next_step に追加し presentation/todo_document.py の text にも出す。show REF は recovery.instructions と details.next_step に追加。list の警告・成功、show の exit 3 は保持。既存の next_step 完全一致試験は先頭の link の全文と追加案内の両方を検査する。dashboard 共用の読取結果は CLI 側で補い変更しない。
			"""
	}
}
compatibility: "v1 保存形式と通常の remove は不変。配布側の docs/canonical.md、reference_cli.md、todo.md とインストールする spec-dock skill の破壊操作の記述・static-inventory.json を同期。既存 consumer の更新・実機へのインストールは行わない。"
