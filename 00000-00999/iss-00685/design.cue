package spec

// 設計（Issue）。型 specdock/v1。

goals: [
	"帯の対象のボタンを、文字なしのアイコンだけにし、名前を title と aria-label に持たせる",
	"スマホでは、形と範囲を1つの「表示」メニューにまとめ、帯の列を短くする",
	"構造の図と横断の構造で、同じ部品・同じアイコン・同じ名前にそろえる",
	"振る舞い（収める、整えて収める、範囲と形、`0` キー）を変えない",
]

current: """
	- `views/graph/draw.js`：`RANGES`（[値, 名前, アイコン, 説明]。これからは sparkle）、`zoomHtml(s)`、`rangesHtml(range)`（`tool-group role=group aria-label=見せる範囲` の3つのボタン。aria-pressed、title、アイコンと `<span class="lab">名前</span>`。aria-label なし）。
	- `views/graph.js` の `renderBar(focus)`：`zoomHtml` ＋ 整えて収める（`tool(...)`、sparkle と `.lab`）と fit（`is-icon`）の tool-group ＋ 形のトグル（`data-act="mode"`、今の形の名前と `.lab`、`data-mode` は今の形）＋ `rangesHtml`。`onClick` の `a === "mode"` で形を反転、`a === "range"` で `o.range = dataset.range`、その後に保存と描き直し。`onKey` の Esc は、パネル・選択・強調を順に解く。
	- `views/allgraph.js` の `renderBar()`：`zoomHtml` ＋ 整えて収める（`.lab`、`busy()` で disabled）と fit ＋ `rangesHtml`。形はない。
	- `views/graph.css`：`.gx .tool`、`.tool.is-icon`（32px 角）、`.tool-group`、`[aria-pressed=true]` の見た目。`@container app (max-width: 640px)` で帯を右下の縦1列にし、`.lab` を隠し、zoomval を隠す。
	- golden（`tests/fixtures/issue614/graph_dom_golden.json`）に今の帯の HTML がある。
	"""

target: """
	- 対象のボタンは `.lab` を持たない `tool is-icon`。名前は aria-label と title。
	- PC の帯：zoom ｜ 整えて収める・fit ｜ 形（入れ子・木、構造の図だけ）｜ 範囲（全体・いま・これから）｜（隠れた）表示。
	- スマホの帯：zoom ｜ 整えて収める・fit ｜ 表示（メニュー）。形と範囲の個々のボタンは隠れる。
	- メニューの開閉・キーボード・描き直しをまたぐ状態は、新しい部品 `views/graph/view_menu.js` が持ち、両方の画面が同じものを使う。
	"""

design: {
	"D-01": {
		title: "アイコン：「これから」と「表示」の2つを ICONS に足す"
		text: """
			`core/ui.js` の `ICONS` に、今の形式（`viewBox 0 0 24 24` の中の線の path／rect／circle の文字列）で2つ足す：

			- `ahead`：前へ進む形（右向きの矢印が縦の線へ向かう、など。layers・clock・sparkle・nest・tree・fit と形が違うこと）。`RANGES` の「これから」のアイコンにする。
			- `sliders`：表示の設定（横の線に丸いつまみ2〜3つ）。「表示」ボタンのアイコンにする。

			形の細部は実装担当が決め、実ブラウザーの写しで区別できることを確かめる。sparkle は「整えて収める」に残す。
			"""
		satisfies: ["R-03", "R-04"]
	}
	"D-02": {
		title: "帯の HTML の部品（views/graph/draw.js）"
		text: """
			`draw.js` に帯の HTML を集め、両方の画面が使う：

			- `RANGES` の「これから」のアイコンを `ahead` にする。ほかの値・名前・説明は今のまま。
			- `MODES = [["nest", "入れ子", "nest"], ["tree", "木", "tree"]]` を足す。
			- `rangesHtml(range)`：今の group（`class="tool-group tools-pc"`、`role="group"`、aria-label「見せる範囲」）の中の各ボタンを `tool is-icon`、`aria-label="見せる範囲：<名前>"`、title は今のまま、`.lab` なし、にする。
			- `modesHtml(mode)`：`tool-group tools-pc`、`role="group"`、aria-label「表示の形」の2つのボタン（`tool is-icon`、`data-act="mode"`、`data-mode`、`aria-pressed`、aria-label と title「表示の形：<名前>」、アイコン）。
			- `arrangeHtml({ disabled })`：整えて収める（`tool is-icon`、`data-act="arrange"`、sparkle、aria-label と title「配置を整えて画面に収める」、disabled のときは `disabled`）と、今の fit のボタンの tool-group。両方の画面がこれを使う（構造の図は disabled なし）。
			- `viewMenuHtml({ mode, range, open, id })`：`<span class="tool-group tool-view">` の中に、「表示」ボタン（`tool is-icon`、`data-act="view"`、`aria-haspopup="menu"`、`aria-expanded`、`aria-controls=id`、aria-label と title「表示：<形の名前>・<範囲の名前>」、`mode` が null なら「表示：<範囲の名前>」、アイコン `sliders`）と、メニュー（`<div class="view-menu" role="menu" id=id aria-label="表示"` に `open` でないとき `hidden`）。メニューの中は、`mode` が null でなければ「表示の形」のまとまり、次に「見せる範囲」のまとまり（各 `role="group"`、aria-label、見出しの文字は `aria-hidden` の小さな文字）。各項目は `<button type="button" role="menuitemradio" aria-checked tabindex="-1" data-act=… data-mode|data-range=…>` にアイコン、名前の文字、選ばれていれば check のアイコン（`aria-hidden`）。

			id は画面ごとに一意（`gx-view-menu`、`ax-view-menu`）。
			"""
		satisfies: ["R-01", "R-02", "R-03", "R-04", "R-05"]
	}
	"D-03": {
		title: "メニューの部品（views/graph/view_menu.js）"
		text: """
			`bindViewMenu(root, { onEscape })` を返す小さな部品。`root` は帯の要素（`.gx-tools`）。状態 `{ open, focus }`（focus は開いているときの項目の番号）を持つ。

			- `isOpen()`：開いているか。帯の描き直しで `viewMenuHtml({ open: menu.isOpen(), … })` に渡す。
			- `restore()`：描き直しの後に呼ぶ。開いていれば、番号 focus の項目にフォーカスを戻す。`returnFocus` の印があれば「表示」ボタンにフォーカスを戻して印を消す。
			- `root` の click（委譲）：`data-act="view"` で開閉する（開くとき focus は選ばれている最初の項目。開いたら、その項目にフォーカス）。`role="menuitemradio"` の項目のクリックでは、閉じて `returnFocus` の印を付ける（形・範囲の処理は画面の今の `onClick` が同じ `data-act` で行い、その描き直しの後の `restore()` でフォーカスが戻る）。`data-act="view"` も項目も、画面の `onClick` の今の分岐に当たらないこと（`view` は画面では何もしない）を確かめる。
			- 文書の keydown（capture）：開いていて、フォーカスがメニューか「表示」ボタンにあるとき、↓↑ Home End で項目を移り（端で回る）、Esc で閉じて「表示」ボタンにフォーカスを戻し `preventDefault` と `stopPropagation`（画面の Esc に渡さない）、Tab で閉じる。Enter・Space は項目のボタンの既定の click に任せる。
			- 文書の pointerdown（capture）：開いていて、対象が `.tool-view` の外なら閉じる。
			- 開閉は DOM を直接書き換える（`hidden`、`aria-expanded`）。描き直しを待たない。
			- `dispose()`：文書の listener を外す。画面の `dispose` で呼ぶ。

			画面の Esc（`onKey`）は、メニューが開いていれば何もしない（部品が capture で止めるので、念のための守り）。
			"""
		satisfies: ["R-04", "R-05", "F-01"]
	}
	"D-04": {
		title: "画面の帯（graph.js と allgraph.js）"
		text: """
			- `graph.js` の `renderBar`：`zoomHtml(V.s) + arrangeHtml({}) + modesHtml(o.mode) + rangesHtml(o.range) + viewMenuHtml({ mode: o.mode, range: o.range, open: V.menu.isOpen(), id: "gx-view-menu" })`。描いた後に `V.menu.restore()`。`V.menu = bindViewMenu(V.el.tools, …)` は mount で作り、`dispose` で外す。`onClick` の形は `o.mode = act.dataset.mode`（`nest`/`tree` のどちらかのときだけ。同じなら変えない）。
			- `allgraph.js` の `renderBar`：`zoomHtml(A.s) + arrangeHtml({ disabled: busy() }) + rangesHtml(A.range) + viewMenuHtml({ mode: null, range: A.range, open: A.menu.isOpen(), id: "ax-view-menu" })`。同じく `restore()`、mount と dispose。
			- 範囲・形の処理、保存、描き直しの経路は今のまま（PC のボタンとメニューの項目は同じ `data-act` で同じ分岐に入る）。
			"""
		satisfies: ["R-01", "R-02", "R-04", "R-06"]
	}
	"D-05": {
		title: "CSS（graph.css と allgraph.css の帯の部分）"
		text: """
			- PC（container query の外）：`.gx .tool-view { display: none; }`。
			- スマホ（`@container app (max-width: 640px)`）：`.gx .gx-tools .tools-pc { display: none; }`、`.gx .tool-view { display: inline-flex; position: relative; }`。メニュー `.gx .view-menu` は「表示」ボタンの左に開く（`position: absolute; right: calc(100% + 6px); bottom: 0;`、`var(--ds-surface)` の地、`var(--ds-border)` の線、角丸、影、最小の幅、`z-index` は帯より上）。項目は高さ 36px 以上（タッチ）、アイコン・名前・右端の check。`aria-checked="true"` の項目はアクセントの文字色。`:focus-visible` の輪郭。見出しは小さな muted の文字。明暗は今の token（`--ds-*`）だけで作る。`[hidden]` は `display: none`。
			- 今の `.lab` を隠す規則は、対象のボタンから `.lab` がなくなるので残しても害はない。対象外のボタン（「全体へ戻る」）のために今の規則は残す。
			- 横断の構造（`allgraph.css`）に固有の帯の規則が要れば、同じ考えで足す（今の PC の行の規則 iss-00640 を壊さない）。
			"""
		satisfies: ["R-01", "R-04", "F-01"]
	}
	"D-06": {
		title: "確かめ方（seam）"
		text: """
			- 帯のテスト（node の fake DOM。`tests/js/dashboard_graph_toolbar.mjs` と `test_dashboard_graph_toolbar.py`、横断の構造は `tests/js/dashboard_allgraph_screen.mjs` か新しいハーネス）：帯の HTML の属性（`.lab` なし、is-icon、aria-label、title、aria-pressed、アイコンの path の重なりなし）、形の2つのボタン、メニューの開閉・キー・選択・フォーカス・描き直し・dispose。fake DOM が `focus`・`document.activeElement`・capture の listener を持たなければ、ハーネスに最小限を足す。
			- CSS の規則のテスト：`graph.css` の文字列で、PC で `.tool-view` が隠れ、スマホの container query の中で `.tools-pc` が隠れ `.tool-view` が出ることを確かめる（今の CSS のテストの書き方に合わせる）。
			- golden：帯の HTML が変わるので、`tests/fixtures/issue614/graph_dom_golden.json` を、その再生成の手順で作り直し、差分が帯の部分だけであることを確かめる。
			- 実ブラウザー（S-03）：前（開始のコミットの wheel）と後（終わりのコミットの wheel）を、同じ状態の写しで、1440 × 900 と 390 × 844、明・暗で、構造の図と横断の構造を写す。数：PC の `.gx-tools` の幅、スマホの `.gx-tools` の高さ、対象のボタンの `innerText` が空、title と aria-label。スマホでメニューを開いた写し。PC でホバーの名前（title の属性の値）。キーボード（Tab で「表示」へ、Enter で開く、↓、Esc で戻る）の `document.activeElement`。ブラウザーのエラー 0、横のスクロールなし。
			"""
		satisfies: ["R-01", "R-02", "R-03", "R-04", "R-05", "R-06", "F-01"]
	}
}

compatibility: "画面の道、JSON、保存のキー（`specdock.graph.v3`）、`data-act` の値（mode・range・arrange・fit・zoom）は変わらない。`data-act=\"view\"` が増える。形のボタンが1つから2つになり、`data-mode` の意味が「今の形」から「そのボタンの形」になる。"

risks: [
	"fake DOM の制約でメニューのフォーカスの確かめが弱くなる：ハーネスに最小の `focus`/`activeElement` を足し、実ブラウザー（S-03）でキーボードを確かめて補う",
	"メニューが帯の外（図の領域）に重なる：開いている間だけで、外のタップで閉じる。実ブラウザーの写しで、画面の外にはみ出さないことを確かめる",
]
