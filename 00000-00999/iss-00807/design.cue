package spec

current: "direct_installation.py が update と uninstall を direct_static_update.update_static_assets に渡す。現状の _backup_destination は親鎖の is_symlink() で一律拒否する。差分なしの判定より先に明示先を検査する。"
target: "update だけで、引数を一度、検査済みの絶対パスと親の物理識別子に変換する。以後はこの値を計画・作成・検証・報告で共有する。"
design: {
	"D-01": {
		title: "入力の字面と親の実体を順に検査する"
		satisfies: ["R-01","R-02","R-03","F-01","F-03"]
		text: """
			src/spec_dock/runtime/application/direct_static_update.py で update 専用の判定を分ける。未指定なら従来の None。指定ありは解決前に絶対パス、.. 成分なし、ルート単体でないことを確認。既存の Path の区切り・単独ドット正規化を踏襲し、最後の名前はリンク解決しない。親だけを resolve(strict=True) し、open_guarded_directory で各成分をリンク非追跡で開く。元の親の stat と開いた親の fstat の (st_dev, st_ino) 一致を確認し、実親に元の名前を足す。親 fd 相対の lstat は FileNotFoundError だけを空きとする。fd は例外時も閉じる。
			保護集合は inventory の全 item.path と対象 root、context.common_dir、Path(sys.prefix)、Path(__file__).resolve().parents[2]。既存の字面同士の双方向包含拒否も残す。さらに保護根も実体に直し、実退避先と双方向に成分単位で比較する。大文字小文字等の別表記に備え実親から / までの各ディレクトリの dev/ino と保護根の dev/ino の一致も拒否する。既存の祖先・同一は末尾の存在検査でも止まる。保護根の解決や同一性の確認ができない場合（消失した登録先を含む）は F-03。登録されたパスごとに失敗を捕捉し、当該パスを診断に渡す。prunable・locked は存在判定の代用にしない。類似接頭辞の別ディレクトリは通す。
			"""
	}
	"D-02": {
		title: "検査した場所だけに排他的に作成し、退避を検証してから公開する"
		satisfies: ["R-01","R-02","F-01","F-02"]
		text: """
			backup_path、backup effect、create_verified_backup、partial は固定した実パスを使う。別名を再びたどらない。infra/migration_backup.py の create_verified_backup に任意の期待親識別子を追加し、update だけから渡す。open_guarded_directory で開いた実親の fd を try/finally 内で fstat し期待値と照合。作成直前の verify で Git の識別子・HEAD・branch・一覧、入力、保護根と実親の一致と外部性を再確認する。末尾の空き検査は作成前だけ。mkdir(mode=0o700, dir_fd=parent) の競合は上書きせず停止。
			作成後は同じ fd 起点の O_NOFOLLOW、verify_backup_root、static の digest、独立した復元比較、VerifiedBackup.verify と公開前後の再検査を維持。作成後の MigrationBackupIncomplete と公開失敗は既存の _incomplete に集約する。保全済みフラグと効果を実際の到達点に合わせる。tree_backup.py の共有検査を緩めない。
			"""
	}
	"D-03": {
		title: "入口で修正可能な原因を伝える"
		satisfies: ["R-03","F-01","F-02","F-03"]
		text: """
			runtime/cli/catalog.py の update 固有の help と application の診断に R-03 の条件と例を載せる。外部とは全 worktree・Git 管理域・本体領域の外と明記する。入力形式、親が利用不能、末尾使用済み、保護領域との重なり、保護根自体の確認不能（F-03 のパス・復旧手順を案内）、検査中の変化、--yes 不足を区別する。複数該当時は最初の違反を返す。保護根や退避先の解決の OSError・循環の RuntimeError・作成前の親再オープンや mkdir の失敗は退避先に起因する箇所だけで ValueError に変換し、既存の終了3へ渡す。--yes 単独不足も両引数を示す。Git・資産・版・作成後のエラーを退避先の入力エラーで覆わない。
			"""
	}
}
compatibility: "公開 JSON のキーや確認順序は維持。従来拒否した安全な別名が通り、退避先には実パスが出る。既存の保護根が確認不能なときは明示先の検査を厳しくする。uninstall は既存判定を通し、他の呼出元には親識別子を要求しない。"
risks: ["検査と mkdir は一つの原子操作ではない。既存と同じく信頼できる親を使い、特権による mount 変更、開いたディレクトリ自体の並行移動を完全に防ぐ保証はしない。観測した相違は停止し、作成後なら現物を保全する。"]
