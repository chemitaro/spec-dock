package spec

// 設計（Issue）。型 specdock/v1。

goals: [
	"触れる端末で、描く要素の数を、見えている範囲（と、その近く）の分か、簡略な形の分に抑える",
	"配置と、その入力の DOM の測定を、今と同じに保つ",
	"PC では何も変えない",
]

current: """
	`draw()` は、毎回 world の HTML 全部（全部のリポジトリの全部の部品と線）を `innerHTML` で作る。`graphHtml(key)` はリポジトリの図の HTML を `r.html` に覚える（木の線の SVG、枠、箱、片付けの印、空の線の SVG の順）。`paint()` は、全部の本体の線の SVG を `edgeSvg()`（`graph/router.js` の `svg()`）で書き直し、全部の部品の class を付け直す。`paintOrca()`・`checkRows()`・`paintCommand()` は、描いた DOM から印を描き、測り、読む。範囲「全体」で DOM 約 3.3 万。
	"""

target: "触れる端末では、`draw()` と描く範囲の更新が、各リポジトリの本体に、描く範囲に掛かる部品（詳しい段階）か簡略な形の部品（簡略な段階）と、残す部品だけを置く。リポジトリの枠・見出し・本体の領域・帯・指揮の線は今のまま。PC では今と同じ。"

design: {
	"D-01": {
		title: "触れる端末の判定（`A.light`）"
		text: """
			`mount()` で `A.light = touchLight()` を1回決める。`touchLight()` は `globalThis.matchMedia?.("(hover: none) and (pointer: coarse)")?.matches === true`（例外は false）。`dispose()` で消す。以下の D-03〜D-06 は `A.light` のときだけ働き、そうでなければ今のコードの道を通る（`draw()` は今と同じ `graphHtml`、`paint()` は今と同じ `edgeSvg`）。
			"""
		satisfies: ["R-01", "F-01"]
	}
	"D-02": {
		title: "描く範囲と段階の純粋な計算（新しい `views/allgraph/virtual.js`）"
		text: """
			DOM に触れない関数だけを持つ（node のテストで確かめる）：
			- `LITE = {enter: 0.3, leave: 0.34}`：倍率が `enter` より小さくなったら簡略な段階、`leave` 以上になったら詳しい段階。その間は前の段階のまま。`levelOf(prev, s)` は `"detail"` か `"lite"` を返す（`prev` が null なら `s < enter` で決める）。閾値の根拠：箱の題名（約 12〜13px）が 0.3 倍で 約 4px になり読めない。スマホの最初の表示（0.74）と PC の 100% 近くは詳しい段階。
			- `windowOf(view)`：見えている world の矩形 `view = {x1, y1, x2, y2}` を、各辺で幅・高さの半分ずつ広げた矩形。
			- `covers(win, view)`：`view` が `win` の中にあるか（端を含む）。
			- `nodeRect(base, n)`：本体の world の原点 `base = {x, y}`（compose の frame の `body.x`、`body.y`）と layout の node（または片付けの印の group）の矩形から、world の矩形。
			- `meets(a, b)`：矩形が掛かるか（端だけの接触は掛からない）。
			- `pick(L, base, { win, level, pinned })`：layout `L` の部品のうち描くものを、今の HTML の順（枠、箱、片付けの印、各々 `L.nodes`・`L.groups` の順）で返す：`[{kind: "frame"|"box"|"chip", key, n, lite}]`。`key` は部品の `n:<id>` か `c:<group key>`。`pinned` に入る部品（`n:<id>` または `c:<group key>`）はいつも `lite: false` で返す。それ以外は、`level === "detail"` なら `meets(nodeRect, win)` のものを `lite: false` で、`level === "lite"` なら全部を `lite: true` で返す（本体が `win` に掛かるかは呼ぶ側が決める）。
			"""
		satisfies: ["R-02", "R-03"]
	}
	"D-03": {
		title: "簡略な形の HTML（`views/allgraph/virtual.js`）と、まとめた線（`graph/router.js` の `svgMerged`）"
		text: """
			- `liteBoxHtml(s, n)`：`<div class="gx-box is-lite[ is-frame]" data-id data-st role="button" tabindex="0" aria-label="<id> <題名>" style="<pos(n)>"></div>`（`is-frame` は layout の node の type が `tframe` のとき。今の `boxHtml` と同じ判定）。
			- `liteFrameHtml(s, n)`：`<section class="gx-frame gx-ini|gx-epic is-lite" data-id data-st style="<pos(n)>"><div class="gx-fh" data-id role="button" tabindex="0" aria-label="<id> <題名>"></div></section>`（`gx-ini` は kind が initiative のとき。縮めた枠は残す部品なので来ない）。
			- `liteChipHtml(g)`：`<button type="button" class="gx-clean is-lite" data-clean data-ids style aria-label="片付けの候補 N件（押すと一覧）"></button>`。
			- 文字は今の `esc` で包む。
			- `svgMerged(G, routes, classes)`（`graph/router.js` に足す。今の `svg()` は変えない）：今の `svg()` と同じ rank の順に並べた線を、class ごとに1つの `<g class="e <class>"><path class="ln" d="<各線の pathD をつないだもの>"/><path class="ah" d="<各矢じりの d をつないだもの>"/></g>` にまとめ、`<g class="lines">…</g>` で返す（交差の切れ目と上の線は描かない）。class が現れる順は、rank の順で最初に現れた順。
			- `views/allgraph.css`：`.gx .ax-body > .gx-box.is-lite:not(.is-sel):not(.is-hl), .gx .ax-body > .gx-frame.is-lite:not(.is-sel) { box-shadow: none; }`、`.gx .gx-box.is-lite { padding: 0; }`、`.gx .gx-frame.is-lite > .gx-fh { min-height: 22px; }`。選んだ・強調の縁取りの影（`is-sel`、`is-hl`）は今の規則のまま付く（R-03）。色の値・token は足さない。
			"""
		satisfies: ["R-03"]
	}
	"D-04": {
		title: "本体の中身を描く範囲どおりにする（`allgraph.js` の `bodyItems`・`bodyHtml`・`syncBody`）"
		text: """
			状態：`A.win`（描く範囲の world の矩形、または null）、`A.level`（`"detail"`・`"lite"`）、`A.full`（`edgeAudit` の間 true）。リポジトリごとに `r.drawn = {key: string（描いた部品の key と lite の並び）, edges: "full"|"merged"|"none"}`。
			- `pinnedOf(key)`：残す部品（R-05）の `n:<id>` の集合。layout の node の `compact`、`slotWorktree(A.ctx.orca, r.structure, id)` が null でない部品（`views/_shared/orca_logic.js` から import するだけ）、`A.sel` がこのリポジトリならその `n:<id>`、focus のある要素（`document.activeElement` の `closest(".gx-box, .gx-fh, .gx-clean")`）がこのリポジトリの本体にあればその key（`.gx-clean` は `c:<data-clean>`、ほかは `n:<data-id>`）。
			- `bodyItems(key)`：`A.light` でない、または `A.full`、または `A.win` が null なら全部の部品（今の HTML）。そうでなければ、本体の world の矩形（compose の frame の `body`）が `A.win` に掛かれば `pick(L, base, {win: A.win, level: A.level, pinned})`、掛からなければ残す部品だけ。線は、全部を描くときと詳しい段階で本体が掛かるときは `"full"`、簡略な段階で本体が掛かるときは `"merged"`、掛からないときは `"none"`。
			- `bodyHtml(key)`：`A.light` でなければ今の `graphHtml(key)`（`r.html` の覚えもそのまま）。`A.light` なら `bodyItems` の順に、木の線の SVG（今と同じ。`"none"` のときは描かない）、各部品（`lite` なら D-03、でなければ今の `D.frameHtml`・`D.boxHtml`・`D.chipHtml`）、空の線の SVG。各部品の最上位の要素に `data-k="<key>"` を付けない（今の HTML を変えないため。key は `data-id`・`data-clean` と class から読む：`keyOf(el)`）。
			- `frameHtml()`（world の HTML）は `graphHtml(key)` の代わりに `bodyHtml(key)` を使う。`draw()` は描く前に `A.light` なら `A.win`・`A.level` を今のカメラで決めるだけで、古い本体の突き合わせはしない（D-05 の `refreshWindow({force: true, sync: false})`。直後の `innerHTML` で本体は新しく作られる）。最初の描画で表示領域が 0 以下・ビューが隠れているときは `A.win = null`（全部を描く。F-01）。
			- `syncBody(key, body)`：今の `bodyItems(key)` と、本体の子（木の線と線の SVG を除く）を keyed で突き合わせる。要る key の並びを今の HTML の順に歩き、同じ key で同じ形（`is-lite` の有無）の要素があればそのまま使い（順が違えば `insertBefore` で動かす）、なければ HTML から作って次の要素の前に入れ、要らない要素は外す。最後に線の SVG を最後の子に保つ。木の線の SVG は `"none"` で外し、それ以外で無ければ先頭に入れる。新しく入れた部品があれば、そのリポジトリの本体に `paintOrcaMarks` と、ResizeObserver への `.sd-orca` の登録を行う。突き合わせの途中で layout が変わっていた（`r.drawnFor !== r.eg`）・本体が見つからないときは、その本体を `bodyHtml(key)` で書き直す（F-02）。
			"""
		satisfies: ["R-02", "R-03", "R-05", "F-02"]
	}
	"D-05": {
		title: "描く範囲の更新の時機（`refreshWindow`）"
		text: """
			`refreshWindow({force = false, also = null, sync = true})`（`A.light` のときだけ）：表示領域が 0 以下・ビューが隠れていれば何もしない（F-01）。`view = viewRect()`、`also` があればそのカメラでの見えている範囲との和。`level = levelOf(A.level, also ? also.s : A.s)`。`force` でなく、段階が同じで `A.win` が `view` を覆っていれば何もしない。そうでなければ `A.win = windowOf(view)`、`A.level = level` とし、`sync` なら描いた全部の本体に `syncBody` を行い、何か変わったら `paint()`（D-06）を行う。
			呼ぶ所：
			- `applyT()` の終わり。ただし動きの間（`A.moving` が true）は呼ばない。`A.moving` は `animate()` の始め（`refreshWindow({force: true, also: to})` の後、`moveItems` の前）に true にし、`moveItems` の最初の同期の一歩（`step(0)` → `setCamera` → `applyT`）でも描く範囲を作り直さない。動きの終わり（`onEnd`）と、動きを止める所（`A.anim` を null にする所、`cancel`、`dispose`）で false に戻す。パン・ピンチ・ホイール・ボタンのズーム・「収める」・`centerOn`・`keepAbovePanel`・`setCamera` は全部 `applyT()` を通る。
			- `animate()` の始め（`moveItems` の前）に `refreshWindow({force: true, also: to})`：動きの始めと終わりの両方の見えている範囲に掛かる部品を描く（`animate` は描いた部品から動かす要素を集める）。動きの終わり（`onEnd`）に、`A.moving = false` の後で `refreshWindow({force: true})`。
			- `paintOrca()` の始め：`A.light` なら、描いた全部の本体に `syncBody` を行う（Orca の知らせで `slotWorktree` が変わり残す部品が増えた・減った分を、印を描いて `checkRows` で測る前に描き足す。R-05）。新しく入れた部品は `paintOrcaMarks` の対象になる。
			- `select()` で選んだ時（選んだ部品を残す部品に入れるため）、と、パネルの一覧から選んだ時の `centerOn` の前：`A.sel` を決めた直後に、そのリポジトリの本体に `syncBody` を行う。
			- focus の移り（world の `focusin`）で、移った先の部品は既に描かれているので何もしない。外れた部品は、次の描く範囲の更新で外れてよい。
			ズーム・パンでは、layout・compose・routing は呼ばない（`refreshWindow` は `syncBody` と `paint` だけ）。
			"""
		satisfies: ["R-02", "R-03", "R-05", "R-06", "F-01"]
	}
	"D-06": {
		title: "`paint()` と線、`edgeAudit` の全部を描いての測定"
		text: """
			- `paint()`：`A.light` のとき、本体ごとの `r.drawn.edges` で線を描く：`"full"` は今の `edgeSvg(G, routes, classes)`、`"merged"` は `svgMerged(G, routes, classes)`、`"none"` は空。線の SVG の `innerHTML` は、その内容が前と同じなら書き直さない（本体ごとに覚える）。部品の class の付け方は今と同じ（描いた要素だけに付ける。簡略な形の箱にも `is-frame` の判定を今と同じに使う）。
			- `edgeAudit(options)`：`A.light` なら、測る前に `A.full = true` として全部の本体を `syncBody` で全部の部品にし、`paint()`、測り、`finally` で `A.full = false` に戻して `refreshWindow({force: true})` で軽い描き方に戻す（F-03）。
			- `checkRows()`・`measureMarks`・`compactNeeds`・`paintOrca()`・`cmdRepos()`・`animate()`・`refocus()`・`hitOf()`・`onTap()`・`onKey()` は今のまま（描いた要素だけを見る。残す部品で、測る対象は今と同じ）。
			"""
		satisfies: ["R-03", "R-05", "R-06", "F-03"]
	}
	"D-08": {
		title: "触れる端末の Worker：1つ、使わない間は止める、前もっての準備をしない（R-08）"
		text: """
			- `createRoutePool({size, idleMs})`：`idleMs`（正の数）を渡すと、slot の仕事が終わり（`settle` の後）、待ちの列が空で、その slot に仕事がないとき、`idleMs` の時計を置く。時計が切れた時にまだ仕事がなければ、その slot の Worker を `terminate` して `slot.worker = null` にする（`failed` を呼ばない。`failures` を変えない）。新しい仕事をその slot に渡すとき（`pump`）は時計を消し、Worker がなければ今の道（`attach(slot, spawn())`）で作り直す。作り直しの失敗は今の `failed` の道。`terminate()`（pool を閉じる）は時計も消す。最初の Worker（pool を作る時に作るもの）も、仕事のないまま `idleMs` が過ぎたら止める。`idleMs` を渡さないときは今と同じ（止めない）。
			- pool に読み取りだけの `alive`（今 Worker がある slot の数）を足す。
			- `mount()`：`A.light` なら `createRoutePool({ size: 1, idleMs: LIGHT_IDLE_MS })`（`LIGHT_IDLE_MS = 3000`）、そうでなければ今と同じ `createRoutePool()`。`A.light` は pool を作る前に決める。
			- `keepRoute()`：覚える数の上限を `A.light ? ROUTES_MAX_LIGHT : ROUTES_MAX`（`ROUTES_MAX_LIGHT = 2`、PC は今の 4）にする。古いもの（最も前に使ったもの）から捨てる今の規則のまま。
			- `schedulePrepare()`：`A.light` なら何もしない（前もっての準備をしない）。`prepare()` も `A.light` なら何もしない。
			- `arrangeAudit()` に `workersAlive`（`livePool()?.alive ?? 0`）を足す。今の `workers`（pool の大きさ）はそのまま。
			- 実ブラウザー（S-04）：D-07 の手順で、直す前（開始のコミット）と S-03 の HEAD と S-04 の HEAD の範囲「次」「今」「全体」の各 3 回。加えて、範囲ごとに「整えて収める」を、Worker が止まった後（4 秒以上待つ）と、止まる前（すぐ続けて）に押し、押してから描き終わるまで（`arrangeAudit().last.ms` と、click から次の描画までの実測）と、Worker の作り直しの時間（Worker の作り始めから最初の答えまで、または `performance` の印）を各 5 回測って中央値を report に書く。
			"""
		satisfies: ["R-08", "R-04"]
	}
	"D-07": {
		title: "測る項目（`arrangeAudit().drawn`）と実ブラウザーの測定"
		text: """
			- `arrangeAudit()` に `drawn: {light, level, window, nodes, total, pinned, repos}`（R-07）を足す。`nodes` は描いた部品の要素の数（本体の子のうち、`.gx-box`・`.gx-frame`・`.gx-clean`）、`total` は全部のリポジトリの layout の node と group の数、`pinned` は残す部品の数、`repos[key] = {nodes, lite, edges}`。
			- 実ブラウザーの測定の手順（worktree の `.workbench/coding-task/iss-00696/` の道具を元に、実装担当が `mem2.mjs` として固める）：WebKit、iPhone 13 の模擬 390 × 664。開いて 8 秒、範囲を選んで 8 秒、パン（ホイールの縦の動き 600px を 5 回、2 秒）、ズーム（「拡大」2 回・「縮小」2 回、2 秒）、「収める」（3 秒）、「整えて収める」（5 秒）、「幅に合わせて並べ直す」（5 秒）、高さの変化 ×10（各 350ms、後に 3 秒）、の「繰り返し」を 3 回。各段の後の値（今）と各段の間の最大を 50ms ごとの `ps` で記録する。範囲「次」「今」「全体」、直す前（開始のコミットの wheel、別の venv とポート）と後（HEAD の wheel）、各々 3 回。`pageerror` と crash を数える。
			- PC（Chromium、1440 × 900、マウス）で、範囲「次」「今」「全体」ごとに、開く・ズーム（「拡大」「縮小」）・パン（ホイール）・「収める」・「整えて収める」・「幅に合わせて並べ直す」の各段の後の DOM の数（箱・枠・片付けの印・線の子孫）とスクリーンショットを、直す前と後で比べる（R-01）。
			"""
		satisfies: ["R-04", "R-07", "R-01"]
	}
}

compatibility: "画面の道、JSON、保存のキーは変わらない。PC の DOM・見た目・操作と、Worker の数・前もっての準備は変わらない。触れる端末では、world の中の部品が見えている範囲の近くだけになり、小さい倍率では簡略な形になる（統括の方針で許す）。`graph/router.js` に新しい export `svgMerged` が増える（構造の図は使わない）。`arrangeAudit()` に `drawn` が増える（テストと確かめの道具だけが読む）。"

risks: [
	"描いていない部品を DOM で探す既存の所（`boxEl`、`refocus`、パネル・キーボードの道）が見つけられない：選んだ・focus のある部品を残す部品にし、選んだ直後に `syncBody` する（D-05）。ほかに DOM で部品を探す所があれば、実装担当が一覧にして report に書く",
	"`slotWorktree` が null でない部品が多いと残す部品が増える：測定で数を report に書く（今の実データでは Orca の印がある worktree の分だけ）",
	"WebKit の RSS は揺れる（±50MB）：3 回の中央値で比べる",
	"触れる端末で Worker を止めると、止まった後の最初の押下で Worker の作り直し（module の読み込み）の分だけ描くまでが遅くなる：時間を測って report に書く（R-08）",
	"触れる端末で Tab の移動が描かれた部品だけを通る：触れる端末に限る違いとして受け入れる（R-06）",
]
