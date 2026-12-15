package spec

goal: "epic-00751 B1 の全体を、同じ版の API から配布画面・操作の実測まで通して確認する。"
phase_a_base: "a2d995642b69877bb1ae9146371dc392568972a7"
method: "sdd。iss-00758・00761 の直接依存と epic-00750 の継承依存の completed を実装前に照合する。行の可視先と実測座標を依存・配置・指揮で共有し、同じ画面で再配置を検証するため、一人が次の手順を順番に担当する。別 Issue には分けない。"
steps: {
	"S-01": {title: "工程表が読む2項目の型と件数を固定する", realizes: ["R-10"], status: "todo", session: "impl", text: "D-03、T-01。既存の GanttExamples に追加。負の対照で試験が誤変換を検出し、実際の両経路で通る。製品変更なし。", command: "uv run pytest tests/unit/presentation/test_dashboard_gantt.py tests/integration/test_dashboard_gantt.py"}
	"S-02": {title: "タブと範囲別取得をつなぎ、版と全体通知を照合する", realizes: ["R-01","R-04","R-05","R-09","F-02"], status: "todo", after: ["S-01"], session: "impl", text: "D-01・02・07、T-02〜04。HTTP と画面の入口、3範囲、空・取得失敗・競合・破棄を検証し、同版のデータだけを行描画に渡す。", command: "uv run pytest tests/unit/application tests/unit/presentation tests/integration tests/cli_runtime/test_issue529_dashboard_server.py -k dashboard"}
	"S-03": {title: "階層・作業帯・◇を描き、範囲と開閉を分ける", realizes: ["R-01","R-04","R-05","R-10","F-01","F-02"], status: "todo", after: ["S-02"], session: "impl", text: "D-03〜05、T-05〜08。並びと座標、件数・状態印と開閉を検証。別尺度でも同じ実端点を得る。", command: "uv run pytest tests/unit/presentation -k dashboard"}
	"S-04": {title: "選択行の両方向の束と前提を重ねる", realizes: ["R-01","R-02","R-03","R-04","R-05","R-09","F-01","F-02"], status: "todo", after: ["S-03"], session: "impl", text: "D-04〜07、T-08〜11。全階層の方向別本数・合流・隠れた端・解除を DOM と照合。依存の全辺を常設しない。", command: "uv run pytest tests/unit/presentation tests/integration -k dashboard"}
	"S-05": {title: "既存の購読からノード内に配置と稼働を表示する", realizes: ["R-04","R-05","R-06","F-02","F-03"], status: "todo", after: ["S-04"], session: "impl", text: "D-08・10、T-12・13。模擬通知と開閉で各体の所属と集計を検算し、状態変更で段を取り直さない。", command: "uv run pytest tests/unit/presentation -k dashboard"}
	"S-06": {title: "黄色い指揮線と切断からの復帰を結合する", realizes: ["R-02","R-05","R-06","R-07","R-08","F-02","F-03"], status: "todo", after: ["S-05"], session: "impl", text: "D-08〜10、T-12〜14。両端の制限・時刻境界・印の位置変更と破棄を検証し、通知と操作が競合しても最後の行と両種の線が揃う。", command: "uv run pytest tests/unit/presentation tests/integration -k dashboard"}
	"S-07": {title: "配布物を実ブラウザで結合し537件を測る", realizes: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","R-08","R-09","R-10","F-01","F-02","F-03"], status: "todo", after: ["S-06"], session: "impl", text: "D-01〜10、T-15〜17 と全 T の回帰。下記の実画面試験と計測も必須。手順、観察、数値、修正と再測定を report.md に残し、最終候補で照合する。", command: "uv run pytest tests/unit/presentation tests/unit/application tests/integration"}
}
tests: {
	"T-01": {title: "真偽値と不明件数の変換", verifies: ["R-10"], text: "GanttExamples の render で in_progress が真と偽の Issue を同時に返し、各 readiness.in_progress を is True、is False で検査。直下に open、completed、not_planned 各1と closed で理由なし2を持つ Epic を置き、summary.counts のキーと値を open=1、completed=1、not-planned=1、unknown=2、各 type が int と確認。Initiative は直下の Epic だけを数える。試験プロセス内だけで真偽値を個別に1・0へ、unknown を0へ変える負の対照でそれぞれ失敗することを確認する。"}
	"T-02": {title: "入口と互換性", verifies: ["R-01","R-05","F-02"], text: "両画面幅でタブ、直 URL、戻る・進む、embed=1 を確認。既定 graph、横断、ボード、時間の軸、人のタスク、詳細、検索、版通知を維持。工程表以外の Gantt GET は0、既存 seen の回数と条件に追加なし。"}
	"T-03": {title: "採用する要求は最後の一つ", verifies: ["R-01","R-04","R-05","F-02"], text: "遅延可能な fetch で now→next→now、旧版→新版、同番号の別 repository、タブを離れて復帰の順を反転して応答。遅い失敗も無視。同じ組の並行 render は GET 1回。版違いでは図なし、更新で新しい組を採用し、選択が残る場合と消える場合を検査。"}
	"T-04": {title: "空・古さ・異常・復旧", verifies: ["R-01","R-04","R-09","F-01","F-02"], text: "空200、古い200、404、503、通信断、壊れた JSON、範囲や ID 不一致、重複番号、不正端点、整数の in_progress を分け、再試行と正常復旧を確認。structure が読めないときは前回観測あり・なしを区別。題名・診断・印の文字列でタグやイベントを作らない。"}
	"T-05": {title: "3範囲の対象と段", verifies: ["R-01","R-04","F-01"], text: "全体→いま→これから→全体。graph_next・graph_parents の GET と nest の nodes と groups の和、開閉前の工程表の番号集合と各段を照合。R-04 の鎖、不明の葉、片付け候補、終了枠、完了端なしと子に残る継承、全件未確定、未所属を含む。甲の A,B と乙の C,D に A→D と C→B だけなら A,C=1、B,D=2、両 Epic は3。別の根でも偽の循環なし。"}
	"T-06": {title: "第8回の帯と順番", verifies: ["R-01","R-04","F-01"], text: "band_observation で集計1〜2に対し作業帯1〜1、◇2と3。sibling_observation で Epic の番号順2,4,6に対し表示は6,4,2、6は帯なし◇1。根と兄弟で同じ完了段・開始段の異なる例、両段同点、作業なし、未確定混在・全件未確定を逆順入力でも検査。集約・再展開で全件の位置と順を復元。"}
	"T-07": {title: "状態と直下の内訳", verifies: ["R-01","R-05","R-10"], text: "T-01 を画面で読み、真偽・不明2件・閉じ待ちなしを検算。未詳細と全子が範囲外、子が全件終了し親が open、子の再開と親の取りやめ、入辺0でも blocked、親の状態と本人の readiness が違う例を照合。"}
	"T-08": {title: "尺度と再配置", verifies: ["R-01","R-02","R-03","R-05"], text: "同じ行に等間隔と不等間隔の人工尺度を注入。目盛り・箱・両帯・◇・矢印が期待座標に一致し、行順・選択・端点番号は不変。印の折返しと幅の変更後も照合。"}
	"T-09": {title: "全階層で直接の入出辺だけ", verifies: ["R-02","R-04","R-05","F-02"], text: "各階層で入出あり、片側のみ、両方0をクリック・キーで選択。6境界、本人優先と継承元、同じ相手への重複宣言、畳んだ親の◇と専用印、束の方向別の和と各実端点、終了・待ち混合を確認。別行・再選択・Escape・隠す開閉・更新で旧線と強調が残らない。"}
	"T-10": {title: "前提集合と完了説明", verifies: ["R-02","R-03","F-01"], text: "A→B,C→D（B と C はともに A を待ち、D は両者を待つ）、D→E で D の直接2・間接1・合計3、E は下流だけ。A→D 追加で直接3・間接0。親 P の子 X が Z を待ち Y が P を待てば Y の直接 P、間接 X,Z、説明 X。隠れた内訳、直接と説明の重なり、確定前提なし、本人未確定の件数と長さを検査。"}
	"T-11": {title: "全体診断と範囲内の影響", verifies: ["R-02","R-09","F-01","F-02"], text: "tests/js/dashboard_cycle_notices.mjs と tests/unit/application/test_dashboard_http.py の _cycle_structure を参照。循環6,7だけの例と、3,4,5,6,7 の例で error 1件、対象2件または5件・先頭3件とほか、両 next_steps を照合。循環→後続と独立枝、範囲外の原因番号、版違い、正常復旧を確認。"}
	"T-12": {title: "誰をどの枠に数えるか", verifies: ["R-05","R-06","F-03"], text: "R-06 の3体、親直付け、複数 worktree、同一 ID 重複、末尾 /、パス優先、確認済み project のブランチ、他 repository の同名ブランチ、未所属、範囲外を検証。Initiative から Issue 内の全印まで開閉し、印順・件数・開閉と選択の独立性を比較。配置0、全待機、終了、Scope の doing との不一致も検査。"}
	"T-13": {title: "両端が自リポジトリの指揮", verifies: ["R-02","R-05","R-06","R-07","F-03"], text: "親不在、自己参照、重複、片端だけ外部の両向き、両端外部は0本。別枠、同枠の弧、同じ集約先、Unscoped、印の順序変更と欠損を確認。子の working・done・待機で向き・動きと減速設定を検証。解除後も線が残り範囲変更で端点だけを再配置。"}
	"T-14": {title: "通知と切断の境界", verifies: ["R-06","R-07","R-08","F-02","F-03"], text: "模擬購読で off・読込中・取得不能・worktrees 不備・不正 ID・印の失敗でも工程表は操作できる。仮時計で最終正常取得から299999msは前回指揮のみ、300000msで消える。遅れて切断、再切断、復帰、通知と範囲変更の競合、破棄後の通知も試し、購読・監視の解除と Gantt 再取得なしを確認。"}
	"T-15": {title: "配布画面の実ブラウザ試験", verifies: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","R-09","F-01","F-02","F-03"], text: "新規 wheel を隔離導入し、直リンクから CSS と全 import が読み込めることを確認。PC と狭幅、明暗で構造の図と5状態・枠・矢尻・強調・終了破線・混合実線・黄色い指揮を並べて比較。T-02、T-09、T-12〜14 の代表操作と、T-11 の全体通知を実画面で試す。3範囲×通常・埋め込みで循環全点が隠れる next、対象なし、折り畳みと選択、訂正後と別 repository の0件を含める。"}
	"T-16": {title: "大規模例の本数と最後の状態", verifies: ["R-02","R-03","R-04","R-06","R-07","R-08"], text: "large_observation の537件・宣言626本を検算。全体は継承359本を加え985本。範囲ごとに全 Scope を順に選ぶ自動試験で、入出別に GET の辺集合と束を解いた端点対、境界別の和、直接・間接数を比較。未選択では依存0。実画面では複数 Epic・Issue の稼働と待機、指揮を加え、連続入力後の最終選択・範囲・集計と線を比較する。"}
	"T-17": {title: "描画と操作を反復計測", verifies: ["R-08"], text: "T-16 の配布画面で R-08 の全操作を下記の方法で測る。正常操作と通知中の操作を分け、数値と実際の操作感、再現・修正後の比較を記録する。"}
}
verification: """
	各手順は tdd で先に失敗を確認し、通った試験、変更パス、残作業と手順別のコミットを記録する。既存正常動作の保証には試験プロセス内の負の対照を使う。各 command と make lint を通す。CUE の手順状態を更新したら spec-dock scope check iss-00759 を通す。仕様変更が必要なら統括に戻す。
	既存 tests/support/dashboard_gantt.py の人工例と tests/integration/test_dashboard_gantt.py の隔離した DashboardServer（port=0、固定時計、register、write_snapshot、paired）を使う。tests/js/ の Node 試験は tests/unit/presentation/test_dashboard_gantt_view.py など dashboard 名の pytest から呼び、必須例の skip は合格にしない。偽 DOM と仮時計では形・操作・時刻、実ブラウザでは座標・外観・操作感を確認する。
	実ブラウザは再現用の手順と試験入口を残し、通常の pytest と別に必ず実行する。uv build --wheel で候補を作り、新規の隔離環境に非 editable で入れ、checkout の src を参照していないことを確認。上記の人工観測と一時カタログ、loopback の Dashboard と模擬 Orca 配信だけを使い、既存の許可 origin と購読経路を試す。個人プロファイルは使わない。Chrome 起動は初回から require_escalated、--disable-features=MacAppCodeSignClone を指定し、終了は CDP Browser.close、サーバーも必ず停止する。
	T-16 の候補 SHA、機材・OS、ブラウザと版、画面幅、配置数・指揮組数、キャッシュ条件・通知間隔を固定する。初期は遷移開始から初期行・印・線が揃い操作可能になるまで。全体を全展開・折り畳み、連続選択・解除、全体→いま→これから→全体の各切替、縦横スクロール、通知と操作の重なりは入力・通知から対応する最終状態を描いたフレームまで。performance.now と描画後の次の requestAnimationFrame で同じ方法で近似し、連続操作では途中の入力反映順も照合する。各3回以上で個別の値・中央値・最大値（ms）、フレーム間隔が50msを超えた回数と最長、体感と R-08 の合否を記録する。50ms は観測用で速度の合格閾値を新設しない。修正した操作は同条件で再測定し、最終候補での有効性を確認する。
	試験と必須実測は人工データのみ。任意の補足実測で taikyohiyou_project を使う場合も読み取り限定。実データを含む材料は隔離した .workbench 内に限り、Git・正本・審査 packet・外部モデルには入れない。渡せるのは件数・所要時間等の集計数値だけ。
	"""
rollback: "工程表のタブ、ルート、専用の画面と取得関数を取り消し、既存タブと通知・購読を再検証する。先行 GET と計算、保存済みの構造・作業状態は維持する。"
exit: "Phase A は scope check と spec-review 合格を report.md に記録して終了。実装後は全 T の証跡と実測、同じ候補の最終品質ゲートと PR の CI 合格を統括が検証してマージする。iss-00757〜00759 の完了・結合確認後、統括が別 Issue で1つの版にまとめて公開し、その版の導入前に本人の明示承認を得る。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様作成のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括の依頼 ctx_dfac57bd826a で起動した値"}
		impl: {task: "Phase B S-01〜07 と実測", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "model-effort/policy.md §2。親の Opus 想定から、統括指定の最終主審 Opus と別会社にするため変更。外観は構造の図に固定し、既存 API、座標と人工例を試験で検証できる。"}
		gate: {task: "Phase C 最終品質ゲートと PR 作成", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "実装と同じ検証を扱う別担当"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終の合否。実装と別会社", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終の追加。既存利用者・互換性・権限・データと失敗経路", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "仕様と最終の各回に並行する別の追加担当。Gemini 4 Neon", provider: "google", backend: "gemini-web", model: "neon", effort: "指定なし"}
	}
}
gates: {
	checkpoints: "中間コード審査なし。単独で戻せる画面のため、結合後の全範囲を審査する。"
	scope: "phase_a_base から S-07 完了候補までの全差分。統括指定の主審と追加を review-run で同じ対象に並行起動。仕様は最大2回、残る P0/P1 は統括に返す。主審合格、未審査範囲なし、各追加の全 P0/P1 の修正または証拠付き反論が必要。最終は campaign v3、同一 clean SHA で全検査 exit 0 と実ブラウザの証跡を照合する。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	records: "正本 report.md は Git 管理外。記録専用コミットなし。"
	second_opinion: "review-run"
	route: "仕様と最終の通常の追加は openai gpt-6.3-astra high。別枠の Gemini は review-execution.md §1 に従い --provider google --backend gemini-web --model neon（--effort と --billing なし）。clean HEAD の追跡ファイルだけで全範囲を渡せない場合、特に外部 canonical が必要な今回は送信せず、未取得理由を残し通常の二者で進める。送信可能時は予約・preview・確認・approve-input、復旧は recover のみ。ChatGPT・Oracle・Deep Research は使わない。"
	merge: "agent"
	merge_permission: "2026-12-14 本人「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。当リポジトリの AGENTS.md と本人の明示指示に従い、最終品質ゲートと PR の CI 合格を確認した統括だけがマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
