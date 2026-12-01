package spec

// 要件（Issue）。型 specdock/v1。

schema: "specdock/v1"

assurance: {
	level:  "standard"
	reason: "ダッシュボードの横断の構造の枠と行の測り方だけを変える。データ・CLI・書き込みは変えず、誤りは見た目に留まり戻しやすい"
}

purpose: """
	横断の構造（`/graph`）で、リポジトリの枠の中の Unscoped の行と、すべての枠の上の「ほかの場所」の行が、項目の多いときに横一列に伸び、その幅が枠（と図全体）の最小の幅になって、収める倍率が下がる。iss-00702 で直した構造の図と同じく、行を枠の中身の幅で折り返し、行のせいで枠が横に伸びないようにする。
	"""

background: """
	利用者の依頼（2026-12-01、Claude Code の会話）：iss-00702（構造の図の Unscoped の行の折り返し）の完了の報告を受けて「横断の構造も同じく修正して下さい」。
	タスク担当の調べ（2026-12-01、読むだけ。main 2feeb4c07）：
	- `allgraph/command.js` の `bandShape(rows, keep)` は、行ごとに `{ h: REPO.band + bandRowHeight(items) - BAND.h, w: bandRowWidth(items, lead) + 2 * REPO.pad }` を作る（1段の幅と高さ）。「ほかの場所」の行も同じ形（`other`）。
	- `allgraph/compose.js` の `frameBox(body, bodyY, band, shelf)` は枠の幅を `Math.max(中身の幅 + 2 * REPO.pad, band.w)` にし、`worldBox(top, other)` は図の幅を `Math.max(other.w, top.w)` にする。`compose` の `measure` は `bodyY = REPO.head + warnH + bandH`（bandH は `bands[key].h`）を先に決める。
	- 「整えて収める」の探索 `allgraph/arrange.js` の `outerShelf` は、候補の棚ごとに `frameBox(body, body.y - frame.y1, options.bands?.[key], shelf)` で枠を測り、`worldBox(shelf, options.other)` で図を測る。
	- 描く側 `crossModel` は、行を `{ key, left: f.x1 + REPO.pad, top: f.band.y1 + REPO.bandTop, lead, items }`（「ほかの場所」は `comp.other` から）で `commandModel` に渡す。iss-00702 で `commandModel`（`bandModel`）は行の `width` での折り返しに対応した。
	"""

includes: [
	"枠の中の Unscoped の行を、その枠の中身の幅で折り返す（compose と arrange の枠の測り方、描く側の行の幅）",
	"「ほかの場所」の行を、図の外側の棚の幅で折り返す",
	"折り返しの計算は graph/command.js の1か所（iss-00702）を使い、数だけの形（項目の幅と高さ）からも測れるようにする",
	"試験と実ブラウザーの確かめ",
]
excludes: [
	"構造の図（iss-00702 で直した）",
	"項目の中身・順・+N の畳み・押したときの動きの変更",
	"枠の並べ方（棚・探索）の考え方の変更（行の大きさの測り方だけを変える）",
]

requirements: {
	"R-01": {
		title: "枠の中の Unscoped の行を枠の中身の幅で折り返す"
		text: """
			リポジトリの枠の中の Unscoped の行は、その枠の中身の幅（見出しの最小の幅・中身・棚のうち最も広いもの、`frameBox` の contentsW）で折り返す（iss-00702 R-01 と同じ規則：左から右、段の最初の項目はいつも置く、lead は1段目の左だけで2段目からは1段目の最初の項目の左にそろえる、段の間は `BAND.rowGap`）。
			行の幅は枠の最小の幅にならない（1つの項目が中身の幅より広いときだけ、その項目の幅まで枠が広がる）。行の高さは段の合計で、枠の中で行の下の中身（グラフ・子の枠）はその分だけ下がる。
			"""
		acceptance: [
			"Unscoped の項目の多い枠で、枠の幅が行の1段の幅でなく中身の幅で決まり、行が2段以上になる",
			"行の段の高さの分だけ、枠の中身（body）の y と枠の高さが増える",
			"行が中身の幅に収まるときは今と同じ（1段、同じ位置と大きさ）",
		]
	}
	"R-02": {
		title: "「ほかの場所」の行を図の幅で折り返す"
		text:  "すべての枠の上の「ほかの場所」の行は、外側の棚の幅（`worldBox` の top.w）で折り返し、その幅が図の幅の下限にならない。行の高さは段の合計で、枠はその分だけ下がる。"
		acceptance: [
			"「ほかの場所」の項目が外側の棚の幅より多いとき、図の幅が棚の幅で決まり、行が2段以上になる",
			"収まるときは今と同じ",
		]
	}
	"R-03": {
		title: "整えて収めるの探索も折り返した大きさで測る"
		text:  "「整えて収める」の探索（`planArrange`・`outerShelf`）が候補ごとに測る枠と図の大きさは、その候補の中身の幅・棚の幅で折り返した行の大きさを使う（compose と同じ測り方）。"
		acceptance: [
			"同じ候補について、探索の `frameBox`・`worldBox` の幅と高さが、その候補で `compose` した枠・図の大きさと一致する",
		]
	}
	"R-04": {
		title: "描いた行が測った大きさと一致し、線と操作が今どおり動く"
		text:  "描く側（`crossModel`）は、枠を測ったときと同じ幅で行を折り返す（枠に記録した幅を使う）。行の項目は枠の行の範囲に収まり、指揮の線は項目の今の位置から出る。項目を押したときの動きは今どおり。"
		acceptance: [
			"描いた行の最後の段の下の端が、枠の行の範囲（`f.band`）の中にある",
			"今の横断の構造の試験（compose・arrange・command・画面）が通る（幅と高さの期待が折り返しで変わる場合を除く）",
		]
	}
}

failures: {
	"F-01": {title: "行の数の形（wrap）がない band（今の `{h, w}` だけ・数だけの高さ）を渡されたときは、今どおり1段の大きさを使う"}
	"F-02": {title: "1つの項目が折り返しの幅より広いときは、その項目だけの段にし、枠をその項目の幅まで広げる（隠さない）"}
	"F-03": {title: "折り返しの幅がない・0 以下のときは折り返さない"}
}

constraints: [
	"ダッシュボードは素の ES Modules。compose.js・arrange.js・command.js の計算は純粋な関数のまま（DOM・時計・ネットワークなし）。",
	"band の形は JSON にできる数だけにする（探索の鍵 `prepareKey` と bandShape の key が JSON で比べる）。",
	"折り返しの規則は graph/command.js の1か所（iss-00702 の `bandLines`）と同じ結果になるようにする（二重に持たない）。",
	"道具の環境と常駐のダッシュボード（47800）は変えない。実ブラウザーの確かめは worktree の中に立てた別のポートで行う。",
]

decisions: [
	"横断の構造も構造の図と同じく折り返しで直す（利用者、2026-12-01、会話：「横断の構造も同じく修正して下さい」）",
	"枠の中の行の折り返しの幅は枠の中身の幅（タスク担当、2026-12-01。行が枠の最小の幅にならなければ、枠は中身で決まる）",
	"「ほかの場所」の行も同じ問題なので一緒に直す（タスク担当、2026-12-01）",
]

questions: []
