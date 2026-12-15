package spec

current: """
	src/spec_dock/runtime/domain/dependency_vnext.py の dependency_listing は自分から祖先へ走査し、同じ対象は先に見た宣言元を残す。validate_dependency_graph は有効な依存と子をたどる。canonical_structure.py は自己・祖先子孫間の依存や循環を異常として記録する。全件を一括拒否する検査を工程表の表示条件にはしない。
	canonical_readiness.py の evaluate_readiness は自分と祖先の open と、その列が宣言した相手の状態を見る。Scope の前提は completed のみ、snapshot.external の通常 Issue は closed なら満たす。前提の先まで再判定しない。application/scope_completion_plan.py の require_descendants_settled は子孫の completed と not-planned を許す。両規則は異なる。
	"""
design: {
	"D-01": {
		title: "点と二種類の辺を作る"
		satisfies: ["R-01", "R-02", "F-01"]
		text: """
			domain に純粋な計算を追加する。DashboardModel の同じ snapshot から Scope ごとに1点を置く。Issue は作業点、Epic と Initiative は自身の完了点。正しい種類の parent をたどって所属を決める。親が欠けた行や不正な鎖は診断し、無理に別の親に入れない。範囲判定は既存のモデルの親子で行い、完了用の辺と表示用 parent には不正な親子を使わない。
			各 Scope v について v、親、さらに親の順に blocked_by を読む。相手 u ごとに最初の宣言元を採り u→v を1本にする。宣言元≠v なら継承。対象が親ならその◇が先行点。親が待つ場合、親の◇への1本に加え子孫も各自の有効辺を持つ。Scope だけの正常系は dependency_listing.effective と照合する。
			同じリポジトリで観測済みの通常 Issue（external）は番号ごとに先行専用の点を1つ置く。状態は open/closed。Scope 外の境界点は段数に含めない。欠落番号には未観測の端点だけを置く。他リポジトリの異常から番号を推測しない。
			別に正しい親子の各直下の子→親◇を完了のための辺とする。兄弟間の辺を足さない。例として甲の A→乙の D、乙の C→甲の B は独立した2本であり、甲◇と乙◇の間には辺がない。
			"""
	}
	"D-02": {
		title: "範囲ごとの段と未確定の伝播"
		satisfies: ["R-02", "F-01"]
		text: """
			まず全観測で異常を確定する。有効辺と完了用の辺の和で強連結成分を求める。複数点の成分と自己ループを循環とする。自己・祖先子孫間など不正な宣言を有効辺に混ぜず、宣言者と継承に影響する子孫に異常を付ける。壊れた親の鎖、観測できない前提、構造異常もその点で診断する。祖先の未知の宣言は子孫にも及ぶ。親の完了がある子の異常で未確定になっただけなら兄弟には戻さない。
			これらの点から両種の辺を順方向にたどり、到達先も含め stage=null、原因コードと原因点番号を残す。除外された前提の異常であっても、全観測で未確定の点を範囲変更で正常扱いしない。次に D-06 の範囲内の確定 Scope と両種の辺だけで有向非巡回部分を前から処理し、入力なしを1、ほかを入力の最大段+1とする。全体では閉じた点も取りやめた点も残す。子なしの親は未詳細であり、同じ式で自身の前提だけから◇を置く。範囲内に子があれば◇は少なくとも最後の子の次の段に置く。子が範囲外にしかいない親は自身の範囲内の前提だけで数える。入力順と行の開閉では段を動かさない。
			"""
	}
	"D-03": {
		title: "状態は既存の観測を使う"
		satisfies: ["R-03", "F-01"]
		text: """
			ScopeModel の state と reason、readiness（state、ready、in_progress、blockers、unknown）と observe_github_state の結果を区別して返す。たとえば作業中の子がいる親の Dashboard 表示と本人の readiness は違い得る。段未確定でも既存の判定を書き換えないし、状態だけが不明でも辺が既知なら段は計算できる。
			親は全観測での直下の子の lifecycle 別件数と、範囲内の子孫の確定点の最小・最大段（0件なら両方 null）、未確定数を持つ。自身は含めない。全観測で子孫が1件以上あり全員 completed または not-planned かつ本人 open のときだけ閉じ待ち。子なしは未詳細。閉じ待ちは終了操作の許可を表さない。
			"""
	}
	"D-04": {
		title: "行ごとの直接の関係と前提の集合"
		satisfies: ["R-01", "R-04", "F-01"]
		text: """
			D-06 の範囲に限定して集計する。どの階層でも行 v 自身への有効入辺が直接の上流、出辺が直接の下流。親の選択を配下全員の選択に置き換えない。各辺の境界は通常 Issue、未観測、所属不明、別 Initiative、同じ Epic、同一 Initiative 内の別 Epic の順で分類する。Epic は自身を所属 Epic とする。階層差は両端の kind で分かる。継承は境界と直交する属性。
			帯は v から逆向きに両種の辺をたどる。v は除き、番号ごとに一度だけ訪問する。直接集合は v の有効入辺の元、間接集合は到達集合から直接を引いた残り。逆探索中に完了用の辺で到達した点（親の完了を説明する子）は別途フラグ集合にも残す。複数経路ならいずれかで該当すればよい。直接を優先し、説明フラグは加算しない。例 P が X を含み X が Z を待ち、Y が P を待つなら Y の直接は P、間接は X と Z、説明は X。逆探索で X の前提も漏らさない。循環も有限で止め、未確定なら判明分と示す。
			"""
	}
	"D-05": {
		title: "工程表専用の読み取り応答"
		satisfies: ["R-01", "R-02", "R-03", "R-04", "R-05", "F-01", "F-02"]
		text: """
			application/dashboard_http.py の既存の Host・登録・可視性検査を通る GET /api/v1/r/<host>/<owner>/<name>/gantt?range=all|now|next（いずれか1値、省略・不正なら now）を追加する。_repository_api の一つの view から presentation で組み立てる。非表示・未登録は既存の404、POST は405。status が ok 以外またはモデルなしは summary 同様503と既存の理由。正常な空は200。古い正常モデルは200で snapshot と notices に structure 同様の時刻・警告を載せる。
			200 は schema=specdock.dashboard/v1、repository、revision、snapshot、notices と gantt={range,nodes,edges,focus}。range は採用した値。番号はこのリポジトリ内の整数。nodes は番号昇順、各点は number、id（Scope 外は null）、kind（initiative/epic/issue/external/missing）、title、parent（番号または null）、stage（正整数または null。境界点も null で、kind によって未確定 Scope と区別）、diagnostics（code と原因番号の組の配列）、lifecycle を持つ。欠落は空題名と unknown。Scope に state、reason、readiness、keep_visible、cleanupCodes（該当する片付け候補コードの配列）、親に summary={counts,minStage,maxStage,unplaced,closing,empty} を足す。
			edges は有効辺だけの {from,to,declaredBy,inherited,boundary} の配列。番号対の昇順、宣言元も番号、境界は D-04 の区分。完了用の辺は parent から復元可能。focus は Scope 番号昇順の {number,direct,indirect,childrenOfPrerequisites}、後ろ3項は D-04 の直接、間接、説明の番号昇順配列。下流は edges の from で引ける。全経路の列挙は避け、各起点で訪問済み集合を使う。最大二次の集合出力を既存の structure に常載しない。
			新規の GitHub 呼び出し・永続化なし。座標、色、折り畳みの指示は渡さない。将来の日付は番号で結合する別入力とし、stage の型は変えない。
			"""
	}
	"D-06": {
		title: "構造の図と同じ範囲で切り出す"
		satisfies: ["R-01", "R-02", "R-03", "R-04", "R-05", "R-06", "F-01"]
		text: """
			基準は src/spec_dock/assets/dashboard/views/graph/draw.js の RANGES と graph/layout.js の DEFAULTS、rangeOpts、visibility、layout 内の showsDone、pairs。mode=nest、focus=null。DashboardModel の state、parent_id、cleanup と keep_visible を使い、既存の JS と同じ例で集合を照合する。選択や手動の開閉を適用する前の集合で決める。
			all（全体）は全 Scope。now（いま、既定）は done 以外、対象の子を持つ親、または直親が done でなく all_descendants_closed でもない行を残す。下から判定し、完了だけの木の根は消える。片付け候補の折り畳みはこの後で行う。
			next（これから）は子なしなら done 以外かつ cleanup 候補外。ready、doing、blocked に加えて unknown も残る。子のある行は対象の子があるときだけ枠として残す。候補は dashboard_model._cleanup の all_descendants_closed、closed_with_open_descendants、open_under_closed_parent をそのまま使う。終了済みの枠は配下を示すために残り、pairs 同様 done を端に持つ依存は next に出さない。
			継承を全体で確定してから対象の両端を持つ有効辺と完了用の辺を残し、範囲外を飛び越す辺は足さない。done 端の除外は依存だけに適用する。対象への通常 Issue・未観測の境界辺は残すが next では closed の通常 Issue または done の Scope に接する境界辺を除く。境界点は残る辺が参照するものだけ。範囲外の相手は段・矢印・前提集合に入れず、全観測の readiness と理由は維持する。範囲内の最初の確定 Scope は段1。全件未確定や空なら段を捏造しない。
			"""
	}
	"D-07": {
		title: "リポジトリと観測の照合を既存の structure に合わせる"
		satisfies: ["R-05", "R-07", "F-02"]
		text: """
			iss-00758 では D-05 の URL で解決した1リポジトリの view に限る。runtime/presentation/dashboard_api.py の structure_document と同じ repository の識別情報・revision を使い、Scope は同じモデルの id・number で対応付ける。境界点は Scope に結合しない。別リポジトリの同番号を探索しない。
			既存の structure が渡す worktrees と各 Scope の対応・進捗を利用できる。Orca は画面が単独で購読しており更新時点も違うため、工程表の計算・GET に取り込まない。iss-00759 が画面で照合し、配置・稼働・指揮を重ねる。iss-00757 の入力・計算・出力は従来のまま。
			"""
	}
}
