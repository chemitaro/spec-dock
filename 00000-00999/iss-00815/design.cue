package spec

// 設計（Issue）。型 specdock/v1。

// 設計目標、今の状態と、この Issue の後の状態（任意）。
// goals: ["..."]
// current: "..."
// target:  "..."

// 設計の単位（責務、interface、data など）。番号（D-01、…）をキーにする。
// title と satisfies（満たす要件・失敗の条件の番号）が必須。
// standard 以上では、すべての要件に、それを満たす設計が要る。
design: {
	// "D-01": {
	// 	title:     "〜の部品"
	// 	text:      "責務と interface"
	// 	satisfies: ["R-01"]
	// }
}

// 移行・互換性、リスク（任意）。
// compatibility: "..."
// risks: ["..."]

current: """
	2026-12-17、基点 e0e8c16e312ed89c5efdaa1ea2cf3b62286b2eb7。人工例で確認した現象。本人が見た条件と同一かは未確定。
	views/graph.js と allgraph.js は ctx.orca.commandSummary()（未対応なら ok 時の summary()）を読む。graph/command.js の commandPairs は同じ要約内で子の parent.id から直接の親を引く。単独は ownWorktrees が git の paths とそこから分かる project.id を照合し、placeAgents が少なくとも片端が自分の組を残す。外の親は unscopedItems で上の帯に載る。横断（仮に repository をまたぐ画面とする）は allgraph/command.js の crossPlace が所属をパス優先で調べ、全一覧が既知で所属先のない親を「ほかの場所」に置く。crossModel も共通の commandModel を使う。

	Node で配布元 src/spec_dock/assets/dashboard/views の上記関数を直接呼んだ。orca-web.worktree-summary/v1 の /b（project B、名前 other、main ブランチ）に p0…p4、/a（project A、feature）にそれぞれを親とする working の cp0…cp4。構造は A のみ、worktrees.status=ok、paths=[/a]、items に /a、iss-00001 に /a を紐付ける。幅900、箱 (30,100)–(270,270)、子の印は i 番目（0始まり）を (40+40×(i mod 4),130+24×floor(i/4))、幅24・高さ20とした。帯は Unscoped、左 BAND.left、上 BAND.top−(bandRowHeight−BAND.h)。横断は A の枠内の図の原点 (20,210)、ほかの場所の左上 (0,0)。

	1組と4組では両画面とも組数と異なる経路 d の数が一致。5組では両画面とも2回中2回、links は5本だが d は4種類。単独で p0 と p4 の波紋中心は (207,−26) と (207,−2) なのに始点はともに (207,−40)。子の印の計測値を渡さない対照でも4種類。bandModel が4列で折り返し、fixedEnd が印の中心 x と項目上端 y を使うため行の違いが消え、子も同列なら hop の入力が一致する。iss-00668 R-09 は折り返しても項目上端を指定している。

	別の対照では外の祖父→外の親→内の子の2組を与えた。単独では後者だけ、横断では2組とも残った（2回）。前者の除外は iss-00616 R-01 どおり。外の直接の親が一律に除かれる証拠はない。
	"""
