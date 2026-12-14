package spec

current: """
	基点 3a730c5b0099c1a87b8b7158bee7d566bb42222d。以下、実装は src/spec_dock/runtime/ 起点。
	application/experiments.py の hidden_destination は W/S を検査し、public_effects は一部の経路だけを覆う。application/experiment_remove.py は common_dir 由来の絶対パスを saved・効果・障害詳細に設定する。presentation/envelope.py は JSON と文字の双方で値を秘匿する。成功時のパスが別の場所に化け、例外や残った台帳の表示にも同じ危険がある。
	infra/experiment_removal.py の preserve は復元結果を先行する観測値と比較する。観測後に初めて preflight で全体の digest を取るため、変化後のコピーと古いパッチがそれぞれ自己一致してしまう。
	"""
target: "操作対象は非公開の原値で照合し、公開する回収情報は書込みより前に確定する。削除の根拠は、実際に読み戻した保全物と変更のない現物の両方とする。"
design: {
	"D-01": {
		title: "同じ製品 clone の Git common dir と ID で保存先を表す"
		satisfies: ["R-01","R-03","F-01"]
		text: """
			C は操作対象の通常 checkout の ProjectContext.common_dir。ID は引数・台帳で検証済みの完全な実験 ID。L は spec-dock-experiments/v1/saved/<ID>（末尾 / なし）、A は C/L。W の .git、呼出元の cwd、仕様の独立 Git を基点にしない。
			採用案は同じ clone に限定した相対参照。既存の --save と非公開の原値を維持でき、clone 名だけが秘匿対象の場合にも回収できる。絶対パスが変形したら計画から一律拒否して手動回収を促す案は単純だが、公開 diff を拒否された既存分まで検証付きで回収する手段を失う。共通秘匿を外す案は秘密を露出する。saved に裸の相対文字列を入れる案は旧利用者が cwd に結合し得る。
			従って --save の公開参照を saved_ref = {base: "git_common_dir", relative: L, experiment_id: ID} とする。通常名でも付ける。saved は秘匿で不変なら A の絶対文字列、変わるなら null。後者でも disposition=save のまま。保存を伴わない通常の結果は saved=null、saved_ref は付けない。
			--save の計画・成功は data.result、removing を読む show は data.result、list は該当 items 要素に置く。失敗時は D-02 で参照を確定した時点以降なら error.details に同じ組を置く。それ以前は両方を省く。占有先・計画・途中の参照は候補位置しか示さない。検証済み成功と取り違えないよう、失敗時は必ず現物確認を促す。removed は従来どおり一覧外、show は4。
			experiment.save.create と experiment.save の effects[].target は全状態で同じ公開 saved（変形時 null）。kind・順序・status と効果の件数は維持し、同一応答の saved_ref で特定する。文字の結果にも同じ組を載せる。文字の効果で null の target は従来どおり省く。失敗時は D-03 で補う。
			"""
	}
	"D-02": {
		title: "返すパスの検査を一つにし、計画と適用で共有する"
		satisfies: ["R-01","R-05","F-01","F-02"]
		text: """
			application の実験処理に非公開の記録と公開用の写しを分ける処理を置く。除去の前提検査、args.path の原値一致を経て、--save は store.private_dir(common, "saved")（作成なし）から A を得る。占有の判定より前に、A が想定した絶対パス C/L と文字列で一致し、L は固定要素と正規 ID だけ、参照の全値が redact_text で不変であることを検査する。saved と両保全効果に同じ安全な値を割り当て、障害用の Progress にもこの公開情報を保持する。書込みを伴う private_dir、mkdir、台帳遷移、削除に先立ち、計画・適用共通でこの組を確定できなければ F-01。占有や危険な親は上書きせず拒む。
			以後、実操作・保存する v1 記録の saved は原値 A のまま。公開情報を台帳、record.json、操作先、照合入力に逆流させない。結果・例外・効果を同じ規則で投影し、再計算した絶対値や例外文から位置を再掲しない。保全中に失敗しても確定した参照を残す。
			既存の台帳も records の読取時に phase と disposition と saved を照合する。creating/ready は後二者が null、removing/removed は save + A または clean/discard + null のみ。矛盾する値や別の場所を示す文字列を信用せず台帳不整合として3、効果なし、誤参照なし。removing の save は、W が消えていても同じ規則で参照を作る。台帳の記述だけで保全完了とはしない。
			全5操作で台帳・管理領域由来の絶対パスも確認する。変形する記録の effect.target は null、障害詳細の変形する record・W・S は省き、identity 内のパスが変形するなら公開 identity 全体を null とする。C の変形だけでは通常の W/S や editable を変えない。パスを含み得る reason と診断は D-03。共通の render_json_v2・render_text の秘匿・エスケープは維持する。
			W/S 自体が変形する場合の #716 の制限を優先する。create は計画から予約前に3、既存分は recovery_view で両パスと identity を null、編集不可、ID と非公開台帳照合の案内を残す。diff と --save 以外の remove は拒否。正しい --path での --save にも全ての安全検査と保全先表示を適用する。通常の W/S でもパッチのパス・内容が変形する公開 diff は3、効果なし、remove --save の案内を残す。
			"""
	}
	"D-03": {
		title: "原因、段階、原値照合の案内を分ける"
		satisfies: ["R-01","R-02","R-05","F-01","F-02"]
		text: """
			run_experiment の既存の failed/partial 経路を対象とする。Progress.stage は初期 preflight、書込中は効果の kind、書込後の再照合中は verify。JSON の error.details.experiment_id（list は null）と stage を保ち、実験の文字エラーに限り stderr に experiment_id=<ID または null> stage=<段階> を付ける。details の安全な残存先と saved_ref の3値、公開 saved もあれば同じく stderr にエスケープして出す。共通のエラー行、回復行と効果の stdout は維持。引数・通常解決・他コマンドは変更しない。
			error.code は F-02 に従う。--save の失敗理由は error.message と文字エラー行で共通の固定文を使う。少なくともパス不一致、実験の印・リンク不一致、製品変更、S の不整合、保全先占有、参照を安全に表せない、途中変更、保全検証不一致、Git 実行失敗、保全書込 I/O を相互に区別する。未分類は整合性違反と I/O を分け段階を併記。失敗点で理由を付けて上位へ伝える（例として ValueError/OSError の派生型で区別し、Git の非0・起動失敗・timeout は Git 障害）。例外文字列の部分一致に頼らない。
			progress.hidden の文は追加の recovery.instructions に置く。保全時と秘匿を要する診断・観測理由は安全な固定文と検証済み項目だけで構成し、生の例外文、stderr、変形した絶対パスを含めない。位置が未確定なら ID と台帳照合の案内だけで位置を補う。非公開原値の確認を促し、リンク修復や権限拡大を促さない。
			"""
	}
	"D-04": {
		title: "台帳の列挙とリンクの実体検査"
		satisfies: ["R-04","R-06","F-02"]
		text: """
			list は records の検証と removed の除外後に ID キーを sorted して inspect_record へ渡す。拡張子やロケールで並べない。未完了・欠損を飛ばさない。
			infra/experiment_store.py の verify で LINK を lstat し symlink でなければ不整合。readlink の文字列 .agent/experiment-spec と解決先 S の両検査を残す。読取時に非リンクと判明する EINVAL も不整合。欠損は FileNotFoundError の区別を残し、権限等の実障害は OSError とする。ready の list/show は通常の観測成功/0 の中で欠損は missing、種類違い・読取不能は invalid、全て編集不可。diff/remove は欠損・不一致で3、実障害で5。効果発生後の再検査なら同じ原因コードで6。秘匿対象の編集不可表示は D-02 を優先する。
			"""
	}
	"D-05": {
		title: "観測の前後を結び、保存した木から復元を検証する"
		satisfies: ["R-07","F-02"]
		text: """
			--save は store.verify（マウント等を含む）後、observe の直前に S 全体の store.digest を取る。観測後の removal.preflight が返す digest と一致することを計画と実行で要求する。異なれば3、保全先新設も削除もなし。実行時はさらに preserve のコピー元 manifest がこの値に対応することを確認する。対象は .git、index、無視ファイルも含む相対名・種類・モード・内容。最初の観測を捨てて後の値でやり直さない。
			独立コピーの manifest と Git 完全性、保存した記録・manifest・patch の再読検査を維持する。初期木はコピーの initial から読み、patch.json を適用する。復元結果を観測時の final と、実際のコピーから再収集した差分対象の最終木の両方に突き合わせる。#716 D-05 と同じく初期・HEAD・index のいずれかで追跡したファイルと無視されない新規だけを対象とし、管理用の印と .git は除く。元の観測で無視と判定した新規の相対名集合を内部で固定し、コピーの場所による Git 除外設定の違いで対象を変えない。コピーの全ファイルを列挙して余分・欠損も検出し、final のキーだけを読む検査にしない。
			元とコピーの一致、復元一致、同期を通してから removing へ進む。verify_saved でコピー全体の digest と記録・manifest・パッチの一致を、preflight 等で台帳と製品・S を、removing の前後（削除直前まで）で再照合する。計画を再利用せず --yes は最初から検査する。
			途中の元の変更や検証後の差替えは BLOCKED、コピー自体の作成・復元検査失敗は既存の IO_FAILED（いずれも EXPERIMENT_ 接頭辞）。書込開始後は Progress.writing の成功・不明を保持して F-02。保全失敗なら ready、removing 公開後の再検査失敗なら removing のまま、どちらも W は消さない。削除自体の成否不明や removed 更新失敗時は残存を断定しない。
			"""
	}
	"D-06": {
		title: "配布する終了手順と旧表示からの回収"
		satisfies: ["R-03","R-01","F-01","F-02"]
		text: """
			src/spec_dock/assets/spec_dock/docs/canonical.md の終了手順を spec-dock experiment remove ID --path W --save で確認後、同じ指定に --yes を追加する形に直す。reference_cli.md にも表示契約を示し、assets/static-inventory.json の該当項目を更新。既存の CLI help の --save 例と照合する。
			旧出力の絶対パスをそのまま使わず、実行した製品 clone の通常 checkout で git rev-parse --path-format=absolute --git-common-dir により C を非公開で確認する。ID と C 内の spec-dock-experiments/v1/records/<ID>.json の原値、L、保全物の record.json の ID・Base・initial、manifest、パッチ・コピーを照合する。旧版の削除済み ID もこの手順で扱う。別 clone、リンク、不一致、不明、途中なら自動適用や再削除をせず統括が退避・調査。台帳原値や無視ファイルを共有しない。
			"""
	}
}
compatibility: """
	specdock.cli/v2 と台帳・パッチの版1、格納場所、既存の通常パスと効果の形を維持。saved_ref は実験固有の追加。秘匿対象での saved や identity、効果の対象が null になる点は、文字列を必須とした試用クライアントには非互換。実験機能は未リリースで、誤った場所を返す既存の振る舞いを残さない。利用者は disposition、状態、参照の基点と ID を検査し、null を cwd や保全なしと解釈しない。旧応答で参照がなければ D-06 に従う。共通の JSON 型や他コマンドに項目を追加しない。
	"""
risks: ["最終確認後の外部変更を原子的に防ぐ仕組みはない。編集停止と同一 clone の排他を継続し、異常時は保全物と現物を残す。"]
