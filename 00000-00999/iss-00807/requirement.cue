package spec

schema: "specdock/v1"
assurance: {
	level: "standard"
	reason: "利用先の更新の手順に関わり、退避先の検査は安全の境界なので、実パスの扱いと失敗時の案内を試験で確かめる"
}
purpose: "0.9.19 で installation update の利用者が、途中にリンクがあっても、安全な外部の新規退避先を指定して更新できる。"
background: "discussions/origin.md によると、0.9.18 導入時に2つの利用先で macOS の /tmp や /var 経由が拒否された。実体の /private/tmp や /private/var を知っていれば進めた。"
includes: ["installation update の --backup-dir の判定、計画・適用時の表示、拒否時の案内と CLI ヘルプ"]
excludes: ["既定先の自動選択、親の自動作成、世代管理、復旧の自動化", "uninstall、scope delete、移行など別の操作の契約変更", "利用先の更新、0.9.18 配布の変更、版上げとリリース、Dashboard の変更"]
decisions: ["退避期間・空き容量・アクセス権は利用先ごとに異なる。消え得る /tmp などを暗黙に選ばず、利用者が指定した親の実体を使う。"]
requirements: {
	"R-01": {
		title: "既存の親までを解決し、新しい名前で退避する"
		acceptance: [
			"全保護根が確認でき、変更のある対象で、外部の既存ディレクトリ P を指す絶対パスの別名 A から A/new を指定する。途中の1段・多段のリンク、相対リンクを含む場合も P/new 直指定と同じく --dry-run --json は終了0、planned。data.result.backup_path と effects の kind=backup の target は P/new の実パス。対象も退避先も変化しない。",
			"同じ条件の --yes --json は終了0、succeeded。上記2か所に同じ実パスを返し、backup_verified と restore_verified は data.result で共に true。P/new/static/ 以下に更新・退役する既存ファイルの旧バイトとモードが相対配置で残り、新設ファイルの旧コピーはない。対象は予定した資産だけ更新される。",
		]
	}
	"R-02": {
		title: "退避先と保護領域の重なり、既存の末尾、検査不能を拒む"
		text: "保護領域は対象を含む同一 clone の全 worktree、Git common_dir、sys.prefix、配布パッケージ領域。各ルートと同一、その内部、その祖先を禁止する。"
		acceptance: [
			"実パス・別名とも保護領域に重なる場合、末尾が既存のファイル・ディレクトリ・リンク（リンク切れを含む）の場合、相対入力、.. 成分、親の欠損・非ディレクトリ・循環・解決不能の場合は計画も適用も終了3、failed、PRECONDITION_FAILED、effects=[]。対象、既存の退避物、リンク先が変化せず、新しい退避物もない。",
			"他の検査を通る明示先でも、保護根の実体が確認不能なら、直指定・別名、計画・適用、差分の有無を問わず終了3、failed、PRECONDITION_FAILED、effects=[]、退避も更新もなし。消えた別 worktree（prunable）や外付けを外した登録先（locked）を含む。印だけで拒まず、全根を確認できれば通常判定に戻る。未指定ならこの検査を増やさない。",
			"検査後の別名の付け替えで書込先が移らない。作成時に実親の置換を検知した場合や末尾が先取りされた場合は作成前に停止し、置換先・先取り物を変更しない。作成後の検証失敗は F-02 に従う。",
		]
	}
	"R-03": {
		title: "次に指定するパスの条件を示し、明示確認と既存の操作を保つ"
		acceptance: [
			"update のヘルプと、退避先の指定不備・不足による作成前の拒否時の error.message および通常のエラー表示に、--backup-dir、絶対パス、既存の外部の親と未使用の末尾、例 /absolute/external/new-backup を示す。拒否時は原因も区別し、ファイル内容を出さない。",
			"差分ありの適用で --backup-dir または --yes がなければ終了3、effects=[]、無変更で両引数を案内。未指定での計画は終了0、planned、backup_path=null、required_apply_arguments は --backup-dir ABS と --yes。差分なしで両方省略した適用は終了0、unchanged、退避なし。差分なしでも不正な明示先は拒否する。",
			"F-03 では error.message と通常表示に、確認不能の保護根のパス、退避先の変更だけでは直らないこと、当該ルートの復旧または登録の照合が先であることを示す。CLI は登録を解除しない。",
			"installation uninstall は従来どおり途中のリンクを拒み、既存の安全な親への新規名は使える。対象資産のリンクや未知の改変への拒否、版検査、版印の最終公開を維持する。",
		]
	}
}
failures: {
	"F-01": {title: "保護根は確認できたが、作成前に退避先が条件を満たさない", impact: "更新を開始できない", recovery: "保護領域の外にある書込可能な実親と未使用名を指定し、計画で実パスを確認する。"}
	"F-03": {title: "保護根の実体が確認できない", impact: "0.9.18 で直指定が通った場合も明示先を拒む。リンク先の外部性を確認できないため、入口の表記にかかわらず同じ安全条件にする。", recovery: "示された根の接続やアクセスを回復する。別 worktree は git worktree list --porcelain で照合し、必要なものは再接続、不要と思われる登録は管理者に確認する。自動で登録を消さず、全根を確認可能にしてから再計画する。"}
	"F-02": {title: "退避ディレクトリ作成後にコピー・復元検証・公開が失敗する", impact: "終了6、partial、INSTALLATION_INCOMPLETE。実パスと検証状態、effects を残し、退避検証未完なら資産は全て not_attempted。自動削除・巻戻しなし。", recovery: "退避先と適用済み・不明・未着手の各パスを現物と照合し、新しい操作を明示する。"}
}
