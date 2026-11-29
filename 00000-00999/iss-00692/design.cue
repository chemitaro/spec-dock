package spec

// 設計（Issue）。型 specdock/v1。

goals: [
	"新しい操作は、各画面の `arrange()` の隣に `rewrap()` を1つ足し、plan・anchor・カメラ・動きの部品（`anchorOf`、`cameraAfter`、`moveItems` の `animate`、`keepsPlan`、`refit`）をそのまま使う",
	"plan に種類（`kind`）を足し、表示領域の変化と読み込みの待ちの後の選び直しを、種類で分ける1か所の分岐にする",
	"「整えて収める」と「配置を変えずに収める」、plan がないときの振る舞いは変えない",
]

current: """
	構造の図（`views/graph.js`）：`layoutWidth() = V.plan?.width ?? seenWidth()`。`arrange()` は `chooseWidth` で幅を探し、`V.plan = {width, ctx, moved, view}`、routing を1回し、`anchorOf` と `cameraAfter` でカメラを決め、`animate`（`moveItems`）で動かす。`relayout()` は plan があれば `keepsPlan` で `refit()`、なければ `arrange({resize: true})`。
	横断の構造（`views/allgraph.js`）：`graphWidthOf(key) = A.plan?.graph?.[key] ?? bodyWidth(A.width, depthOf(key))`、`compose(…, {width: A.width, plan: A.plan})` は `plan.outer`・`plan.limits`・`plan.breaks` を使う。`arrange()` は `planArrange` で探し、`A.plan = {outer, graph, limits, breaks, ctx, moved, view}`。`relayout()` と `stepLayout()` の待ちの後は `arrange({resize: true})`。
	帯（`views/graph/draw.js` の `arrangeHtml`）：収めるの組に `data-act="arrange"`（sparkle）と `data-act="fit"`（fit）。
	"""

target: "収めるの組が [整えて収める, 今の幅と倍率に合わせて並べ直す, 配置を変えずに収める] の3つになり、`data-act=\"rewrap\"` が各画面の `rewrap()` を呼ぶ。plan は `kind: \"fit\" | \"width\"` を持ち、表示領域の変化と待ちの後は、`keepsPlan` でなければ種類に合わせて `arrange` か `rewrap` を呼ぶ。"

design: {
	"D-01": {
		title: "アイコン `fitWidth` と帯のボタン（`core/ui.js`、`views/graph/draw.js`）"
		text: """
			- `ICONS.fitWidth = '<path d="M4 5v14M20 5v14M8 12h8M10.5 9.5 8 12l2.5 2.5M13.5 9.5 16 12l-2.5 2.5"/>'`（左右の縦の線と、その間の両向きの矢印。線の太さ・端は ds-icon の今の CSS のまま）。形の細部は実装担当が描いて確かめてよいが、`|←→|` の形で、帯のほかのアイコン（minus、plus、sparkle、fit、tree、nest、範囲のアイコン、sliders）の path と違うこと。
			- `arrangeHtml({ disabled = false, rewrapDisabled = disabled } = {})`：組の中を `[arrange（disabled）, rewrap（rewrapDisabled）, fit]` の順にする。rewrap のボタンは `<button type="button" class="tool is-icon" data-act="rewrap" aria-label="今の幅と倍率に合わせて並べ直す" title="今の幅と倍率に合わせて並べ直す"${rewrapDisabled ? " disabled" : ""}>${ic("fitWidth")}</button>`。
			- 構造の図の `renderBar` は `D.arrangeHtml({ rewrapDisabled: o.mode === "tree" })`、横断の構造は今のまま `D.arrangeHtml({ disabled: busy() })`（rewrap も busy() で disabled）。
			- CSS：今の `.tool-group` と `.tool.is-icon` の規則で、PC は横に3つ、スマホ（`@container app (max-width: 640px)`）は縦に3つ並ぶ。CSS を足す必要はない見込み。実ブラウザー（D-06）でスマホの帯が画面に収まり、凡例などと重ならないことを確かめ、重なるときだけ graph.css・allgraph.css を直す。
			- golden（`tests/fixtures/issue614/graph_dom_golden.json`）の帯の HTML は、このボタンの分だけ直す。
			"""
		satisfies: ["R-05"]
	}
	"D-02": {
		title: "plan の種類（両方の画面）"
		text: """
			- 構造の図の `V.plan` は `{kind, width, ctx, moved, view}`、横断の構造の `A.plan` は `{kind, outer, graph, limits, breaks, ctx, moved, view}` と、`kind: "width"` のときだけ `width`（選んだ W）。
			- `arrange()` が作る plan（`nextPlan`、構造の図の `V.plan = {…}`）は `kind: "fit"`。
			- `arrange()` の「良くないので今の配置を描き直す」枝（graph の `keepCurrent`、allgraph の R-09）は、今と同じく `prev ? {...prev, moved: …, view: seenSize()} : null` だが、`prev.kind === "width"` なら `moved: true` のまま（幅の plan は読み手の倍率を使う。R-04）。種類は prev のまま（R-03 の「ただし」）。
			- `arrangeAudit()` の `plan` に `kind` を足す（横断の構造は `width` も）。`lastArrange` に `kind`（`"fit"` か `"width"`）を足す。テストと実ブラウザーの確かめはこれを読む。
			- ほかの plan の扱い（ctx の違いで捨てる、`layoutWidth`、`graphWidthOf`、`sigNow`、`sigOf`、`compose` への受け渡し）は今のまま。幅の plan も同じ形の値を持つので、同じ所で効く。
			"""
		satisfies: ["R-03"]
	}
	"D-03": {
		title: "構造の図の `rewrap({resize})`（`views/graph.js`）"
		text: """
			`onClick` の `data-act` に `else if (a === "rewrap") rewrap();` を足す。

			```js
			function rewrap({ resize = false } = {}) {
			  V.anim?.finish();
			  if (!V.el || !V.EG || !V.data || !V.ctx || V.el.view.hidden) return; // F-02
			  if (V.opts.mode === "tree") return; // R-01: the tree does not use a width
			  const view = arrangeView();
			  if (!(view.width > 0 && view.height > 0)) return; // F-01, as arrange()'s F-02
			  if (!(Number.isFinite(V.s) && V.s > 0)) return; // F-01
			  const t0 = performance.now();
			  const W = Math.max(1, Math.round(seenWidth() / V.s));
			  const focus = focusNow();
			  const old = V.EG;
			  V.plan = { kind: "width", width: W, ctx: planCtx(focus), moved: true, view: seenSize() };
			  const same = measureAt(W, focus).key === wrapsKey(old.layout.wraps);
			  V.lastArrange = { kind: "width", count: 1, width: W, scale: V.s, kept: false, same, ms: 0 };
			  if (same) {
			    V.width = seenWidth(); V.height = seenHeight(); V.sig = sigNow(focus);
			    setCamera(widthCamera(null)); // R-07: the width fitted, the height as it is
			  } else {
			    const from = { s: V.s, tx: V.tx, ty: V.ty };
			    const focusedId = focusedBox();
			    V.sig = sigNow(focus);
			    buildWorld(focus); paint(); paintCommand(); paintOrca(); refocus(focusedId);
			    const anchor = anchorOf(old.layout, V.EG.layout);
			    const to = widthCamera(anchor); // R-07: the zoom stays, the world fits the width, the anchor keeps its height
			    if (resize || reducedMotion()) setCamera(to);
			    else animate(rectsOf(old.layout), anchor, from, to);
			  }
			  V.lastArrange.ms = Math.round(performance.now() - t0);
			}
			```

			- 折返しが同じかは、`arrange()` の `same` と同じく wraps のキーで見る（measure は1回、routing はしない）。初めの配置（倍率 100%）では W = seenWidth() = 今の layout の幅なので same になる（R-01）。
			- `keepCurrent` の比べはしない（読み手が求めた幅なので、全体の大きさで良し悪しを決めない）。
			- 縦は収めない：カメラは `widthCamera(anchor)`（D-07）。
			- 実装の細部（`buildWorld` などの呼び方を `arrange()` と共通の小さな関数にまとめるか）は、振る舞いが同じなら実装担当の裁量。
			"""
		satisfies: ["R-01", "R-06", "F-01", "F-02"]
	}
	"D-04": {
		title: "横断の構造の `rewrap({resize})`（`views/allgraph.js`）"
		text: """
			`onClick` の `data-act` に `else if (a === "rewrap") rewrap();` を足す。手順は `arrange()` の形に合わせる：

			1. `A.anim?.finish()`。`!A.el || !A.ctx` なら何もしない。`resize` なら `arrange()` と同じく `A.width`（変われば `updateDepths()`）と `A.height` を今の大きさにする。`A.el.view.hidden || !items().length` なら何もしない（F-02）。
			2. `busy()` なら、`resize` のときだけ `A.resizePending = true; render(A.root, A.ctx)`（今の `arrange()` と同じ）、どちらも終わる。
			3. `arrangeView()` の幅・高さが 0 以下（`arrange()` の F-02 と同じ判定）、または `A.s` が有限で 0 より大きくなければ何もしない（F-01）。`W = Math.max(1, Math.round(seenWidth() / A.s))`。
			4. `graph[key] = limits[key] = bodyWidth(W, depthOf(key))`（`items()` のすべての key）。`nextPlan = {kind: "width", width: W, outer: W − 2·REPO.margin, graph, limits, breaks: null, ctx: planCtx(), moved: true, view: seenSize()}`。`breaks: null` なので、`compose` は計画のないときと同じく、折返しの幅に収まる限り兄弟を横に並べる（R-02）。倍率 100% では W = A.width なので、`outer`・`limits`・`graph` は計画のないときの値と同じで、配置も同じ。
			5. `arrange()` と同じく、`saved`（各リポジトリの `eg`・`sig`・`html`）、`oldComp = A.comp`、`oldCentres`、`focused`、`from` を取り、`A.plan = nextPlan`、各 key に `layoutRepo(key)`（`sigOf` に図の幅が入っているので、幅が変わらないリポジトリは layout しない）、`A.moved = true`、`draw()`、`refocus(focused)`。
			6. layout が1つも起きず、`oldComp` と `A.comp` の各枠の矩形（`x1, y1, x2, y2`）がすべて同じなら、`setCamera(widthCamera(null))` で終わる（same。横だけ合わせる）。
			7. そうでなければ `anchor = anchorOf(oldCentres, scopeCentres(A.comp, …))`、`to = widthCamera(anchor)`（D-07）。`resize || reducedMotion() || !oldComp` なら `setCamera(to)`、それ以外は `animate(oldComp, saved, anchor, from, to)`。
			8. `A.lastArrange = {kind: "width", width: W, layouts: <この押下の layout の数>, same, scale: A.s, ms}`。`keepCurrent` の比べはしない。

			iss-00683 の幅の探索（`planArrange`）は使わない（要件の decisions）。
			"""
		satisfies: ["R-02", "R-06", "F-01", "F-02"]
	}
	"D-05": {
		title: "表示領域の変化と、待ちの後の選び直し（両方の画面）"
		text: """
			- 構造の図の `relayout()`：

			```js
			if (V.plan) {
			  if (keepsPlan(V.plan.view, seenSize())) return refit();
			  if (V.plan.kind === "width") rewrap({ resize: true });
			  else arrange({ resize: true });
			  return;
			}
			```

			`refit()` は今のまま（`cameraAfter(V.plan.moved, null)`。幅の plan は moved が true なので、倍率と位置を保つ）。
			- 横断の構造の `relayout()`：今の分岐（`!busy() && !A.resizePending && keepsPlan(…)` で `refit()`、同じ大きさで return）の後の `arrange({resize: true})` を、`A.plan.kind === "width"` なら `rewrap({resize: true})` にする。`stepLayout()` の `A.resizePending` の後の `if (A.plan) arrange({resize: true})` も同じく種類で分ける。
			- 幅の plan の resize の後は、新しい `seenWidth()` とそのときの倍率で W を選び直す（D-03・D-04 の `resize: true`。動きなし、カメラは `widthCamera(anchor)`）。
			- これを1つの小さな関数（例 `reapply({resize})`：`plan.kind === "width" ? rewrap(o) : arrange(o)`）にまとめるかは実装担当の裁量。
			"""
		satisfies: ["R-04"]
	}
	"D-06": {
		title: "実ブラウザーの確かめとスクリーンショット"
		text: """
			iss-00690 の report（「調査」と S-03 の測定の手順）と同じやり方で：`uv build --wheel` の wheel を新しい一時の venv（worktree の `.workbench/coding-task/iss-00692/`）に入れ、写した状態の置き場（iss-00690 の worktree の `.workbench/coding-task/iss-00690/` の写し方。server.lock と server.json は消す）と別のポート（例 47820）で `spec-dock dashboard serve --offline` を立てる。道具の環境と常駐のダッシュボード（47800）は変えない。Playwright（iss-00690 の `repro/` と同じ 1.49.1）で：

			- PC（Chromium、1440×900）とスマホ（WebKit の iPhone 13 の模擬、390×664、タッチ）。
			- 構造の図（1つのリポジトリ、範囲「全体」と「今」）と横断の構造（範囲「今」）。
			- 手順：開く → スクリーンショット → 「整えて収める」→ スクリーンショット → 新しいボタン → スクリーンショット → 縮小（または拡大）→ 新しいボタン → スクリーンショット。各段で `window.specdockArrangeAudit()` の plan（kind、幅）、倍率、全体の大きさ（shown／world の幅）、見える幅を記録する。スマホでは帯のボタンが見え、タップで押せることを確かめる。
			- スクリーンショットと数は `.workbench/coding-task/iss-00692/shots/` に置き、report には、画面・範囲ごとに「倍率が変わらない」「全体の幅 × 倍率 ≈ 見える幅（折返しの幅に収まる限り）」の数と、ファイルの名前だけを書く（リポジトリ名は書かない）。
			"""
		satisfies: ["R-05"]
	}
	"D-07": {
		title: "幅のカメラ `widthCamera(anchor)`（両方の画面）"
		text: """
			各画面に `cameraAfter` の隣に1つ足す（構造の図は `V`・`shown()`、横断の構造は `A`・`worldSize()`。どちらも world の左端は x = 0）：

			```js
			// R-07: after rewrap the zoom stays, the world fits the room's width (centred as fitCamera when it fits, else its
			// left edge at the left margin) and the anchor keeps its height on the screen.
			function widthCamera(anchor) {
			  const v = V.el.view; // A.el.view
			  const w = shown().width * V.s; // worldSize().width * A.s
			  const tx = w <= v.clientWidth - 16 ? (v.clientWidth - w) / 2 : 8;
			  const ty = anchor ? V.ty + V.s * anchor.old.y - V.s * anchor.now.y : V.ty;
			  return { s: V.s, tx, ty };
			}
			```

			- 縦は `cameraAfter(true, anchor)` の縦と同じ式（anchor の old の画面の y を保つ）。横だけが違う。
			- 動き（`animate`、`moveItems`）は from から to へカメラを補間するので、0.2 秒の動きはそのまま（anchor がある補間は今の式のまま。終わりのカメラが to になる）。
			- 「整えて収める」の `cameraAfter` は変えない。
			"""
		satisfies: ["R-07", "R-01", "R-02", "R-04", "R-06"]
	}
}

compatibility: "画面の道、JSON、保存のキー、メニューは変わらない。帯の収めるの組のボタンが1つ増える（PC は横に3つ、スマホは縦に3つ）。plan の値に `kind`（と横断の構造の `width`）が増えるが、plan は保存しない表示の状態なので互換の問題はない。`arrangeAudit()` の返す値に項目が増える（テストと確かめの道具だけが読む）。"

risks: [
	"横断の構造で、深い枠は `bodyWidth` の下限（360px）で広がるので、小さな倍率では全体の幅 × 倍率が見える幅を超えることがある（計画のないときの初めの配置と同じ性質）。report の数で示す",
	"とても小さな倍率（0.02 など）では W が見える幅の数十倍になり、1行に並ぶ図ができる。押した読み手の求めた幅なので制限しない",
	"スマホの帯が縦に1つ長くなる（約 32px）。D-06 で、凡例や下の余白と重ならないことを確かめる",
]
