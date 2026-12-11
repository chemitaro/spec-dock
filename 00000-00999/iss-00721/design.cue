package spec

// 設計（Issue）。型 specdock/v1。

current: "流れる線は12枚の絵の opacity の切り替えだけで見え、Orca が ok でない瞬間に summaryNow() が null になって線と帯が外れる。"
target:  "流れる線は実線の上を点が流れ、Orca が ok でない間も5分は最後の要約で線と帯が残る。"

design: {
	"D-01": {
		title: "command_motion.js：流れる線の止まった SVG に実線を描く"
		text: """
			- `bodyHtml(link)`：flow のとき、止まった SVG の `<g>` の中を `cl-glow` の path の後に `<path class="cl-base" d="…"/>` を続ける形にする（今は glow だけ）。wait・done は今のまま（glow と cl-line）。
			- `endsHtml(link)`：flow で stubs があるとき、止まった SVG に各 stub の `<path class="cl-base" d="…"/>` を描く（今は flow のとき stubs を止まった SVG に描かない）。矢じりと受けた印の縁は今の順と位置のまま。stubs が空なら足さない。
			- 12枚の絵（phases）の中身、boxOf、MOTION は変えない。実線の d は絵と同じ値で、外接の四角は変わらない。
			- graph.css 8節：`.gx .cl-base { fill: none; stroke: var(--sd-cmd); stroke-width: 1.5; stroke-linecap: round; opacity: .55; }`、`.gx .cl.is-cmd-hl .cl-base { stroke-width: 2.25; }`。`.cl[data-state="flow"] :is(.cl-line, .cl-stub)` の dasharray には入らない（クラスが違う）。prefers-reduced-motion でも同じに見える。凡例（.lg-cmd）は変えない。
			- 節の頭の注釈（流れる線の説明）に、止まった実線を描くことと理由（描画が遅れても線が消えない。iss-00721）を足す。
			"""
		satisfies: ["R-01"]
	}
	"D-02": {
		title: "core/orca.js：最後の ok の要約を保つ commandSummary()"
		text: """
			- deps に `now`（既定 `Date.now`）と `holdMs`（既定 `HOLD_MS = 300000`、export する）を足す。
			- 内部に `held`（最後に status() が ok だったときの要約）と `heldAt`（その要約を受けた時刻）と `expiry`（期限の予約）を持つ。
			- `update(nextRead, nextSummary)` の後：status() が ok なら held = last、heldAt = now()、期限の予約を取り消す。ok でなく held があり、予約がなければ、`heldAt + holdMs - now()`（0 以上）の後に期限の処理を予約する（setTimer）。期限の処理は予約を消し、`now() - heldAt >= holdMs` なら held を null にして購読者に知らせる（今の update と同じく、各購読者の例外は他を止めない）。まだなら残りの時間で予約し直す。
			- 今の update は「状態も last も変わらなければ知らせない」。ok から ok でなくなるときは status が変わるので知らせる（今のまま）。
			- `commandSummary()`：status() が ok なら last。でなければ held があり `now() - heldAt < holdMs` なら held、それ以外は null。
			- off の戻り値にも `commandSummary: () => null` を足す（F-02）。
			- `stop()`：期限の予約も取り消す（F-03）。
			"""
		satisfies: ["R-02", "R-03", "F-01", "F-02", "F-03"]
	}
	"D-03": {
		title: "graph.js と allgraph.js：線と帯の入力を commandSummary にする"
		text: """
			- 両方の `summaryNow` を `const summaryNow = () => { const o = X.ctx?.orca; if (!o) return null; if (typeof o.commandSummary === "function") return o.commandSummary() ?? null; return o.status?.() === "ok" ? o.summary?.() ?? null : null; };` の形にする（X は V または A。F-04）。
			- summaryNow の使い先（paintCommand、エージェントのパネル、Unscoped の項目のワークツリーのパネル）はそのまま。これらは要約だけを読み、Orca を開く操作は orca.status() で別に判断している。
			- Orca の知らせ（subscribe → onOrcaNews → paintOrca → paintCommand）は今のまま。保つ間は同じ要約のオブジェクトなので、crossKey・commandKey が変わらず線を作り直さない。期限の知らせで null になり clearCommand する。
			"""
		satisfies: ["R-02", "R-03", "F-04"]
	}
}

compatibility: "公開の JSON や CLI は変わらない。配布する静的な資産（dashboard の JS・CSS）だけが変わる。orca の ctx に commandSummary がなくても動く（F-04）。"
risks: [
	"保つ間に Orca 側で親子が変わっても、最大5分は古い線が出る（利用者は遅れを許す）。",
	"Orca が ok でない間は印が出ないため、線の端は印ではなく箱の上辺につく（今の『印の位置が分からない』ときの形）。",
]
