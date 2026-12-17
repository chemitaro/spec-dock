package spec

current: """
	8fa924ce4 の src/spec_dock/assets/dashboard/views/ では gantt/data.js が other_initiative を受理し、gantt/selection.js は境界で探索を止めない。一方 endpoints は隠れた子と親の col が一致すると両端を .gt-exceptions に移す。1件の子でも表から線が消え得る。これが本人の全事例の原因とは断定しない。graph.css の .e.is-p1 等は --ln を上書きし、gantt.js の paint は選択を渡さず paintCommands を呼ぶ。
	"""
target: "811 の selected を唯一の選択元にし、実際の依存と指揮の関係を決めてから現在の表示行に写す。"
design: {
	"D-01": {
		title: "実辺の集合と描く場所を分ける"
		satisfies: ["R-01","R-02","R-04","F-01"]
		text: """
			chart.edges が正本。indexEdges と selection の入出別の訪問集合と辺オブジェクト単位の reached を維持。選択本人から各方向にだけ辿り、両方向から届く辺は1回、本人に接する辺は本人から見た方向、他の重複到達は現行の入優先。focus や詳細の強調集合から辺を生成しない。束のキーには方向、直接性、表示行、代理の別、段と表示列、境界、継承、終了区分を残す。
			gantt/rows.js の prepare が決めた圧縮後の col（未定は axis.max）と visible の再帰的な layout.owners を使う。選択のない paintSelection は従来どおり線・帯・代理・追跡を消す。選択時は endpoints で同じ表示先または first >= last なら従来の別欄。異なる行の順方向で畳んだ Initiative・Epic の場合、本人との列一致だけを別欄の理由から外す。他の集約種別の衝突は既存どおり。
			表示中の本人は .gt-end、隠れた端は該当行の .gt-anchor と axis.center(子の列)。親の箱と同じ位置では新しい印を重ねずその箱の矩形を端点として共有し、代理か本人かは束と内訳で区別する。別列は既存の代理を使う。drawRoutes の出口・入口の分散と traceRoute を維持し、同じ場所でも束ごとに追えるようにする。先行の右から出て後続の上辺か下辺に入る。開閉・範囲・幅変更時は最新の行と列の矩形で再計測。814 の帯へ移行しても全幅の中央ではなく該当列を使う。
			"""
	}
	"D-02": {
		title: "線と矢尻の共通色を工程表の中だけで上書きする"
		satisfies: ["R-03","F-01"]
		text: """
			第8版 mocks/v8.css の --dep の明暗値を gantt.css で現在のテーマに合わせる。.gt-world .gx-edges.gt-links .gt-link.e のように graph.css の状態別指定より詳細度を上げて --ln を指定する。.ln の stroke と .ah の fill が参照する。graph/router.js の edgePaths、graph.css、箱や追跡の輪郭、統括の --sd-cmd は変更しない。
			"""
	}
	"D-03": {
		title: "統括線の対象を選択のたびに絞る"
		satisfies: ["R-04","R-03","F-02"]
		text: """
			811 の gantt.js の paint から selected?.id を gantt/commands.js の paintCommands に渡す。pick の行や詳細の開閉では判定しない。dirty で配置を使い回しても絞り込みは毎回行う。現行の commandSummary と同じ観測の placements.byScope.get(id) に属するエージェント ID 集合を作る。assigned は畳んだ後の場所なので所属判定に使わない。
			全ペアで placeAgents と unscopedItems を計算し、帯・印・余白を維持する。commandModel に渡す直前に既存の描画資格のあるペアのうち親か子の ID が集合にあるものだけ残す。選択なしなら空。ペアごとに一度、推移的に増やさない。layersHtml の線・上層・波紋と motion.watch を一緒に更新。失敗時は表示と lastLayers のキャッシュを無効化し、復帰時に現選択で再構成する。取得不能・前回観測の表示、所属照合と他リポジトリ除外、専用操作を緩めない。
			見本 .work/gen8.py の cmd_sel と同じく #58 選択では #4 からの2組、閉じた #4 選択ではその2組と #22 側への1組を渡す。812 単体では既存の印・箱への接続と同一集約先で端点を分けられない場合の省略を保つ。813 はこの集合を使い E-4・E-5・K-12 の点から点への曲線を描く。同じ帯でも別々の点なら省略しない。依存矢印をエージェントの点にはつながない。
			"""
	}
}
compatibility: "iss-00811 の requirement.cue R-01〜04 と design.cue D-01・02 を引き継ぐ。共有する gantt.js と選択・配布試験はマージ後の実物に合わせ、旧仕様の黄色い線の常設だけを更新。詳細の非同期制御・軸・入力は変更しない。"
