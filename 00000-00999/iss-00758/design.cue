package spec

current: """
	基点 687ea9002 の src/spec_dock/runtime/。application/dashboard_site.py の DashboardSite.view が保存済み StructureSnapshot と確認時点から DashboardModel を組み、RepositoryView に status、model、revision などを束ねる。unreadable では最後の正常モデルが残ることがある。structure はこの場合も200で通知を出す。summary はモデルが使える場合だけ200。
	domain/dashboard_model.py の child_stages は兄弟の部分木間にまとめるため、異なる Issue 同士の交差でも親が循環に見える。工程表に structure の stage.all/open を転用しない。A1 の domain/gantt.py が全体を計算済み。全起点の集合出力は最大二次なので structure の通常取得には載せない。
	"""
design: {
	"D-01": {
		title: "同じ受付を通り、指定リポジトリの一回の観測から返す"
		satisfies: ["R-05","R-06","R-07","F-02"]
		text: """
			application/dashboard_http.py の DashboardHttp.handle → _get → _api → _repository_api を使う。従来どおり Host 名とポートの検査（421）、メソッド、パス検査、不正パス400を通す。POST gantt は405（Allow は GET, HEAD）、seen には到達しない。site.lookup の unknown と hidden は既存の404（DASHBOARD_REPOSITORY_UNKNOWN / DASHBOARD_REPOSITORY_HIDDEN）、view を読まない。例外は既存の500 DASHBOARD_REPOSITORY_FAILED に隔離する。
			GET /api/v1/r/<host>/<owner>/<name>/gantt の op == ["gantt"] だけを追加。末尾の / と HEAD は既存どおり（infra/dashboard_server.py が HEAD 本文を送らない）。余分な階層は既存の未定義経路。SCREENS や別名を増やさない。parse_qs(..., keep_blank_values=True) 後の request.query の range が厳密に1要素で all/now/next のどれかならその値。空、大小違い、前後空白、未知、複数（同値・空との混在も）は now。先頭しか見ない Request.param は使わない。他の query は無視。
			_repository_api が一度得た view だけを使う。status != ok 又は model が None なら _summary と同じ条件・_SNAPSHOT_ERRORS・_error による503。missing/unreadable/unsupported は順に DASHBOARD_SNAPSHOT_MISSING / DASHBOARD_SNAPSHOT_UNREADABLE / DASHBOARD_SNAPSHOT_UNSUPPORTED。ok でモデルなしは missing のコードと手順。schema と error={code,message,next_steps} を summary と同じ文言・順で返し、gantt は付けない。summary 自体や計算を呼ばない。
			成功時は span と view.model で build_gantt を一度呼び、view、結果、self.now() の1時点を presentation に渡す。_json で UTF-8、no-store、nosniff、既存の CSP、CORS 許可なし。選択・seen・同期・保存の処理を呼ばない。既存の view の版算出に必要なローカルの署名取得は維持し、詳細・進捗の追加収集や GitHub・Orca への問い合わせ、応答の永続化は行わない。
			"""
	}
	"D-02": {
		title: "同じ観測の識別情報と通知を共有する"
		satisfies: ["R-03","R-05","R-07","F-01","F-02"]
		text: """
			presentation/dashboard_api.py に gantt_document を置き、200の最上位キーを schema（API_SCHEMA = specdock.dashboard/v1）、repository（view.repository.key、host/owner/name）、revision（view.revision の不透明な文字列）、snapshot、notices、gantt に限定する。structure_document を組み立て直さず同じ _snapshot_block と notices に同じ view と now を渡す。snapshot は status、fetched_at、age_seconds、stale、detail。fetched_at は既存の確認時点を反映した model.fetched_at。model.stale 又は整数秒の age_seconds > 1800 で SNAPSHOT_STALE を含む。notices は {code,level,text,next_steps} の既存の順序付き配列。
			iss-00761 D-05 の導入時は共通関数に加わる DEPENDENCY_CYCLE 通知もそのまま通る。A2 から共通通知を追加・除去せず、全番号の別フィールドも設けない。全体診断の正本は同版の structure.notices と structure.anomalies。B1 が共通欄に一度だけ表示する。範囲内の diagnostics は伝播先も含み、全体の循環メンバー一覧の代用にはできない。A2 の合否は共通通知との一致で確かめ、761 の取り込み順に依存させない。
			照合単位は (repository,revision)。同じ番号・同じ revision だけでは別 repository を排除できない。structure.scopes の (id,number) と Scope ごとに一致し、境界点は照合しない。版は時刻やローカルの署名でも変わり得る。別リクエスト間の版を固定せず、B1 は組が違えば併用しない。worktrees・進捗は structure、稼働・指揮は独立した画面の購読を使う。
			"""
	}
	"D-03": {
		title: "A1 の範囲別計算を唯一の入力にする"
		satisfies: ["R-01","R-02","R-03","R-04","R-06","F-01"]
		text: """
			以下は build_gantt(model, span) の照合規則。API 側では再実装しない。全観測で本人から祖先へ blocked_by の最初の宣言を採り、先行→待ち手を有効辺とする。正しい直結の子→親自身の完了は別の辺。自己・祖先・子孫への禁止宣言は依存辺にせず診断する。所属の異なる子同士の線も端点を保ち、兄弟間へ集約しない。
			全体で構造異常と両種の辺を含めた循環を確定し、原因を順方向に伝える。壊れた親鎖・不正宣言の継承先も含む。子から親に伝わっただけの異常は独立の兄弟へ戻さない。範囲変更で原因が隠れても診断を消さない。両種の辺が既知で状態理由だけ不明なら段は求められる。
			対象は views/graph/layout.js の nest、focus=null の折り畳み前に対応。ScopeModel.parent_id の実在する自分以外の親で判定する。all は全 Scope。now は done 以外、又は直親が done 以外で all_descendants_closed でもない行を起点にする。next は子なし、done 以外、cleanup 候補外の行が起点で unknown も残る。now と next は起点から祖先を既出まで加える。閉じた枠も残り得る。不正な親鎖での表示対象と完了に使える直結を区別する。
			両端が対象の辺と対象へ入る境界辺を残す。next は done 端又は closed の通常 Issue からの有効依存を除く。完了辺には適用しない。継承元が done でも実端が残れば依存を保つ。境界点は残る辺の先行だけ。範囲外を飛び越さない。範囲内の診断のない Scope 同士の両種の辺で全 Initiative を一度に数え、段は先行の最大段（なしは0）+1。境界点と診断のある Scope は null。空や全件未確定に段を足さない。
			"""
	}
	"D-04": {
		title: "点と状態の JSON を明示的に写す"
		satisfies: ["R-01","R-02","R-03","R-05","R-06","R-07","F-01"]
		text: """
			gantt は {range,nodes,edges,focus}。range は採用した文字列。残りは常に配列で空は []。A1 の tuple は配列、None は null。以下に列挙するキーだけを出し、該当するキーの null、false、0、空文字も省かない。全番号は当該 repository 内の整数、Scope ID は文字列。Python の内部表現や将来増えるフィールドを自動公開しない。
			nodes は番号昇順で番号ごとに1個。共通キーは number、id、kind、title（文字列）、parent（対象内の正しい直親番号又は null）、stage（正整数又は null）、diagnostics（{code:文字列,cause:原因番号} を code,cause 昇順、重複なし）、lifecycle。kind=external は同じリポジトリの通常 Issue で題名と open/closed。kind=missing は空題名と unknown。ともに id、parent、stage は null で共通キーのみ。issues に id なしで存在する種類競合は external に同番号があっても missing かつ KIND_LABEL_MULTIPLE。未観測なら DEPENDENCY_NOT_IN_SNAPSHOT。別リポジトリから番号を補わない。
			kind=initiative/epic/issue は Scope。lifecycle は open/completed/not-planned/unknown。共通キーに state（ready/doing/blocked/done/unknown）、reason={code,text,numbers}（文字列2つと番号列）、readiness、keep_visible（真偽）、cleanupCodes（cleanup_codes の文字列昇順、重複なし）を加える。候補コードは all_descendants_closed、closed_with_open_descendants、open_under_closed_parent。
			readiness は ScopeReadiness の {scope_id,number,state,ready,in_progress,blockers,unknown}。state は READY/DOING/BLOCKED/DONE/UNKNOWN、ready と in_progress は真偽。blockers は {number,scope_id,role,required_state,observed_state,declared_by}、unknown は {number,scope_id,code,message} の配列。role は self/ancestor/prerequisite/external。各要素の scope_id と宣言元 declared_by は ID 又は null、状態や文言は文字列。理由と開始判定の内部順・範囲外の番号を保つ。配下が作業中の親は state=doing でも本人の readiness.state は READY などになり得る。
			親2種だけに summary={counts,minStage,maxStage,unplaced,closing,empty}。counts は NamedTuple を配列化せず {open,completed,"not-planned",unknown} の非負整数（not_planned を変換）。全観測の正しい直下の子の内訳。closing は R-03 の条件、empty は全観測で子なしの真偽。min_stage/max_stage は minStage/maxStage に写し、本人を除く範囲内の全子孫の確定段の最小・最大、確定0件なら共に null。unplaced はその範囲内の全子孫の未確定数。
			"""
	}
	"D-05": {
		title: "依存線、前提集合、表示用の帯を読み分ける"
		satisfies: ["R-01","R-02","R-03","R-04","R-05","R-06","F-01"]
		text: """
			edges は有効辺だけ。Edge.source→from、target→to、declared_by→declaredBy は番号、inherited は真偽、boundary は external/missing/unknown/other_initiative/same_epic/other_epic（通常、解決不能、所属不明、別 Initiative、同じ Epic、残り）。(from,to) 昇順、対で一意。to で本人の直接上流、from で本人の直接下流。完了辺は parent で復元する。
			focus は Scope ごとに1件、number 昇順。{number,direct,indirect,childrenOfPrerequisites} の後ろ3項は重複なしの番号昇順配列。direct は有効入辺の元。両種の辺を逆にたどった到達集合から本人と直接を除くのが indirect。children_of_prerequisites は childrenOfPrerequisites に写す。完了辺を逆に渡った子（本人を除く。選んだ親の子も含む）の印で、直接・間接に重なっても加算しない。各起点で既訪問を再展開しない。辺の両端、非 null の parent と前提集合の番号は nodes に解決できる。診断や理由の番号はその限りでない。
			親の作業の帯と選択行の前提の帯は別。B1 は parent をたどり、範囲内の kind=issue の確定 stage だけから親の作業の両端を得る。親自身の stage が◇。例えば全体で Initiative 1 の下に Epic 2 とその子 Issue 3 のみなら、3=1、2=2、1=3。1 の summary は1〜2、作業の帯は1〜1、◇は3。兄弟の表示順には完了点、最初の作業段、番号を使える。未確定や Issue なしの扱いを含む描画は B1。API に表示順・画素・日付を追加せず、将来の横軸は別入力を番号で結合できる。
			"""
	}
}
compatibility: "A2 は専用 GET と変換、試験だけを追加する。snapshot の版、計算、structure・summary・revision・詳細・seen、構造の図と時間の軸、配布する静的資産を変更しない。"
