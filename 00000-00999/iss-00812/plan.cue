package spec

goal: "811 の選択操作に合わせ、工程表で境界を越える灰色の依存と選択本人の黄色い統括線を追えることを実ブラウザーで確認する。"
phase_a_base: "8fa924ce41fea3faaa64f200ae96da312c14591a"
steps: {
	"S-01": {title: "依存の実端点を保ち、閉じた相手まで灰色で描く", realizes: ["R-01","R-02","R-03","F-01"], status: "todo", session: "impl", check: "811 マージ後の選択操作で T-01〜03 の失敗と既存の成功を分けて記録。selection.js と gantt.css を直し、下記の関連 pytest と wheel で全期待値を満たす。"}
	"S-02": {title: "同じ選択で統括の対象ペアを絞り、両方の線を検証する", realizes: ["R-04","R-01","R-02","R-03","F-02"], status: "todo", after: ["S-01"], session: "impl", check: "T-04・05 を先に失敗させ、gantt.js と gantt/commands.js を変更。関連 pytest と wheel で T-01〜05 と既存の計測・幾何が通り、813 へ対象ペアの契約を渡せたら完了。"}
}
tests: {
	"T-01": {title: "人工の甲 A→乙 B→丙 C→丙 D（各文字は Issue）と A→X を置く。B で A→B、B→C、C→D のみ、A で4辺。全展開と甲・丙を畳んだ場合で比較。別例で親自身の入出、子だけの辺、継承、同一端点の別宣言、共通前提、独立行、同じ番号の別リポジトリを検査する。3範囲の実辺を HTTP 応答と照合。", verifies: ["R-01","R-02"]}
	"T-02": {title: "先行・後続それぞれで単一の子、最終列の子、途中の列の子を作り、Epic、さらに Initiative を畳み、逆順に戻す。順方向の別行では別欄0、本体の行と子の列に端点が残る。隠れた中継点の両側も確認。同じ行内の辺と循環は理由付き別欄で追える。内訳の追跡、移動、スクロールと幅変更後にも向き・列と本数を照合。", verifies: ["R-01","R-02","F-01"]}
	"T-03": {title: "明暗で T-01・02 に終了辺と待ち辺を含め、全 .gt-link の .ln の stroke と .ah の fill を追跡中も R-03 の値と照合。直接と間接の太さ、終了の線種、青枠、構造の図の依存色が既存と一致する。", verifies: ["R-03","F-01"]}
	"T-04": {title: "模擬統括 p（#4）から a,b（#58）と c（#22 配下）への3組、無関係な d→e を作る。#58 で p→a,b の2組、#4 で3組、無関係な独立行で0。畳んだ #4 に #58 が入っても #58 本人だけの別ペアは含めない。展開時は黄色い統括線の要素の ID 集合、閉じた場合は絞った入力集合と現行で接続可能な線を照合。813 合流後は閉じた帯の点からも3本を再確認。", verifies: ["R-04"]}
	"T-05": {title: "初期、クリック・タップ・Enter の初回、詳細の開閉、別行、空マス、列、背景、Esc、畳みと範囲変更による選択消失を検証。両線、片方のみ、両方なしを確認。詳細遅着、Orca 通知、前回観測、欠落、描画失敗後の復帰を挟み、旧線や波紋が残らず依存・帯と配置数が独立する。", verifies: ["R-04","F-02","R-01"]}
}
verification: """
	sdd。811 合流後の基点と重複ファイルを記録し、同じ impl が手順ごとに Red と Green のコマンド、終了値、差分を report.md に残す。uv run pytest tests/unit/presentation/test_dashboard_gantt_view.py tests/integration/test_dashboard_gantt.py を使用。tests/js/dashboard_gantt.mjs では旧衝突の別欄期待と常設の指揮線期待を新契約で置き換え、残る別欄・内訳・印の検査は保つ。
	tests/integration/test_dashboard_gantt.py で人工の2登録と範囲別の期待辺を固定し、tests/browser/gantt.py と gantt.mjs で同じ例を配布 wheel に通す。既存の未選択時の指揮線数による待機は行・印・観測反映と線0本の確認に置き換え、選択後に対象 ID と幾何を検証。既存の折り畳み時の別欄2件固定も実端点に対応する表内の検査に更新し、別欄の検査は同じ集約先の例で残す。537件の計測、既存の矢印監査を弱めない。
	毎回新しい出力先で下の wheel 手順を実行。隔離 HOME、模擬通知、loopback の空きポート、1440px と 390px のタッチ相当、明暗。実機 iPhone とは区別する。data-pairs を重複込みで集計し、内訳と照合。SVG の始点と矢尻の先端を getScreenCTM で画面座標に変換し、対象行と圧縮後の列の矩形、入口の辺・出口の右端に一致するかを分散分を含めて検査。PNG で遮蔽も確認し、計算色、矩形、選択、辺の JSON とともに保存する。
	pytest は tests/ 配下だけ。常駐47800、実サービス管理、実カタログ同期、実 todo は使わない。tests/ 外の手動 spec-dock は launchctl・systemctl・loginctl の身代わり（表示して exit 1）を PATH 先頭に置き command -v launchctl で確認。Chrome は初回から require_escalated、--disable-features=MacAppCodeSignClone、終了は CDP Browser.close。
	"""
rollback: "当該表示と対応試験を一緒に差し戻し、811 の選択操作は残す。データ移行なし。"
exit: "全 T の記録と同一 clean SHA の最終審査・テスト合格後、統括が PR の CI 合格を確認して統合する。813 の点接続は別途検証する。"
execution: {
	sessions: {
		spec: {task: "Phase A 仕様作成", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "Orca 統括が指定して起動した値"}
		impl: {task: "Phase B の両手順を1人で実装", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "統括指定。既存の操作を人工データで検証できる"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "統括指定。実装と同じ基準の別担当"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "統括指定の仕様追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終合否。policy §2", provider: "anthropic", model: "claude-opus-5-5", effort: "medium"}
		final_secondary: {role: "統括指定の最終追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}
gates: {
	checkpoints: "なし。表示だけの可逆な変更であり、両手順を通して最終審査する。"
	scope: "phase_a_base から最終候補までの全差分。仕様と最終は review-run で同一対象を並行審査し、主審合格、未審査範囲なし、追加の P0/P1 は全件修正または証拠で反論。最終は同じ SHA で全コマンド exit 0。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","security-baseline"]
	test_commands: ["make lint","uv run pytest tests/",#"""
		set -eu
		d="$(mktemp -d "$PWD/.workbench/gantt.XXXXXX")"
		uv build --wheel --out-dir "$d/dist"
		uv venv --python 3.11 "$d/env"
		uv pip install --python "$d/env/bin/python" "$d"/dist/*.whl pytest playwright
		"$d/env/bin/python" -m tests.browser.gantt "$d"
		"""#]
	record_paths: []
	records: "正本 report.md は自動保存。Git 記録専用の変更なし。"
	second_opinion: "review-run"
	route: "通常の追加は統括指定の GPT-6.3 Astra high。別枠で仕様・最終とも毎回 Gemini 4 Neon（review-run --provider google --backend gemini-web --model neon、推論指定なし）を並行追加し、review-execution.md §1 に従い結果または未取得理由を記録。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_ea4c998fe6a0、iss-00757/plan.cue 参照）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。当リポジトリで最終品質ゲートと PR の CI 合格後に統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
