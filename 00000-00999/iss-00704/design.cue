package spec

// 設計（Issue）。型 specdock/v1。

goals: [
	"折り返しの規則は graph/command.js の1か所に置き、項目の形（DOM の要らない数）からも測れるようにする",
	"枠と図の大きさは compose と arrange が同じ関数（frameBox・worldBox）で測り、描く側は測ったときの幅を使う",
	"band に wrap の形がないときは今と同じ結果にする",
]

current: """
	bandShape は各行の1段の `{h, w}` を作り、frameBox はその w を枠の最小の幅に、compose は h を先に bodyY に入れる。worldBox は other.w を図の最小の幅にする。arrange の outerShelf は `frameBox(body, body.y - frame.y1, band, shelf)` で候補の枠を測る。crossModel は行に幅を渡さない（1段）。
	"""

target: """
	band は `{h, w, wrap}`（wrap は項目の幅と高さと lead の幅の数だけ）を持つ。frameBox は枠の中身の幅で行を折り返して行の高さと幅を決め、bodyY・shelfY をその高さで出す。worldBox は外側の棚の幅で「ほかの場所」を折り返す。compose は折り返しの幅を枠（`bandWidth`）と other（`wrapWidth`）に記録し、crossModel はそれを行の `width` にして commandModel に渡す。
	"""

design: {
	"D-01": {
		title: "数の形からの折り返し（`graph/command.js`）"
		text: """
			- `export function bandSizes(items, lead = null)`：`{ lead: leadWidth(lead), items: items.map((it) => [itemWidth(it), itemHeight(it)]) }`（JSON にできる数だけ）。
			- `export function wrapSizes(sizes, width)`：`sizes.items` を順に段へ詰める（`width` が数でないか 0 以下なら1段、段の最初はいつも置き、2つ目からは「段の右の端 + BAND.gap + 幅」が `width - sizes.lead` を越えると次の段）。`{ width: sizes.lead + 最も広い段の幅, height: 段の高さの合計 + (段の数-1)×BAND.rowGap, lines: 段ごとの項目の数 }` を返す。項目がなければ `{ width: 0, height: BAND.h, lines: [] }`。1段なら height は今の `bandRowHeight`（いちばん高い項目、最低 BAND.h）と同じ。
			- `bandLines`・`bandRowHeight`・`bandRowExtent`（iss-00702）は `wrapSizes(bandSizes(items, lead), width)` の段の数で項目を分けるように直し、規則を1か所にする（結果は今と同じ）。
			"""
		satisfies: ["R-01", "R-02", "F-02", "F-03"]
	}
	"D-02": {
		title: "band の形（`allgraph/command.js` の `bandShape`）"
		text: """
			各行の band を `{ h, w, wrap: bandSizes(items, UNSCOPED.lead) }`、「ほかの場所」を `{ h, w, wrap: bandSizes(items, OTHER_LEAD) }` にする。h・w は今の1段の値のまま（F-01 の互換と、wrap を使わない呼び手のため）。key は wrap を含む今の JSON。
			"""
		satisfies: ["R-01", "R-02", "F-01"]
	}
	"D-03": {
		title: "枠と図の測り方（`allgraph/compose.js`）"
		text: """
			- `frameBox(body, aboveY, band, shelf)`：第2引数を「行の上の端の y（見出しと警告の下、枠の上の端から）」にする。`contentsW = Math.max(REPO.headW, graph ? 0 : body.w, shelf?.w ?? 0)`。band に wrap があれば `ext = wrapSizes(band.wrap, contentsW)`、`bandH = REPO.band + ext.height - BAND.h`、`bandW = ext.width + 2 * REPO.pad`、`bandWidth = contentsW`。wrap がなければ今どおり（bandH は band.h か数の band、bandW は band.w、bandWidth は null。band がなければ bandH 0）。`bodyY = aboveY + bandH`、`shelfY`・`contentsH` は bodyY から今と同じ式。返り値は `{ w: Math.max(contentsW + 2 * REPO.pad, bandW), h: contentsH + REPO.pad, shelfY, bodyY, bandH, bandWidth }`。
			- `compose` の `measure`：棚を先に詰め（棚は bodyY によらない）、`frameBox(body, REPO.head + warnH, band, shelf)` の bodyY・bandH・bandWidth を b に入れる。`place` は `frames.set` に `bandWidth` を足す。
			- `worldBox(top, other)`：other に wrap があれば `ext = wrapSizes(other.wrap, top.w - 2 * REPO.pad)`、`otherH = REPO.other + ext.height - BAND.h`、`w = Math.max(ext.width + 2 * REPO.pad, top.w)`、返す other に `wrapWidth = top.w - 2 * REPO.pad` を足す。wrap がなければ今どおり。`compose` の otherH は `options.other.h` でなく返った other の高さ（`y2 - y1`）にする。
			"""
		satisfies: ["R-01", "R-02", "F-01", "F-02"]
	}
	"D-04": {
		title: "整えて収めるの探索（`allgraph/arrange.js` の `outerShelf`）"
		text:  "`frameBox(body, frame.band.y1 - frame.y1, options.bands?.[key], shelf)` にする（行の上の端は候補によらない）。worldBox の呼び方は今のまま（D-03 で other を折り返す）。これで候補の枠と図の大きさは compose と同じ関数・同じ幅で測られる。"
		satisfies: ["R-03"]
	}
	"D-05": {
		title: "描く側（`allgraph/command.js` の `crossModel`）"
		text:  "枠の行は `{ ..., width: f.bandWidth ?? null }`、「ほかの場所」は `{ ..., width: comp.other.wrapWidth ?? null }` を commandModel に渡す。bandModel（iss-00702）がその幅で折り返すので、項目の段は測ったときと同じになる。"
		satisfies: ["R-04"]
	}
	"D-06": {
		title: "試験と実ブラウザー"
		text: """
			- graph/command.js：`wrapSizes`・`bandSizes` と、`bandLines`・`bandRowHeight`・`bandRowExtent` が今の試験のまま通ること（tests/js/dashboard_graph_command.mjs）。
			- compose（tests/js/dashboard_allgraph_compose.mjs）：wrap のある band で枠の幅が中身の幅、bandH・bodyY・枠の高さが段の分だけ増える、収まるときは今と同じ、1つが広いときは枠がその幅、wrap のない band は今と同じ。other の折り返しと図の幅・枠の y。
			- arrange（tests/js/dashboard_allgraph_arrange.mjs）：同じ候補の frameBox・worldBox の大きさが compose と一致する。
			- command（tests/js/dashboard_allgraph_command.mjs）：bandShape の wrap、crossModel が行に bandWidth・wrapWidth を渡し、描いた項目が f.band の中に収まる。
			- 実ブラウザー：worktree のソースのダッシュボードを別のポートで立て、横断の構造を幅 1600px で撮り、直す前（常駐 47800）と比べる（範囲「これから」で「整えて収める」も）。
			"""
		satisfies: ["R-01", "R-02", "R-03", "R-04"]
	}
}

rejected: [
	"compose に関数（bandAt）を渡す：探索の鍵と band の key が JSON で比べるので、数の形にする。",
	"compose の中に折り返しの規則をもう1つ書く：規則が二重になる。graph/command.js の wrapSizes を使う。",
]

compatibility: "band が `{h, w}` だけ・数だけのとき、frameBox・worldBox は今と同じ値を返す。frameBox の第2引数の意味が変わるので、呼び手（compose・arrange）を一緒に直す。frames に bandWidth、other に wrapWidth が増える。"

risks: [
	"枠の中の行の高さが中身の幅で変わるので、探索の候補ごとに枠の高さが変わる（今は一定）。探索の結果（選ぶ幅）が今と変わりうる（意図どおり）。",
]
