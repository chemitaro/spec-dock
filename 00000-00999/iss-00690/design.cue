package spec

// 設計（Issue）。型 specdock/v1。

goals: [
	"動きの部品（`graph/move.js`）の終わりの処理だけを直し、両方の画面に効かせる",
	"高さだけの小さな変化の判定を、DOM なしの純粋な関数1つにして、両方の画面の relayout で使う",
	"選んだ幅がないときの扱い、動きの見た目、PC での押下の結果は変えない",
]

current: "`moveItems().finish()` は、各要素の `style.transform` と `style.opacity` を空にし、同じ同期の処理の中で `world.classList.remove(\"is-arranging\")` をする。次のスタイルの計算で、`transition: none` が外れた状態と transform の変化が同時に見えるので、`.gx-box`（`transition: box-shadow .15s, opacity .2s, transform .15s`）などで transition が始まる。`relayout()` は、plan があると `seenSize()` が `plan.view` と少しでも違えば `arrange({resize: true})`（探索と routing）をする。"
target:  "`finish()` は、transform・opacity を空にした後に `world` の計算されたスタイルを1回確定させ（`void world.offsetWidth`）、それから `is-arranging` を外す。`relayout()` は、plan があり、幅が同じで高さの差が `plan.view.h` の 25% 以下なら、探索せずに高さの記録とカメラだけを直す。"

design: {
	"D-01": {
		title: "動きの終わりでスタイルを確定してから is-arranging を外す（`views/graph/move.js`）"
		text: """
			`moveItems()` の `finish()` の順を、次にする：

			1. `raf` を止める（今のまま）。
			2. 各 item の `el.style.transform = \"\"`、`el.style.opacity = \"\"`（今のまま）。
			3. **`world` の計算されたスタイルを1回確定する**：`void world.offsetWidth`（レイアウトを読むと、スタイルの計算が先に行われる。`world` に `is-arranging` があるので、`transition: none` のまま transform・opacity が消えた状態が確定し、transition は始まらない）。読むのは1回だけ（要素ごとに読まない）。
			4. `world.classList.remove(\"is-arranging\")`（今のまま）。このとき transform・opacity の計算値は変わらないので、transition は始まらない。
			5. `apply(to)`、`onEnd()`（今のまま）。

			`cancel()`（画面を離れるとき）は今のまま（world ごと捨てる）。動いている間（`step`）は、`is-arranging` の `transition: none` で、毎フレームの transform の書き換えから transition は始まらない（今のまま。R-01 の「動いている間も増えない」は、実ブラウザーの測定で確かめる）。

			確かめ（テストの seam）：fake の world で、`offsetWidth` の読み取りと `classList.remove` と各 item の style の書き換えの順を記録し、「最後の style の書き換え → offsetWidth の読み取り → is-arranging を外す」の順であること、読み取りが1回であることを確かめる（時間で終わる場合と `finish()` で途中で終わる場合の両方）。実ブラウザー（S-03）で `document.getAnimations()` を測る（動かした要素の transition が 0。線の層の `opacity .15s` の戻りは意図した見た目で数えない）。
			"""
		satisfies: ["R-01", "F-01"]
	}
	"D-02": {
		title: "高さだけの小さな変化の判定 `keepsPlan(view, now)`（`views/graph/arrange.js`、純粋な関数）"
		text: """
			`ARRANGE` に `heightSlack: 0.25` を足し、`export function keepsPlan(view, now, slack = ARRANGE.heightSlack)` を足す。

			- `view` は plan を選んだときの `{w, h}`、`now` は今の `seenSize()` の `{w, h}`。
			- `now.w === view.w`、かつ `view.h` が有限で 0 より大きく、かつ `Math.abs(now.h − view.h) <= slack × view.h` なら true。それ以外（幅が違う、`view.h` が 0・負・NaN・未定義、差が 25% を超える）は false（F-02）。
			- 閾値の根拠は要件 R-02（iOS のアドレスバー・ツールバーの出入りは高さの約 6〜11%、キーボードは約 35〜45%、回転は幅が変わる）。
			"""
		satisfies: ["R-02", "F-02"]
	}
	"D-03": {
		title: "構造の図の relayout（`views/graph.js`）"
		text: """
			`relayout()` の plan の枝を、次にする：

			```js
			if (V.plan) {
			  const z = seenSize();
			  if (keepsPlan(V.plan.view, z)) return refit();
			  arrange({ resize: true });
			  return;
			}
			```

			`refit()`（新しい関数）：`V.height = seenHeight()`、`V.width = seenWidth()`、`V.sig = sigNow(focusNow())`（arrange の `same` の枝と同じく、次の render で高さだけの違いから描き直さない）、`setCamera(cameraAfter(V.plan.moved, null))`（moved が false なら上限 200% で全体を収め直し、true なら今のカメラ）。`V.plan.view` は書き換えない（比べる高さは選んだときのまま。R-02）。layout・routing・measure をしない（`V.counts` が増えない）。選んだときと同じ大きさに戻ったとき（`keepsPlan` は差 0 で true）も `refit()` を通るので、664→740→664 のようなアドレスバーの往復で、カメラは毎回いまの領域に収め直され、`V.height`・`V.sig` もいまの高さになる（今の「同じ大きさなら何もしない」の早い return は、plan の枝からはなくす）。

			plan がないときの枝（`seenWidth() === V.width && seenHeight() === V.height` で何もしない、違えば render）は今のまま（R-03）。
			"""
		satisfies: ["R-02", "R-03"]
	}
	"D-04": {
		title: "横断の構造の relayout（`views/allgraph.js`）"
		text: """
			`relayout()` の plan の枝を、次にする：

			```js
			if (A.plan) {
			  const z = seenSize();
			  if (!busy() && !A.resizePending && keepsPlan(A.plan.view, z)) return refit();
			  if (z.w === A.plan.view.w && z.h === A.plan.view.h) return;
			  arrange({ resize: true });
			  return;
			}
			```

			`refit()`（新しい関数）：`A.height = seenHeight()`、`setCamera(cameraAfter(A.plan.moved, null))`。`A.plan.view`、`A.width`、各リポジトリの `sig`（高さを含まない）は書き換えない。選んだときと同じ大きさに戻ったときも `refit()` を通る（構造の図と同じく、往復でカメラがいまの領域に合う）。読み込みの途中で同じ大きさのときだけ、今のまま何もしない。layout・routing・compose・measure をしない（`stats` が増えない）。読み込みの途中（`busy()`）や選び直しの待ち（`A.resizePending`）があるときは、今の `arrange({resize: true})` の扱い（待ってから選ぶ）のまま。

			plan がないときの枝（幅が同じなら何もしない、違えば render）は今のまま（R-03）。
			"""
		satisfies: ["R-02", "R-03"]
	}
	"D-05": {
		title: "測定（`.workbench` のスクリプト、report）"
		text: """
			直す前の測定は、調査で使ったスクリプト（worktree の `.workbench/coding-task/iss-00690/repro/` の `probe.mjs`、`mem.mjs`、`anim.mjs`。Playwright 1.49.1）と、`.workbench/coding-task/iss-00690/measure-before.md` にある。直した後は、`uv build --wheel` の wheel を新しい一時の venv に入れ、写した状態の置き場（`.workbench/coding-task/iss-00690/state11` と同じ作り方）と別のポートで `spec-dock dashboard serve --offline` を立て、同じスクリプトで同じ手順を測る。`anim.mjs` は、押す前・動きの間・終わった後の `document.getAnimations()` の数（全体と transform の transition の数）を出す。表は画面（構造の図、横断の構造）× 範囲（次、今、全体）で、メモリーの最大、getAnimations の最大、高さの変化 10 回での measures・routes の増え、長いタスクの合計、crash の有無。report にはリポジトリ名を書かない。
			"""
		satisfies: ["R-04"]
	}
}

compatibility: "画面の道、JSON、保存のキー、ボタン、メニューは変わらない。PC で、選んだ幅があるときにウィンドウの高さだけを 25% 以下変えると、今は選び直していたが、選んだ配置のまま全体を収め直すようになる（R-02 の意図した変化）。それ以外の振る舞いは変わらない。"

risks: [
	"実機（iOS Safari）で確かめられない：A・B がなくなったことは WebKit の模擬で測るが、落ちる原因が C（「全体」の大きさ）なら、この修正では止まらない。統括が本人に画面と範囲を確かめ中で、C は別の Issue",
	"`void world.offsetWidth` は同期のレイアウトを1回起こす：動きの終わりの直後に `onEnd()` の印の測り直しがレイアウトを読むので、増えるのは多くて1回",
]
