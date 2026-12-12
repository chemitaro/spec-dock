package spec

// 要件（Issue）。型 specdock/v1。

schema: "specdock/v1"

assurance: {
	level:  "light"
	reason: "ダッシュボードの表示だけの変更で、データや公開の契約に触れず、すぐ戻せる"
}

purpose:    "構造の図と横断の構造を軽くする。Orca の要約の中身が同じなら指揮の線を作り直さず、ページが重い間は流れる点の層を減らす。"
background: """
調査（`docs/dashboard-graph-rendering-load-investigation.md` §5、main の 5951979f4）の案4aと、案3の代わりの「重いときだけ点を止める」。
- 4a：指揮の線を作り直すかの鍵（`views/graph/command.js` の commandKey、`views/allgraph/command.js` の crossKey）は、要約のオブジェクトの同一性（idOf(summary)）を使う。orca-web は約10秒ごとに新しいオブジェクトを返すので、中身が同じでも毎回、線の配置の計算と SVG の作り直しが起きる（調査 E6）。2026-12-12 に orca-web の要約を12秒あけて2回読むと、変わったのは generatedAt、connection.checkedAt と、1つのエージェントの since・elapsedFrom だけだった（エージェント232）。dashboard の JS は generatedAt と checkedAt を読まない。
- 3の代わり：流れる線1本ごとに12枚の SVG が opacity のアニメーションで別々の合成の層になり、層は全部で325枚（調査 E8）。点線の位置（stroke-dashoffset）を動かす案3aは、iss-00646 の計測で主スレッドの仕事が約10倍になるため退けられている（`iss-00646/requirement.cue` の背景）。
利用者の決定（2026-12-12、会話）：「おすすめどおり4aと3aで進めてください」の後、3a が iss-00646 で退けられていたと知らせ、選択肢から「重いときだけ点を止める（推奨）」を選んだ。
"""

includes: [
	"構造の図と横断の構造の両方で、指揮の線を作り直すかの鍵を、要約の中身（時刻の項目を除く）で比べる",
	"ページが重い間（長いタスクが続く間）、流れる点を止め、12枚の絵のうち1枚だけを残して残りを描かない。波紋も止める",
]
excludes: [
	"点線の位置を動かす方式（案3a）。iss-00646 で退けられた",
	"図の全体の作り直しを減らすこと（案4b・4c）、画面の外を描かないこと（案5）",
	"利用者が設定で点を止める切り替え",
	"orca-web の側の変更",
]

requirements: {
	"R-01": {
		title: "要約の中身が同じなら、指揮の線と帯を作り直さない"
		text: """
			commandKey と crossKey は、要約を、そのオブジェクトの同一性ではなく中身の文字列で表す。中身からは、取得の時刻の項目（最上位の generatedAt、connection.checkedAt）だけを除く。それ以外（エージェントの since、elapsedFrom、detail、ワークツリーの branch など）は鍵に含め、変われば今どおり作り直す。
			要約が null、または形が誤っているときは、今と同じ鍵の値の扱い（null は null として同じ鍵）にする。
			"""
		acceptance: [
			"generatedAt と connection.checkedAt だけが違う別のオブジェクトの要約2つで、commandKey と crossKey が同じ文字列を返す",
			"エージェント1つの parent、mark、since、または ワークツリーの branch が違う要約では、鍵が違う",
			"構造の図と横断の構造（偽の DOM）で、時刻だけが違う新しい要約を知らせても、指揮の線の層が作り直されない（要素が同じ）",
		]
	}
	"R-02": {
		title: "ページが重い間、流れる点を止め、点の絵を1枚に減らす"
		text: """
			画面ごとの動きの管理（createMotion）が、ページの長いタスク（50ms 超）を見張る。直近の窓の中の長いタスクの合計が上限を超えたら、図の領域に is-busy を付ける。長いタスクの合計が下限を下回る状態が一定の時間続いたら外す。
			is-busy の間は、流れる線の12枚の絵のうち data-ph 0 の1枚だけを、動かさずに見せ、ほかの11枚は描かない（display: none。合成の層にならない）。波紋も動かさない（減らす設定と同じ止まった形）。線は iss-00721 の実線（.cl-base）で見えたまま。
			is-busy を外すと、点は今どおり流れる。図を作り直しても is-busy は図の領域の class なので保たれる。
			"""
		acceptance: [
			"偽の長いタスクの記録で、上限を超えると view に is-busy が付き、静かな時間が続くと外れる",
			"graph.css に、is-busy の間 .cl-ph の data-ph 0 以外を display: none にし、data-ph 0 を animation なしで見せ、波紋の animation を止める規則がある",
			"is-busy の付け外しは class だけで行い、図の作り直し（draw、paintCommand）を起こさない",
		]
	}
}

failures: {
	"F-01": {title: "PerformanceObserver がない、または longtask の型を扱えない環境では、is-busy を付けない（今の動き）"}
	"F-02": {title: "stop() の後は見張りと時計を止め、is-busy を外す"}
	"F-03": {title: "減らす設定（prefers-reduced-motion）の今の止まった形と矛盾しない（どちらでも data-ph 0 の1枚が見える）"}
}

constraints: [
	"配布元の src/spec_dock/assets/dashboard/ を直す。利用者の環境の spec-dock（インストール済みの版）は上げない",
	"動きは合成スレッドで動くもの（opacity、transform）だけという iss-00646 の方針を保つ。stroke-dashoffset のアニメーションを入れない",
	"本人の環境に特化した決まりを入れず、どのリポジトリにも同じに効く仕組みにする（iss-00646 の方針）",
]

decisions: [
	"2026-12-12 利用者：案4aを進める。案3aの代わりに「重いときだけ点を止める（推奨）」を選んだ（会話の選択肢）",
	"重さの合図は、ページ自身の長いタスク（PerformanceObserver の longtask）にする。OS の負荷はブラウザーから読めず、主スレッドが詰まっていることがこの不具合の条件に最も近い。タスク担当が判断（2026-12-12）",
	"既定の値：窓5秒の中の長いタスクの合計が1000ms 以上で付け、直近10秒の合計が250ms 未満になったら外す。実装担当は、負荷のない状態の普通の大きさの図で付かないこと、CPU を絞った状態で付くことを測って、この範囲で調整してよい（report.md に記録）。タスク担当が判断（2026-12-12）",
	"要約の鍵から除くのは generatedAt と connection.checkedAt だけにする。線や帯、パネルが読む項目を漏らさず含めるため、項目を選び出すのではなく除く形にする。タスク担当が判断（2026-12-12）",
]
