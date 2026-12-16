package spec

goal: "左列と22pxの枠、選択と矢印、隠せる凡例を同じ配布画面で確認し、実測・写しと再現手順を渡す。"
phase_a_base: "94c0b90b3cfea883533daebcb836e7beb2581bbe"
method: "sdd。選択、描画、印と指揮が同じ行・列・実端を使う。一つのIssueで試験を積み上げ、実装担当1人が順に統合する。"
steps: {
	"S-01": {title: "mainを取り込み比較元を固定する", status: "todo", session: "impl", realizes: ["R-06","R-09"], text: "Phase Bの最初にmain（確認時708f15795bd7445365ca94444cdcbc71feb11eaa、iss-00766を含む）を取り込む。取込前後のSHAと差分を記録。工程表・共用画面・試験の前提が変われば統括に戻す。取込直後のclean SHAとwheelを保存。D-08、T-01・10の基点の写し、実測、DOMを採る。追加の観測は同じ人工入力と基点wheelに対し試験側だけで行い、T-10の全展開直後に6体の印と指揮5組を確認。基点の製品DOM・CSS・開閉状態を試験用に改変しない。", command: "git diff --name-status 94c0b90b3..HEAD と D-08"}
	"S-02": {title: "範囲と凡例、共有部品を確立する", status: "todo", after: ["S-01"], session: "impl", realizes: ["R-01","R-04","R-06","R-08","F-02"], text: "D-01・05・06。箱・枠・線・選択の部品を共用可能にし、既存画面の不変、範囲操作、凡例開閉を先に確認。T-01・07・09。", command: "uv run pytest tests/unit/presentation -k dashboard と D-08の該当画面"}
	"S-03": {title: "固定列・入れ子の格子とOrcaの端をそろえる", status: "todo", after: ["S-02"], session: "impl", realizes: ["R-01","R-02","R-06","R-07","R-09","F-01","F-03"], text: "D-01・02・07。階層と段を保ち、行を固定高にして印の個別展開を分離。現行の直接線も新しい本人バーへ接続。T-01〜03・08・10のレイアウトと印を確認。", command: "uv run pytest tests/unit/presentation -k dashboard と D-08の該当画面"}
	"S-04": {title: "位置と行の選択、同版の詳細を結ぶ", status: "todo", after: ["S-03"], session: "impl", realizes: ["R-01","R-02","R-03","R-04","R-06","R-08","F-02"], text: "D-03・04・06。網掛けの置換、前提帯、強調と大もと、詳細の寿命と選択消失をT-03・04・07・09で検証。", command: "uv run pytest tests/unit/presentation tests/integration -k dashboard と D-08の該当画面"}
	"S-05": {title: "前後の全実辺を右から上下へ結ぶ", status: "todo", after: ["S-04"], session: "impl", realizes: ["R-02","R-03","R-04","R-05","R-07","R-09","F-01","F-02","F-03"], text: "D-04・05・07。実辺の探索、束、例外の端、共通描画と重なり時の追跡を順に統合。T-04〜08・10。", command: "uv run pytest tests/unit/presentation tests/integration -k dashboard と D-08の該当画面"}
	"S-06": {title: "配布物で前後を比較し再現手順を渡す", status: "todo", after: ["S-05"], session: "impl", realizes: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","R-08","R-09","F-01","F-02","F-03"], text: "D-01〜08、T-01〜10。負の対照、全試験・実測と写しを確定。tests/browser/README.md と design.cue の reshoot に対応する現行セレクタ・操作を引き継ぐ。本人向け公開資料の再制作は含めない。", command: "make lint、uv run pytest、D-08の全手順"}
}
tests: {
	"T-01": {title: "共有部品と構造側の不変", verifies: ["R-01","R-04","R-06"], text: "両画面の呼び出しと同一CSS規則を照合。構造の図の既存golden・JS・横断の試験を維持。明暗で5状態、親の単体・入れ子、選択・解除・開閉、終了と待ち、範囲操作を基点と比較。動きの時点を固定し、文字・位置・状態印・色・影・矢尻・線種を実DOMとPNGで照合。工程表直リンク単独でも共通スタイルが効き、案Aの塗り分けと状態印がそろう。"}
	"T-02": {title: "枠・格子・尺度", verifies: ["R-01","R-02","R-06","F-01"], text: "band_observation、複数段・空のEpic・範囲外・部分不明・閉じ待ち・同点の兄弟を展開と畳みで検査。48pxと48/72px交互でセル両端と軸、本人バー中心と目盛り、前提帯両端は差1 CSS px未満。全行22px、親枠の上下左右、内訳、旧帯・◇と『段n』の消失を確認。明暗の選択前後に枠外・親内・二重枠内で線幅、色と透明度、重ね順をgetComputedStyleで検査。障害物のない縦横各2境界で点を避けたPNG断面の画素と隣の地の差を確認。格子を地の裏に回すと失敗。"}
	"T-03": {title: "文字・診断・開閉", verifies: ["R-01","R-02","R-03","R-06","F-01"], text: "長い題名、入出0と多桁、人のタスク、閉じ待ち、4区分、#999・診断なし・複数・未知・HTML断片を含む人工例。固定列を広狭にし横スクロール。番号、矢印と数のまとまり、全文・理由・内訳・原コードと区切り、小窓・詳細へのアクセス、非実行を検査。開閉後も行と軸を追える。"}
	"T-04": {title: "クリックごとの行と列を実測", verifies: ["R-02","R-03","R-04","R-05","R-08","F-02"], text: "T-06の通常例で非先頭の行rと列cを使う。Playwrightの実クリックで行名→({r},空,r)、見出し→(空,{c},なし)、空きセル→({r},{c},なし)、バー→({r},空,r)。順に網掛け行集合・列集合・選択番号。見出しと帯のDOM数、キー、色、矩形を独立実測した全セル位置と突合。交点、四隅、同一行別列と別行同列、無関係セルの画素と矢印・詳細有無を各写しで照合。親・子、枠内外、スクロール・幅変更後、再選択、別行置換、Enter・Space、Escape、開閉と印、凡例、隠れた選択、範囲変更も確認。"}
	"T-05": {title: "全辺の集合と前提を独立に検算", verifies: ["R-03","R-04","R-05","R-06","R-09","F-01"], text: "各階層の入出各3段の鎖、片側・両側0、合流・近道・継承・境界・外部・同じ集約先・自己辺・相互依存とD-04の完了説明を確認。A→B,C、B,C→D、D→EならD選択は直接3辺・間接2辺、前提直接2件・間接1件。A→Dを足すと直接4辺、前提直接3件・間接0。large_observationの全体537件985辺（宣言626）、いま513件931辺、これから420件643辺の全1470選択で、Nodeで応答の辺を反復走査して両方向別に到達を求め、描画対象の束を実辺へ戻し多重集合で完全一致を確認。本人入出・6境界・宣言元とfocusの各集合も検算。"}
	"T-06": {title: "通常と密集の全矢印を数える", verifies: ["R-02","R-03","R-04","R-05","R-07","F-01"], text: """
		一つの固定snapshotに同一Epic内の7件の鎖と、別枝の独立4件→中央1件→後続4件を置く。先行に完了と未完を混ぜる。全体・全展開・列48pxを保ち、鎖中央（入1出1、前後各3本）と密集中央（入4出4、隣列）を順に選び同倍率で撮影。上下両向きは別Epic間の交差例でも確認。各階層の鎖、折り畳み、通知、異尺度、未定、循環、代理の例とT-10の各選択にも以下を適用。
		実DOMの全依存SVGを列挙。T-05の期待辺との過不足、束数、線と三角の個数、右出口数、上・下入口数、曲がり別本数、違反の実番号を記録。getScreenCTMで全経路と三角の頂点を画面座標へ変換し、独立に測ったバーの外周と突合（誤差1 CSS px未満、角を除く）。水平右進、縦終端、矢尻先端と向き、直線と丸めを含む接線方向の変化を調べ、連続した単調な90度の弧は1回。右出口＝上＋下入口＝全矢印数、折れ2以上・逆走・不正座標・欠落0。非空例で0本は不合格。各束の強調時にも線と矢尻が見えることを写しで検査。直接・間接×終了・待ちでcomputed stroke、幅、dasharray、fillを構造側と照合し、光・無関係の濃度と大もとも比べる。左入口・余分な折れ・三角欠落・線種反転の各改変で失敗する。
		"""}
	"T-07": {title: "範囲と通知の回帰", verifies: ["R-01","R-03","R-04","R-06","F-01","F-02"], text: "既存GET・実HTTP・in_progressの真偽とunknown正数の検査を維持。R-06の例で印・説明・押下状態、狭幅表示メニュー、初期と空・集約、再選択、タブ・履歴、埋め込み有無。cycle・pair・hidden・訂正・別リポジトリで共通通知を照合。表と詳細の遅着・失敗再試行・別版・不正・破棄で旧表示なし。詳細取得失敗でも依存と前提を維持。"}
	"T-08": {title: "配置と指揮の回帰", verifies: ["R-01","R-02","R-03","R-05","R-07","F-03"], text: "R-07の人数、親直付け、範囲外、Unscoped、同番号の別リポジトリ、動きの抑制、印失敗、仮時計で299999/300000msと復帰。実画面で6体5組、畳みと個別展開、同じ枠、7印への折り返しと復帰、選択解除、通知で人数・行高と両種の線の全端点を再検査。各印の実矩形を基準に折り返し後の印にも指揮が届く。"}
	"T-09": {title: "凡例の見える場所を一つにする", verifies: ["R-03","R-04","R-08"], text: "初期・選択中・空で上の帯の凡例ボタンは1個、表示は ? だけ、aria-expanded=false、可視の状態札群・説明領域0、隠した内容へのTab移動なし。実クリックとキーでtrue、可視領域1、その同じ内部にD-06全項目と線見本4通り、外部の重複0。再押下とEscapeで閉じ、焦点と行選択を確認。明暗と390・1440pxで初期・開・閉のDOMとPNGを残す。"}
	"T-10": {title: "同じ537件の密度と反応を測る", verifies: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","R-09","F-02","F-03"], text: """
		基点と候補でwindow.measureGanttの初期、全体へ、展開、連続選択・置換・解除、縦横末尾、通知中の連続入力・復帰、畳み、いま→これから→全体、通知を挟む切替と再展開を測る。同一機材・Chrome・明1440×900・倍率1・キャッシュ無効・6体5組。初期は遷移開始、操作は入力から期待した最新の行・印・線がそろった次のrequestAnimationFrameまで。初期と再取得を待ち旧DOMを採らない。詳細完了時間も別記。各3回以上の個別ms、中央値・最大、50ms超のフレーム間隔の数と最長、操作感、欠落・取りこぼし・最終状態、SHA・wheelハッシュ・機材・OS・各版・通知順を記録。悪化は原因を調べ、操作不良は修正し同条件で再測定。
		密度は全体の全537番号が各1行、左上、選択なし。詳細・凡例を操作せず、基点は常設凡例あり、候補は ? のみ。次の2条件を混ぜず、それぞれで前後の実測と写しを残す。①同じ操作。初期から全体へ切り替え全展開を1回押し、反映を待つ。基点は親子共通のopenで6体の個別印も開く。候補は階層だけ開き、6体はバー内の小アイコンで個別展開なし。各々の配置6体と指揮5組を確認。②同じ個別印。基点は①と同じ。候補はさらに#4・22・58・59・218・219の各バーで個別表示を開いたままにし、両版で全537件・個別印6体・指揮5組を確認。候補の印の領域は全高に含める。展開時間は①を比較し、②へ進む追加操作の時間は別記。表のclient領域から固定見出し等の被覆を除き、上下端が完全に入る.gt-row数とそのうちScope数、左右端が入る番号列数を実測。集約操作行は別記。scrollHeight・scrollWidthと行数×22、軸・補助領域の内訳も比較。①②とも基点実測より完全行・列が多く縦横が短いこと、候補の行高22・既定列48を必須とする。見本の5→33行、6→23列、65,854→約13,024pxとの差は理由を記す。
		"""}
}
verification: """
	Phase BはS-01の取込・基準測定後、変更ごとにtddのRed→Green、既存動作には負の対照。各手順で変更パス、失敗と成功・終了値、観測、残作業と手順別コミットを記録。status更新とspec-dock scope check iss-00776。仕様変更は統括へ。Nodeはtests/js/dashboard_gantt.mjsをtests/unit/presentation/test_dashboard_gantt_view.py経由で確認。旧DOM・直接だけの総数・混在1束・全展開と個別印展開の連動の期待は新契約へ移し、実辺と人数、端点検査を残す。実画面はD-08の明暗×1440・390px、通常・埋め込み。候補別の.workbenchにPNG・計算値・ログを保存する。
	"""
rollback: "工程表と共有化を一緒にS-01直後の表示へ戻し、両画面の既存試験を確認。データ修復不要。"
exit: "Phase Aはscope checkと仕様審査の合格記録で終了。実装は全Tと最終品質ゲート、PRのCIを統括が照合してマージ。版更新・公開・導入は扱わない。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "Orca 統括が ctx_cb62584ea4fc で起動した値"}
		impl: {task: "Phase B S-01〜06", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "policy.md §2 のロジック中心の例外。外観は本人の選択と既存部品に固定。主作業は区間、依存集合、座標変換と試験で、合否担当と別会社。"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "実装と同じ座標・到達集合の検証と回復が必要。実装担当とは別セッション。"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "依頼指定の仕様追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終の合否。依頼指定、実装と別会社", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "共通部品と既存画面の互換性を追加確認", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "仕様と最終の各回に並行する追加担当。Gemini 4 Neon", provider: "google", backend: "gemini-web", model: "neon", effort: "指定なし"}
	}
}

// 関門
gates: {
	checkpoints: "なし。途中のコード審査は置かず、双方で共有部品を呼び出す完成状態で一括審査する。"
	scope: "S-01で確定した取込後の基点から S-06 完了候補までの全差分。仕様は最大2回、残る P0/P1 を統括に返す。通過する回で review-run 主審合格と追加の全 P0/P1 の修正又は証拠付き反論が必要。最終は同じ clean SHA で全試験 exit 0、実画面証跡を照合。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest","d=\"$(mktemp -d \"$PWD/.workbench/gantt.XXXXXX\")\" && uv build --wheel --out-dir \"$d/dist\" && uv venv --python 3.11 \"$d/env\" && uv pip install --python \"$d/env/bin/python\" \"$d\"/dist/*.whl pytest playwright && \"$d/env/bin/python\" -m tests.browser.gantt \"$d\""]
	browser: "通常の pytest と別に D-08 の新規 wheel、隔離導入、実 Chrome の全手順を同じ SHA で必須とする。起動権限と一時環境を要するため独立実行し、終了値・ログ・画像と T-09・10 の比較を最終判定に含める。"
	record_paths: []
	records: "正本 report.md は自動保存。Git の記録専用変更なし。"
	second_opinion: "review-run"
	route: "仕様・最終とも主審と通常追加を同一対象で並行。別枠の Gemini は review-execution.md §1 に従い毎回 --provider google --backend gemini-web --model neon、effort・billing 指定なし。予約、診断、preview で canonical_head・git_blob・SHA-256・全コピーと入力を確認後 approve-input、復旧は recover のみ。同一 clone の canonical の要件・設計・計画は実体パスと SHA-256 で渡し、説明・記録・議論は送らず除外範囲を記録。未取得理由を残し他の審査で進める。ChatGPT・Oracle・Deep Research は使わない。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_cb62584ea4fc、当リポジトリの AGENTS.md）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。最終品質ゲートと PR の CI 合格を確認した統括だけがマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission

