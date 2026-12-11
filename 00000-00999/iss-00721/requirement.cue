package spec

// 要件（Issue）。型 specdock/v1。

schema: "specdock/v1"

assurance: {
	level:  "light"
	reason: "ダッシュボードの表示だけの変更で、データや公開の契約に触れず、すぐ戻せる"
}

purpose:    "PC の負荷が高いときでも、構造の図と横断の構造に Orca の指揮の線（黄色い線）が出続ける。数秒〜数十秒の遅れはよいが、消えないこと。"
background: """
調査（`docs/dashboard-graph-rendering-load-investigation.md`、2026-12-12、ブランチ docs/graph-rendering-load-investigation の 0a052a261）で、線が消える理由を2つ確かめた。
1. 流れる線（state flow）の本体と端の短い線は、点をずらした12枚の SVG を opacity のアニメーションで1枚ずつ見せるだけで、止まった実線がない（`views/graph/command_motion.js` の bodyHtml、endsHtml）。合成と描画が追いつかず、見せる番の1枚が描けていないと、線が無になる。下地の光はダークテーマで 22% で、縮小するとほぼ見えない。
2. Orca の要約を1回読めない、または要約の connection.state が connected でないと、画面は要約を null として線と帯を全部外す（`core/orca.js`、`views/graph.js` と `views/allgraph.js` の summaryNow）。次に読めるまでの最大10秒（orca-web の再起動や高負荷での接続の確認の失敗のあいだ）、線が消える。
利用者の言葉（2026-12-12、会話）：「数秒、数十秒遅い状態でも別に構わない」「表示が出されないとなると困る」「1と2の修正を実装して下さい」。
"""

includes: [
	"流れる線の本体と端の短い線に、止まった実線を必ず描く（構造の図と横断の構造の両方。同じ command_motion.js を使う）",
	"Orca の要約を一時的に読めない・connected でない間、最後に ok だった要約で指揮の線と帯を描き続ける（保つ時間に上限を置く）",
]
excludes: [
	"合成の層の数を減らす、図の作り直しを減らすなどの軽くするための改善（調査レポートの §5 の 3〜5。別の Issue）",
	"Orca の印（orca-web の agent-marks）の表示。Orca が ok でない間の印の出方は今のまま",
	"orca-web の側の変更",
	"保っている要約が古いことの画面の表示",
]

requirements: {
	"R-01": {
		title: "流れる線は、点のアニメーションが描けていなくても実線として見える"
		text: """
			state が flow の線の本体（.gx-cmd の層）の止まった SVG に、線の道の全体を実線（.cl-base）で描く。端の層（.gx-cmd-top）の止まった SVG にも、短い線（stubs）を同じ実線で描く。
			点（.cl-hd、.cl-tl を持つ12枚の絵）は今のまま実線の上に重ね、流れの向きを示す飾りにする。実線は点より細く薄くして、点の流れが見分けられるようにする。
			wait と done の線、矢じり、受けた印の縁、波紋は今のまま。
			"""
		acceptance: [
			"flow の線の bodyHtml の最初の（止まった）SVG に、線の道と同じ d の .cl-base の path が1つある。12枚の絵の中身は今と同じ",
			"flow の線の endsHtml の最初の SVG に、stubs の各 d の .cl-base の path がある。stubs がないときは足さない",
			"wait と done の線の HTML は今と同じ",
			".cl-base は dasharray を持たず、stroke は --sd-cmd、アニメーションしない。選んだ線（is-cmd-hl）では太くなり、ほかを選んだときの薄め（is-cmd-off）に従う",
		]
	}
	"R-02": {
		title: "Orca を一時的に読めない間も、最後に読めた要約で指揮の線と帯を描き続ける"
		text: """
			createOrca は、状態が ok だった最後の要約と、それを受け取った時刻を覚える。状態が ok でなくなっても（取得の失敗、connection.state が connected でない、形の誤り）、その時刻から保つ時間（5分）の間は、指揮の線と帯にその要約を渡す。
			状態（status()）と summary() と forScope は今のまま（ok でなければ null・空）で、ほかの部品（Orca の印、パネルの「Orca で開く」、エージェントのタブ）の動きは変わらない。
			"""
		acceptance: [
			"ok の要約を受けた後に onError が来ても、commandSummary() はその要約を返し、status() は unreachable、summary() は null のまま",
			"connection.state が starting・unreachable の要約を受けても、commandSummary() は最後の ok の要約を返す",
			"新しい ok の要約を受けると、commandSummary() はそれを返す",
			"構造の図と横断の構造は、Orca が ok でない間も保つ時間の中では線と帯を外さない",
		]
	}
	"R-03": {
		title: "保つ時間を過ぎたら、今と同じく線と帯を外す"
		text: "ok でない状態が保つ時間を過ぎて続くと、commandSummary() は null を返し、購読者に1回知らせる。画面はそれを受けて線と帯を外す（今の F-01 の形）。"
		acceptance: [
			"最後の ok から保つ時間を過ぎると commandSummary() は null になり、購読者が1回呼ばれる",
			"保つ時間の前に ok に戻ったら、期限の知らせは出ない（予約を取り消す）",
		]
	}
}

failures: {
	"F-01": {title: "一度も ok の要約を受けていないときは、commandSummary() は null（今の動き）"}
	"F-02": {title: "Orca を使わない設定（off）では commandSummary() は常に null"}
	"F-03": {title: "stop() の後は期限の予約を取り消し、知らせない"}
	"F-04": {title: "commandSummary を持たない orca（テストの偽物、古い ctx）では、今と同じく status() が ok のときだけ summary() を使う"}
}

constraints: [
	"配布元の src/spec_dock/assets/dashboard/ を直す。利用者の環境の spec-dock（インストール済みの版）は上げない",
	"動きは合成スレッドで動くものだけという iss-00646 の方針を保つ（.cl-base は動かさない）",
]

decisions: [
	"保つ時間は5分（300000ms）。orca-web の再起動や高負荷での一時的な失敗をまたぎ、Orca が本当に止まったときは5分で今の形に戻す。タスク担当が判断（2026-12-12。利用者は「判断できることは判断し進めて」と委任）",
	"保っている要約が古いことの表示はしない。利用者は数十秒の遅れを許すと述べ、目的は線を消さないこと。タスク担当が判断（2026-12-12）",
	"保つ要約は線と帯（と、それを入力にするエージェントのパネル・行の項目のワークツリーのパネル）にだけ使い、status()、summary()、forScope の意味は変えない。印や開くボタンへの影響を避けるため。タスク担当が判断（2026-12-12）",
	"実線の太さは 1.5px、不透明度 .55（点の頭 3.5px・尾 2px より細く薄い）。実装担当は画面で見て、点の流れが見分けられる範囲で調整してよい（report.md に記録）",
]
