package spec

current: """
	基点 4055eb6de198587bb3ee8c3e95e5c8225c091d6d。以下 src/spec_dock/runtime/ 起点。導入済み 0.9.16 の help にはまだ experiment がない。
	application/experiment_source.prepare が code（製品）と base（正本）を固定し、create が独立 Git の initial を別に作る。
	infra/experiment_store.records は records の名前とキー集合を検査する。application/experiment_compare.observe_locked は台帳全体の digest を比較値に含める。
	application/experiment_remove.remove は worktree と sidecar を消し、台帳を removed にする。既存 list/show はその ID を除く。ID は再利用しない。
	"""
target: "通常の統括が提案の版と試行の判断を順に保存する。一つの論理参照から判断と依頼を読み返せる。"

design: {
	"D-01": {
		title: "通常の schema 4 checkout に三つの入口を加える"
		satisfies: ["R-01","R-02","R-03","R-04","R-05","F-01","F-02","F-03"]
		text: """
			cli/catalog.py・options.py で次の語彙、help、completion と変更系の区別を定義し、commands/canonical_dispatch.py の CANONICAL_HANDLERS から専用の application に渡す。experiments.perform の末尾の remove に流さない。ID は create と同じ exp-[a-z0-9][a-z0-9-]{0,58} の完全一致。選択やブランチから補わない。
			- spec-dock experiment request ID --stdin [--yes] は依頼一版、experiment record ID --stdin [--yes] は判断一件を受ける。入力は標準入力の EOF までの UTF-8 JSON object 一つ。端末入力は拒否し、質問しない。引数や入力パスに本文を取らない。入口の保護・宣言解決後、排他の前に読み切る。
			- spec-dock experiment history ID [--ref H] は全履歴を保存順に、又は H（行の sha256）に一致する一件を返す。判断一件のときは対応する依頼も先に返す。--yes は不可。読取・計画はディレクトリを作らない。
			共通指定は既存の実験と同じ。--offline の有無にかかわらずローカルのみ。構文、ID、H（小文字16進64桁）、固有指定の重複・不足、--expect-current/--expect-backend は引数エラー2。書込2操作を MUTATING_LEAF_PATHS に含め、--yes なし又は --dry-run は同じ検査だけを行う。--yes かつ --dry-run なしだけが記録を公開する。既存の writer 前提を保ち、実施時は context.require_writer() を通す。
			commands/runtime_dispatch.py の入口と解決後の印の検査を維持。実験 worktree（W）と sidecar（S）の内側、通常側との --project の交差、壊れた印でも既存の CANONICAL_EXPERIMENT_CHECKOUT/3、effects=[] と復旧案内を優先する。許可4操作は増やさない。
			"""
	}
	"D-02": {
		title: "依頼の入力と、確定したといえる範囲"
		satisfies: ["R-01","R-02","R-04","F-01"]
		text: """
			domain で両入力と保存済み行を検査する。以下の object は挙げたキーだけがすべて必須。重複キー（入れ子も）、不正 UTF-8、BOM、孤立サロゲート、非有限数、型違いを拒否。整数は bool を除く0〜2^53−1。以下で型の指定がない値は文字列。文字列は空白だけ不可、制御文字と改行不可。Unicode の空白を前後から除いて「未定」「未確定」「適宜」「TBD」「十分に小さい」と一致する依頼の自由記述は不可。値を書き換えて通さない。
			依頼は {version:1,experiment_id,revision,brief,assignee,issue,code,base,worktree,authority_ref,terms,check}。version は形式の整数、revision は ID ごとの正整数、初回1、次から直前の依頼版+1だけ。ID はコマンドと同値。issue は正規 iss- と5桁以上の数字。brief は通常依頼の {ref,sha256}（原ファイルの生バイトの H）。assignee は担当を特定する名、authority_ref は決定・委任の出所を指す文字列。権限や資格情報自体を渡さない。
			worktree は W の正規絶対パス（単一の / から始まり、空成分・.・..・末尾 / なし）。code と base は個別に git: に続く小文字16進40又は64桁の完全な commit ID、又は sha256: に続く H。後者の対象は対応する commit の生の本文（git cat-file commit の出力全バイト、改行を含む）。initial や今の HEAD と混同しない。成果物の sha256 は成果そのものの生バイトに対する値。
			terms のキーは次の七つ。
			1. purpose は結果によって決めること。
			2. hypothesis は {prediction,refuted_if}。予想と外れたと分かる観測。
			3. change は変更可能な対象名の非空配列。
			4. keep は維持する対象名・条件の非空配列。両配列で前後空白除去・NFKC・casefold 後の空、重複、交差を拒否する。
			5. evaluation は {metric,method,criterion,mandatory_checks}。対象、測り方、合否の線、必須条件の検査。criterion は {operator,value,unit}。operator は lt/le/eq/ge/gt、value は先頭に - を付けてもよいの十進文字列（整数部必須、小数点以下は1桁以上、指数なし、ASCII）、unit は単位。二値の試験は合格数などで表す。閾値だけで必須条件の検査を省かない。
			6. budget は {trials,seconds,cost,cost_unit}。回数と秒は正整数、費用は最小単位で非負整数、単位は明記。追加費用ゼロ可。
			7. stop は停止の条件の非空文字列配列。最初に一つでも成立したら止める。
			check は {by,settled,observable,consistent}。統括の識別子と三つの真偽値。すべて true を要求。通常依頼と七欄を通読し、曖昧な表現、反証できない仮説、実際に測れない線、別名や包含関係での衝突、予算・停止条件の矛盾が一つでもあれば統括は true を付けず着手不可とする。形式検査は自然言語の正しさ、証拠の真偽、許可を保証しない。
			"""
	}
	"D-03": {
		title: "判断入力と試行の対応"
		satisfies: ["R-01","R-02","R-03","R-05","F-01"]
		text: """
			判断は {version:1,mode,experiment_id,revision,request_sha256,trial_id,decision_id,at,decider,stage,decision,reason,evidence,baseline,actual,validity,result,spent,remaining,next}。
			mode は measurement（測定の判断）又は stop（固定した依頼に対する停止の判断）。依頼 ID は experiment_id。revision と request_sha256 は最新の依頼の版と行の H に両方一致させる。旧版は参照専用にし、差し替え前にその版の判断を記録し切る。trial_id と decision_id は各々 [a-z0-9][a-z0-9-]{0,63}。試行は (ID,revision,trial_id) で識別し、別版の同名は別試行。着手前の停止にも予定した試行の ID を使う。未割当の場合だけ予約語 before-trial を使い、これは stop 専用で試行の実施を表さない。decision_id は実験全体で一意、同じ内容の再投入も同じ ID なら拒否。同じ試行に別の判断を追記できる。訂正は元の参照を reason に残した新しい判断。旧版の誤りが後で分かったら当時の結果を採用せず、新版で再判断する。
			at は実在する暦日時 YYYY-MM-DDTHH:MM:SS と Z 又は ±HH:MM（00:00〜23:59、-00:00 不可、秒00〜59）。記載した時差を保つ。decider・stage・decision・reason・next は判断者、段階、判断、理由、次の処置の文字列。段階の体系を新設しない。
			measurement の evidence は {artifact_ref,artifact_version,measurement_ref,measurement_sha256,baseline_at,actual_at}。成果の所在と版（git:完全 SHA 又は sha256:H）、測定資料の所在と生バイトの H、資料内の基準と案の位置（行やセル、欠測なら値が入るはずの位置）。参照を開かず、統括が別途保全・照合する。
			measurement の baseline と actual は単位つきの観測文字列、欠測時のみ null。validity は valid/missing/invalid。いずれか null のときだけ missing、両方あれば valid 又は invalid。result は「支持」「反証」「判定不能」の一つ。missing/invalid は判定不能だけを許す。比率の分母がゼロなど無効な観測は判断者が invalid とする。valid でも差が決まらなければ判定不能可。意味の評価、必須条件、証拠の位置の実在は判断者が確認して reason に根拠を残す。
			stop は判断対象を依頼に限り、decision は「停止」、result は「判定不能」、validity は unverified 固定。どれも他の値を拒む。evidence は上記6キーに stop_ref を加える。stop_ref は必須の {ref,sha256,location}。中断の根拠となる非公開資料の所在・原バイトの H・箇所（例は時間切れの時計記録、依頼の不足箇所、印の照合失敗の診断）。資料自体がないときも、統括が観測事実のみのメモを保全し参照する。日誌に判断を写さない。
			stop に限り、成果の2キーは未作成・確認不能なら両方 null、測定資料の4キーもなければ全て null とし、その場合 baseline と actual も両方 null とする。ある場合は各組を measurement と同じ形式で残し、観測値は各々得たものを記し未取得・確認不能は null。いずれの欠落も reason に事情を記す。停止を測定結果や実験との対応の証明に使わない。測定を伴う通常判断の欠測は従来どおり measurement の missing とする。
			両 mode とも spent と remaining は各 {trials,seconds,cost}。依頼の単位による当該版での累計と残りの非負整数。各軸で累計は前行（同じ版の直近判断、なければ0）以上、残りは max(上限−累計,0)。同じ試行への再判断で自動加算しない。超過時にも実際の累計を残し、停止後の判断も記録できる。隔離異常などで消費が不明な stop に限り不明な軸は累計と残りを対で null として理由を残す。以後はその軸の直近の既知値を累計の下限とし、消費が確かめられるまで測定を再開せず残りを予算に使わない。改版で予算が復活しないよう、統括は従前の消費を引いた繰越枠又は別途決定済みの新しい枠だけを次版に記す。回数・時間又は使用が必要な費用の枠がなければ実施を止める。新しい記録を実行や延長の根拠にしない。
			"""
	}
	"D-04": {
		title: "提案を実験の作成から分離し、判断時に台帳を照合する"
		satisfies: ["R-01","R-02","R-03","R-04","R-05","F-01","F-02"]
		text: """
			application は git_timeout と infra/experiment_store.locked(common) の中で履歴、入力、必要な場合のみ台帳の順に対応を検査して公開まで直列化する。入力の読み取りだけは D-01 の順。新操作は既存7操作を暗黙実行しない。
			- request は台帳に ID がなければ未登録の提案として保存できる。物理的な場所・基点の実在を認定せず、実験の予約も作成もしない。登録前の差し替えも別版。create は従来どおり依頼を読まないため、同じ ID の別条件で作成しても古い提案は自動で結び付かない。
			- 登録済みの request と measurement の record は ready が必要。両 mode の record は対応する依頼が必須。ready を要する場合のみ、store.records、hidden_destination、store.verify と infra/experiment_files.observe を用い、両印、リンク、物理識別、独立 Git、initial の系譜と編集状態を diff と同じく検査。ID、issue、worktree、code、base を対象の依頼と照合する。git: は台帳の値そのもの、sha256: はその完全 SHA で infra/experiment_git.git を使って得た commit 本文の H と照合（code は製品、base は require_linked のローカル正本。取得できなければ停止）。今のブランチから補完しない。公開直前にも台帳と対象を再確認する。
			- creating/removing/removed、物理不一致では request と measurement は書けない。登録と違う提案は過去のまま保存し、一致する依頼を再確認して新しい版で固定し直す。登録済みの W・基点を変更して再実験するには新 ID が要る。
			- stop の record は未登録、登録途中、物理不一致、削除中・削除後も履歴にある依頼だけに結び付ける。入口での印の検査後は対象の台帳・印・W・S・正本を参照せず、実体の照合も復旧も試さない。D-01 の通常側限定、書込前提、履歴の安全検査と排他、ID・最新版・依頼 H・判断の一意性・予算の検査は維持する。measurement の拒否から自動変換しない。履歴自体が信用できなければ停止判断も書かず F-02。統括は停止して資料を保全し、履歴の安全を回復してから記録する。
			- history は台帳・W・S・正本の有無によらず ID の履歴だけを検査する。過去に入力された値として返し、今の実験との一致を主張しない。実験を消しても履歴は消さない。remove --save の中身にも入れない。
			"""
	}
	"D-05": {
		title: "clone 内に一つの追記履歴を原子的に公開する"
		satisfies: ["R-01","R-03","R-05","F-01","F-02","F-03"]
		text: """
			infra の専用ストアを製品 Git common dir 直下の spec-dock-experiments/v1/history/<ID>.jsonl とする。records の兄弟。従来の台帳を拡張するとキー検査と比較値が変わり、S に置けば案に混ざり削除で消える。カタログ、Git の追跡対象、同期登録、日誌、別の TSV には置かない。統括が管理するローカル資料。clone の喪失には耐えない。
			一行は {kind,seq,previous,payload,sha256}。kind は request 又は record、seq は1始まりの連番、previous は一つ前の行の sha256（先頭だけ null）、payload は検査済み入力そのもの。sha256 はそれ以外の4キーの object に domain/experiment_comparison.digest を適用した値。行全体も同じ json.dumps(sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False) の UTF-8 に LF 一つを加える。行番号・時刻だけで参照しない。
			読取と書込の前に全行の正規バイト、末尾 LF、順序、連鎖、ID、入力の型、依頼と判断の関係を先頭から検証する。過去行に現在の台帳条件を再適用しない。既存の空ファイル、途中行、未知の版、破損では全体を拒否。以前の参照があれば --ref で末尾喪失も検出できる。履歴単独では正常な末尾ごとの切詰め、ファイル全体の消失、管理者の再計算を検出できない。参照が失われた場合は初版を投入し直さず保全・調査する。
			信頼する通常 clone と同一利用者の協調操作を前提にする。common からディレクトリ fd 相対、各要素 O_NOFOLLOW、実効所有者、配下は所有者専用、別マウント・別名・非通常ファイル・複数リンクを拒否。private_dir の検査に加え open 前後の実体と正確な名前を照合。初回の実行だけ不足する親を0700で作り親を fsync。既存の台帳・保全物を編集しない。
			一件の入力、正規化後の一行（LF 込み）、全履歴はそれぞれ1 MiB、2 MiB、64 MiB 以下。上限+1で読取を打ち切り、超過・深すぎる JSON（コンテナ8段超）を無変更で拒否する。満杯なら統括に返し、履歴の切捨て・自動分割をしない。
			同じディレクトリに0600の一時ファイルを排他作成し、元の全バイトと新しい一行だけを書き、fsync・再読検証。宛先の同一性、元バイト又は不在を再照合してから一回の原子的 rename で公開、親を fsync し再読照合。元行の更新・削除 API は作らない。未公開の自分の一時物だけを片付ける。中断時に残った一時物を採用・上書きしない。非協調の同時差替えや OS 権限の強制は保証しない。
			"""
	}
	"D-06": {
		title: "結果・日誌の参照と失敗時の効果"
		satisfies: ["R-01","R-02","R-03","R-04","R-05","F-01","F-02","F-03"]
		text: """
			通常の文字出力と specdock.cli/v2。成功・計画の data.kind=experiment、result は {version:1,experiment_id,execution_authorized:false,entries}。false はこの操作が許可を一切付与しない意味。各 entry は D-05 の行。書込は予定又は実績一行、history は D-01 の順。文字でも全項目と許可なしを確認できる。history --dry-run の共通 can_apply・blockers は参照操作だけに対する値。計画は planned/0、実行・読取は succeeded/0。判断の参照は同じ clone での experiment history ID --ref H。日誌には clone の識別とこの参照だけを書く。計画時の参照は保存前なので日誌に使わない。
			全入力・保存行の全文字列について presentation/envelope.redact_text が変える値、および共通秘匿で値が変わる構造は保存・表示を拒否する。秘匿を弱めず、成功時だけ（計画含む）非公開の本文を通常側に返す。秘密の混入を全て検出するものではない。失敗は本文、stdin、生の例外・パス・Git 出力を出さず、ID、段階、固定の項目名・理由、既知の安全な行 H、残存物の有無と照合手順を示す。
			入口の既存エラーを維持。実験固有では measurement の登録なし、両 mode の record の履歴なし、history のファイルなし又は --ref 不在は EXPERIMENT_NOT_FOUND/4。入力不備、版・登録の不一致、登録を要する操作での未完了・removed、危険な配置、破損、秘匿、排他競合は EXPERIMENT_BLOCKED/3。I/O・Git 実行障害は EXPERIMENT_IO_FAILED/5。効果なしの失敗は failed、effects=[]。読取は常に効果なし。
			書込の効果は不足親の作成（experiment.history.mkdir、親ごとの相対名）と公開（experiment.history.append、ID と H）。計画は planned のみ。失敗時は確認できた変更を succeeded、確定できないものを unknown とし、一つでもあれば原因コードを保って partial/6。rename 前で変更なしなら元の履歴のまま。rename 後の同期・検証失敗は少なくとも unknown。準備用一時物は履歴に数えず、片付け不能なら残存を報告する。応答なしも含め、再送前に history と直前の版・判断 ID・H を突き合わせる。自動再試行しない。
			"""
	}
	"D-07": {
		title: "配布案内で許可と記録の境界を具体化する"
		satisfies: ["R-01","R-02","R-03","R-04","R-05","F-01","F-02","F-03"]
		text: """
			提供元 src/spec_dock/assets/spec_dock/docs/ の README.md、canonical.md、reference_cli.md、cli-redesign-guide.html に反映し、リポジトリ直下の README.md の件数も更新する。既存 C81 までを維持し request、record、history を C82〜84 として加え、全件表・件数・目録 static-inventory.json の新旧ハッシュを合わせる。S-05 をこの worktree の対応4文書だけの同期手順とする。隔離 consumer を確認後、既存差分がなければ spec-dock/docs/ の対応する追跡済み写しをそろえる。差分や並行変更は上書きせず統括に返す。
			help と案内で R-04 を明示。既存の「始める前」の手順・手運用への言及も有効化後の条件つきのものと明示し、現在は提案止まりとする。権限が不明なら止める。既存の実効権限の検証と前後の照合を省かず、実験側に履歴への書込権限を渡さない。新 CLI による仕様の Git 操作・製品への取込み・GitHub 操作・権限拡張はない。
			案内には架空の通常依頼と版の固定、B1〜B7 と三つの不足、測定前に history 全件から最新版を特定し show と現物に対して行う全項目再照合、変更時の停止・別版、反証条件→基準値→最小変更→実測→判定の順、三結果の完全な入力、未測定・隔離異常時の stop の完全な入力と未照合の意味、試行の都度の記録、参照だけの日誌、障害と削除後の読み方を載せる。非公開の入出力と証拠を保全し、判断を使う前に版と前提・証拠を照らす。欠測や無効は判定不能、必須条件合格かつ同条件だけで比較、全失格・同点に勝者を作らない。予算の自動延長なし。証拠だけを統括に返す。実験外の方法の判断は通常の依頼書・仕様に残す。iss-00717 の採否と独立審査は別の手続きで、試行の判断行から自動採用しない。
			"""
	}
}
compatibility: "台帳 v1、印、diff、比較値、adopt の入力、remove と保全物、カタログ、同期規則は不変。外部 CLI の更新や他の checkout への導入を含めない。"
