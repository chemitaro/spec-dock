package spec

goal: "同じ Scope を選び、関連を見てから詳細を開く操作を、人工例で3画面とも確認する。"
phase_a_base: "e0e8c16e312ed89c5efdaa1ea2cf3b62286b2eb7"
steps: {
	"S-01": {title: "工程表の選択と詳細を分け、箱で両軸を強調する", realizes: ["R-01","R-02","R-03","R-04","F-01","F-02"], status: "todo", session: "impl", check: "T-01〜05 の工程表分を先に失敗させ、gantt.js を変更。uv run pytest tests/unit/presentation/test_dashboard_gantt_view.py tests/integration/test_dashboard_gantt.py と下記 wheel 試験で選択・軸・詳細の観測が全て一致したら完了。中間審査なし。"}
	"S-02": {title: "構造の図と横断の構造にも同じ操作を通す", realizes: ["R-01","R-02","R-03","F-01","F-02"], status: "todo", after: ["S-01"], session: "impl", check: "T-01〜03・05 の両図分を先に失敗させ、graph.js・allgraph.js を変更。uv run pytest tests/unit/presentation -k dashboard と下記 wheel 試験で横断の分離を含む全画面の観測が一致したら完了。中間審査なし。"}
}
tests: {
	"T-01": {title: "各画面の人工例 A→B→C と独立 D で B を押す。初回は選択印と両方向の関連、D の減光、詳細なし。通信完了後も閉、2回目で B の詳細だけ、3回目も維持。別の D で閉じて選び直す。横断では異なる題名の同一 ID を2リポジトリに置き、他方の初回と2回目・URL・題名を照合する。", verifies: ["R-01","R-02"]}
	"T-02": {title: "3画面の箱で click、狭幅の実タッチイベント、Enter、Space の各2回と混用を確認。親の枠見出し、工程表の名前→箱と箱→名前、PC の高速2連打、キー反復、フォーカス移動、パン・ピンチ・スクロール・取消も試し、二重発火と詳細ページ遷移がない。", verifies: ["R-01","R-02","R-04"]}
	"T-03": {title: "各画面で詳細内から×、狭幅のシートを閉じるドラッグ、Esc の各経路で選択保持とフォーカス復帰、再 Enter で再表示。Esc 2段、背景、別対象、メニュー優先、凡例、畳みでの消失、範囲変更、画面離脱を試す。専用印、作業ツリー、片付け、詳細リンク、開閉ボタンの独立性も照合。", verifies: ["R-02","R-03","F-02"]}
	"T-04": {title: "工程表の #34 の既存8辺と帯、独立行の0本、解除後0本、指揮線維持を確認。色付きの箱・未定・親・空マスで帯の矩形と見出しが実際の行と表示列に一致。空マス連打、同じ行の箱への移動、名前のみ、列のみ、背景、選択へ、再描画を含む。", verifies: ["R-03","R-04"]}
	"T-05": {title: "各画面で scope 応答を保留して初回と2回目、応答前に閉じて成功、別キーへ切替・解除・破棄後の遅着、失敗後の2回目と工程表再試行、同じキーの版更新と削除を検証。勝手な表示・旧内容混入・2回目の重複 GET がない。", verifies: ["R-01","R-03","F-01"]}
}
verification: """
	sdd。手順ごとに Red と Green の対象・結果を report.md に記録。tests/js/dashboard_gantt.mjs、dashboard_allgraph*_screen.mjs 等の DOM 試験は初回表示・再押下解除・直行の旧期待だけを更新。既存の線数・計測・幾何・専用操作の検査を弱めない。
	tests/integration/test_dashboard_gantt.py の隔離・2登録を参考に tests/browser/gantt.py と gantt.mjs の wheel 試験を拡張。人工スナップショット、模擬 Orca、隔離 HOME、loopback の port=0 だけを使う。tests/browser/README.md の工程表の配布試験に従い、毎回新しい d で wheel をビルドし隔離環境に pytest・playwright と導入する。下記の最後のコマンドはその環境で実行。Chrome は初回から require_escalated、--disable-features=MacAppCodeSignClone、終了は CDP Browser.close。通常の pytest だけでは受け入れない。
	通常幅と390px・has_touch の Playwright で T-01〜05 を実施。iPhone 相当はエミュレーションと明記。click/tap/press と必要な CDP 入力、page.route で応答を制御。入力直後・描画後・応答後に .is-sel、.is-poff、辺のクラス、.gt-link、data-highlight、data-shaded、.sd-pn.is-open の可視性・対象・占有領域、フォーカス、URL を照合。check_selection、selectionAudit、checkViewport 等で初回と詳細を独立に観測し、bar の列を固定値で代用しない。PNG・状態 JSON・コマンドと終了値を保存する。
	pytest は tests/ 配下のみ。常駐 47800、実カタログ同期、実 todo、実サービス管理を使わない。tests/ 外の手動 spec-dock は launchctl・systemctl・loginctl の身代わり（表示し exit 1）を PATH 先頭に置き command -v launchctl を確認。
	"""
rollback: "両手順の表示と対応する試験を一緒に差し戻す。永続データの移行はない。"
exit: "全 T の証跡、同じ clean SHA の全検証成功と最終審査合格を確認し、統括が PR の CI 合格後に統合する。公開・導入は別判断。"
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
	merge_permission: "2026-12-14 本人（統括依頼 ctx_a53b322d33d6、iss-00757/plan.cue 参照）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。当リポジトリで最終品質ゲートと PR の CI 合格後に統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
