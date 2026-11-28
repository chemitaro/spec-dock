package spec

// 設計（Issue）。型 specdock/v1。

goals: [
	"押したときだけ並べ直し、ふだんのズーム・パンでは配置を変えない",
	"配置の規則はそのままに、折返しの幅を選ぶ層だけを足す",
	"探索の部品を DOM なしの純粋な関数にし、node で確かめ、iss-00683 でも使えるようにする",
]

current: "`buildWorld()` は毎回 `seenWidth()`（図の領域の幅 − 16）を `routeLayout()` の `width` に渡し、`V.width` は配置の幅と大きさの変化の合図を兼ねる。道具の列の「収める」（`data-act=\"fit\"`、`0` キーも）は `fit()`：`shown()`（layout と command band）を、上限 100%・下限 `minScale()` で収める。"
target:  "配置の幅は `V.plan?.width ?? seenWidth()`。「整えて収める」（`data-act=\"arrange\"`）が `arrange.js` の `chooseWidth()` で幅を選び、`V.plan` に持ち、1回だけ routing して上限 200% で収め、0.2 秒で動かす。「配置を変えずに収める」（`data-act=\"fit\"`、`0` キー）は今の `fit()`。"

design: {
	"D-01": {
		title: "探索の部品 `views/graph/arrange.js`（純粋な関数）"
		text: """
			DOM と layout.js に依存しない。export：

			- `ARRANGE = {budget: 24, first: 14, near: 3, maxScale: 2}`。
			- `wrapsKey(wraps)`：`layout()` の `wraps`（Map：容器の key → places）を、key の昇順に並べた JSON の文字列にする。同じ文字列なら同じ配置。
			- `scaleOf(size, view, maxScale = 2)`：`min(maxScale, view.width / size.width, view.height / size.height)`。寸法が正の有限値でなければ 0。
			- `chooseWidth({measure, view, current, area, maxScale = 2, budget = 24})`：`measure(W)` は `{width, height, key}` を返す（呼ぶ側が band を足した表示の範囲の寸法と wraps の key）。返り値 `{width, size: {width, height}, key, scale, evals: [{W, width, height, key, scale}], count}`。
			- `keepCurrent(before, after)`：`before`・`after` は `{scale, problems}`。`after.scale < before.scale − 1e-9` か `after.problems > before.problems` なら true（今の配置を保つ）。

			`chooseWidth` の手順（W はすべて整数に丸め、評価済みの W は評価しない。`measure` の呼び出しの合計は `budget` 以下）：

			1. 端：`narrow = measure(1)`（折返しが最多）、`wide = measure(1000000)`（折返しなし）。範囲 `lo = max(1, narrow.width)`、`hi = max(lo, wide.width)`。
			2. 最初の候補（この順に全部。評価済みの W は飛ばす。1 の2回を含めて最大 `first` = 14 回）：`current`（正のとき）、見積り `round(sqrt(area × view.width / view.height))` を `[lo, hi]` に収めたもの（`area` が正のとき）、`lo × (hi/lo)^(k/9)`（k = 0…9）。
			3. 近傍：順位の上から、key の違う評価を `near`（3）個まで選び、それぞれ、W の昇順で隣り合う評価のうち key の違うもの（下と上）との幾何平均の W を評価する（最大6回）。
			4. 境目：残りの回数で、その時点の1位の評価の key の連続（W の昇順で同じ key の続く範囲）の下の端と上の端の外側の、key の違う評価との間の幾何平均を、下・上の順に交互に評価する。どちらの側にも新しい整数の W がなければ終える。
			5. 順位：`scaleOf` が大きい（差が 1e-9 を超えるとき）、`|log((w/h) / (view.width/view.height))|` が小さい、key が `current` の評価の key と同じ、`|log(W / current)|` が小さい、W が小さいの順。1位を返す。

			二分探索・三分探索は使わない（高さと倍率は W について単調でも単峰でもない）。同じ入力なら同じ結果（決定的）。
			"""
		satisfies: ["R-02", "R-05"]
	}
	"D-02": {
		title: "ページの幅の状態と、配置の入口"
		text: """
			`views/graph.js`：

			- `V.plan = null | {width, ctx, moved}`：選んだ幅、それを選んだ配置の文脈 `ctx = \"${focus}|${mode}|${range}\"`、押した後にカメラを動かしたか。localStorage には保存しない。
			- `V.counts = {route: 0, measure: 0}`：`routeLayout()` と探索の `layout()` の呼び出しの数（mount で 0）。
			- `layoutWidth() = V.plan?.width ?? seenWidth()`。`buildWorld(focus, given = null)`：`V.width = seenWidth()`・`V.height = seenHeight()`（大きさの変化の合図、今のまま）。`given`（とっておいた routing の結果）があれば routing せずにそれを描き、なければ `V.counts.route++` して `routeLayout(…, {width: layoutWidth(), height, marks, heads})`。
			- `sigNow(focus)`：今の signature に `|${V.plan?.width ?? \"\"}` を足したもの。`render()` は、`V.plan` があってその `ctx` が今の文脈と違えば、先に `V.plan = null` にする（R-04：範囲、入れ子・木、focus）。
			- データの更新と checkRows の再配置は今の `render()` の経路のままで、`layoutWidth()` を使うので、選んだ幅が保たれる。カメラは今と同じく動かさない。
			- `layout.js` の `layout()` の `options.width` の説明を「折返しの幅（world の px）。ページは `seenWidth()` か選んだ幅を渡す」に直す（契約は同じ）。
			"""
		satisfies: ["R-03", "R-04"]
	}
	"D-03": {
		title: "「整えて収める」の処理 `arrange()`"
		text: """
			`arrange({resize = false} = {})`：

			1. 動いていれば終わりの状態にする（F-03）。`V.EG` がない、図の領域が隠れている、表示の領域の幅か高さが 0 以下なら何もしない（F-02）。
			2. 木：探索も再配置もせず、`fitCamera(2)` を適用して終わる（R-07）。
			3. `view = {width: clientWidth − 16, height: clientHeight − (barBottom() + 8) − 16}`。`measure(W)`：`V.counts.measure++`、`layout(scopes, cleanup, {...V.opts, focus, width: W, height, marks: V.marks, heads: V.heads}, {})`、返り値 `{width: max(L.width, V.cmd.right), height: L.height − V.cmd.top, key: wrapsKey(L.wraps)}`。`V.cmd.right` は band の行だけの右端（`commandModel` の返り値の `band.right + SIZE.margin`、band がなければ 0）で、`drawCommand` が `V.cmd = {top, width, right}` として記録し、`clearCommand` と `dispose` は `right: 0` にする。`V.cmd.width` は今の配置の幅を含む（`command.js` の `width: max(layout.width, right)`）ので、探索には使わない。`area` は今の `shown()` の幅 × 高さ、`current = layoutWidth()`。`chooseWidth` を同期で呼ぶ（F-01）。`V.lastArrange = {count, width, scale, kept: false, same, ms}` を記録する。
			4. 選んだ key が今の `wrapsKey(V.EG.layout.wraps)` と同じ：`V.plan = {width, ctx, moved}`、`V.width = seenWidth()`、`V.height = seenHeight()`、`V.sig = sigNow()`。再配置も routing もせず、カメラだけ（7 の決め方）。

			`moved` は、`resize` のときは前の plan の `moved`（前の plan がなければ false）を引き継ぎ、再押下のときは false。
			5. 違う：今の `V.EG` と前の `V.plan` をとっておき、前の箱・枠・畳んだまとまりの world の矩形（`layout.nodes` の `n:<id>`、`layout.groups` の `c:<key>`）、基準の Scope（D-05）、今のカメラを記録する。`V.plan = {width, ctx, moved}`（moved は 4 と同じ規則）にし、`V.sig = sigNow()`、`buildWorld(focus)`（routing 1回。`V.width`・`V.height` もここで今の値になる）、`paint()`、`paintCommand()`、`paintOrca()`。箱にキーボードのフォーカスがあったら、同じ `data-id` の新しい要素に `focus({preventScroll: true})` を戻す。
			6. 安全策（R-05）：`before = {scale: 押す前の shown() の scaleOf(…, 2), problems: 前の V.EG.problems}`、`after` は描いた後の同じ値。`keepCurrent(before, after)` なら、`V.plan` を前に戻し、`buildWorld(focus, とっておいた V.EG)`（routing しない）、`paint()`・`paintCommand()`・`paintOrca()`、`V.sig = sigNow()`、`V.lastArrange.kept = true`。カメラは 7 の決め方で即時に適用して終わる（動かした後の resize なら倍率と基準の位置を保つ）。前の plan に戻すときも、`V.width`・`V.height` は今の値にする（`buildWorld` が行う）。
			7. カメラの行き先：`resize` で `moved`（4 の規則で引き継いだ値）が true のときは、倍率を保ち、基準の Scope の画面の位置を保つ位置。それ以外は `fitCamera(2)`。`resize` か reduced motion（`matchMedia(\"(prefers-reduced-motion: reduce)\")`）か前の矩形がないときは即時に適用し、それ以外は D-04 で動かす。

			`fitCamera(max)`：今の `fit()` の計算を、上限を引数にしたもの（`s = max(minScale(), min(max, Vw/S.width, Vh/S.height))`、横は中央、縦は道具の列の下から中央）。`fit()` は `fitCamera(1)` を適用する（今と同じ動き）。

			カメラを動かす操作（ドラッグ、矢印キーのパン、`zoomAt`、`centerOn`、`keepAbovePanel`、`fit()`）は `V.plan.moved = true` にする（plan があるとき）。`relayout()` は、大きさが変わっていて `V.plan` があれば `arrange({resize: true})`、なければ今のとおり `render()`。
			"""
		satisfies: ["R-02", "R-04", "R-05", "R-07"]
	}
	"D-04": {
		title: "並べ直しの動き"
		text: """
			`V.anim = {raf, finish}`。200ms、`e = 1 − (1 − t)^3`。

			- world に `is-arranging` を付け、`graph.css` で、その間 `.gx-edges`、`.gx-tree`、`.gx-cmd`、`.gx-cmd-top`、`.gx-band` を `opacity: 0` にする（外すと 0.15s で戻る。reduced motion では transition なし）。
			- 新しい `.gx-box`・`.gx-frame`（`data-id`）、`.gx-clean`（`data-clean`）ごとに、前の矩形があれば `d = 前の左上 − 新しい左上` を求め、毎フレーム `transform: translate(d.x(1−e)px, d.y(1−e)px)`。前の矩形がない要素は `opacity` を 0 から 1 にする。
			- カメラ：`s(t) = s0 + (s1 − s0)e`。基準の Scope の中心の world の位置 `a(t) = aNew + (aOld − aNew)(1 − e)`（その要素の見える位置）、画面の位置 `p(t) = p0 + (p1 − p0)e`（`p0 = s0·aOld + t0`、`p1 = s1·aNew + t1`）、`t(t) = p(t) − s(t)·a(t)`。基準がなければ `tx`・`ty` を線形に補間する。毎フレーム `applyT()`。
			- 終わり（e = 1、または `finish()`）：transform と opacity を消し、`is-arranging` を外し、`V.anim = null`、`checkRows()` を1回、`paintCommand()`。
			- `checkRows()` と `onMarksResize()` は `V.anim` の間は何もしない（R-06）。`render()`、`arrange()`、`fit()`、`zoomAt`、パン、`centerOn`、`select()`、`onResize()` は、始めに `V.anim?.finish()` を呼ぶ（F-01、F-03）。`dispose()` は動きを止める（transform は world ごと捨てられる）。
			"""
		satisfies: ["R-06"]
	}
	"D-05": {
		title: "基準の Scope"
		text:  "選択中の Scope が前と新しい配置の両方の箱・枠にあればそれ。なければ、前の配置の箱・枠のうち、中心の画面の位置が図の領域の中央にいちばん近いもの（同じ距離なら layout.nodes の順で先）。新しい配置にないものは選ばない。どちらもなければ基準なし。"
		satisfies: ["R-04", "R-06"]
	}
	"D-06": {
		title: "道具の列とテストの入口"
		text: """
			`renderBar()`：今の `tool(\"fit\", \"収める\", …)` を、`<span class=\"tool-group\">` に入れた2つのボタンに置き換える：`<button … class=\"tool\" data-act=\"arrange\" aria-label=\"配置を整えて画面に収める\" title=\"配置を整えて画面に収める\">${ic(\"sparkle\")}<span class=\"lab\">整えて収める</span></button>` と `<button … class=\"tool is-icon\" data-act=\"fit\" aria-label=\"配置を変えずに収める\" title=\"配置を変えずに収める\">${ic(\"fit\")}</button>`。`onClick` の `arrange` は `arrange()`。`view_input` の `fit`（`0` キー）は今の `fit`。mount の図の領域の aria-label の「0 で全体」は「0 で配置を変えずに全体」にする。

			`window.specdockArrangeAudit()`（`export function arrangeAudit`、`dispose` で消す）：`{plan: {width, moved} | null, layoutWidth, routes, measures, last: V.lastArrange, animating, s, fitScale: scaleOf(shown(), view, 2), shown, view, wraps: wrapsKey(V.EG.layout.wraps)}`。実ブラウザーとページのテストが使う。
			"""
		satisfies: ["R-01", "R-02", "R-03"]
	}
}

compatibility: "画面の道、JSON、保存のキーは変わらない。道具の列の「収める」のボタンが「整えて収める」と「配置を変えずに収める」の2つになる（`data-act=\"fit\"` は今の動きのまま）。横断の構造は変わらない。"

risks: [
	"大きな構造で24回の layout が遅いこと：実ブラウザーで `V.lastArrange.ms` を測り report に残す。この repo の『全体』で 1 秒を超えたら、評価の回数の上限を下げる案を統括に上げる",
	"線を引いた後に、候補の比較が逆転し得ること（線なしで比べるため）：安全策で今より悪くはならないが、未評価のよりよい配置は保証しない",
	"command band の幅が W によって変わる場合：最終の収めは実寸なので全体は収まる。探索の倍率の予測との差は report に残す",
]
