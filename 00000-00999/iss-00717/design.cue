package spec

current: """
	基点 3a730c5b0099c1a87b8b7158bee7d566bb42222d（以下 src/spec_dock/runtime/ 起点）。外部環境の 0.9.16 にはまだ experiment 群がない。
	application/experiment_source.prepare は作成時に正本 HEAD、製品 HEAD、保存済みの親列を読み、リンクを除いた正本の木を複製する。application/experiments.perform は登録・印を検査し、diff で initial と最終実体の patch を返す。removed は検索対象外。
	application/canonical_catalog.catalog_changes は CatalogLock 下で書込形式を検査し、例外時も finally で登録済みパスの changeset を発行する。複数ファイルのトランザクションではない。
	application/canonical_sync は排他下で保存・統合し、外で push する。保留しても changeset が消費され得る。同期競合ではリモートを元名に残しローカルを別名にし得る。application/canonical_work._wait_saved の消費・同期確認に、期待内容の照合を加える必要がある。
	"""
target: "通常側で比較値を発行し、統括の採否記録から最終候補を組み立て、独立再審査と実行直前の照合を経た選択だけを保存する。"

design: {
	"D-01": {
		title: "二つの入口と出力"
		satisfies: ["R-01","R-02","R-03","R-04","R-06","F-01","F-03"]
		text: """
			cli/catalog.py・options.py、help・completion と commands/canonical_dispatch.py の CANONICAL_HANDLERS に追加する。application で専用処理に振り分ける。既存 perform 末尾の remove への流入を許さない。通常の schema 4、ID の構文・完全一致、--project、--json 等は diff と同じ。入口と解決後の印検査、許可4操作、保護拒否と案内置換を維持する。
			- spec-dock experiment compare ID [--offline] は読取専用。競合も比較結果として succeeded/0、--dry-run は同じ結果で planned/0。effects=[]。--yes 不可。
			- spec-dock experiment adopt ID --decision FILE [--review FILE] [--yes]。--yes なし又は --dry-run は planned/0、予定だけを返す。計画では審査依頼用に --review を省ける（review_state=required、実行不可）。渡した審査記録は計画でも検証する。実行は --yes かつ --dry-run なしだけ。--offline は計画に限り、実行指定との併用は引数エラー。期待値オプション2種、固有引数の重複・不足、相対 FILE、構文違反は2。審査記録なしの実行は業務上の拒否（3）。
			specdock.cli/v2、data.kind=experiment。data.result に version=1、experiment_id、issue、ancestors、base、current、initial、experiment_sha256、comparison_sha256、rows（D-03）。adopt は selected（相対パス列）、decision_sha256、candidate（3ファイルの path・sha256 列）、review_key、acceptance_changes、review_state、review_sha256、changeset、saved_head を加える。未確定の値は null。文字でも同じ判断に必要な値を示す。失敗時の最小情報は D-07。
			既存の実験5操作のローカル限定を保つ。新しい実行だけが正本を変更し、通常の同期により通信・共有を伴うことを help の Reads/Writes/Does not/Effects と実例で区別する。
			"""
	}
	"D-02": {
		title: "二つの Git と三方向の入力を照合する"
		satisfies: ["R-01","R-02","R-04","R-06","F-01","F-02"]
		text: """
			infra/experiment_store.locked（clone 共通ディレクトリ）→ カタログの順に限る。読み取りは CatalogLock、書込区間はそれを内包する catalog_changes を使い、二重取得しない。ネットワーク・審査・同期待ちを排他内に入れない。
			records の ready 一件に対して hidden_destination、store.verify、infra/experiment_files.observe を diff と共有する。W と S の物理識別、両印、リンク、独立 Git、initial の系譜、index とファイルの検査を省かない。domain/experiment_patch.make_patch の全操作の全値に diff と同じ redact_text 一致検査を掛ける。出力対象の全相対名も検査し、変形時は全体を拒否。復元用の原値を CLI 引数から取り込まない。
			通常側で require_linked を通し、カタログの実パス・識別、正しい登録・ブランチ、現在のリポジトリを確認。SnapshotStore.load の保存済み構造で prepare 同様に Issue→Epic→Initiative の種類、異常なし、親列と記録の一致を確認する。観測時刻を明示し、対応する構造がなければ停止。ライブの最新性は主張しない。
			B は記録の base、C は今のローカル正本 HEAD。完全な commit として読み B が C 自身か祖先であることを要求。infra/experiment_git の環境隔離・tree・blobs を用い、scope_relative の3範囲だけを読む。B の通常ファイル全体が initial と等しく、リンク一覧が omitted_links と一致すること。E は observe.final。無視される新規は除外、追跡履歴があればディスクを優先する。HEAD・index だけに残る案は採用しない。
			C は保存済みの木を使い、3範囲の index・実体が一致しない間は比較も反映も止める。Git status だけに頼らず stage 0、全追跡の生バイトと mode、リンク文字列、無視されない新規を確認する。未解決 index、競合コピー、必須ディレクトリの欠損・表記違い、別名衝突、不正な階層・特殊物は拒否。無視される新規でも文書・検査入力と衝突するものは拒否。範囲外の未保存編集は取り込まない。取得の前後で HEAD と対象を再確認し、観測中の変化では結果を確定しない。
			"""
	}
	"D-03": {
		title: "比較表と固定値"
		satisfies: ["R-01","R-02","R-03","F-01","F-02"]
		text: """
			domain で B,C,E のパスの和集合を UTF-8 バイト昇順に並べる。各行は path、base/current/experiment（各々 {mode,sha256} 又は欠落の null）、classification、eligible、reason。比較は mode と原バイトの組、欠落は独立値。リンクは文字列だけを読み、B で省いたリンクは E に同名の実体がない場合に限り比較用に B を補い omitted=true とする。省略を削除に見せない。リンクに触れる行は選択不可。
			- B=C=E は unchanged。B=E≠C は current_only。B=C≠E は experiment_only。C=E≠B は same_change。残りは conflict。片側削除対編集や別内容の同名追加も conflict。別々のパスは独立に比較し、rename は削除と追加で表す。
			- eligible は experiment_only かつ正規の Issue 直下の指定3名のいずれかで B,C,E とも mode 100644 の通常ファイル。その他は分類又は対象外の理由を返す。これは行の資格だけ。conflict が一つでもあれば adopt は計画から全体を止める。行の非重複を理由に自動統合しない。
			H は SHA-256 小文字16進。ファイルは生バイト、構造は Python json.dumps(sort_keys=True, ensure_ascii=False, separators=(',',':'), allow_nan=False) の UTF-8、改行なし。experiment_sha256 は補完前の E の全 {path,mode,sha256} 昇順列の H。comparison_sha256 は {version:1,record_sha256:H(台帳の当該 object),repository:リポジトリキー,current:Cの完全SHA,experiment_sha256,rows} の H。時刻の再取得だけでは失効しない。別 Scope の保存でも C の SHA が進めばやり直す。
			"""
	}
	"D-04": {
		title: "採否の入力、候補検査と独立再審査"
		satisfies: ["R-02","R-03","R-04","F-02","F-03"]
		text: """
			統括が通常側の非公開領域に記録を作り保持する。FILE は実験・正本・Git 管理領域の外の絶対パス、リンクを経由しない所有者専用の単一リンク通常ファイル。UTF-8 JSON object、記載したキーだけを必須とし、重複キー、型違い、空白だけの文字列、不正なハッシュを拒否。ファイルの sha256 は原バイト。CLI は読取だけで採否記録を正本や台帳に追記しない。
			decision は {version:1,experiment_id,issue,comparison_sha256,author,decider,decided_at,items}。author は案の作成者、decider は統括。日時は UTC の YYYY-MM-DDTHH:MM:SSZ。items は B≠E の全パス（補完後）を一度ずつ含む {path,choice,reason} の列。choice は adopt/reject/defer。採用が1件以上あり全件 eligible であること。選択外は常に C。採用ゼロなら統括は記録だけを残し adopt は呼ばない。渡されても拒否する。
			検査は通常側の信頼済み CUE と配布型・リポジトリ型を使う。B,C と選択後の候補の3組について Issue の3文書を読み、各々 UTF-8、通常ファイル、同一対応 schema、Markdown 混在なしを要求。application/scope_check.check_scope_documents(kind=issue) 相当を隔離した一時コピーで行う。説明資料は各正本のもの（候補では C のもの）を使う。型・入力は固定し、外部 import・埋め込み等で未検査の内容を読ませない（Scope の3文書では import、@embed を許さず、外部モジュール取得を無効化）。一時領域は製品・正本・実験の外で破棄する。checked、評価結果あり、errors 空を要求。warnings はコードを示す。assurance の引下げは C から許さない。候補は canonical_sync_rules のサイズと秘密の検査も通す（既承認の例外を使わない）。
			各評価の requirements の ID 和集合を取り、各 ID の存在と acceptance の配列全体（順序・欠落を保持）の組を比較。B→C、B→候補、C→候補のどれかが異なる ID を acceptance_changes に昇順で返す。要素は {id,base,current,candidate}、後3者は各組の H。Scope を横断せず、3文書を統合評価する。ファイル名や行検索に頼らない。
			review_key は {comparison_sha256,decision_sha256,candidate,acceptance_changes,types_sha256,cue_version} の H。candidate はパス昇順、types_sha256 は配布型・追加型を区別した各型の相対名と原値 H の昇順列の H。計画でこの値を返す。統括は候補3文書の実物と H を照合して審査に渡す。条件の意味が説明や試験の変更でも変わり得るので、選択置換はすべて独立審査を経る。
			review は独立者の審査記録 {version:1,review_key,reviewer,reviewed_at,verdict,evidence,conditions}。reviewer は author、decider と異なる識別子（3者の識別子は英小文字・数字・ハイフンのみ、1〜64字）。時刻は同形式で決定以降。verdict は pass のみ受理。evidence は審査原記録の参照文字列。conditions は上記全 ID を重複なく過不足なく含む {id,reason,original_result,assessment} 列。元の試験結果又は未実施理由、変更の必要性、元の狙いと同等以上の検証を維持できる根拠を審査する。根拠がなければ通さず、目的変更は別の仕様判断に戻す。条件差がなくても conditions=[] と合格が要る。
			機械検査は書式、固定値、別 ID、判定と全件対応まで。統括が独立した担当への依頼・戻り経路と原記録を照合し、本人性、理由の妥当性、過去の失敗を隠していないことを確認する。自己申告の別名・偽造や自然言語の意味を CLI 単独で判定する保証はない。
			"""
	}
	"D-05": {
		title: "通常側で置換直前に照合し、選択分を一つの変更記録にする"
		satisfies: ["R-03","R-04","F-02","F-03","F-04"]
		text: """
			application で計画と同じ検査を実行時も行う。計画時を含め登録済みカタログと同期状態を確認し、登録不一致・未確認・停止・対象の hold・既存の重なる未消費 changeset を拒否する。型と照合した原バイトを手元に固定し、再読した sidecar の内容をそのまま流し込まない。
			実行では D-02 の順に store.locked と catalog_changes(catalog, command="experiment adopt", origin="command", timeout=10) に入り、変更前に D-02〜04 の入力を再取得する。実験 ID、印、リンク、構造、実体、C の完全 SHA、比較値、候補、型・ツール、両 FILE の原値と審査対象、同期の前提を全て再照合する。検査済み入力に差があれば一つも置かない。再評価が必要ならロックを解いて比較から戻す。
			infra は検証したカタログからディレクトリ fd と O_NOFOLLOW で正規の bucket/Issue を開き、名前と device/inode を照合する。経路の差替え、マウント境界、通常ファイル以外、複数リンク、別名、所有・権限異常を拒否。changes.staging() の同一ファイルシステム内で排他的に用意し、既存の通常アクセス権を保って内容を検証し fsync。未公開の一時物は自分のものだけ片付ける。
			パス昇順、各置換の直前にも親・対象の識別と期待する現行バイト、既済分は候補、未済分は C であることを再確認。fd 相対の原子的な置換を一件ずつ行う。成功ごとに直ちに効果を残し changes.add(カタログ相対パス) を行い、ディレクトリを同期し再読する。全体の事前検査後の異常では先に進まず、finally の changeset には確定した分だけを渡す。選択外のパス・Scope 全体を登録せず、delete は呼ばない。
			"""
	}
	"D-06": {
		title: "同期と内容の二段階の確認"
		satisfies: ["R-04","R-05","F-04"]
		text: """
			changes.written.name を捕捉し両方の排他を解放する。canonical_work の _wait_saved、_saved、_require_saveable 等の保存確認部分を共用する（必要なら application に切り出し、work finish の挙動は維持）。request_sync_now は促進だけ。全登録先の通常周期が起動し得る。直接の Git 操作による保存、独自の push、work finish や GitHub の変更はしない。
			対象 Issue の場所と changeset 名で同じ期限（180秒、2秒間隔、外部呼出は --timeout）を使う。開始以後の周期で consumed_changesets に当該名、remote_contains_head=true、state.head と現 HEAD が同じ、未保存なしが必要。促進要求が届かなくても条件成立まで待てる。保留・停止・状態読取不能・時間切れは成功にしない。
			確認後、短い CatalogLock 下で require_linked、同じカタログ、同期状態と HEAD を再確認する。saved_head が C の子孫、対象に未保存・競合コピー・保留なし、保存木と実体が全3文書について候補と同じ mode・生バイトであること、型・検査入力の一致と D-04 の候補検査成功を再確認する。再検査の前後も HEAD と実体を照合。観測後の将来の更新は保証しない。正常時だけ succeeded/0、review_state=passed と D-01 の証跡を返す。
			"""
	}
	"D-07": {
		title: "段階と効果を失わない終了規則"
		satisfies: ["R-04","R-05","R-06","F-01","F-02","F-03","F-04"]
		text: """
			既存の入口・canonical・CUE ツール診断はコードと通常の終了値を維持。実験固有では未知・removed が EXPERIMENT_NOT_FOUND/4、競合・変更検出・不整合・証跡拒否・秘匿・候補の検査不合格は EXPERIMENT_BLOCKED/3、読み書きや Git 実行障害は EXPERIMENT_IO_FAILED/5。無変更確定時は failed、effects=[]。保存確認不能は CANONICAL_SAVE_UNCONFIRMED、保留は CANONICAL_SAVE_HELD。事後の内容不一致は EXPERIMENT_BLOCKED。
			実施時は catalog.replace（相対パスごと）、catalog.changeset（発行名）、catalog.save_confirm（確認版）の順で Effect を積む。確認済み succeeded、成否不明 unknown、失敗確定 failed、未着手 not_attempted、対象不明は null。予定では planned のみ。同期の結果は確認できた範囲だけを示す。先頭の置換自体が不明でも unknown とし、後の finally 失敗でも既済分を消さない。最初の原因を error.code に残し、二次障害は別の診断にする。
			失敗で succeeded 又は unknown が一つでもあれば必ず partial/6。変更記録だけを成功判定の根拠にしない。公開前の準備用一時物は効果に数えず、片付け不能の残存物は段階と共に報告する。捕捉可能な例外は presentation/envelope.OperationResult に集約。強制終了では結果の返却を保証しない。
			失敗時も ID、段階、既知の比較値・選択・記録名・確認版、安全な残存先と確認手順を示す。共通の秘匿を保ち本文、判断の自由記述、CUE や Git の生の入出力、変形したパスを診断に流さない。実験内の拒否は既存の専用復旧を優先する。
			"""
	}
	"D-08": {
		title: "配布する統括手順"
		satisfies: ["R-01","R-03","R-05","R-06","F-01","F-02","F-03","F-04"]
		text: """
			提供元 src/spec_dock/assets/spec_dock/docs/{canonical,reference_cli}.md を先に更新し、static-inventory.json で旧ハッシュを保って現行値を合わせる。隔離した新規 consumer で提供元と一致することを確かめ、S-05 をこの worktree の対応する追跡済み静的文書の同期手順とする。spec-dock/docs/ の対応する写しは既存差分がないことを確認してから同じ内容にそろえ、バイト一致を検査する。既存差分があれば上書きせず統括に戻す。既存の実効権限・事後照合の前提を残し、通常側で show・diff、canonical status と scope show、compare、D-04 の記録例、adopt の計画、独立者による候補の実物確認、--review 付き再計画、--yes、scope check と保存版の照合まで示す。正本の確認・審査中に更新があれば再比較する。
			統括は非公開の採否記録・検査結果と終了時の JSON を対応付けて残す。採らない場合・比較しかできない対象も理由と次の判断者を残す。競合は両方を保ち通常の仕様変更で別途判断する。部分失敗・中断時は同期が一部を既に共有し得る。canonical status、変更記録、保存済みの各値、競合コピー、実験を先に確認し、機械的な再実行や正本の Git による巻戻しをしない。
			秘匿で止まった場合に diff を迂回して取り込まない。回収が必要な場合や完了後の後始末は対象と実パスを非公開で確かめ、既存 experiment remove ID --path W --save を計画してから別途 --yes。実験を消す効果を明示する。保全先を入力にも成功条件にもせず、既存の案内・表示は iss-00747 に委ねる。
			"""
	}
}
compatibility: "台帳、印、diff v1、remove、カタログ形式、同期規則と既存診断は互換。新しい CLI のみ追加する。S-05 の静的文書以外の dogfood 更新、外部 CLI の入替え、他 worktree への導入は行わない。"
risks: ["ファイルごとの置換の間の中断や、最終照合と置換の間の非協調書込は完全には防げない。統括が編集を止めて実行し、部分失敗や応答なしでは現物を優先する。","独立性と意味の審査には信頼できる通常側の運用が必要。悪意ある管理者・clone・ツールや他端末の同時変更に対する認証・分散ロックは提供しない。"]
