package spec

current: """
	2026-12-17、基点 e0e8c16e312ed89c5efdaa1ea2cf3b62286b2eb7。人工例で確認した現象。本人が見た条件と同一かは未確定。
	views/graph.js と allgraph.js は ctx.orca.commandSummary()（未対応なら ok 時の summary()）を読む。graph/command.js の commandPairs は同じ要約内で子の parent.id から直接の親を引く。単独は ownWorktrees が git の paths とそこから分かる project.id を照合し、placeAgents が少なくとも片端が自分の組を残す。外の親は unscopedItems で上の帯に載る。横断（リポジトリをまたぐ画面）は allgraph/command.js の crossPlace が所属をパス優先で調べ、全一覧が既知で所属先のない親を「ほかの場所」に置く。crossModel も共通の commandModel を使う。

	Node で配布元 src/spec_dock/assets/dashboard/views の上記関数を直接呼んだ。orca-web.worktree-summary/v1 の /b（project B、名前 other、main ブランチ）に p0…p4、/a（project A、feature）にそれぞれを親とする working の cp0…cp4。構造は A のみ、worktrees.status=ok、paths=[/a]、items に /a、iss-00001 に /a を紐付ける。幅900、箱 (30,100)–(270,270)、子の印は i 番目（0始まり）を (40+40×(i mod 4),130+24×floor(i/4))、幅24・高さ20とした。帯は Unscoped、左 BAND.left、上 BAND.top−(bandRowHeight−BAND.h)。横断は A の枠内の図の原点 (20,210)、ほかの場所の左上 (0,0)。

	1組と4組では両画面とも組数と異なる経路 d の数が一致。5組では両画面とも2回中2回、links は5本だが d は4種類。単独で p0 と p4 の波紋中心は (207,−26) と (207,−2) なのに始点はともに (207,−40)。子の印の計測値を渡さない対照でも4種類。bandModel が4列で折り返し、fixedEnd が印の中心 x と項目上端 y を使うため行の違いが消え、子も同列なら hop の入力が一致する。iss-00668 R-09 は折り返しても項目上端を指定している。

	別の対照では外の祖父→外の親→内の子の2組を与えた。単独では後者だけ、横断では2組とも残った（2回）。前者の除外は iss-00616 R-01 どおり。外の直接の親が一律に除かれる証拠はない。
	"""

target: "本人の現象を再現する最小の人工例で、親子の抽出、位置、実際に見える線を順に照合する。以下の3案は排他的な候補であり、採用前に実装しない。"
design: {
	"D-01": {
		title: "親子と端の所属を別々に照合する"
		satisfies: ["R-01","R-02","R-03","F-01","F-02"]
		text: """
			既存の core/orca.js の reader を通し、要約中の agent.id と parent.id から組を求める。欠落・自己参照・不正な親は除く。所属はパス優先、既知の project.id と branch による既存の補完まで。名前だけで他のリポジトリに置かない。切断時は commandSummary が保持する正常な要約（HOLD_MS=300000）と失効後の null を区別する。
			単独の placeAgents、横断の crossPlace の結果を親子 ID と照合する。Scope の印、畳んだ塊、描かれた祖先枠、帯への既存の割り当てを保つ。横断では所属未確定の保留と一覧外の「ほかの場所」を区別する。graph/command_view.js の layersHtml と graph/command_motion.js の bodyHtml、endsHtml が描く線本体と矢じりを別々に検査する。
			"""
	}
	"D-02": {
		title: "本人への確認と候補の比較（未決）"
		satisfies: ["R-01","R-02","R-03"]
		text: """
			推奨は t-65y2 の回答と一致する条件だけを直すこと。外という属性だけで線を増やすと、無関係な仕事が混じる。
			① 同じ列の重なり。5組の例で再現済み。これが対象なら、同じ上辺の同列に重なる別の親の始点を列幅内で左右にずらす案を推奨。印の順で決定し、同じ親の複数の子は同じ始点を使う。印、波紋、子の端は動かさない。iss-00648 R-01 の中央と iss-00668 R-09 の上辺の契約を照合し、中央からのずれの許容、何段までどう分けるかを合意する。未計測の子を使う場合と実際に子が同列に並ぶ場合の双方で異なる経路を検査する。
			② 外の祖先の線。単独で外同士の上流1組が落ちるのは現行仕様。これが対象なら、直接の外の親まで、さらに1代、または内の子に連なる祖先全部のどこまで含めるかを確認する。上流表示を求める場合は内につながる祖先だけを親方向にたどる案を推奨。訪問済み ID で循環を止め、組を重複させず、外の兄弟や無関係な鎖を拾わない。iss-00616 R-01 の変更範囲を明示する。横断では既に両方が残る。
			③ 直接1組でも線が消える・切れる。単純な人工例の計算では再現せず。これが対象なら画面、範囲、折り畳み、通知前後など本人の条件を人工例に写し、要約→組→端→経路→SVG→画面の最初の不一致を確定する。色や重ね順を先に変更しない。描画まで正常なら追加条件を統括に返す。
			"""
	}
	"D-03": {
		title: "実ブラウザーで計算と画面の違いを検出する"
		satisfies: ["R-01","R-02","R-03","F-01","F-02"]
		text: """
			tests/integration/test_dashboard_gantt.py の隔離した2リポジトリと tests/browser/gantt.py の wheel 検査、固定時計、StructureFacts、Marks、Playwright を参考に専用の試験を作る。isolate_user_state、人工 snapshot、Probe(None)、ローカルの空きポート2個で DashboardServer と模擬の印の配信を閉じ込める。marks.mjs と同じ watchWorktreeSummary 経由で人工要約を通知する。外部通信を遮断し、実在の Orca、常駐 Dashboard、利用中のカタログ、サービス管理に接続しない。
			/r/github.com/o/a/graph と /graph で描画の安定を待つ。1440px と390px、明暗で収めた後の画面を保存する。.gx-cmd 直下の静止 SVG（.cl-ph を除く）で data-parent と data-child の組、.gx-cmd-top の同じ data-id の .cl-arrow を照合する。flow の12枚を12本と数えない。path の両端を getScreenCTM で画面座標に変換し、実測した印の列と項目・箱の上辺、子の矢先と1 CSS px以内で照合。色は --sd-cmd の計算値と比較し、線が画面内に見えることを PNG でも確認する。経路の一致と消失を区別し、座標・組・画面幅・テーマを JSON に残す。
			"""
	}
}
compatibility: "provider の dashboard 資産が対象。工程表の gantt/commands.js も placeAgents、commandModel、layersHtml を使う。共通処理に修正が必要なら構造図だけが明示的に有効にし、工程表の既定出力は変えない。保存・移行は不要。"
risks: [
	"iss-00811 と views/graph.js、allgraph.js、構造図の画面試験が重なり得る。選択・詳細には触れず、変更が必要なら統括と順番を合わせる。",
	"iss-00812 は工程表の依存線、iss-00813 は工程表の印と統括線、iss-00814 は工程表の配色。特に813は共通の graph/command.js と command_view.js の利用者。工程表の試験支援や CSS を直接編集せず専用の試験を追加する。todo 画面と共通のシェル、版、既存のブラウザー試験の変更は予定しない。",
]
