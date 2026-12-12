package spec

// 設計（Issue）。型 specdock/v1。

current: "要約が届くたびに中身が同じでも指揮の線を作り直し、どれほど重くても流れる線1本ごとに12枚の点の絵が合成の層になる。"
target:  "時刻だけが違う要約では線を作り直さず、ページが重い間は点の絵が線1本に1枚になって止まる。"

design: {
	"D-01": {
		title: "graph/command.js：要約の中身の鍵 summaryKey と、commandKey・crossKey での利用"
		text: """
			- `views/graph/command.js` に `export function summaryKey(summary)` を足す。オブジェクトでなければ `String(summary)`（null は "null"）。オブジェクトなら、最上位の `generatedAt` と `connection.checkedAt` を除いた JSON の文字列（`JSON.stringify` の replacer で、最上位の generatedAt と、connection の下の checkedAt だけを外す。ほかの階層の同じ名前は外さない）。
			- 同じオブジェクトで何度も文字列化しないよう、WeakMap でオブジェクトごとに結果を覚える（要約は受け取った後に書き換えない前提。orca.js は新しいオブジェクトに置き換える）。
			- `commandKey` の `idOf(summary)` を `summaryKey(summary)` にする。`views/allgraph/command.js` の `crossKey` も、graph/command.js から summaryKey を import して同じにする。routing、structure、comp などほかの入力は今のまま idOf。
			- allgraph.js の `A.shapeInput`（crossKey の comp なしの値）も、これで時刻だけの要約で変わらなくなる（帯の形の作り直しの回数の数え直しが起きない）。
			"""
		satisfies: ["R-01"]
	}
	"D-02": {
		title: "graph/command_view.js の createMotion：長いタスクで is-busy を付け外す"
		text: """
			- `createMotion(view, { quiet = 300, busy = {} } = {})`。busy の既定 `{ window: 5000, enter: 1000, calm: 10000, leave: 250, observe, now, setTimer, clearTimer }`。`observe` は既定で `(cb) => { const o = new PerformanceObserver((list) => cb(list.getEntries())); o.observe({ type: "longtask", buffered: false }); return () => o.disconnect(); }`、PerformanceObserver がない・`PerformanceObserver.supportedEntryTypes` に "longtask" がない・observe が投げるときは見張らない（F-01）。テストは observe、now、setTimer を偽物に差し替える。
			- 受け取った長いタスク（startTime、duration）を、終わりの時刻とともに直近 calm ms 分だけ持つ。受け取るたびに、直近 window ms の duration の合計が enter 以上なら `view.classList.add("is-busy")`。is-busy の間は、calm ms ごとに（setTimer）直近 calm ms の合計を見て、leave 未満なら外す。外すまで時計を続ける。
			- `state()` に `busy: !!view?.classList.contains("is-busy")` を足す。`stop()` で見張りを外し（disconnect）、時計を止め、is-busy を外す（F-02）。
			- class だけを変え、draw や paintCommand を呼ばない。graph.js と allgraph.js の createMotion の呼び出しは変えない（既定の値で動く）。
			"""
		satisfies: ["R-02", "F-01", "F-02"]
	}
	"D-03": {
		title: "graph.css：is-busy の間の点と波紋"
		text: """
			- 8節の止める規則の近くに：`.gx .gx-view.is-busy .cl-ph:not([data-ph="0"]) { display: none; }`、`.gx .gx-view.is-busy .cl-ph { animation: none; opacity: 1; }`、`.gx .gx-view.is-busy .cr > i { animation: none; transform: scale(1.4); opacity: .6; }`、`.gx .gx-view.is-busy .cr-b { display: none; }`（減らす設定の波紋の形と同じ）。
			- 減らす設定の規則（`.cl-ph { animation: none; opacity: 0 }`、`[data-ph="0"] { opacity: 1 }`）と重なっても、data-ph 0 が見え、ほかは見えない（F-03）。
			- 節の注釈に、is-busy の意味（重い間は点の絵を1枚にして層を減らす。線は .cl-base の実線で見える。iss-00724）を足す。凡例は変えない。
			"""
		satisfies: ["R-02", "F-03"]
	}
}

compatibility: "公開の JSON や CLI は変わらない。配布する静的な資産（dashboard の JS・CSS）だけが変わる。createMotion の引数は足すだけで、今の呼び出しはそのまま動く。"
risks: [
	"Company OS のような大きな図では、負荷がなくてもページ自身の作り直しで長いタスクが出て、点がいつも止まる可能性がある。S-03 で負荷のない状態を測り、既定の値の範囲で調整する。それでも止まるなら、線は実線で見え、向きは data-ph 0 の点の組で分かる。",
	"is-busy の付け外しのたびに、11枚の display の切り替えでスタイルの計算が1回起きる。calm の時計で外すので、付け外しは多くても10秒に1回。",
	"要約の文字列化（エージェント約230で約100KB）を、新しい要約ごとに1回行う（WeakMap で覚える）。",
]
