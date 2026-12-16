package spec

current: """
	基点 94c0b90b3。以下の画面のパスは src/spec_dock/assets/dashboard/ が起点。views/gantt/rows.js は .gt-work と .gt-diamond、その下の .gt-box を別に描く。gantt.css の箱は独自指定。gantt/selection.js の indexEdges と selection は既に incoming と outgoing の両方を扱う。paintSelection は本人に接する辺だけを独自の縦向きの矢尻で描き、終了なら破線。間接前提は枠だけ。
	init-00749/artifacts/gantt-preview.md の写しは 0af6688a5。shots/02-select-issue.png と .work/log.json に #58→#60 と #60→#220 があり、#59→#58 は出ない。02-select-epic.png の #4 は入0、出5（#22、継承の #218〜221）。子4件は完了説明。入力側が一律欠落するとは断定できない。入出のある親での実画面検証を追加する。基点では #774 の外部行の区切りも入っている。
	views/graph.js は doc.upstream と downstream（終了時は downstream_all）から path を作る。graph/draw.js の edgeClass は実ペアの直接を is-p1、関連内の他の辺を is-p2 にする。graph.css は3pxと2pxで色を変え、破線は is-done にだけ指定している。第13回が明示する次数別の線種は工程表の選択に限り追加する。
	"""
target: "工程表は行・範囲と経路の座標を所有し、箱と矢印は構造の図と一つの実装を呼ぶ。構造の図のデータ取得やレイアウトは持ち込まない。"
design: {
	"D-01": {
		title: "共通の四角に画面ごとの情報を載せる"
		satisfies: ["R-01","R-03","R-06","F-03"]
		text: """
			views/graph/draw.js の boxHtml から箱の外枠、状態印と ID・番号・題名を描く純粋な関数を views/_shared/ に抽出する。両画面から呼び、core/ui.js の stateMark に照合済みの structure と同じ motion を渡す。二重実装や HTML の事後置換はしない。状態と題名は値として渡して esc、差し込みは内部で組み立てた各画面の印・情報欄だけ。構造側は従来の属性、座標、段印、操作、各種の印・順序と Orca スロットを維持する。子を囲む frameHtml は構造専用。工程表は全階層を単体の gx-box とし、親は構造の図の単体親箱（is-frame）を基準にする。親行内に子を入れ子で描かない。
			graph.css の .gx .gx-box と状態別・選択時の規則を共用する。工程表では箱と SVG の局所的な親に適用し、.gx 自体の画面配置や .gx-world の絶対配置を漏らさない。必要なら同一規則のセレクタを併記。app.css の状態変数を共用し、旧 .gt-box の上塗りは除く。工程表の固有指定は配置・寸法・内容の折り返し、前提の外側の印等に限定。構造の図の既存セレクタの優先度・順序を維持。構造の図を先に開く必要はない。
			工程表の行だけに data-number とキーボードの焦点を持たせ、内部の開閉・詳細・印操作では選択しない。行の Enter・Space とクリックで同じ選択を切り替える。左の固定列に全文と状態・開始可否の詳細を残す。箱内でも題名を読み、親の summary.counts、empty、closing と範囲内の children を区別する。集約・通常 Issue・欠落の札を架空の Scope にしない。
			"""
	}
	"D-02": {
		title: "親の横幅と完了位置を同じ尺度で求める"
		satisfies: ["R-01","R-02","R-05","R-07","F-01"]
		text: """
			gantt/rows.js の prepare が畳む前の子孫 Issue だけから求めた start、end、unknown と本人の stage を使う。根・兄弟の比較は stage、start（各 null は末尾）、number のまま。summary の全子孫の最小・最大で代替しない。画面の段・有効辺・前提を計算し直さない。
			段ありの親は axis.interval(start ?? stage, stage)、Issue は interval(stage, stage) のセル内で左右同じ余白を取り全幅に伸ばす。箱内の「作業 段a〜b」は start〜end、右端の完了段の列に「完了段 n」。完了済みかは状態で示す。作業の空白を工期と読ませない。確定 Issue がなければ作業範囲はなし又は未確定。本人の段がなければ未確定欄の単一箱に置き、判明した作業範囲は箱内の文字だけにする。未確定の子孫 Issue 数、判明分、原因番号を残す。段1への補完なし。
			等幅182px と不等幅で scale の目盛り、セルと前提帯を比較。親の完了列中心を示す箱内ラベルと Issue の箱中心を対応する目盛りに合わせる。完了ラベルは幅のある箱でも最終列内に置き、狭い箱では専用行を使える。横線と◇用の DOM・凡例・余白を廃止する。高さは情報量に応じて確保。固定列・目盛りを維持して両軸をスクロールできる。日付は取得せず将来の尺度差し替えを保つ。
			"""
	}
	"D-03": {
		title: "実際の有効辺で前後をたどり、画面上の束へ写す"
		satisfies: ["R-02","R-03","R-05","R-07","F-01","F-02"]
		text: """
			gantt/data.js が採用した当該範囲の edges（from が先行、to が後続）だけを使う。selection.js の indexEdges に基づき、選択番号から入辺だけを逆向き、出辺だけを順向きに別々のキューで探索する。方向ごとに訪問済み番号を持つ。隣が既訪問でも実辺を採ってから再訪を止める。兄弟に折り返さず、経路を列挙せず O(点数＋辺数)。両探索に現れる同じ実辺は一度だけ描く。直接は選択番号に接する全辺、他はすべて2次以降。近道と長い道の合流は各実辺で判定。親子の完了関係は探索しない。
			実辺は応答内の from・to・declaredBy・inherited・boundary で照合し、複数の探索経路で同じ入力要素を重複させない。直接の方向は to が本人なら入、from が本人なら出。自己辺なら1本のループで両件数に1ずつ。間接は上流・下流・双方の別を持つ。循環の戻り辺も元の向きのまま。入出の索引、左列と直接の束の集計には間接を加えない。
			次数決定後に visible の owners で可視行に写す。次数、方向区分、起終の可視行と本人端か隠れた端か、境界、継承の組で束ねる。直接・間接を別表示し、束ごとに件数・両端と宣言元の全番号・各辺の終了区分を内訳で確認可能にする。先行が done 又は external の closed なら終了、全て終了の束と待ち・混在を区別。不明は理由を示す。本人端は箱、隠れた端は最寄り可視先の専用印、外部は番号札。同じ行内の両端にも別の発着位置を作り、小さな折り返しで向きと数を残す。
			focus は別の契約。runtime/domain/gantt.py の _focus は完了を説明する子もたどる。direct・indirect の件数と枠、childrenOfPrerequisites の別記、隠れた内訳、前提帯は既存のまま。例えば X が P の子で Z→X、P→Y なら Y の前提には P・X・Z が入るが、依存線はこの例では P→Y だけ。選択自身または全前提の段が不明なら長さを描かず、判明分は区別する。
			"""
	}
	"D-04": {
		title: "工程表の座標で共通の矢印を描く"
		satisfies: ["R-02","R-03","R-06","R-07","F-01"]
		text: """
			graph/draw.js の edgeClass の強調クラス選択を共用する（直接・間接と終了情報を渡す純粋関数に分離可能）。graph/router.js の svg が使う pathD と .ah の三角、角の丸め・太さ順を一つの描画関数に保ち、両画面から使用する。構造側は従来の右向き終端・交差処理・svgMerged の出力を維持する。工程表の縦の終端は最終線分が右向きになるよう平行移動と90度単位の回転で座標変換して共通関数を呼び、逆変換で全体を配置する。右向き前提の短縮を縦線にそのまま適用しない。束の実端・次数・向きの属性と title は描画順の入れ替え後も対応させる。
			.gx-edges の .e、.ln、.ah の規則と色を共用する。工程表の選択レイヤーだけで is-p1 は3px、stroke-dasharray は none、is-p2 は2px、丸い点を間隔を空けて反復（例 0 5 と round）。終了を示す is-done より優先。交差用の補線で点線を実線に戻さない。構造の図の is-p2 は現在の細さと線種のまま。凡例で前提枠・依存の次数・指揮を区別する。
			paintSelection は .gt-world 原点で箱・印を実測し、先行の外周から後続の外周に向ける。親は箱内の完了列の上下辺を自身の端に使う。矢尻の奥行き以上の最終直線と、同端で入出を分離する位置を確保。横断する帯を縦に貫く旧段間の経路は使わず、行の上下の空きから、中間行の箱に当たらない列間、なければ右外周の予約した通路へ迂回する。スクロール範囲に通路も含める。平行束は端と通路をずらし、密な場合は同方向・同次数の共通部分だけを共有できる。色や重なりで方向や次数を失わず、実辺は内訳で追える。固定列の裏や枠の中に矢尻を隠さない。
			"""
	}
	"D-05": {
		title: "固定列・通知と再配置の整合"
		satisfies: ["R-04","R-05","R-06","R-07","F-01","F-02","F-03"]
		text: """
			counts は方向＋総数だけを分割不可にし、.gt-counts は組単位に折り返す。長い内訳に min-width:0 を許す。共通の循環通知は追加しない。各行では DEPENDENCY_CYCLE に「依存の循環」、DEPENDENCY_NOT_IN_SNAPSHOT に「観測にない依存先」と原因番号を添える。原コードと番号は詳細で保持、未知は原文を残す。外部行は #774 の「unknown · DEPENDENCY_NOT_IN_SNAPSHOT #999」等の既存の文字列を維持し、日本語補足は別要素にする。
			views/gantt.js の要求世代・repository・revision・range の照合、選択の生存確認と dispose を維持。開閉・再取得で選択行が残るときは新しい所有先で再描画。選択が消えたら線・札・強調を全て除く。通知で段の GET はしない。requestAnimationFrame で更新をまとめ、印・高さと隠れた端の位置が決まった後に依存と指揮を測る。ResizeObserver で再計測し、同一寸法での書き戻しループを避ける。
			gantt/agents.js と commands.js の照合・配置・集計を維持。ctx.orca、createOrcaWatch、paintAgents、paintCommands のまま、実測対象の .gt-box と .gt-agents は共通箱とその内部を指す。working のみ稼働、同一 ID は一度、Unscoped と範囲外の区別を保つ。指揮線は commandSummary と graph/command_view.js の経路を保ち、印の上端側（印の中心 x と箱上辺、印がなければ箱上辺中央）に合わせる。黄色の動き・減速、切断時の前回表示と300000msでの失効を維持する。
			"""
	}
	"D-06": {
		title: "配布物の実画面を DOM と写しで照合する"
		satisfies: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","F-01","F-02","F-03"]
		text: """
			tests/js/dashboard_gantt.mjs と tests/browser/gantt.py・gantt.mjs に追加する。旧 .gt-work・.gt-diamond、直接だけの総線数、終了で破線、全箱の中央＝自身の段という期待だけを新契約に移し、直接辺の全数照合と誤りを検出する強度を保つ。構造の図は基点の同じ人工入力の PNG と DOM を先に保存。colors と前後各2辺以上を持つ3階層の人工例で構造の図と工程表を同じ幅・テーマ・開閉で撮る。親は構造側のツリー表示で単体親箱を出す条件も固定する。
			新しい作業ごとにリポジトリ直下の無視済み .workbench に未使用の絶対パス d を取り、tests/browser/README.md どおり次を順に実行する。Chrome 起動は sandbox 外、専用一時プロファイル、--disable-features=MacAppCodeSignClone、終了は CDP Browser.close。一般の pytest に Chrome を入れない。

			~~~sh
			d="$(mktemp -d "$PWD/.workbench/gantt.XXXXXX")"
			uv build --wheel --out-dir "$d/dist"
			uv venv --python 3.11 "$d/env"
			uv pip install --python "$d/env/bin/python" "$d"/dist/*.whl pytest playwright
			"$d/env/bin/python" -m tests.browser.gantt "$d"
			~~~

			site-packages の非 editable と候補の Dashboard 資産を照合する。固定時計、隔離 HOME・一時登録簿、人工 StructureFacts と snapshot、loopback の空きポートの DashboardServer と Marks だけを使う。実案件・常駐47800・launchd・GitHub・実 Orca は使わない。HTTP の失敗とページ例外は0。各シナリオで期待した範囲・行・印・線の反映と描画フレームを待つ。旧 DOM の一致を成功にしない。
			"""
	}
	"D-07": {
		title: "統括が別途依頼する比較用の再撮影"
		satisfies: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07"]
		text: """
			元は main checkout の .workbench/coordinate/gantt-preview/。札は14枚と記すが、2026-12-16 の shots/ は13ファイル。実体と gantt-preview.html の参照を照合する。以前の wheel と環境は流用しない。元を読み取り専用とし、候補のルートから D-06 の新しい環境で次を行う。p の深さは shoot.py の HERE.parents[3] が候補ルートになるよう固定する。p が既存なら新しい末尾名にする。

			~~~sh
			old=/Volumes/990p2t/workspace/company-os/tools/spec-dock/.workbench/coordinate/gantt-preview
			p="$PWD/.workbench/coordinate/gantt-preview-776"
			mkdir -p "$p/.work" "$p/shots"
			cp "$old/.work/serve.py" "$old/.work/shoot.py" "$old/.work/steps.py" "$old/.work/extra.py" "$p/.work/"
			"$d/env/bin/python" "$p/.work/serve.py" "$p/.work/port.txt"
			~~~

			serve.py はフォアグラウンドのまま port.txt の生成と site-packages を確認する。別端末で同じルート、同じ d・p の絶対パスを設定し、作業コピーの旧セレクタを新しい実端・次数属性に合わせる。extra.py の欠落行は data-row=outside-999。D-06 と同じ Chrome 条件で次を順に実行する。

			~~~sh
			"$d/env/bin/python" "$p/.work/shoot.py" "$p/.work/steps.py"
			"$d/env/bin/python" "$p/.work/shoot.py" "$p/.work/extra.py"
			~~~

			失敗時も最後に serve.py の端末で Ctrl-C、両サーバ停止と port.txt 消去を確認。shoot.py の errors、.work/log.json、extra.json と PNG を照合する。showcase は serve.py の人工18件。倍率1.5で3範囲全展開、#60 と #4、colors の配置開閉、cycle の両画面、r の初期・全展開選択・広幅、390×844 暗色を同じ順で撮る。#60 では新たに #59→#58 が点線。#4 は入力の例にならないため、D-06 の両側を持つ親の写しも添える。撮影スクリプトは補助資料で、必須試験はこの外部作業場所に依存させない。
			"""
	}
}
compatibility: "既存のルート、GET、structure の全体通知、購読、構造の図・横断・時間の軸と閲覧記録を保つ。配布先は wheel の assets/dashboard。消費側の静的導入と版は変えない。"
