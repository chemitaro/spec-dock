package spec

current: """
	c29405809 の src/spec_dock/runtime/domain/ では dashboard_model.child_stages が兄弟の部分木同士を比べる。別々の子の線を親同士の線にまとめるため交差例で偽の循環になる。工程表はこの結果を使わず、既存の呼び出し元も変えない。
	dependency_vnext.dependency_listing は本人から祖先へ最初の宣言元を残す。validate_dependency_graph は有効依存と直下の子をたどり、異常なら全体を拒む。canonical_structure._structure_anomalies は正常な親鎖を持つ点を検査する。工程表には独立部分と判明分も要るので、正常時の照合先とし、全件検査を入口にしない。
	"""
design: {
	"D-01": {
		title: "一つの観測から二種類の辺を作る"
		satisfies: ["R-01","R-02","R-04","F-01"]
		text: """
			domain/gantt.py に build_gantt(model: DashboardModel, span: Literal["all","now","next"]) -> Gantt を追加する。入力は build_model が同じ StructureSnapshot から作った1組。スナップショット、時刻、状態を別途取得しない。範囲文字列の受付は A2。内部は不変の値と組で返す。D-01・02 の全観測の処理後、D-06 で切り出し、D-02 の採番、D-03・04 の集計の順。
			同一リポジトリの整数番号がキー。model.scopes の各行を1点にする。Issue は作業、Epic・Initiative はそれ自身の完了を表す。snapshot.issues の parent を PARENT_KINDS と照合する。Issue→Epic、Epic→Initiative の解決できる各直結だけを採用し、子→親に完了辺を置く。Initiative は親なし。誤ったリンクで鎖を止め、それまでの正しい直結は残す。sub_issues や blocking を重ねて数えない。所属は根まで正しく解決できた場合だけ確定。
			宣言者ごとに自身・正しい鎖上の祖先・子孫への宣言を先に無効化する。残る blocked_by を各待ち手 v について本人から直親、根の順に読み、番号 u の初出で有効辺 u→v を置く。宣言者が v 以外なら inherited。親の依存は親と各子孫に効き、子だけの宣言は親や兄弟に写さない。親を待つ場合の u は親自身。別の親への集約や兄弟間の補助辺は作らない。
			u は id ありの Scope を優先する。issues にあり id なしなら種類が解決できない番号（KIND_LABEL_MULTIPLE 等）。issues にないときだけ external を調べ、あれば同一リポジトリの通常 Issue、なければ未観測とする。通常 Issue は external、種類競合と未観測はいずれも missing とし診断で区別する。いずれの境界点も番号ごとに一つ、先行専用。番号が分かる関係は残す。他リポジトリの異常からローカル番号を推測しない。
			"""
	}
	"D-02": {
		title: "異常を全体で伝播してから、範囲内の最長経路を数える"
		satisfies: ["R-02","R-06","F-01"]
		text: """
			診断は (code, cause) の集合。cause は最初の原因の番号で、範囲外でも保持する。snapshot.anomalies の各コードをその番号に付ける。欠けた必須親は PARENT_MISSING、違う種類・不明番号・余分な親は PARENT_INVALID、禁止宣言は DEPENDENCY_INVALID を該当する子または宣言者に補う。外部リポジトリの親は PARENT_FOREIGN_REPOSITORY を使い欠落扱いを重ねない。missing は当該番号の異常（種類競合なら KIND_LABEL_MULTIPLE）、なければ DEPENDENCY_NOT_IN_SNAPSHOT をその番号に置く。状態理由だけの不明は構造異常にしない。
			有効辺と完了辺の和で強連結成分を求め、複数点の成分と自己ループの各点に DEPENDENCY_CYCLE と本人番号を置く。禁止宣言そのものは辺にしていない。壊れた親鎖、無効な宣言、他リポジトリの依存のように祖先・前提の特定に影響する元の異常（PARENT_*、DEPENDENCY_INVALID、DEPENDENCY_FOREIGN_REPOSITORY）は正しい直結を下った子孫にも同じ原因を付ける。missing は継承済みの有効辺で届く。
			全原因を両種の辺の順方向だけに流す。各 (到達点, code, cause) は初回だけ処理し、循環内も複数原因の合流も取りこぼさない。子から親へ届いた原因や親の循環を、親が宣言した異常として子に配り直さない。親が未確定でも、親からの有効な経路がない兄弟は巻き込まない。診断のある Scope は全範囲で stage=null。辺を絞って循環が消えても再認定しない。
			D-06 の後、残った確定 Scope 間の両種の辺を合わせ、入次数0の点から順に処理する。stage(v) = 1 + max({stage(u) | u→v} ∪ {0})。境界点の段は常に null で式に入らない。親も同じ式で、範囲内の子の最後と自身の前提の遅い方の次になる。各範囲で全 Initiative をまとめて一度計算する。閉じた点も残る限り数える。空・全件未確定なら正の段はない。深い依存鎖でも再帰上限に依存しない走査を使う。
			"""
	}
	"D-03": {
		title: "全観測の状態と、範囲内の集計を分離する"
		satisfies: ["R-03","R-06","F-01"]
		text: """
			ScopeModel の state、reason、readiness、keep_visible と model.cleanup の該当コードを維持する。canonical_readiness.evaluate_readiness は本人・祖先の open とその列の直接の前提を検査する。Scope は completed、通常 Issue は closed で満たす。本人の終了、未知、作業中、阻害、開始可の順で state を決め、ready は blockers・unknown が共に空のときだけ真。配下の作業中により親の Dashboard 表示だけ doing になる場合もある。行を絞っても blocker や unknown の範囲外の番号を消さない。
			Scope の lifecycle は lifecycle.observe_github_state(state, state_reason) を用いる。closed でも理由が completed、not_planned のどちらでもなければ unknown。全観測の正しい直結の子を open、completed、not-planned、unknown に分け、0も返す。全観測で子なしの親は empty。closing は本人 open、子孫あり、全子孫が completed 又は not-planned の論理積。終了の内訳は application/scope_completion_plan.require_descendants_settled と同じで、domain から application には依存しない。この表示値から終了操作の許可は決めない。
			親自身を除き範囲内の完了辺を逆にたどった全子孫について、確定段の最小・最大（確定0件なら共に null）と段未確定の件数を返す。範囲内に子がいなくても全観測にいれば empty は偽。
			"""
	}
	"D-04": {
		title: "直接の両方向と前提集合を同じ辺から引く"
		satisfies: ["R-01","R-04","R-06","F-01"]
		text: """
			範囲内の有効辺だけを to と from で引き、各階層の本人の上流と下流を得る。境界は先行が通常なら external、解決不能なら missing、いずれかの所属不明なら unknown、所属 Initiative が異なれば other_initiative、同じ所属 Epic なら same_epic、残りは other_epic。Initiative は自身の Initiative、Epic は自身の Epic に属する。正しい木の同一 Initiative 内で Initiative 自身とその子孫の依存は無効。階層差は両端の kind、継承は inherited で別々に読める。
			各 Scope v から両種の範囲内の辺を逆向きに走査する。v を訪問済みで開始し、各点を一度だけ展開する。external・missing はそこで止める。到達集合から v を除き、有効入辺の元を direct、残りを indirect とする。完了辺を逆に渡るたび、その子（v を除く）を既訪問でも childrenOfPrerequisites に記録する。親行を選んだ場合の自身の子も含む。これは重複加算しない説明用の印。循環でも既知の関係をたどり、段未確定なら判明分と分かる。下流を理由に上流へ加算しない。
			根ごとに訪問済み集合を使い、経路の列挙を避ける。点数 V、辺数 E に対し全行の逆探索は O(V(V+E))、集合の出力は最大二次。表示時の選択や開閉は入力にしない。
			"""
	}
	"D-05": {
		title: "A2 へ渡す値を固定する"
		satisfies: ["R-01","R-02","R-03","R-04","R-06","F-01"]
		text: """
			Gantt は range、nodes、edges、focus を持つ。以下は epic-00750 D-05 との対応名であり、Python では snake_case と予約語を避けた名前を使う。番号と段は整数、欠値は None（以下 null）。範囲外を指し得る診断・理由は番号の記録で、辺の端点ではない。
			nodes は number、id、kind、title、parent（範囲内の正しい直親番号又は null）、stage、diagnostics、lifecycle。Scope の kind は initiative/epic/issue。D-03 の state、reason、readiness（ScopeReadiness 全項目）、keep_visible、cleanupCodes と親の summary={counts,minStage,maxStage,unplaced,closing,empty} を添える。境界点の id と parent は null。external は観測した題名と open/closed、missing は空題名と unknown。
			edges は有効辺の from、to、declaredBy（いずれも番号）、inherited（真偽値）、boundary。完了辺は parent から復元できる。focus は各 Scope の number、direct、indirect、childrenOfPrerequisites。端点と各集合の番号は必ず nodes にある。空なら3列とも空。点と focus は番号、辺は (from,to)、診断は (code,cause)、コードと番号の集合は値の昇順で重複なし。既存の reason と readiness の内部順は観測どおり。canonical_structure.build_snapshot が blocked_by を整列し _finish が異常を整列する。同じ観測とはこれらの正規化を経たものを指す。
			数値座標、色、期間、日付、折り畳みの指示を持たせない。将来は番号で日付を別途結合し横軸の変換を替えられる。stage の型も関係も変えずに済む。
			"""
	}
	"D-06": {
		title: "構造の図の範囲で点と辺を切り出す"
		satisfies: ["R-01","R-02","R-03","R-04","R-06","F-01"]
		text: """
			src/spec_dock/assets/dashboard/views/graph/draw.js の RANGES、同 layout.js の DEFAULTS、rangeOpts、index、visibility、layout の showsDone、pairs に合わせる。mode=nest、focus=null。対象判定だけは ScopeModel.parent_id でモデル内に存在する自分以外の親子を使う。D-01 の正しい直結とは分ける。片付け候補は dashboard_model._cleanup の3種（all_descendants_closed、closed_with_open_descendants、open_under_closed_parent）。keep_visible による折り畳みの例外は対象を変えない。
			all は全 Scope。now は done 以外、又は直親が done 以外かつ all_descendants_closed でない行を起点とする。next は子なしで done 以外かつ候補外の行を起点とする。unknown もこの条件で残る。now・next とも起点の親を順に集合に加え、既出なら止める。従って next で子のある行は対象の子の枠としてだけ残る。壊れた親循環でもこの最小の集合で停止し、描画上の根を捏造しない。all では不正な行も必ず残す。
			全観測で確定した両種の辺を対象 Scope 間に絞る。対象へ入る境界辺も残す。next では done の端を持つ有効辺と closed の external からの辺を除く。完了辺はこの除外を受けない。継承済みの辺は宣言元の状態で除外しない。残った有効辺が参照する境界点だけを加える。範囲外を飛び越す辺は作らず、全体の段の空列を詰める処理もしない。
			"""
	}
}
compatibility: "既存の DashboardModel とその生成、child_stages、readiness、snapshot 形式、完了検査、既存 API と配布物を変更しない。"
