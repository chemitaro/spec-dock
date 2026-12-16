package spec

goal: "第13回の4点を一つの配布画面で確認し、既存の工程表と構造の図の回帰証跡を渡す。"
phase_a_base: "94c0b90b3cfea883533daebcb836e7beb2581bbe"
method: "sdd。既存の API、計算、人工例、実画面の写しで方式を決められる。箱・端点・印を同じ座標で統合し、既存の実ブラウザ試験で確かめるため一人が順に担当する。分割なし。"
steps: {
	"S-01": {title: "共有部品で構造の図の表示を保つ", status: "todo", session: "impl", realizes: ["R-03","R-07"], text: "D-01・04・06、T-01・09。先に基点の PNG・DOM と実測を保存。箱と矢印の描画を共有できる形に切り出し、同一入力で構造の図の出力・操作が変わらない。", command: "uv run pytest tests/unit/presentation -k graph と D-06 の実ブラウザ試験"}
	"S-02": {title: "横長の親に作業・完了と配置を収める", status: "todo", after: ["S-01"], session: "impl", realizes: ["R-01","R-03","R-04","R-05","R-06","F-01","F-03"], text: "D-01・02・05、T-01〜03・07。全階層で共有箱を使い、既存の選択端・指揮端も新しい箱に追従する。旧◇用の試験を完了列の照合に移す。", command: "uv run pytest tests/unit/presentation -k dashboard と D-06 の該当画面"}
	"S-03": {title: "前後の実辺を次数別に描く", status: "todo", after: ["S-02"], session: "impl", realizes: ["R-01","R-02","R-03","R-05","R-06","R-07","F-01","F-02"], text: "D-03〜05、T-04〜06・08。選択集合と折り畳みの照合、共有矢印の向きと実線・点線を順に検証。全件の直接本数と前提の一致、表示の解除までを通す。", command: "uv run pytest tests/unit/presentation tests/integration -k dashboard と D-06 の該当画面"}
	"S-04": {title: "配布物で比較画像と操作の実測を確定する", status: "todo", after: ["S-03"], session: "impl", realizes: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","F-01","F-02","F-03"], text: "D-01〜06、T-01〜09。基点と候補の写しと DOM を比較し、全ての実画面・負の対照、操作と異常復帰の結果を記録する。D-07 の再撮影手順を現行セレクタと突き合わせ、統括に渡す。", command: "make lint、uv run pytest、D-06 の全手順"}
}
tests: {
	"T-01": {title: "共用と構造側の不変", verifies: ["R-03"], text: "両画面の呼び出し先と同一 CSS 規則をソースで確認。graph の golden・JS・横断の既存試験を維持。明暗で5状態、親の単体・入れ子、選択・解除・開閉・矢尻と終了/待ちの線を基点と比較。位置・文字・状態印・背景・左辺と疑似要素・枠・角・影・線色と太さ・破線値を DOM と PNG で照合。動きは同じ時点に固定。"}
	"T-02": {title: "段と親の幅", verifies: ["R-01","R-03","R-05","F-01"], text: "band_observation の1→2→3の階層、複数段の Issue、完了段の離れた親、空・範囲外・未確定・判明分、閉じ待ち、未所属、同点の兄弟を開閉。箱の個数・内部情報・作業末段・完了列・並びを照合し、旧要素がない。182px と170/260px 交互でセル両端と目盛り、完了ラベルと Issue の中心、前提帯の両端は差1 CSS px未満。"}
	"T-03": {title: "文字と診断が衝突しない", verifies: ["R-04","R-05","F-01"], text: "左右を入れ替えた長い境界内訳と0件、複数桁、長い題名を390px・1440pxで表示。方向と数の文字範囲が同一行で固定列内。#999・診断なし・複数・未知・循環のコードと原因番号、補足と区切り、HTML 断片の無害化を確認する。"}
	"T-04": {title: "選択両側の実辺と前提", verifies: ["R-02","R-03","R-05","F-01"], text: "各階層で入出各3段の鎖と枝、片側・双方0、継承、外部、合流、近道、親子の完了説明、相互依存と自己辺を人工例で検査。A→B,C、B,C→D、D→E で D 選択は直接3辺・間接2辺、前提直接2件・間接1件。A→D 追加で直接4辺、A→B,C は点線のまま、前提直接3件・間接0。親に依存しても説明だけの子を線にしない。"}
	"T-05": {title: "実際に見える矢尻と線種", verifies: ["R-01","R-02","R-03","R-06","F-01"], text: "D-06 の実 Chrome で各階層の鎖をクリック・Enter・Spaceで選択。入出各1次・2次・3次の全ペアを同時に照合。終了と待ちの両方で computed stroke、width、dasharray、linecap と矢尻の塗りを検査。SVG の始点と三角の先端を getScreenCTM で変換し、独立に測った発着端との差1 CSS px未満、最終線分と矢尻の向きが一致。親の横断・逆方向・同段・隠れた端・同じ集約内・複数束で枠の貫通や重なりによる消失がなく、スクロールで追えることを PNG でも確認する。"}
	"T-06": {title: "範囲と通知の回帰", verifies: ["R-02","R-05","F-01","F-02"], text: "既存の GET・実 HTTP・真偽値と unknown 件数を維持。3範囲、空、集約、埋め込み有無、cycle・pair・hidden、訂正と別リポジトリで共通通知を実画面で照合。遅着・形式不正・版違い・失敗再試行・破棄と再選択・Escape・隠す開閉・選択残存時の再配置で旧線を残さない。"}
	"T-07": {title: "配置と指揮の回帰", verifies: ["R-01","R-02","R-06","F-03"], text: "R-06 の人数、親直付け、Unscoped、別リポジトリ、同じ枠、動きの抑制、印失敗、仮時計で299999/300000msの切断境界と復帰。実画面でも6体5組、畳み・展開、選択解除、7印への折り返しと復帰で人数と指揮・依存の全端点を再検査。"}
	"T-08": {title: "全1470選択と折り畳み", verifies: ["R-02","R-05","R-07"], text: "tests/support/dashboard_gantt.py の large_observation。全体537件985辺（宣言626＋継承359）、いま513件931辺、これから420件643辺。Node で各 Scope を選び、応答の辺から独立に反復して求めた両方向の到達辺と、束の全実辺を次数別に比較。本人の直接入出、6境界、宣言元、focus 各集合も別に検算。畳み・展開で実端に戻る。"}
	"T-09": {title: "537件を反復操作する", verifies: ["R-02","R-05","R-06","R-07","F-02","F-03"], text: "基点と候補の wheel で同じ人工入力の window.measureGantt を使う。初期、全体へ、展開、連続選択・置換・解除、縦横スクロール、通知中の連続入力・復帰、折り畳み、いま→これから→全体、通知を挟む連続切替と再展開を実測。表示された全行と最終選択の全端、縦横の最後の到達、欠落なしを確認する。"}
}
verification: """
	Phase B は各手順で tdd の Red→Green、既存動作には負の対照、整理後の再検査と make lint。変更パス、失敗と成功・終了値、観測、残作業と手順別コミットを記録。status 更新と spec-dock scope check iss-00776。仕様変更は統括へ戻す。Node は tests/unit/presentation/test_dashboard_gantt_view.py 経由。実画面は tests/browser/README.md の手順を D-06 と同期し、明暗×1440・390px、通常・埋め込みを確認。新しい人工例をリポジトリ内で再現可能にし、PNG・DOM 値とログは候補別の .workbench に保存。片側の矢尻消去や線種反転で検査が落ちることを確かめる。
	T-09 は明1440×900、キャッシュ無効、6体5組、同一機材・ブラウザ・模擬通知条件。初期は遷移開始、操作は入力時から期待状態の次の requestAnimationFrame まで。performance.now で各3回以上の個別値、中央値・最大値、50ms超のフレーム数・最長、全展開の scrollHeight・scrollWidth、読みやすさと引っ掛かりを基点と並べる。50ms は観測用。候補 SHA、wheel の SHA-256、機材・OS・各版・操作順・通知条件を記す。悪化の原因を確認し、操作不能・取りこぼし・表示不一致は修正後同条件で再測定する。
	"""
rollback: "工程表の描画と共有化を一緒に基点の表示へ戻し、構造の図と工程表の既存試験を再確認。データの修復は不要。"
exit: "Phase A は scope check と仕様審査の合格記録で終了。実装は全 T と最終品質ゲート、PR の CI を統括が照合してマージ。比較資料の再作成を別途依頼し、公開・導入の判断を統括へ渡す。導入前に本人承認を得る。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "Orca 統括が ctx_07d2457a83a9 で起動した値"}
		impl: {task: "Phase B S-01〜04", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "policy.md §2 と iss-00759 の同じ画面の実績。外観は共通部品に固定し、座標・経路・CSS を試験で検証可能。指定の合否担当 Opus と別会社。"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "実装と同じ検証基準の別担当。外部審査の起動は権限指定に従い統括側。"}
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
	scope: "phase_a_base から S-04 完了候補までの全差分。仕様は最大2回、残る P0/P1 を統括に返す。各回の review-run 主審合格と追加の全 P0/P1 の修正又は証拠付き反論が必要。最終は同じ clean SHA で全試験 exit 0、実画面証跡を照合。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest","d=\"$(mktemp -d \"$PWD/.workbench/gantt.XXXXXX\")\" && uv build --wheel --out-dir \"$d/dist\" && uv venv --python 3.11 \"$d/env\" && uv pip install --python \"$d/env/bin/python\" \"$d\"/dist/*.whl pytest playwright && \"$d/env/bin/python\" -m tests.browser.gantt \"$d\""]
	browser: "通常の pytest と別に D-06 の新規 wheel、隔離導入、実 Chrome の全手順を同じ SHA で必須とする。起動権限と一時環境を要するため独立実行し、終了値・ログ・画像と T-09 の比較を最終判定に含める。"
	record_paths: []
	records: "正本 report.md は自動保存。Git の記録専用変更なし。"
	second_opinion: "review-run"
	route: "仕様・最終とも主審と通常追加を同一対象で並行。別枠の Gemini は review-execution.md §1 に従い毎回 --provider google --backend gemini-web --model neon、effort・billing 指定なし。予約、診断、preview で canonical_head・git_blob・SHA-256・全コピーと入力を確認後 approve-input、復旧は recover のみ。同一 clone の canonical の要件・設計・計画は実体パスと SHA-256 で渡し、説明・記録・議論は送らず除外範囲を記録。未取得理由を残し他の審査で進める。ChatGPT・Oracle・Deep Research は使わない。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_07d2457a83a9、当リポジトリの AGENTS.md）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。最終品質ゲートと PR の CI 合格を確認した統括だけがマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
