package spec

goal: "epic-00781 の B。先行 Issue なし。読む境界を一つのブラウザ試験で検証できるため一人が連続して担当。A と別に完結し、C に親側の差込位置と試験例を渡す。"
phase_a_base: "215e5cb7a70f16643d09f99b3d612aa3e6dd44fc"
steps: {
	"S-01": {title: "隔離した本文と親の原文を表示する", realizes: ["R-01", "R-08", "R-11", "F-01"], status: "todo", after: [], session: "impl", text: "B1。D-01・02。T-01〜03 の保存・旧記録・平文・隔離を U と I で確認。詳細に原文と平文があり、別の親への混入、書込、保護の緩和がない。途中審査なし。"}
	"S-02": {title: "六項目と資料を DS で読めるようにする", realizes: ["R-01", "R-02", "R-08", "R-11", "F-01"], status: "todo", after: ["S-01"], session: "impl", text: "B1。D-03。T-04〜06 を U と I で確認。全書式・順序・装飾が合い、安全な明示リンクだけ開く。ここまでは図を原文で保持。途中審査なし。"}
	"S-03": {title: "同梱部品で複数の図を描く", realizes: ["R-01", "R-08", "R-10", "F-01"], status: "todo", after: ["S-02"], session: "impl", text: "B1。D-04・05。T-07〜09 を U と I で確認。実 CSP 下で2図が見え、不正な図だけが代替になる。仮置きの幅でも本文を読める。途中審査なし。"}
	"S-04": {title: "部品欠落や偽入力でも閲覧と隔離を保つ", realizes: ["R-01", "R-02", "R-08", "R-11", "F-01"], status: "todo", after: ["S-03"], session: "impl", text: "B2。T-10〜12 の障害注入と配布照合を加え、U・I 全件と W で再検証。実行・外部自動通信・回答 POST・記録変更0、原文と他の判断材料を確認。C に DOM 順と fixture を渡せる。途中審査なし。"}
}
tests: {
	"T-01": {title: "原文と非変更", verifies: ["R-01", "R-08"], text: "人工 checkout で todo add --title に --body または --body-file、各親に todo update ID で逆の入力を使う。各 exit 0 後に todo show ID --json と todos/YYYY-MM/ID.json、詳細 GET、親の原文を比較。LF・末尾改行・空行・日本語・記号・CRLF ファイル、更新前後の異なる値を含む。各閲覧の直前直後で todos/ の全パスと bytes が一致。"}
	"T-02": {title: "旧記録と任意欄", verifies: ["R-11", "R-08"], text: "人の題だけの v1 親を横断・個別から開く。open の状態語と題、空欄・frame・例外なし。閉じたものは表示切替でも確認。本文あり・選択肢のみ・推奨なし、束と子一覧、タグや状態、履歴を保持し、題や理由のタグは文字。回答部品なし。"}
	"T-03": {title: "固定ページと世代", verifies: ["R-01", "R-08", "F-01"], text: "GET/HEAD の Content-Type、キャッシュ、CSP 全指定、sandbox、Host 不一致421、POST 405、既存 shell・seen・API と各 CORS を検査。直接 GET は本文なし。単独・既存埋込で平文の行と間隔を確認。5秒更新、不変再描画、別 repo の同 ID、A→B→A の遅延 GET・load・dispose 後の通知で旧本文の再利用や二重生成なし。"}
	"T-04": {title: "判断シートの二つの書き方", verifies: ["R-11", "R-01"], text: "同じ六項目を ## 見出し版と空行付き番号版で作る。③に2案の子リスト。各内容と順序、6見出しまたは最上位6項目、子の位置、本文→2つの option→一致する推奨の文字と強調・理由→差込位置を DOM で確認。長い経緯は後。"}
	"T-05": {title: "Markdown と全14種の囲み", verifies: ["R-01", "F-01"], text: "R-01 の全種類をパラメータ化し D-03 の構造・題・子の順・表示・CSS を照合。compare の推奨列、proscons の2節、details 開閉、入れ子、コード内の :::、未知と未閉鎖の原文を含む。"}
	"T-06": {title: "資料を開く境界", verifies: ["R-02", "R-08"], text: "D-03 の全リンク入口で絶対 http/https と Tailscale 形式、資格情報・制御文字・相対・危険な scheme・文字参照を検査。無操作で資料要求なし。操作時は隔離した別ポートまたは CDP で応答する架空の宛先で新タブ、正しい URL、Referer なし、opener=null。不許可はアンカーなし。"}
	"T-07": {title: "実 CSP 下の複数図", verifies: ["R-01", "R-08"], text: "図なし一覧・詳細の vendor/plantuml 要求0。plantuml id=seq の Alice → Bob と puml の component Client → Server を同時に置き、viz-global.js と plantuml.js が同じサーバー由来で Graphviz の Wasm 実行も確認。各 figure に SVG 1枚、期待する文字と線・矢印の形、正の表示寸法、computed stroke/fill・不透明度、画像の目視を照合。原文・前後の文・推奨を確認。重複 id でも別の図。D-04 の生成時拒否を分けて CSP 違反を記録。"}
	"T-08": {title: "図ごとの失敗", verifies: ["R-01", "F-01", "R-08"], text: "正常図の間に構文誤り・禁止命令・外部画像・リンク・診断 SVG・壊れた XML・タイムアウトを個別に挟む。該当枠は理由と開いた原文、他の図は各1枚。遅い成功で失敗表示を上書きしない。"}
	"T-09": {title: "390 CSS px の詳細（採用（本人が t-5cwq で iphone を選択、2026-12-16））", verifies: ["R-10"], text: "長い URL・選択肢、表、コード、幅広の図を単独詳細に置き、R-10 の幅を親と子、主要なスクロール領域で測る。末尾・拡大図の両端まで到達でき、切り捨てで通していない。"}
	"T-10": {title: "配布部品がない場合の原文", verifies: ["F-01", "R-01", "R-08", "R-11"], text: "専用ページ、body.js、必須 CSS、marked、viz-global.js、plantuml.js を一つずつ配信から外す。応答なしも模擬。本文失敗は親に理由と全文、図部品失敗は各図だけ理由と原文。題・状態・選択肢・推奨理由・差込位置は残り、外部代替なし。"}
	"T-11": {title: "未信頼データと偽通知", verifies: ["R-02", "R-08", "F-01"], text: "HTML、属性、タグ引数、URL、SVG 変換入力に script・イベント・埋込・外国名前空間・危険な参照・CSS 宣言を含む人工例を渡す。安全な線の style 変換も対照にする。別窓・別 origin・古い port・重複初期化・偽の保存要求・不正な高さを混ぜる。DOM・実行印・要求記録・サーバーログ・ファイルを照合し、不許可ノード・未信頼コード実行・外部自動通信・子からの API・回答 POST・保存変更が各0。"}
	"T-12": {title: "配布物と共通部の回帰", verifies: ["R-01", "R-08"], text: "基点と候補 wheel の圧縮容量と展開サイズの差、JS/CSS、marked と PlantUML 各1組、版・manifest のハッシュ・LICENSE を照合。静的コピーなし。D-05 の共通部と既存 Dashboard 試験、旧 todo fixture を確認。"}
}
verification: """
	sdd_with_experiment。上位の方式を維持し、同梱部品の非変更計測を D-04 の入力形式と CSP 判定に反映した。各手順で担当例の意図した Red → 最小変更 → Green と整理後の再実行を記録。既存の読取専用・エスケープ検査を保ち、新しい描画経路も直接検査。U は uv run pytest tests/unit/infra tests/unit/application -k dashboard、I は uv run pytest tests/integration -k todo（新設 test_dashboard_todo_body.py から tests/browser の専用スクリプトを起動）。W は T-12、uv build --wheel --out-dir を基点と候補で別々の空の外部ディレクトリに実行し zipfile で比較する。基点は phase_a_base の Git archive を一時展開。各手順で該当検査 exit 0、make lint、scope check、report.md にコマンド・件数・結果・SHA を記録。status 更新と審査時の pin は区別する。
	人工のカタログ・登録簿・専用 HOME、固定時計、偽の外部境界、loopback の空きポートの DashboardServer と実際の HTTP ヘッダーを使用。実在 todo、47800、launchd に触れない。Node 22 以上と Chrome の専用一時プロファイル、--disable-features=MacAppCodeSignClone、CDP で全 frame・新タブの要求と CSP 違反・例外を収集。外向き通信を遮断し試行自体を数える。正常時に CDN 代替や CSP 回避を使わない。finally で CDP Browser.close、サーバー停止、一時物を片付ける。環境にブラウザがない場合は理由を明示し、同一 SHA の実行可能な環境で必ず I を完走する。未収集・skip を合格証拠にしない。
	"""
mobile: "採用（本人が t-5cwq で iphone を選択、2026-12-16）。統括が採用を記録した。以下は記録として残す戻し方：mac なら上位 plan.mobile に合わせ R-10 と acceptance、D-05 の幅指定、S-03 の幅部分、T-09、各参照と説明の幅記載を外す。通常幅と DS 互換性は維持。親と影響する子を scope check・再審査。"
rollback: "B 単独は原文を文字表示に戻し、専用ページと部品を一緒に外す。保存データの操作はない。C 合流後は Epic の復旧順で回答 POST を先に止め、新履歴を読める版を維持。"
exit: "Phase A は scope check と仕様審査の合格を正本 report.md に記録して統括へ。製品の完了は全試験、最終品質ゲート、PR CI の合格と統括のマージ。0.9.19 への収録、公開・導入は別管理。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_320fc4701b20 で起動した値"}
		impl: {task: "Phase B S-01〜04", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "Epic plan の b と model-effort/policy.md §2。既存 DS を使い DOM と通信を自動検証する"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "Epic の gate。実装と同じ検証基準で別セッションが再現する"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終品質ゲートの合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終品質ゲートの追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "仕様・コード・最終の全回で並行追加", provider: "google", backend: "gemini-web", model: "neon", effort: "指定なし"}
	}
}
// 関門
gates: {
	checkpoints: "なし。Epic 指定で全差分を最終品質ゲートで審査。各手順から安全条件は維持。"
	scope: "仕様は phase_a_base と正本一式。最終は phase_a_base から S-04 完了後の clean な候補までの全差分と正本。並行の変更を取り込んだら共通部の差分を照合する。"
	perspectives: ["functional-correctness", "requirements-closure", "test-adequacy", "compatibility-regression", "reliability-recovery", "integration-boundaries", "performance-capacity", "security-baseline"]
	test_commands: ["make lint", "uv run pytest"]
	record_paths: []
	records: "canonical report.md に自動保存。Git の記録専用変更なし。"
	second_opinion: "review-run"
	route: "統括指定。仕様・最終とも Opus 5.5 high 主審と GPT-6.3 Astra high 追加。別途 Gemini 4 Neon を並行追加し effort・billing を渡さない。review-execution §1 の予約、preview 全件照合、承認、recover のみの復旧、未取得理由記録を守る。ChatGPT・Oracle・Deep Research は使わない。"
	pass: "同じ対象に対し主審の検証済み合格、追加の全 P0/P1 を修正または証拠で反論、未確認範囲なし。2回で残れば統括へ。最終は同じ SHA の全試験 exit 0（I 実行と W の証跡を含む）。マージ前に PR CI 合格も確認。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_320fc4701b20 に引用）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。当リポジトリで同一候補の最終品質ゲートと PR CI 合格を確認した統括がマージする。Phase A では行わない。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
