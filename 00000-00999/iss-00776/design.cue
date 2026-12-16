package spec

current: """
	基点 94c0b90b3。以下は src/spec_dock/assets/dashboard/ 起点。views/gantt.js の draw は RANGES の文字ボタンと常設凡例を生成。gantt/rows.js は幅182、.gt-work・.gt-diamond と文字の箱、gantt.css は可変高。gantt/selection.js は既に本人の入出を取るが、直接だけを複数の曲がりで描く。graph/draw.js の edgeClass は次数と終了を独立に付け、graph.css は終了にだけ dasharray を付ける。graph/router.js の pathD は右向きの終端を前提とする。
	配置の参照は init-00749/artifacts/gantt-layout.md の第2版と mocks/v2-frame-22*.html、第1版の置き場所表。第17・18回を優先。以下のセルとバーの区別、代理端、密集対策は決定を実現する設計である。
	"""
target: "構造の図の部品に、工程表が範囲別の行・列、選択と経路を渡す。位置、強調、内訳を同じ観測から描く。"
design: {
	"D-01": {
		title: "情報を左列、バー、必要時の説明に分ける"
		satisfies: ["R-01","R-02","R-06","R-07","F-01"]
		text: """
			.gt-scroll の固定列を既定320px、題名12px、数字10.5pxとする。ドラッグとキーで幅を変更し、表に最低2列分残す。390pxでは初期幅を画面の半分程度に抑える。木の字下げと開閉、Initiativeは青い上線と地、Epicは太字、Issueは通常字、種類名は読み上げと小窓にも出す。#番号、1行省略の題名、親は全観測直下のsummary.counts.completed／4区分合計、←入数 →出数、graph/marks.js の humanCount による「人 n」（正のとき）。数と向きの途中で改行しない。狭いときは補足を小窓へ順に移し、番号・題名の先頭と入出を優先。桁が多ければ短縮し全文への経路を残す。
			行名とバーのhover・focusで小窓。タッチでも行選択の欄から同じ内容を読める。全文、kind・ID、状態・理由と作業中の動き（idleText）、PR概況、後続数、着手の順、境界別・継承数、診断、親の直下4区分と未詳細・子が範囲外・閉じ待ち、作業の初末と完了位置、配置と稼働を出す。詳細はさらにreadiness・blockers・unknown、lifecycle、宣言元、配置一覧と既存の保証・作業場所・時刻・リンクを利用可能な範囲で示す。構造の段を工程表の順序欄に使わない。外部・欠落は番号と種別、状態と診断を区切る（#774の unknown · DEPENDENCY_NOT_IN_SNAPSHOT #999 等）。循環は「依存の循環」、欠落は「観測にない依存先」。原因番号と未知を含む全コードを残す。文字列はesc又はtextContent。
			箱・枠はgraph/draw.js のboxHtml・frameHtmlから外枠と状態印の組み立てを純粋な共通部品に切り出す。既存の属性と描画順を保ち、内容は各画面が渡す。app.cssとgraph.cssの状態色、左辺、角、影、枠、core/ui.js のstateMark（対応するstructureのScopeと全体のbyId、motion:true）を共有。工程表では16px高のバーに12pxの印。readyは青の再生と明暗の標準面、doingは緑の進捗環と薄緑、blockedは一時停止と斜線、unknownは疑問符と破線枠、doneはチェックと灰色。診断は小さな ! 。別画面の絶対配置や旧.gt-boxの上塗りを持ち込まない。
			"""
	}
	"D-02": {
		title: "枠とセルを一つの尺度で重ねる"
		satisfies: ["R-01","R-02","R-03","R-06","R-09","F-01"]
		text: """
			rows.js の prepare・visible・owners を維持。stage、子孫Issueだけから得たstart、番号で根・兄弟をソート（null末尾）。開閉前にstart・end・unknownを得る。親の枠の横は範囲内の子孫Scopeと自身の確定stageの最小〜最大。空のEpicも含める。未確定があれば右端の別列「未定」まで含め、確定0ならそこだけ。判明した作業範囲はIssueだけのstart〜end。未定は期間にも順番にも足さない。本人バーは全階層で自分のstageの1セル、なければ未定。Issueが1、Epicが2、Initiativeが3なら枠は1〜2と1〜3。旧作業帯・独立の◇・旧カードと余白を廃止。
			枠の上下は自分の行頭から最後の可視子孫行末（集約操作行を含む）まで。深さごとに左右を2px内側へ、下端も子のバーに触れない範囲でずらす。畳み・子なしは1行。Initiativeの上の青線と薄い地、Epicの細枠と面、終了面を共有する。先頭行には本人バーと、graph/draw.js のtallyとmarks.jsのsbarで全観測の配下の状態比を示す短い帯。幅が1列しかないときも帯をバー下端内の細線にし、印と重ねない。割合を工期として伸ばさない。
			scale の既定を48px、未定も1列とし、axis.interval とcenterで固定目盛りと列境界・バー・枠・前提帯・クリック位置を統一。尺度の注入を保つ。見出しと各行は境界込み22px。左と地は --ds-bg-2、表は .gx-view と同じ22px間隔の点（--ds-border-2 の28%）。親の地→子の地→網掛け→縦横の格子→バーと印→線・矢尻→固定見出しの順。格子は境界1px、--ds-border-2 を透明に22%混色した縦破線と横細線。枠の不透明な地より上に表全体で一度描く。枠・格子・線はクリックを横取りしない。
			"""
	}
	"D-03": {
		title: "位置と仕事の選択を排他的に扱う"
		satisfies: ["R-01","R-03","R-04","R-06","F-02"]
		text: """
			gantt.js の選択は none、row(scopeId)、column(columnKey)、cell(rowKey,columnKey) のいずれか一つ。data-row の安定キー、列は1始まりの番号又は未定。各行のtrackとaxisの累積端で論理セルを作り、実測track左端からのclientXを半開区間で引く。行×列のDOMを常設しなくてよい。開閉・印・他のボタンを先に処理し、本人バーと行名はrow、軸番号はcolumn、空き部分はcell。状態印はバーに含む。集約と区切りは開閉・説明専用でScopeにしない。外部と欠落の見出しは説明専用、空きセルでは位置を選べる。親枠の余白はその場所のセル。行とバーの連続選択も同じrowなら解除。
			見出しに選択属性、表内にdata属性で行・列キーを持つ半透明の帯を各最大1枚。行は全列、列は全行、交点は重ね、stickyの見出しにも同じ色を出す。rowだけが依存表示と詳細を持つ。Enter・Spaceはフォーカス中の見出し・バーでクリックと同じ。Escapeは開いた凡例・メニュー等を先に閉じ、通常時は選択を解除。画面・リポジトリ・範囲変更で破棄。同一範囲の描き直しでは同じキーが実際に見える場合だけ復元し、隠れた本人を親に読み替えない。版更新時は古い表示を外し再照合。開閉や再配置ではスクロールと焦点を保ち、選択点へ移動可能にする。
			views/gantt/data.js の照合と要求世代を維持。行選択ではgraph.jsのloadSelected同様に既存のcore/api.js のscopeを取得し、_shared/panel.js のcreateScopePanelと共有スタイルで右欄（狭幅は下）を表示。工程表固有の内訳も欄内に独立して置く。表を操作できる領域を残す。詳細欄を閉じるだけでは行を解除しない。schema・repository・revision・scope.idと番号、選択・要求・画面の世代、rangeが一致する詳細だけを採用。未着・不正・失敗時は表の確定情報と再試行手段を残し、旧詳細と大もとは出さない。詳細が取れなくてもD-04の依存は追える。終了時に監視・予約・購読を解除する。
			"""
	}
	"D-04": {
		title: "有効辺で前後をたどり、構造の図の強調を載せる"
		satisfies: ["R-03","R-04","R-05","R-06","R-09","F-01","F-02"]
		text: """
			selection.js の indexEdges を使い、当該範囲のgantt.edgesだけで、本人から入辺を逆向き、出辺を順向きに別々にたどる。方向ごとに訪問済みを持ち、既訪問への辺も採用して再帰を止める。途中で逆方向へ分岐しない。実辺の和集合を応答内の添字で重複排除し、本人に接する辺を直接、残りを間接とする。O(点＋辺)。親子の完了関係を依存にしない。自己辺は描画1本、本人の入出各1。どの祖先で畳まれても判定は実端で行う。
			構造の図と同じく選択の輪3pxと外の光8px、is-poff は無関係な箱・集約0.3、親の見出しと内訳0.35（子に乗算しない）。選択自身、祖先、配下、たどった実端とその可視先を薄めない。さらに同版の詳細があればgraph.js のpaint・loadSelected同様、upstream、downstream（終了時downstream_all）のdirect・indirectも関連表示し、root_waits.scope_idsの「◎大もと」を対応する行名の端に付ける。隠れた分は集約先に件数と実番号の内訳。札を他行にかぶせない。画面ごとの段と対象辺は別。構造の図の常時線・無関係線や、範囲外の関係を工程表の矢印に足さない。資料の親同士の例でも、経路外の祖先間の辺は本人の依存には数えず、親の行を選んで追う。
			焦点の集合はAPIのfocusを使う。directは実線枠、indirectは破線枠、左列にも区分、隠れた数とchildrenOfPrerequisitesの完了説明は別記。最初の確定前提〜本人に前提帯。本人又は全前提が未定なら長さを出さず、部分不明は判明分と記す。Z→X、XがPの子、P→YだけならYの前提はP・X・Z、依存線はP→Yだけ。
			実辺からvisible.ownersへ投影。次数・方向、両端の行と本人／隠れた端の別、位置、境界、継承、終了区分が同じものだけを束ねる。先行のstateがdone又は通常Issueのlifecycleがclosedなら終了。他は実線、不明は理由を添える。混在は終了と待ちに分け、合計も残す。束を開くと全from・to・declaredBy、境界6種の別、継承、方向、終了と本数が分かる。直接入出の計に間接を入れない。
			"""
	}
	"D-05": {
		title: "矢印の始点・終点と曲がりを固定する"
		satisfies: ["R-02","R-04","R-05","R-07","F-01"]
		text: """
			配置後に.gt-world原点で実測。Aを元のバー、Bを先のバーとし、A右辺内のyとB上下辺内のxを選ぶ。点列は (A.right,y) → (x,y) → (x,B.top 又は B.bottom)。x>A.right。下行なら上、上行なら下で受ける。角を避け、横・縦とも正の長さを残す。高さ16・行間22なら中心から隣行の入口まで14px。縦は矢尻7pxと余白1pxを超える長さにする。親は枠の外周でなく完了セルの本人バーを使う。確定した両端が開いていれば必ず表内の本人同士を結ぶ。
			隠れた相手は最寄りの可視先の行で元の段に短い代理バーを描き、本人バーと区別する。外部と欠落は未定に置く。代理と本人が衝突する、同じ行に集約される、循環や未定で右へ進めない場合は、該当する束に限り表に続く無目盛りの「順序未定・集約内の関係」欄に実番号付きの一対の代理バーを上下別行・先行を左に置く。行選択と同時に描き、内訳からその場所へ移動できる。自己辺も同番号の出側・受側に分ける。段・行数・選択対象を増やさず、代理の理由と所有先を示す。この欄は表のスクロール領域内に設け、代理の番号はバーの外。展開で通常の端に戻せる辺は必ず戻す。同じ辺を二重描画しない。ここも同じ経路検査を通す。
			同一バーへの入りは上下別にxを分散し、出はyを分散。可能なら矢尻の幅8px以上離す。経路の交差や共通区間は許す。中間のバーと交わる場合も曲がりを追加せず、線を前面に通す。混雑時は直接を前にし、内訳の各束のhover・focus・タップで対象経路と実端を最前面に単独強調し、ほかを薄める。各線を追え、解除で全束へ戻る。経路ごとの対応と矢尻を消さない。
			graph/draw.js のedgeClassへ選択ID・実ペア、実辺から作った直接集合と、たどった全端を含む関連集合、終了区分を渡す。外部は衝突しない番号キーを使う。graph/router.js のsvgから線と三角を描く純粋関数を共用。工程表は終端が右を向くよう点列を90度単位で回してpathDと三角に渡し、逆回転で配置する。R上限7、短い辺では縮める。構造側の探索・交差処理・svgMergedは不変。graph.cssの.gx-edges .e .lnと.ahを共用し、is-p1は--ds-accent、is-p2は--edge-p2、is-doneの破線を打ち消さない。各束に一意キーと実辺一覧を付け描画順とは独立に照合する。
			"""
	}
	"D-06": {
		title: "範囲の操作と凡例を共有する"
		satisfies: ["R-01","R-03","R-04","R-06","R-08","F-02"]
		text: """
			上の帯に開閉、観測時刻・古さ、Orcaの状況、範囲と「?」。graph/draw.js のrangesHtmlをそのまま使い、all／now／nextは層・時計・先への矢印、title、aria-label、aria-pressedと選択色を共用。appコンテナ640px以下はviewMenuHtml（mode:null）とgraph/view_menu.js のbindViewMenuで「表示」メニューとaria-checkedに切り替える。graph.cssのツールを旧汎用button指定から外す。空のときも切替を残す。共通の循環通知を二重に作らず、凡例と別に保つ。
			小さな「?」ボタン1個にaria-label「凡例」、aria-expanded、aria-controls。初期は閉、説明はhiddenか未生成で高さも焦点も取らない。クリック・Enter・Spaceで同じ一つの領域を開閉しEscapeで閉じてボタンに戻す。狭幅は内容をスクロール可能にする。ほかの入口、常設の.gt-legend、左下の別凡例は置かない。graph/draw.jsの状態の札・凡例から必要な見本を共有し、5状態とマージ待ち2区分、親枠・内訳、数字・入出・人、未定・診断、網掛け・選択・大もと、前提枠と帯、集約・代理、依存の方向・次数と終了、配置・稼働・指揮をまとめる。説明用で絞り込みはしない。線見本はD-05の色・幅・破線の4通りを使い、前提の破線枠と区別。見本は実データの依存線に数えない。
			"""
	}
	"D-07": {
		title: "印の展開と指揮を行高から独立させる"
		satisfies: ["R-01","R-02","R-03","R-05","R-07","R-09","F-03"]
		text: """
			gantt/agents.js のplacements、ctx.orca とcreateOrcaWatchを維持。全構造で照合し、自リポジトリの有効IDを一度だけ採用。workingだけ稼働。親直付け、非表示の配下、範囲外から寄せた分、Unscopedを区別。バー内の小さな丸（稼働は塗り、待機は白抜き、混在は両方、不明は ?）と、人数が分かる読み上げ・focus・hover・タップの小窓を組にする。畳んだ親でも「配置3体・1体稼働」等をその場で読める。置けない件数や長い名前をバー内に詰めない。
			個別展開では全員を共有paintOrcaMarksでバーに接する開閉式の領域に表示。表と同じ座標系でバーにひも付け、行本体は22pxに保つ。多数なら折り返し、直後に行とは別の領域を必要高だけ確保する。各配置の開閉を階層開閉と独立させ、全行展開と全印の展開も別操作にする。印操作で行選択しない。開閉時は枠の縦寸法と格子も再計測。
			gantt/commands.js・graph/command.js のcommandModelとcommand_view.jsの動き・減速・黄色を維持。閉じた集約先はバー上辺中央、同じ集約先に潰れた線は省略。展開先は各印をmarkIds順で実測し各印の上辺中央を使う。折り返した印も個々の矩形をノードとして渡し、共通の箱上辺に投影しない。同一配置内でも親子の線が復元される。印失敗時は集約先と警告に戻す。切断時はcommandSummaryの前回分だけを明記し最終正常観測から300000msで消す。現在の人数に流用しない。通知で段を再取得しない。requestAnimationFrameで印・寸法・両種の線の順に更新し、ResizeObserverで幅・配置変化も拾う。変化なしの再描画ループを避ける。
			"""
	}
	"D-08": {
		title: "配布物の実画面を測り、写しを再現できるようにする"
		satisfies: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","R-08","R-09","F-01","F-02","F-03"]
		text: """
			tests/browser/README.md の iss-00759 の手順。基点・候補で別々にリポジトリ直下から実行し、未使用の出力先を使う。Chrome起動は初回からsandbox外の専用一時プロファイル、--disable-features=MacAppCodeSignClone、終了はCDP Browser.close。通常のpytestはChromeを起動しない。

			~~~sh
			d="$(mktemp -d "$PWD/.workbench/gantt.XXXXXX")"
			uv build --wheel --out-dir "$d/dist"
			uv venv --python 3.11 "$d/env"
			uv pip install --python "$d/env/bin/python" "$d"/dist/*.whl pytest playwright
			"$d/env/bin/python" -m tests.browser.gantt "$d"
			~~~

			site-packages の非 editable と候補の Dashboard 資産を照合する。固定時計、隔離 HOME・一時登録簿、人工 StructureFacts と snapshot、loopback の空きポートの DashboardServer と Marks だけを使う。実案件・常駐47800・launchd・GitHub・実 Orca は使わない。意図した失敗注入以外のHTTP の失敗とページ例外は0。各シナリオで期待した範囲・行・印・線の反映と描画フレームを待つ。旧 DOM の一致を成功にしない。
			tests/browser/gantt.py・gantt.mjs に同じ混雑例、実入力、比較値と撮影を常設する。D-03の行・列キー、D-05の束・実端をDOMから読めるようにする。PNGと対応するJSONに対象SHA、人工データ名、範囲、テーマ、開閉、選択、倍率、スクロール位置、集計と全違反を記録。試験の実行だけで通常と密集、選択4種、凡例開閉、枠内の格子、537件の写しを再生成できるようにする。
			"""
	}
}
compatibility: "既存のルート、GET、structureの通知とOrcaの購読、構造の図・横断・時間の軸・閲覧記録を保つ。wheelのassets/dashboardだけに配布し、消費側の静的導入と版は変えない。"

// 統括の別依頼用。上の試験はこの作業場所を必要としない。
reshoot: """
			元は main checkout の .workbench/coordinate/gantt-preview/。札は14枚と記すが、2026-12-16 の shots/ は13ファイル。実体と gantt-preview.html の参照を照合する。以前の wheel と環境は流用しない。元を読み取り専用とし、候補のルートから D-08 の新しい環境で次を行う。p の深さは shoot.py の HERE.parents[3] が候補ルートになるよう固定する。p が既存なら新しい末尾名にする。

			~~~sh
			old=/Volumes/990p2t/workspace/company-os/tools/spec-dock/.workbench/coordinate/gantt-preview
			p="$PWD/.workbench/coordinate/gantt-preview-776"
			mkdir -p "$p/.work" "$p/shots"
			cp "$old/.work/serve.py" "$old/.work/shoot.py" "$old/.work/steps.py" "$old/.work/extra.py" "$p/.work/"
			"$d/env/bin/python" "$p/.work/serve.py" "$p/.work/port.txt"
			~~~

			serve.py はフォアグラウンドのまま port.txt の生成と site-packages を確認する。別端末で同じルート、同じ d・p の絶対パスを設定し、作業コピーの旧セレクタを新しい行見出し・範囲メニュー・印開閉・実端と次数属性に合わせる。extra.py の欠落行は data-row=outside-999。D-08 と同じ Chrome 条件で次を順に実行する。

			~~~sh
			"$d/env/bin/python" "$p/.work/shoot.py" "$p/.work/steps.py"
			"$d/env/bin/python" "$p/.work/shoot.py" "$p/.work/extra.py"
			~~~

			失敗時も最後に serve.py の端末で Ctrl-C、両サーバ停止と port.txt 消去を確認。shoot.py の errors、.work/log.json、extra.json と PNG を照合する。showcase は serve.py の人工18件。倍率1.5で3範囲全展開、#60 と #4、colors の配置開閉、cycle の両画面、r の初期・全展開選択・広幅、390×844 暗色を同じ順で撮る。#60 では新たに #59→#58 が終了の細い破線。#4 は入力の例にならないため、D-08 の両側を持つ親の写し、T-04〜06の通常と密集・選択4種、T-09の凡例、T-10の密度比較も添える。撮影スクリプトは補助資料で、必須試験はこの外部作業場所に依存させない。
			"""
