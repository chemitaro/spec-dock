package spec

// 設計（Issue）。型 specdock/v1。

goals: [
	"探索（`planArrange`）は純粋な計算のまま、今の探索を候補に含めて、寸法の候補の組み合わせ（子から親への上限付きの探索）を足す",
	"時間は routing にかかるので、routing の結果を折返しで使い回し、Worker で並行に行い、落ち着いた時に先回りで準備する。`graph/layout.js`・`graph/router.js` は変えない",
	"Worker を使えないときは今と同じ同期の振る舞いにし、今のページのテストの多くをそのまま通す",
]

current: """
	`views/allgraph/arrange.js` の `planArrange`：各図を `chooseWidth`（配線なしの layout を最大 24 回）で1つの幅に決め、その寸法を固定して、葉から外へ、各枠の折返しの幅（`limits[key]`）を `chooseWidth`（compose を最大 24 回）で、最後に一番外の幅（`outer`）を同じく決める。返り値 `{outer, graph, limits, breaks, predicted, wraps, counts}`。
	`views/allgraph.js` の `arrange()`：同期で `planArrange`、同じ予測なら収めるだけ、違えば `layoutRepo`（`routeLayout`）を図ごとに1回、`draw()` を1回、悪くなれば前の routing と plan へ戻す（`keepCurrent`）、`anchorOf`・`cameraAfter`・`animate`。`layoutRepo` は `sigOf(key)`（revision、範囲、幅、作業中、marks、heads）が前と同じときだけ routing を省く（幅が違えば、折返しが同じでも routing する）。
	`allgraph/compose.js` の `compose`：plan の `outer`・`limits`・`breaks` を使い、`breaks` が同じ ids なら行を再生する。
	"""

target: "押した時、準備した探索と routing があればすぐ描き、なければ要る図だけを Worker で並行に routing して、その間も画面は動く。探索は、今の探索の結果と、寸法の候補の組み合わせの結果の良い方を選ぶ。"

design: {
	"D-01": {
		title: "寸法の候補の組み合わせの探索（`views/allgraph/arrange.js`、`views/allgraph/compose.js`）"
		text: """
			`planArrange({repos, sizes, options, graphs, view, prev})` の形と返り値は今のまま（返り値に `predicted.fill`、`source`、`counts.states` を足してよい）。中を次の順にする。

			1. 図の候補：各図（`graphs` のキーの昇順）について今と同じ `chooseWidth` を呼ぶ（今の探索の選択と、評価した全ての幅 `evals` を得る）。`evals` を折返しの key で重ねず（同じ key は一番小さい W を残す）、(幅, 高さ) のパレート集合にし、上限 `ARRANGE_BEAM.graph`（8）に間引く。間引いても、一番狭いもの、一番広いもの、今の探索の選択、今の幅（`current`）の評価は残す。
			2. 今の探索：今の手順（枠の `limits` の探索、`outer` の探索）をそのまま行い、その plan と予測を「基の候補」にする。今のコードを関数 `planArrangeBase`（export）に移し、`planArrange` から呼ぶ（テストの比べる相手にもなる）。今の node のテスト（`test_dashboard_allgraph_arrange.py` の、今の探索の中の値（limits の集合、outer、composes の数、prev の幅の保持など）を確かめる所）は、相手を `planArrangeBase` に替えて、期待は変えずに残す。
			3. 組み合わせの探索：plan なしの compose の `rows` と `frames` から、各並び（枠の中、一番外）の項目の順を得る。枠の寸法の式は compose と同じにするため、`compose.js` に、枠の部品（種類、`bodyY`、本体の寸法、帯の幅）と並び（shelf）の寸法から枠の幅と高さを出す純粋な関数（例 `frameBox`）を切り出し、`compose` の `measure` とこの探索の両方が使う（式を2か所に書かない）。
			   - 並びの候補：項目を順に足す状態 `{x, rowH, y, w, picks, starts}` を持ち、各項目の各候補について「同じ行に続ける」「次の行にする」の両方を作る。ほかの状態に x・rowH・y・w のすべてで負ける状態を捨て、状態の数を上限 `ARRANGE_BEAM.states`（並びごと 256）に間引く（幅の順に等間隔、両端を残す）。終わりに、その並びの幅 w を折返しの幅として今の `pack()` の規則で切れ目を出し直し、同じ切れ目になる状態だけを残す。
			   - 枠の候補：並びの候補から `frameBox` で枠の寸法を出し、パレート集合にし、上限 `ARRANGE_BEAM.frame`（8）に間引く（両端と縦横比の散らばりを残す）。子から親へ（`order` の逆順）作る。図のない枠（読み込み中、Scope なし、この範囲で出すものなし、失敗）は本体が1つの寸法で、子の並びだけを探す。子のない図のない枠は候補が1つ。
			   - 一番外：一番外の並びの候補ごとに world（上の帯 `other` を含む、compose と同じ式）の大きさを出し、倍率 `scaleOf(world, view, maxScale)`、占める割合（一番外の枠の面積の和 ÷ world の面積）、決まった順（候補の作られた順）で一番良いものを選ぶ。
			   - 読み戻し：選んだ候補から、各図の幅（`graph[key]`）と折返しの key（`wraps[key]`）、各並びの `limits[key]`（その並びの幅。一番外は `outer`）、`breaks[key] = {ids, starts}` を作る。選ばれない図（並びの外）は今の探索の幅を使う。
			4. 選択：組み合わせの探索の結果を、選んだ plan で `compose` し直して予測を出し（compose の式で確かめる）、基の候補と、倍率、占める割合、基の候補を先、の順で比べて良い方を返す。`source` は `"beam"` か `"base"`。

			定数は `ARRANGE_BEAM = Object.freeze({graph: 8, frame: 8, states: 256})` として arrange.js に置く。値はテストと実データの時間で直してよい（report に書く）。計算量の上限：配線なしの layout は今と同じ（図ごとに最大 24 回）、組み合わせは図の数と並びの項目の数に比例する矩形の計算。
			"""
		satisfies: ["R-01", "R-02"]
	}
	"D-02": {
		title: "routing の結果と、配線なしの寸法の使い回し（`views/allgraph.js`）"
		text: """
			- 図の内容の key：`contentKey(key) = revision|範囲|作業中の ids|marks|heads`（今の `sigOf` から幅を除いたもの。高さは含めない：`layout()` は高さを配置に使わず（graph/layout.js の注記）、今の `sigOf` も高さを含まない）。
			- 配線なしの寸法：`r.measures = Map(\"contentKey|W\" → {width, height, key})`（上限 128、古いものから捨てる）。`arrange()` の `measure(W)` と先回りの準備は、ここを先に引く（`stats.measures` は実際に layout した数だけ数える）。
			- routing の結果：`r.routes = Map(\"contentKey|wrapsKey\" → eg)`（上限 4、使ったものを新しくする）。`layoutRepo(key)` は今の `sig` の速い道のまま、違うとき、その幅の配線なしの寸法（`r.measures` か layout）から wrapsKey を得て、`r.routes` にあれば routing せずに `r.eg` にする（`count(key, \"reuses\")`、`r.html = null`）。なければ今と同じく `routeLayout` し、`r.routes` に入れる。
			- 途中の依頼：`r.inflight = Map("contentKey|wrapsKey" → Promise<eg>)`。Worker に渡す前にここを引き、同じ key の依頼があればその Promise を待つ（準備と押下で同じ図を2回 routing しない）。終わったら（成功でも失敗でも）消す。
			- `load(key)` で新しい構造を読んだら `r.measures`、`r.routes`、`r.inflight` を空にする（途中の依頼の結果は contentKey の照合で捨てる）。`dispose` で全部捨てる。
			"""
		satisfies: ["R-03", "R-07"]
	}
	"D-03": {
		title: "Worker の routing（`views/allgraph/route_worker.js`、`views/allgraph/route_pool.js`）"
		text: """
			- `route_worker.js`（module worker）：`import { routeLayout } from \"../graph/layout.js\"`。`onmessage({id, scopes, cleanup, options})` で `routeLayout(scopes, cleanup, options)` を計り、`postMessage({id, ok: true, eg: {...res, ms}})`、例外なら `{id, ok: false, error}`。
			- `route_pool.js`：`createRoutePool({size})` は `globalThis.Worker` が関数でない、または1つ目の Worker を作るときに例外なら `null` を返す（1つ目はここで作る）。ある場合は `size = min(3, max(1, (navigator.hardwareConcurrency || 2) − 1))` 個まで、2つ目からは必要な時に `new Worker(new URL(\"./route_worker.js\", import.meta.url), {type: \"module\"})` で作り（そのときの例外はその依頼の reject にし、F-01 の同期へ回す）、`route(scopes, cleanup, options) → Promise<eg>`（空いた Worker に順に渡す）、`terminate()`。Worker の `error`・`messageerror` と `ok: false` は、その依頼を reject し、その Worker を作り直す。
			- `allgraph.js` は `mount` で pool を作り（なければ `null`）、`dispose` で `terminate()` する。テストは `globalThis.Worker` に偽物を入れて pool を作らせる。
			"""
		satisfies: ["R-04", "F-01"]
	}
	"D-04": {
		title: "押した後の待ち（`views/allgraph.js` の `arrange()`）"
		text: """
			1. 今の判定（F-03）のあと、`A.anim?.finish()` に加えて、前の待ちを捨てる（`A.gen++`、`A.pending = null`）。
			2. 探索：先回りの準備（D-05）の入力の key が今と同じなら、その結果を使う。違えば今と同じく `planArrange`（measure は D-02 の使い回し）。同じ予測（same）なら今のまま。
			3. 要る routing：選んだ各図の `contentKey|wrapsKey`（wrapsKey は `res.wraps[key]`）が `r.routes` にない図。そのうち `r.inflight` にある図はその Promise を待ち、ない図だけを pool に渡す（D-02）。ない、または pool が `null` なら、今の同期の手順（4 の「描く」）をその場で行う（`layoutRepo` が使い回しを引く）。
			4. 待ち：要る図があり pool があるとき、`A.pending = {gen, plan: nextPlan, res, keep, resize, t0}` にし、帯を描き直す（`renderBar` の `disabled` を `busy() || !!A.pending` にするので「整えて収める」と「今の幅と倍率に合わせて並べ直す」は disabled になる。加えて「整えて収める」のボタンに `aria-busy=\"true\"`。`busy()` 自体は変えない）。要る図を pool に渡し、届いた結果を `r.routes` に入れる。すべてそろったら（`Promise.allSettled`）、まず `gen` が今の `A.gen` と同じで `A.el` があるかを見る。違えば何もしない（後始末もしない。待ちを捨てた側が後始末をした）。同じなら、ビューが見えていて、`planCtx()` が `pending` の ctx と同じで、`arrangeView()` と `A.width` が依頼の時と同じで、各図の contentKey が依頼の時と同じときだけ、失敗した図をその場で routing し（F-01）、「描く」を行う。合わなければ描かない（F-02）。どちらでも、この場合だけ `A.pending = null` にして帯を戻す。
			5. 描く：今の `arrange()` の `saved` から終わりまで（`A.plan = nextPlan`、`layoutRepo`、1回の `draw()`、`keepCurrent` なら前へ戻す、`anchorOf`、`cameraAfter`、`animate`）。`before`（押す前の倍率と問題の数）と `from`（カメラ）と見ていた Scope は、描く時点の値を使う（待ちの間のズーム・パンの後でも、描く直前の画面から動く）。
			6. 待ちを捨てる（`dropPending()`：`A.gen++`、`A.pending = null`、`A.el` があれば帯を戻す）所：`arrange()`・`rewrap()` の始め、`render()` で `planCtx()` が `A.pending.ctx` と違うとき（plan の有無によらない。範囲・リポジトリの並びの変化）、`load(key)` で新しい構造を読んだとき、`dispose`（`A.el` を捨てる前）。待ちを捨てた後に押した意図を取り消すかやり直すかは D-08 による（4 の照合が合わないときも同じ）。
			   表示領域の変化：`relayout()` の始めで、押した意図があれば、待ちを捨てて、意図の `resize` の値で `arrange()` をもう一度呼ぶ（押した意図は新しい大きさで続ける。plan の有無によらない。D-08）。意図がなければ今のまま。
			7. `A.lastArrange` に `{reused, worker, sync, waited}`（使い回した図、Worker に渡した図、その場で routing した図の数、待った ms）を足す。`ms` は押してから描くまで（待ちを含む）。
			"""
		satisfies: ["R-04", "R-06", "R-07", "F-01", "F-02", "F-03"]
	}
	"D-05": {
		title: "先回りの準備（`views/allgraph.js`）"
		text: """
			- `schedulePrepare()`：pool があるときだけ、`requestIdleCallback(prepare, {timeout: 1000})`（ないときは `setTimeout(prepare, 300)`）を1つだけ予約する。呼ぶ所：`stepLayout()` が待つ layout をなくした後、「描く」の後、表示領域の変化が落ち着いた後。
			- `prepare()`：F-03 の判定、`busy()`・`A.pending`・`A.anim` がなく、ビューが見えているときだけ。入力の key（`planCtx()`（範囲とリポジトリの並び・親）、`arrangeView()`、`A.width`、`A.sizes`、`A.shape` の bands・keep・other、`A.plan` の outer・graph・limits、各図の contentKey と今の幅）を作り、`A.prepared?.key` と同じなら何もしない。違えば `planArrange` を行い（measure は D-02）、`A.prepared = {key, res}` にし、要る図（D-04 の 3）を pool に渡して、届いた結果を `r.routes` に入れる（その時の contentKey が依頼の時と同じときだけ）。表示（plan、配置、カメラ）は変えない。
			- 押した時の探索の再利用（D-04 の 2）は、この key が同じときだけ。
			"""
		satisfies: ["R-05", "R-06", "F-02", "F-03"]
	}
	"D-06": {
		title: "測る項目（`specdockArrangeAudit`）"
		text: "`arrangeAudit()` に `pending`（待ちがあるか）、`prepared`（今の入力の key が準備と同じで、その要る図の routing がすべて覚えてあるか）、`workers`（pool の大きさ、ないとき 0）、`reuses`（使い回した数の合計）を足す。`last` は D-04 の 7 のとおり。今の項目は変えない。"
		satisfies: ["R-02", "R-05", "R-06"]
	}
	"D-07": {
		title: "テストの継ぎ目と実ブラウザーの測定"
		text: """
			- node のテスト（`tests/js/dashboard_allgraph_arrange.mjs` と py の包み）：D-01 を合成の入力で確かめる（`planArrange` と `planArrangeBase` の比較、行の規則、親子と順、同じ入力で同じ結果）。
			- ページのテスト（fake DOM、`tests/js/dashboard_allgraph_arrange_screen.mjs` などと py の包み）：偽の Worker（`postMessage` を記録し、テストが `routeLayout` の結果か失敗を返す）と偽の `requestIdleCallback` を入れた場面を足す。Worker のない場面は今のテストのまま。
			- 実ブラウザー：worktree の `.workbench/coding-task/iss-00693/` の道具（`profile.mjs`、`perrepo.mjs`、`capture.mjs`、`harness.mjs`）を使ってよい（直してよい。Git の外）。HEAD の wheel を同じ所の venv に入れ、写した状態の置き場（同じ所の `state`）を別のポート（例 47841）で立てる。4つの場面で、(a) 準備の後の押下（`prepared` が true になるまで待つ）、(b) 読み込みが終わってすぐの押下（準備の前）について、click から描画（requestAnimationFrame の後の setTimeout 0）までの時間、`PerformanceObserver('longtask')` の一番長い処理、倍率、占める割合、図の本体の割合、world の大きさ、`last`、edge/command の audit、ズーム・パンの後の frames・rows・wraps を測り、スクリーンショットを撮る。開始の測定は report の「開始の測定」の数を使う（同じ手順で測り直してもよい）。終わったら立てたサーバーを止める。
			"""
		satisfies: ["R-01", "R-02", "R-04", "R-05", "R-06", "R-07"]
	}
	"D-08": {
		title: "押した意図とやり直し（`views/allgraph.js`）"
		text: """
			- 状態：`A.intent = {kind: "fit", resize, ctx: planCtx(), tries: 0} | null`。`arrange()` がやり直しでなく呼ばれた（押下、`reapply` の選び直し）ときに作り直す（前の意図は取って代わられる）。やり直しの呼び出し（`arrange({resize, again: true})`）は今の意図を使い、始めに `tries` を1つ増やす（押下が 0、1回目のやり直しが 1）。意図がないときの `again: true` の呼び出しは何もしない。
			- 終わり：`drawArranged`（同期でも待ちの後でも）、`same` の場合、`keepCurrent` で前に戻した場合に `A.intent = null`。
			- 取り消し（`cancelIntent()`：`A.intent = null`、やり直しの予約を消す、`dropPending()`）：`render()` で `planCtx()` が `A.intent.ctx` と違う、`rewrap()` の始め、`dispose`、一覧が空（`showEmpty`）。
			- 落ち着きの待ち：`A.settling`（真偽）。`onResize()` で true にし、`RESIZE_SETTLE` の timer が発火した始め（`relayout()` の前）と `dispose` で false にする（timer の値の有無では判定しない）。
			- やり直しの予約（`againLater()`。予約は1つだけ。2回目の呼び出しは何もしない）：意図があり待ちを使えないとき（D-04 の 4 の照合が合わない、`load(key)` の dropPending の後、押した時・やり直しの時に `busy()`、表示領域が 0 以下・ビューが隠れている）に呼ぶ。その時、`A.settling` なら何もしない（落ち着いた後の `relayout()` が意図を続ける）。`busy()` なら `A.resizePending = true` と `A.again = {resize, ctx, again: true}`（今の `stepLayout()` の待ちの後のやり直し。`stepLayout()` はこれを `arrange({resize, again: true})` として呼び、やり直しとして数える）。それ以外は `setTimeout(…, 0)` で `arrange({resize, again: true})`。F-03 の表示領域が 0 以下・隠れている間は、表示領域の変化（`relayout()`）か `render()` で続ける。
			- 上限：`tries` が 3 の呼び出し（3回目のやり直し）は pool を使わず（`need` を空にして）`drawArranged` でその場で routing して描く（F-04）。`tries` が 1・2 は Worker を使う。F-03 の判定（表示領域が 0 以下など）で描けないときは `tries` を戻さずに待ち、続ける時も 3 のままその場で描く。
			- `onResize()` は、落ち着く前でも、待ちがあればその待ちの結果を使わない印を付ける（`A.pending.stale = true`。D-04 の 4 の照合で合わない扱いにし、`againLater()` は `A.settling` なので何もしない）。
			- 測る項目：`arrangeAudit()` に `intent`（`{kind, tries}` か null）、`last` に `tries`（描いた時のやり直しの回数）と `final`（上限でその場で描いたか）を足す。
			"""
		satisfies: ["R-08", "F-03", "F-04", "R-04"]
	}
	"D-09": {
		title: "Worker の失敗の間と上限（`views/allgraph/route_pool.js`）"
		text: """
			- pool に `failures`（成功のない続けての失敗の数）を持つ。失敗（`renew` の理由、作るときの例外）で1つ増やし、成功（`ok: true`）で 0 にする。
			- 作り直しは、すぐでなく `delay = min(4000, 250 · 2^(failures−1))` ms の後に行う（その間、その slot に依頼を渡さない。ほかの空いた slot は使う）。
			- `failures` が3に達したら `broken = true`：待っている依頼とそれ以後の `route()` をすぐ reject し、Worker を作らない（ページはその場で routing する、F-01）。`size` はそのまま、`broken` を pool から読める（audit の `workers` は broken なら 0）。
			"""
		satisfies: ["R-09", "F-01"]
	}
	"D-10": {
		title: "やり直しの確かめと、描かれなかった1回の原因"
		text: """
			- ページのテスト（偽の Worker、偽の時計の setTimeout と RESIZE_SETTLE）：R-08 の受け入れ条件の場面。新しいデータ・照合の不一致の場面は、その前に一度 resize が落ち着いた後でも確かめる（`A.settling` が残らないこと）。偽の Worker の依頼の数、`arrangeAudit()` の `intent`・`last.tries`・`last.final`、plan、帯の disabled・aria-busy を見る。pool のテスト（node、偽の Worker）：R-09。
			- 実ブラウザー：`.workbench/coding-task/iss-00693/` の道具（S-05 の `measure.mjs` など）を使い、Chromium（1440 × 900、390 × 844）と WebKit（Playwright の `devices["iPhone 13"]`）で、範囲「全体」「これから」、準備の前と後、待ちの間に `page.setViewportSize` で高さを 5〜10% 変える（アドレスバーの模擬）、Playwright の `page.route` で revision の答えを変えて新しいデータを起こす、を組み合わせて押し、描かれた（`last` が新しくなり `intent` が null になる）かを数える。
			- 原因：S-05 の head2 の1回について、開始の HEAD（6ed037d1b）の wheel で、待ちの間に新しいデータを起こすと押下が描かれないことを再現し（同じ道具）、直した HEAD では描かれることを示す。再現しなければ、その記録（何を試したか）を report に書く。
			"""
		satisfies: ["R-08", "R-09"]
	}
}

compatibility: "画面の道、JSON、保存のキー、帯の見た目は変わらない。新しい静的な資産（`views/allgraph/route_worker.js`、`route_pool.js`）が増える（同じ origin の module worker。ページの CSP の `script-src 'self'` の中）。`arrangeAudit()` と `planArrange` の返り値に項目が増える（テストと確かめの道具だけが読む）。Worker を使えないブラウザーでは今と同じ同期の振る舞い。"

risks: [
	"Worker を使うと、押した後の処理が非同期になり、待ちの間の操作との組み合わせが増える。待ちの番号（gen）と文脈の照合で古い結果を捨て、ページのテストで確かめる",
	"先回りの準備は、データが変わるたびに大きい図の routing（1 つで数秒の CPU）を Worker で行う。表示が見えていて落ち着いている時だけ、入力が変わった時だけ行う",
	"組み合わせの探索の予測と routing の後の実際の寸法は少し違う（routing で隙間が広がる）。行は `breaks` で保ち、悪くなれば今の仕組み（`keepCurrent`）で前へ戻す",
	"実データの数は、この Mac の Chromium で測る。スマホの実機では Worker の数と CPU が違う",
	"やり直しの上限に達したときのその場の routing は、「全体」で数秒画面を止めることがある（押した操作を必ず描くことを優先する。上限に届くのは、待ちの間にデータや大きさが変わり続けるときだけ）",
]
