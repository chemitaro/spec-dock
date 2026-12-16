package spec

current: """
	基点 d33e3df9a。runtime/domain/gantt.py の build_gantt は依存辺と子→親の完了辺を _stages に渡し、両方で1を足す。summary.maxStage にも子 Epic の段が入る。iss-00776 後の views/gantt/rows.js は親の stage も最大列と枠の範囲に含め、そこに .gt-box.gt-end を置く。独立の .gt-diamond は既に0。印の非表示だけでは列が残る。完了辺を API から除くと親を待つ後続の順序を壊す。
	"""
design: {
	"D-01": {
		title: "工程表の表示列だけを詰める"
		satisfies: ["R-01","R-04","F-01","F-02"]
		text: """
			src/spec_dock/assets/dashboard/views/gantt/rows.js の prepare で範囲別の parent の森を作り、開閉前に以下を一度計算。元の stage と子孫 Issue の作業開始段による並べ替え（完了点→開始→番号）はそのまま。
			1. この範囲で子のない Scope を末端とする。Issue、未詳細の親、子が全員範囲外の親、未所属の木の末端を含む。末端の確定 stage の異なる値を昇順で1から振り、表示列 col とする。例 [1,3,3,5]→[1,2,2,3]。未定は番号なしで末尾の専用欄（常に1欄）。通常 Issue・欠落もそこに置く。空応答は従来の「対象なし」。
			2. 下から各親に子の表示区間の最小左端と最大右端を渡す。未定の末端があれば右端は未定欄、全て未定ならそこだけ。子なしは自分の1列。親の col は右端。各親の1行の .gt-box.gt-end をここに移す。状態印・診断・Orca・操作・指揮の接点を残し、独立した完了点は作らない。親自身だけの stage が null でも子が全て確定なら子の右端に状態を示し、親の完了は未定と明示。枠は axis.interval に深さ×2pxの左右の内寄せ、縦は既存 sizeFrames のまま。開閉と集約は visible で行だけを変える。
			3. chart.max は番号列数、axis は未定込み。目盛り・格子・data-stage（未定欄は空）・data-interval・セル・印のトレイ・選択と網掛け・選択へ戻る操作は全て表示列基準。旧段は別に保持。行情報には表示列、子孫 Issue の作業範囲（表示列の判明分、未定件数）、元の計算段（親は完了位置、null は未定）を別名で示す。状態・理由・開始可否は元の観測に従う。
			4. selection.js の前提帯は確定した直接・間接前提の最左表示列から本人列まで。計算段が未定なら確定扱いせず、本人未定又は確定前提なしなら帯なし。実辺と宣言元、入出、束の区別は維持し、隠れた実端の代理位置・本人との衝突・左右順は col で判定。同一集約先・本人と代理の衝突・順序逆転や同列は従来の欄外の左右一対へ。隠れた端があるだけなら最寄りの可視行の元の表示列で代理を使う。親と最終子の同列化で衝突が増えるが、変わるのは接点だけ。endpoints は衝突した束ごとに .gt-exceptions 内の .gt-pair に実番号と所有先を付け、先行を左上、後続を右下に置く。両者を含む全経路を共通の drawRoutes に渡し、同じSVG層で次数・終了区分・矢尻を保つ。内訳からの追跡と移動も同じ。展開で衝突が消えたら代理対を除き実端へ描き直す。実辺が確定なら親の前提は子孫へ継承され、親を待つ後続は全末端より後なので左右順は保たれる。非表示の端を親の辺に変えない。更新後の列選択は同じ表示番号があれば維持、消えれば解除。未定は独立キー。範囲変更で選択解除。
			"""
	}
	"D-02": {
		title: "親の状態と中の濃淡を分ける"
		satisfies: ["R-02","R-04"]
		text: """
			graph/draw.js の frameShell・boxShell・scopeMark を既存どおり使う。構造の図の枠自体は中立色なので、比較元は同じ Scope の .st-ico。app.css の data-st が解決する var(--st) を gantt.css の .gx.gt-scroll .gt-frame の四辺に適用。Initiative は太い上辺で区別。バーには構造の図の再生・作業中の輪・一時停止と左斜線・疑問符と破線・チェックを保つ。選択は外側の光と輪。共用 CSS・構造の図は変更しない。
			visible で done 祖先の有無を集約行にも伝え、未選択の内側のバーを見本同様 opacity .45 にする。入れ子でも1回。枠線・格子・左列・矢印をまとめて薄めない。選択中は既存の強調・無関係の減光を優先し解除で戻す。自動折り畳みは加えない。
			"""
	}
	"D-03": {
		title: "左列の分数に輪と札を添える"
		satisfies: ["R-03","R-04","F-02"]
		text: """
			rowHtml の親の分数を専用の一組に置換。summary.counts の completed を4区分の和で割り、直径13pxのSVGの背景円にその割合の弧を描く。分母0は比0。輪は装飾、数字と closing の札を文字で同じ行名に含め、読み上げでも分かるようにする。empty と範囲外、4区分の実数は既存の行情報に残す。表の tally・sbar は外す。親自身の doing の状態印は共通部品のまま。
			狭幅で消える既存の small 規則から独立させる。開閉・番号と進捗を確保し、題名は省略、幅不足時は補助情報（入出・人・注記）の全文をフォーカス・行情報で読めるようにする。必要なら固定列の最小幅を内容に合わせ、表に少なくとも1列を残す。22pxのまま。gantt.js の legend の青固定・内訳帯の説明を、状態色・上辺・薄さ・計算段と表示列の違い・輪の分母・札に替え、既存の「?」に収める。
			"""
	}
	"D-04": {
		title: "第5版用の写しを配布試験から再生成する"
		satisfies: ["R-01","R-02","R-03","R-04","F-01","F-02"]
		text: """
			tests/browser/README.md に従い各 clean SHA のルートで別々に実行。Git管理外の .workbench を確認し、Chrome 起動は初回からサンドボックス外。専用一時プロファイル、--disable-features=MacAppCodeSignClone、CDP Browser.close。
			~~~sh
			d="$(mktemp -d "$PWD/.workbench/gantt.XXXXXX")"
			uv build --wheel --out-dir "$d/dist"
			uv venv --python 3.11 "$d/env"
			uv pip install --python "$d/env/bin/python" "$d"/dist/*.whl pytest playwright
			"$d/env/bin/python" -m tests.browser.gantt "$d"
			~~~
			非editableのJS/CSS全数照合、隔離HOME・固定時計・人工登録・模擬印・loopback空きポート。実データ・47800・launchd・実Orca・GitHubは使わない。候補の tests/browser/gantt.py の exercise に人工 progress 例を追加し、/r/github.com/o/progress/gantt で全体→全展開。通常・完了・閉じ待ちの両階層が入る位置へスクロールし、行・印・線の反映と描画フレームを待ち capture で progress-幅-テーマ.png と .state.json を出す。明暗、1440/390×900。対応する構造の図と、既存 selection-*、legend-*、crowd-*、density、individual も保存。run.json・計算色・矩形・件数とログを添え、手順をREADMEに反映。別担当はこの候補で再実行し、最新の写しだけを gantt-layout-v5.html に使い旧版はリンクで残す（第19回）。
			"""
	}
}
compatibility: "API の入力・応答・段・依存・focus、構造の図の尺度、保存と購読は不変。新しい列番号は工程表内に限る。"
