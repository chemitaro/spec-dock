package spec

// 設計（Issue）。型 specdock/v1。

goals: [
	"折り返しの計算は `graph/command.js` の純粋な関数の1か所に置き、項目の位置（x・y）を決めるだけにする（描く側の command_view.js と graph.css は位置に従うので変えない）",
	"幅の上限を渡さない呼び手（横断の構造）は今と同じ結果のままにする",
]

current: """
	`bandModel(rows)` は各行の項目を `row.left + leadWidth(lead)` から右へ `BAND.gap` ずつ並べ、項目の y はいつも `row.top`。行の高さ `bandRowHeight(items)` はいちばん高い項目の高さ。
	`graph.js` の `paintCommand` は `top = BAND.top - (bandRowHeight(items) - BAND.h)` で行の下の端を保ち、`rows = [{ key: "", left: BAND.left, top, lead, leadTitle, items }]` を `commandModel` に渡す。`drawCommand` は `V.cmd = { top: model.top, width: model.width, right: model.band.right + SIZE.margin }` を覚え、`measureAt`・`fitCamera` は `Math.max(L.width, V.cmd.right)` を図の幅にする。
	"""

target: """
	行に `width`（折り返しの幅）があれば、項目を段に分けて並べる。段は上から下へ、段の y は前の段の高さと `BAND.rowGap` だけ下がる。`graph.js` は図のレイアウトの幅から折り返しの幅を決め、折り返した行の全体の高さで `top` を決めるので、行の下の端は今の位置に残り、行の右の端は図の幅を越えない。
	"""

design: {
	"D-01": {
		title: "段に分ける純粋な関数（`graph/command.js`）"
		text: """
			- `BAND` に `rowGap: 8`（段の間の隙間、px）を足す。
			- 新しい `export function bandLines(items, { lead = null, width = null } = {})`：項目を順に段へ詰める。`width` が数でないか 0 以下なら1段（F-01）。段の最初の項目はいつも置き（F-02）、2つ目からは「段の今の右の端 + `BAND.gap` + 項目の幅」が `width - leadWidth(lead)` を越えるとき次の段に移す（lead の幅は各段の左に空ける：2段目からも項目の左の位置をそろえるため）。返り値は `[{ items, h }]`（h はその段のいちばん高い項目、`itemHeight`）。
			- `bandRowHeight(items, { lead = null, width = null } = {})`：`bandLines` の段の高さの合計と `(段の数 - 1) * BAND.rowGap`。幅を渡さなければ今と同じ値（いちばん高い項目、項目がなければ `BAND.h`）。
			- `bandRowWidth(items, lead)` は今のまま（横断の構造が使う。1段の幅）。
			- 新しい `export function bandRowExtent(items, { lead = null, width = null } = {})`：`bandLines` で折り返した行の `{ width, height }`（width は lead と各段の項目と隙間の幅のうち最も広い段、height は `bandRowHeight` と同じ）。項目がなければ `{ width: 0, height: BAND.h }`。
			"""
		satisfies: ["R-01", "R-02", "F-01", "F-02"]
	}
	"D-02": {
		title: "行の項目の位置（`graph/command.js` の `bandModel`）"
		text: """
			- 行に `width` があれば `bandLines(row.items, { lead: row.lead, width: row.width })` の段ごとに、`x` を `row.left + leadWidth(row.lead)` から始め、段の y を `row.top` から段ごとに `前の段の h + BAND.rowGap` 下げる。項目の `y` はその段の y、項目の `h` はその段の `h`（今の行の高さの代わり。1段なら今と同じ）、エージェントの印の位置 `at(i)` もその段の y を起点にする（今の `row.top` の代わり）。command_view.js の `itemHtml` と `commandModel` の項目の矩形は項目の `h` を使うので、段ごとの高さで描かれ、重ならない。
			- 出す行の `h` は段の合計の高さ（`bandRowHeight(items, { lead, width })`）、`right` はすべての段のいちばん右の端。`width` のない行は今と同じ計算（1段）。
			- 線の端（`commandModel` の band の項目の位置）は `bandModel` の項目と印の位置から決まるので、ほかは変えない（R-04）。
			"""
		satisfies: ["R-01", "R-02", "R-04", "F-03"]
	}
	"D-03": {
		title: "構造の図での使い方（`graph.js` の `paintCommand`）"
		text: """
			- 折り返しの幅 `width = V.EG.layout.width - BAND.left - SIZE.margin`（数でないか 0 以下なら null）。
			- `top = BAND.top - (bandRowHeight(row.items, { lead: UNSCOPED.lead, width }) - BAND.h)`、`rows = [{ key: "", left: BAND.left, top, width, lead: UNSCOPED.lead, leadTitle: UNSCOPED.leadTitle, items: row.items }]`。
			- 描いた行の項目を `V.cmdItems` に覚える（行がなければ null）。`measureAt(W, focus)` は候補のレイアウト L について、`V.cmdItems` があれば `bandRowExtent(V.cmdItems, { lead: UNSCOPED.lead, width: L.width - BAND.left - SIZE.margin })` から `right = BAND.left + extent.width + SIZE.margin`、`top = BAND.top - (extent.height - BAND.h)` を出し、`{ width: Math.max(L.width, right), height: L.height - top }` を返す（なければ今どおり `V.cmd` の値）。
			- これで `V.cmd.right`（`model.band.right + SIZE.margin`）は、段の最初の項目が1つで幅を越える場合を除き `V.EG.layout.width` 以下になり、`measureAt`・`fitCamera` の幅は図のレイアウトの幅で決まる（R-03）。`commandKey` は `V.EG` を含むので、レイアウトの幅が変われば行も描き直される。
			"""
		satisfies: ["R-01", "R-02", "R-03"]
	}
	"D-04": {
		title: "試験"
		text: """
			- `tests/js/dashboard_graph_command.mjs`（と、それを走らせる pytest）に、`bandLines`・`bandRowHeight`・`bandRowExtent`・`bandModel` の折り返しの場合を足す（項目の `h` が段の高さであることを含む）：幅に収まる・収まらない・1つが幅より広い・幅なし・lead あり、段の y と隙間、項目の順、2段目の左の端、エージェントの印の y、`right`。
			- `commandModel` に幅のある行を渡し、2段目の項目の印から出る線の端の位置が印の位置と一致することを確かめる。
			- 今の試験（Unscoped・指揮の線・横断の構造の行）は変えずに通る。
			"""
		satisfies: ["R-01", "R-02", "R-04", "F-01", "F-02", "F-03"]
	}
	"D-05": {
		title: "実ブラウザーの確かめ"
		text: """
			worktree の中（`.workbench/coding-task/iss-00702/`）に、worktree のソースで動くダッシュボードを別のポート（例 47820）で立て、taikyohiyou_project の構造の図を幅 1600px と 1280px で撮る（直す前の常駐 47800 の同じ幅の画像と並べる）。Unscoped の行が折り返して図の右端を越えないこと、収めた倍率が上がること、線が項目から出ることを目で確かめる。立てたサーバーは止める。道具の環境と常駐のダッシュボードは変えない。
			"""
		satisfies: ["R-03", "R-04"]
	}
}

rejected: [
	"Unlinked の項目を隠す・完了だけのものを +N に畳む：利用者は折り返しを求めた。項目を隠すと、紐づかない worktree をいつも出す（iss-00668）目的に反する。",
	"折り返しの幅を画面（ビューポート）の幅にする：倍率で変わり、図の幅と食い違う。図のレイアウトの幅なら、収める倍率が行で決まらない。",
	"`bandModel` の中で `graph.js` の値を読む：command.js は純粋な計算のまま、行に `width` を渡す。",
]

compatibility: "横断の構造（allgraph）は行に `width` を渡さないので、今と同じ1段のまま。`bandRowHeight(items)` の幅なしの呼び方も今と同じ値を返す。"

risks: [
	"下の段の項目から出る線は上の段の項目の後ろを通りうる（線は箱と項目の下の層に描かれる）。見え方は実ブラウザーで確かめる。",
	"行の高さが増えるぶん、図の上に空きが増える（収める倍率は高さでも決まるが、横の 4000px 近い伸びに比べて小さい）。",
]
