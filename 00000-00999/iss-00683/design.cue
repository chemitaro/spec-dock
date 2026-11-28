package spec

// 設計（Issue）。型 specdock/v1。

goals: [
	"押したときだけ並べ直し、ふだんのズーム・パン・データの更新では選んだ幅を保つ",
	"配置の規則はそのままに、幅を選ぶ層と、行の割り当てを保つ層だけを足す",
	"幅を選ぶ部品と compose の拡張を DOM なしの純粋な関数にし、node で確かめる",
	"構造の図（iss-00682）と、UI・キー・動き・安全策・順位の規則をそろえる",
]

current: "`layoutRepo(key)` は `routeLayout(…, {width: bodyWidth(A.width, depthOf(key))})`。`compose()` は枠の中の項目（自分の図と子の枠）を `bodyWidth(width, depth)` で、一番外を `width − 2·margin` で `pack()` する。`sigOf(key)` は `bodyWidth(A.width, depth)` を含む。`relayout()` は幅が変わったときだけ `render()`。道具の列は `tool(\"fit\", \"収める\", …)`。`fit()` は上限 100%、下限 `minScale()`（0.002 以上）。"
target:  "`A.plan`（outer・graph・limits・breaks・ctx・moved・view）があれば、`layoutRepo` は `graph[key]`、`compose()` は `plan` の幅と記録した行で並べる。「整えて収める」（`data-act=\"arrange\"`）が `allgraph/arrange.js` の `planArrange()` で計画を選び、各図を1回だけ routing して、上限 200% で収め、0.2 秒で動かす（動きは `graph/move.js`）。「配置を変えずに収める」（`data-act=\"fit\"`、`0` キー）は今の `fit()`。"

design: {
	"D-01": {
		title: "compose の拡張：計画の幅と、行の割り当ての記録・使い回し（`allgraph/compose.js`）"
		text: """
			`compose(repos, sizes, options)` に `options.plan`（省略は null）を足す。`plan = {outer?: px, limits?: {key: px}, breaks?: {container: {ids: [id…], starts: [id…]}}}`。

			- 一番外の折返しの幅 = `plan.outer ?? width − 2·REPO.margin`。各枠の折返しの幅 = `plan.limits?.[key] ?? bodyWidth(width, depth)`。
			- 項目の ID：枠の中の自分の図は `\"@\"`、子の枠はそのリポジトリの key。一番外の容器の key は `\"\"`（空の文字列）。図のない枠（loading など）の棚は子の枠だけを項目にする（今の構成のまま）。
			- `pack(items, limit, ids, rec)`：`rec`（`plan.breaks?.[container]`）があり、`rec.ids` が今の `ids` と同じ並び（長さと各要素が一致）なら、`rec.starts` にある ID の項目（先頭の項目は常に）で新しい行を始め、`limit` は見ない。なければ今と同じ規則（`x > 0 && x + gap + w > limit` で次の行）。座標・行の高さ・幅の計算は今と同じ。
			- 返り値に `rows: {container: {ids, starts}}` を足す：項目が1つ以上ある各容器（表示する枠と一番外）の、今回の並びと、実際に行の先頭になった ID（先頭の項目を含む）。
			- `plan` がないときの `frames`・`order`・`width`・`height`・`other` は今と同じ（R-02）。`bodyWidth`、`anchorShift`、`REPO` は今のまま export する。
			"""
		satisfies: ["R-02", "R-04", "R-09"]
	}
	"D-02": {
		title: "幅を選ぶ部品 `views/allgraph/arrange.js`（純粋な関数）"
		text: """
			DOM と layout.js に依存しない。`graph/arrange.js` の `chooseWidth`・`scaleOf`・`ARRANGE` と、`compose.js` の `compose` を使う。export：

			`planArrange({repos, sizes, options, graphs, view, prev})`

			- `repos`・`sizes`・`options`（`range`・`width`・`bands`・`keep`・`other`）：ページが今の `compose()` に渡すものと同じ（帯の形を含む）。
			- `graphs`：key → `{measure(W) → {width, height, key}, current: W}`。図を見せているリポジトリ（`sizes[key].status === \"ok\"` かつ `shown > 0`）だけ。`measure` は線なしの `layout()` の寸法と wraps の key（ページが作る）。
			- `view = {width, height}`：表示の領域。`prev`：今の計画（なければ null）。

			手順（すべて同期。同じ入力なら同じ結果）：

			1. 図の幅：`graphs` の key の昇順に、`chooseWidth({measure, view, current, area: 0, maxScale: ARRANGE.maxScale, budget: ARRANGE.budget})`。`graph[key] = res.width`。`sizes2` は `sizes` の各 key の `w`・`h` を `res.size` に置き換えたもの（ほかの値はそのまま）。`predictedWraps[key] = res.key`。
			2. 並べ幅：`base = compose(repos, sizes2, {...options, plan: {limits: {}}})` の `order` を逆順にたどり（子が親より先）、`base.rows[key]` の項目が2つ以上ある key ごとに、`chooseWidth({measure: (X) => 枠の寸法, view, current, area: 0, maxScale, budget})`。枠の寸法の measure は `c = compose(repos, sizes2, {...options, plan: {limits: {...limits, [key]: X}}})` の `f = c.frames.get(key)` で `{width: f.x2 − f.x1, height: f.y2 − f.y1, key: JSON.stringify(c.rows[key]?.starts ?? [])}`。`current` は `prev?.limits?.[key] ?? bodyWidth(options.width, depth)`。`limits[key] = res.width`。
			3. 一番外：`base.rows[\"\"]` の項目が2つ以上なら、同じく `chooseWidth` で、measure は `compose(…, {plan: {outer: X, limits}})` の world の `{width, height, key: JSON.stringify(rows[\"\"].starts)}`、`current` は `prev?.outer ?? options.width − 2·REPO.margin`。そうでなければ `outer = options.width − 2·REPO.margin`。
			4. `final = compose(repos, sizes2, {...options, plan: {outer, limits}})`。返り値 `{outer, graph, limits, breaks: final.rows, predicted: {width: final.width, height: final.height, scale: scaleOf(final, view, maxScale)}, wraps: predictedWraps, counts: {layouts: 1 の measure の合計, composes: compose の呼び出しの合計}}`。

			候補の組み合わせは見ない（各枠の候補は、選び済みの子の寸法を固定して評価する）。beam search は範囲外。
			"""
		satisfies: ["R-03", "R-09", "F-02"]
	}
	"D-03": {
		title: "ページの計画の状態と、配置の入口（`views/allgraph.js`）"
		text: """
			- `A.plan = null | {outer, graph, limits, breaks, ctx, moved, view: {w, h}}`。localStorage には保存しない。`stats.measures`（探索の `layout()` の数）を足す（`stats.layouts` は今のまま `routeLayout()` の数）。`dispose` で `A.anim?.cancel()`、`A.anim = null`、`A.plan = null`、`A.lastArrange = null`、`A.resizePending = false`、`window.specdockArrangeAudit` を消す（自分のものなら）。
			- `graphWidthOf(key) = A.plan?.graph?.[key] ?? bodyWidth(A.width, depthOf(key))`。`sigOf(key)` の幅の部分と `layoutRepo(key)` の `width` はこれを使う。
			- `compose()` を呼ぶ所（`draw()` の `A.plain` と `A.comp`、`visibleWith`）は `plan: A.plan` を渡す（`plan` の `outer`・`limits`・`breaks` だけが効く）。`updateDepths()` は計画なし（深さは幅によらない）。
			- `planCtx() = ${A.range}|${items().map((r) => `${r.repository}>${r.parent ?? \"\"}`).join(\",\")}`。`render()` の始めで、`A.plan` の `ctx` が今と違えば `A.plan = null`（R-06）。
			- `busy()`：`items()` のどれかが、`R` にない、`status === \"loading\"`、または `needsLayout(key)`。`renderBar()` は `busy()` のとき arrange のボタンに `disabled` を付ける。
			- 大きさの変化：`relayout()` は、`A.plan` があり、`seenSize()`（`{w: seenWidth(), h: seenHeight()}`）が `A.plan.view` と違えば `arrange({resize: true})`。`A.plan` がなければ今のとおり（幅が変わったときだけ `render()`）。
			- `arrange({resize: true})` が `busy()` で何もできないときは、`A.resizePending = true` にして `render()`（今の計画で組み立て、`A.width`・`A.height` を今の値にする）。`stepLayout()` は、配置の待ちがなくなった（どの key も `needsLayout` でない）とき `A.resizePending` なら、それを false にして `arrange({resize: true})` を呼ぶ（R-06：落ち着いた後の選び直しを失わない）。
			- カメラを動かす操作（ドラッグ、ピンチ、矢印キーのパン、`zoomAt`、`fit()`、`centerOn`、`keepAbovePanel`）は、`A.moved = true` に加えて、`A.plan` があれば `A.plan.moved = true` にする。
			"""
		satisfies: ["R-02", "R-05", "R-06", "R-07"]
	}
	"D-04": {
		title: "「整えて収める」の処理 `arrange({resize = false})`"
		text: """
			1. 動いていれば終わりの状態にする（F-01）。`resize` のときは、まず `A.width = seenWidth()`（変われば `updateDepths()`）、`A.height = seenHeight()` にする（計画にない図・枠の既定の幅と、current の既定が今の画面の幅になる）。`A.el` がない、図の領域が隠れている、`items()` が空、`busy()`、表示の領域 `view = {width: clientWidth − 16, height: clientHeight − (barBottom() + 8) − 16}` の幅か高さが 0 以下なら何もしない（F-02、R-07）。
			2. `graphs`：図を見せている各リポジトリの `measure(W)`：`stats.measures++`、`layout(scopes, cleanup, {mode: \"nest\", range: A.range, focus: null, width: W, height: A.height, marks: r.marks, heads: r.heads}, {})`、返り値 `{width: L.width, height: L.height, key: wrapsKey(L.wraps)}`。`current = graphWidthOf(key)`。
			3. `before = {scale: scaleOf(worldSize(), view, 2), problems: 図の eg.problems の合計}`。`res = planArrange({repos: items(), sizes: A.sizes, options: {range, width: A.width, bands/keep/other: A.shape の値}, graphs, view, prev: A.plan})`。`keep = resize && !!A.plan?.moved`。`A.lastArrange = {measures, composes, ms, same, kept: false, predicted: res.predicted.scale, scale: null}`。
			4. 同じ：各図の `res.wraps[key]` が `wrapsKey(r.eg.layout.wraps)` と同じで、`res.breaks` が今の `A.comp.rows` と同じ（JSON の比較）なら、`A.plan = {…res, ctx, moved: keep, view: seenSize()}`、各図の `r.sig = sigOf(key)`、`A.moved = true`。routing も描き直しもせず、カメラだけ（7）。
			5. 違う：各リポジトリの `{eg, sig, html}`、前の `A.plan`、前の `A.comp`（枠と各図の配置）、今のカメラ、基準の Scope の候補（D-05）、キーボードのフォーカスのある箱（repo と id）をとっておく。`A.plan = {…}`（4 と同じ）にし、図のある各リポジトリを `layoutRepo(key)`（それぞれ routing は多くても1回。幅も入力も変わらず sig が同じ図は今の結果を使い、routing しない）してから、`A.moved = true`、`draw()` を1回（R-07：途中で world を書き換えない）。フォーカスを同じ (repo, id) の新しい要素に戻す。
			6. 安全策（R-09）：`after = {scale: scaleOf(worldSize(), view, 2), problems: 合計}`。`keepCurrent(before, after)` なら、とっておいた `{eg, sig, html}` と前の計画（なければ null。`view` は `seenSize()` にする）に戻して `draw()`、`A.lastArrange.kept = true`、カメラを 7 の決め方で即時に適用して終わる。
			7. カメラ：`keep` のときは倍率を保ち、基準の Scope の画面の位置を保つ位置（基準がなければ今のカメラ）。それ以外は `fitCamera(2)`：`s = max(minScale(), min(2, view.width / W, view.height / H))`、`tx = (clientWidth − W·s)/2`、`ty = top + max(0, (clientHeight − top − 8 − H·s)/2)`（W・H は `worldSize()`、top は `barBottom() + 8`。今の `fit()` の上限を引数にしたもの。`fit()` は今の上限 1 のまま）。`resize`、reduced motion（`matchMedia(\"(prefers-reduced-motion: reduce)\")`）、前の配置がないときは即時、それ以外は D-06 で動かす。`A.lastArrange.scale` と `ms` を記録する。
			"""
		satisfies: ["R-03", "R-06", "R-07", "R-09", "F-01", "F-02"]
	}
	"D-05": {
		title: "基準の Scope（repository, scopeId）"
		text:  "Scope の world の矩形 = その枠の `body` の原点（`comp.frames.get(repo).body.x, y`）+ その図の `layout.nodes` の箱・枠の矩形。選択中の Scope（`A.sel`）が前と新しい配置の両方にあればそれ。なければ、前の配置の Scope のうち、中心の画面の位置が図の領域の中央にいちばん近いもの（同じ距離なら `A.comp.order` の順、その中で `layout.nodes` の順で先）で、新しい配置にもあるもの。どちらもなければ基準なし。返り値 `{repo, id, old: {x, y}, now: {x, y}}`（world の中心）。"
		satisfies: ["R-06", "R-08"]
	}
	"D-06": {
		title: "並べ直しの動きと、共有の部品 `views/graph/move.js`"
		text: """
			`graph.js` の `animate` の時間（200ms）・緩急（`1 − (1 − t)^3`）・カメラのつなぎ方（基準の Scope の world の位置と画面の位置を補間）・`is-arranging` の付け外し・終わりの処理の呼び方を、`move.js` に切り出す：`MOVE_MS = 200`、`reducedMotion()`、`moveItems({world, items: [{el, dx, dy} | {el, fade: true}], from, to, anchor, apply(camera), onEnd()}) → {finish, cancel}`（`finish` は終わりの状態にして `apply(to)` と `onEnd()`、`cancel` は何も呼ばずに止める）。`graph.js` は `animate` をこれで書き直し、振る舞いを変えない（R-10）。

			`allgraph.js`：
			- 要素：`section.ax-repo`（`data-repo`）、その中の `.gx-box`・`.gx-frame`（`data-id`）・`.gx-clean`（`data-clean`）。前と新しい world の左上の差を求める。枠は `d = 前の枠の左上 − 新しい枠の左上`。枠の中の要素は、自分の枠の中で translate されるので、`d = (前の world の左上 − 新しい world の左上) − その枠の d`。前にない要素は `fade`。
			- `A.anim = {finish, cancel}`。終わり（`onEnd`）：`A.anim = null`、`checkRows()`、`paintCommand()`。`cancel` の後も `A.anim = null` にする（呼ぶ側が行う。graph.js の今の cancel と同じく、止めた動きは残さない）。
			- `allgraph.css`：`.gx .gx-world.is-arranging .ax-body > :is(.gx-edges, .gx-tree) { opacity: 0; transition: none; }` と `.gx .gx-world.is-arranging :is(.ax-repo, .gx-box, .gx-frame, .gx-clean) { transition: none; }`（command の層は graph.css の今の規則で隠れる）、reduced motion では transition なし。
			- `checkRows()` と `onMarksResize()` は `A.anim` の間は何もしない。`render()`、`draw()`、`arrange()`、`fit()`、`zoomAt()`、パン、`centerOn()`、`select()`、`onResize()` は、始めに `A.anim?.finish()` を呼ぶ（F-01）。`dispose()` は `A.anim?.cancel()`。
			"""
		satisfies: ["R-08", "R-10", "F-01"]
	}
	"D-07": {
		title: "道具の列とテストの入口"
		text: """
			`renderBar()`：`D.zoomHtml(A.s) + <span class=\"tool-group\">（arrange のボタン：class=\"tool\"、ic(\"sparkle\")、ラベル「整えて収める」、aria-label と title「配置を整えて画面に収める」、busy のとき disabled）（fit のボタン：class=\"tool is-icon\"、ic(\"fit\")、aria-label と title「配置を変えずに収める」）</span> + D.rangesHtml(A.range)`（graph.js と同じ HTML の形）。`onClick` の `arrange` は `arrange()`。mount の aria-label を「…0 で配置を変えずに全体」にする。

			`window.specdockArrangeAudit()`（`export function arrangeAudit`）：`{plan: {outer, graph, limits, moved} | null, busy, routes: stats.layouts, measures: stats.measures, composes: stats.composes, last: A.lastArrange, animating: !!A.anim, s: A.s, fitScale: scaleOf(worldSize(), view, 2), world: worldSize(), view, rows: A.comp?.rows ?? null, frames: {key: [x1, y1, x2, y2]}, wraps: {key: wrapsKey(r.eg.layout.wraps)}, side: 子の枠が2つ以上並ぶ行の数（一番外を含む）}`。ページのテストと実ブラウザーが使う。
			"""
		satisfies: ["R-01", "R-03", "R-05", "R-07"]
	}
}

compatibility: "画面の道、JSON、保存のキーは変わらない。計画がないときの横断の構造の配置は今と同じ。道具の列の「収める」が「整えて収める」と「配置を変えずに収める」の2つになる（`data-act=\"fit\"` と `0` キーは今の動き）。構造の図の振る舞いは変わらない（動きの部品の切り出しだけ）。"

risks: [
	"大きな範囲（全体）で、リポジトリの数 × 24 回の layout が遅いこと：実ブラウザーで `A.lastArrange.ms` を測り report に残す。既定の範囲（次）で 1 秒を超えたら、図ごとの回数の上限を下げる案を統括に上げる",
	"各枠を、選び済みの子の寸法の1つで評価するので、組み合わせとしての最良は保証しない（beam search は範囲外）：予測と実際の倍率、全体の空き（world の面積に対する枠の面積の割合）を report に残し、beam search の要否の判断の材料にする",
	"線を引いた後に図が広がり、予測より倍率が小さくなること：行の割り当ては保ち、最終の収めは実寸で行う。差を report に残す",
	"同期の routing（図のあるリポジトリの数だけ）で、押した直後に画面が止まること：ms を report に残す",
]
