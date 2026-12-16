package spec

goals: ["親 D-01〜07 と A〜C の実装を、配布された手順から同じ結果を確認できる形にする。"]
current: """
	基点 708f15795bd7445365ca94444cdcbc71feb11eaa。#769 の direct_installation と direct_static_update、#772 の VERSION_POLICY と閲覧警告、#777 の runtime_dispatch と切替先の判定・version_guidance が揃った。親 design.cue の current は実装前の記録。
	cli/catalog.py の installation の JSON 説明には show 固有の比較値がなく、canonical.md の表は版警告と資産違反をまとめて終了7としている。pyproject.toml と版印は 0.9.17 のまま、v0.9.17 タグ以降にも #761 で参照文書と inventory が変わった。同じ版番号を配布内容や機能の証明には使えない。
	"""
target: "既存の判定を唯一の実装とし、利用者には診断の読み方、変更を依頼する前の条件、切替表と復旧の手順を届ける。演習の判断と観測はテストと報告に閉じる。"

design: {
	"D-01": {
		title: "配布元と届いたファイルを対応付ける"
		satisfies: ["R-01","R-03","R-04","R-06","R-07","F-05"]
		text: """
			src/spec_dock/ 以下を基点とする。runtime/cli/catalog.py の help（必要時のみ cli/options.py の説明文）で installation show / update / uninstall、通常の閲覧と変更の代表 active show / work finish、canonical sync / check に該当する条件と次手を示す。既存の引数・応答・分岐は変えない。
			assets/spec_dock/docs/reference_cli.md に D-02 の早見表、C37〜40、C43 と JSON の読み方、canonical.md の診断表に警告と失敗の区別と手順への参照を置く。migration.md の文書先頭から歴代の更新記事までは既存の全バイトを保ち、見出し順も維持する。既存「static資産の更新・削除」節の先頭（コマンド例より前）に、過去版の指示を現在の一律更新に使わない旨と D-03〜06 の手順・記入例を置く。reference_cli.md と両スキルからこの節へ案内する。
			assets/install_root/.agents/skills/ の spec-dock/SKILL.md は変更依頼前の台帳確認、診断時の停止・参照先、既存の link・finish・更新案内に対する優先条件を示す。spec-dock-grill-with-docs/SKILL.md は閲覧警告を執筆許可と扱わず、事前確認と書込直前に変更可否を確認。禁止なら artifact create や直接編集をしない。既存の一回限りの公開・保護を維持する。
			変更ごとに assets/static-inventory.json の該当行で sha256 を実バイトに合わせ、直前値を known_old_sha256 に一度だけ残し過去値を全保持。無関係な行、path、source、mode、init_only、退役定義を変えない。本 Issue の更新前後で各資産の境界を固定し、同じ資産を複数手順で書き換えない。
			Phase B の投影工程はこの開発ブランチで追跡する対応5ファイル（spec-dock/docs/ の3文書と .agents/skills/ の2文書）のみ。提供側を先に直し、隔離した新規導入から該当バイトを反映し比較する。#551・#756・#761 の一致検査を保つ。実作業先への installation update、実行状態や他の投影の書換えはしない。
			"""
	}
	"D-02": {
		title: "どこを何のために検査するか"
		satisfies: ["R-01","R-02","R-03","R-04","R-05","R-06","F-01","F-02","F-03","F-04"]
		text: """
			親 D-01〜06 と tests/unit/commands/test_issue765_routes.py の84 leaf を照合。接頭辞で一律に決めない。--project は正確な root、無指定は cwd 基準。installation の --target と対象競合の拒否も記す。実験、宣言・移行、対象解決の先行拒否を上書きしない。
			通常は実行中の本体と spec-dock/system/spec-dock-version をローカルで比較。ASCII の正式な数値3成分、先頭ゼロ禁止（0 自体は可）、版印は末尾 LF 一つを含め64バイト以内。installation show --project "$ROOT" --json の data.result で target、package_version、version_file、relation（match / checkout_older / package_older / undetermined）、reason（通常 null、package_invalid / missing / invalid / unsafe / unreadable / changed）、workspace、assets[].path と classification を読む。版印の生値や推定版でコマンドを組まない。
			通常の閲覧は不一致なら SPEC_DOCK_VERSION_MISMATCH、判定不能なら SPEC_DOCK_VERSION_UNVERIFIED を一度追加。通常変更は dry-run も停止。入口の拒否と、先の読み取りや readiness 照会後に固定 commit（work start、branch switch、worktree create）または別 root（bootstrap、remove）で拒否する場合を区別する。location、該当時の commit、target、expected、actual、relation、reason、next_step と recovery を確認。先の不一致で元を更新しない。操作後の交換は D-06。
			help・版表示・補完、doctor --raw の宣言診断、init、show、update、uninstall の差を明記。uninstall は停止対象。単一の canonical sync は停止、--registered と unregister は独立。pr link / gate、todo list / show、dashboard summary / hide / show は親 D-03 の該当引数・解決先別に示し、todo settings は対象解決時のみ版警告。dashboard list / serve / service と canonical check は D-05。例外は他の保護を免除しない。
			"""
	}
	"D-03": {
		title: "本人決定から変更を依頼できるまで"
		satisfies: ["R-03","R-07","F-06"]
		text: """
			統括は所管 GM・PM から repository（host/owner/name）に対応する共有カタログと担当 Scope の正確な参照を受け、切替表に固定する。所管 Scope 直下の discussions/freeze-ledger.json は親 D-07 で指定された運用台帳。通常の議論・Artifact の作成経路とは分ける。製品 checkout や PC 設定に複製しない。
			配布する JSON 例は時系列の配列。各行に repository、state（frozen / released）、維持版、決定日時、本人の決定への参照、担当、解除条件を含める。決定時に GM・PM が追記して共有を確認する。最新の決定と履歴・共有状態を突合し、同一 repository の全 clone・worktree に適用。未凍結の通常先も所管が当該先の決定状況と台帳の確認を終えた証跡を要する。記載が見えないだけでは許可せず、未凍結を解除決定として捏造しない。
			統括が一覧作成時と割当前、実行担当が各変更直前に再確認。凍結、所管や照合根拠の欠落、競合、矛盾、未同期なら依頼・割当をせず、既存の割当も止める。更新の dry-run も、削除、通常変更の計画、直接編集、PR 反映も発行しない。閲覧、台帳管理、既存の自動保存と表示の既読を残す。非表示や版の一致で解除しない。CLI は台帳を読まないため運用で守る。
			解除は本人決定→担当の履歴追記→共有済みの最新状態と根拠を照合→対象を再調査→許可された版合わせ→再検査→開発再開。演習では架空の別対象を解除し、維持する凍結行も残す。
			"""
	}
	"D-04": {
		title: "切替表を作り、作業の区切りを決める"
		satisfies: ["R-01","R-02","R-05","R-07","F-01","F-03","F-05","F-06"]
		text: """
			環境担当が配布元 SHA、候補と復旧用の wheel の出所・ハッシュ、同梱版印・inventory・タグ対応と入手性を照合。共有本体を変える前に独立環境の候補 CLI の絶対パスで dashboard list --json、data.result.repositories[] の各 main_checkout と担当が git worktree list --porcelain 等で確認した利用 root に個別の show を行う。未登録の申告先も補い、列挙・集計では GitHub に問い合わせない。非表示、repository 不明、同名別 clone も行を残す。registry_error は母数不明、読取失敗・不明な対応は保留。
			列は時点、登録名・repository、clone・root・branch・HEAD、担当、worker と保存・選択、候補/現行の識別子、両版・relation・reason、current / known-old / missing / unknown / unsafe 件数、台帳参照・確認者・状態、保留理由、対処・保全先・復旧用本体、PR と検査 SHA、再開可否。登録件数、識別済み repository 数、対象 root 数を別に計上。同じ root の二重計上を避け、旧版、凍結、要対応、未確認を独立集計し重なりを明記。要対応は許可済みで版や資産の対処が必要な行。変更可能とは限らない。
			統括と担当が日時を合わせ、新規開始を控え、処理の終了・保存・直接選択を確認。finish まで進めない worker には検証済み同版本体を独立環境に残し選択方法を確認する。稼働先の保全・継続が未確定、一覧の母数が不明なら延期。強制終了しない。次の起動から判定が変わり、旧版の finish や start が止まり得ることを通知する。
			"""
	}
	"D-05": {
		title: "許可した root を更新し、検査済みの差分を利用 branch に届ける"
		satisfies: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","F-01","F-02","F-03","F-05","F-06"]
		text: """
			事前に用意した更新用 checkout 一つを選ぶ。版が先行する間は対応する独立 CLI を使う。旧版で start が止まっても選択の偽装をせず installation 経路を使う。D-03 と show を確認後、既知旧版、同版の既知差分、許可された欠損補充は候補の installation update --target "$ROOT" --dry-run --json で計画を確認。未導入は init の前提へ。本体が古い・不明なら本体を選び直す。改変・危険な実体は退避し手動照合。版印単独の修正は禁止。
			適用は許可・対象・差分を再確認し --dry-run を --backup-dir "$BACKUP" --yes に替える。全 worktree、Git 管理領域、パッケージの外、既存の物理親の下の未使用絶対パス。保全・復元検証、変更・退役と最後の版印公開を予定と実績で照合。PR に更新差分全体を載せ、保全物や選択は含めない。
			提供側 .github/scripts/specdock-ci-check.sh は指定 SHA のソース wheel、利用側 docs/ci/spec-dock-check.yml は版印由来の v タグで導入。検査対象は canonical check の HEAD または --commit。既知旧版だけなら警告、STATIC_ASSET_INVALID 等は CANONICAL_CHECK_FAILED / 7。タグ欠落による導入失敗は検査前。見本は共有最新版との差を検査せず既存 workflow は自動更新されない。対応する公開物のない開発版を同名の公開タグで代用しない。
			PR 検査合格を確認し、予定時刻に環境担当が検証済み本体を選ぶ。PATH と shim の --version、Dashboard の稼働版と登録同期の状態を個別に確認。登録先の版差でサービスを再起動しない。各担当が検査済み更新を利用 branch に反映し、各 root で show、更新の再計画、閲覧と通常変更の計画を照合する。match、init_only 以外が全て current、退役残なし、計画に変更なし、他の拒否なし、台帳確認済みの先から再開する。凍結先は内容不変と閲覧だけを確認する。
			"""
	}
	"D-06": {
		title: "途中停止と切り戻しを区別する"
		satisfies: ["R-03","R-04","R-06","R-07","F-02","F-04","F-05","F-06"]
		text: """
			展開を止め既に操作した先を一覧化。終了値、effects の成功・不明・未実施、HEAD・branch、選択、登録、保全物、残存資産を照合。操作の再送や自動復元はしない。許可を再確認して show と計画で残差を調べ、新規の明示操作を判断。版印だけでは完了としない。
			切り戻すときは対象別に保全した差分・編集を確認し更新 PR 全体を取り消す。対応する検証済み本体と組にし、取り消しの PR 検査と各 root の D-05 の再検査を繰り返す。旧 CLI の update による逆更新をしない。復旧に影響する未確認行があれば展開停止を維持し、他の対象は対応本体を分離。共有本体を一律に戻さない。
			"""
	}
}
compatibility: "公開 API や台帳の自動判定を追加しない。版一致だけの判定では同版の凍結や未知改変を保護できず、全件更新では作業を中断するため、担当による照合と対象ごとの操作を採る。"
risks: ["更新前の利用先は古い手順を持つ。統括は候補の配布資料を先に参照させる。試験用のタグ対応と見本の結果は本番での入手性や導入成功を保証しない。"]
