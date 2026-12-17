package spec

goal: "帯で詰まりの位置を、円で全体の進みを読む"
phase_a_base: "8fa924ce41fea3faaa64f200ae96da312c14591a"
steps: {
 "S-01": {title: "811統合後に2種類の集計と面の描画を実装する", realizes: ["R-01","R-02","F-01","F-02"], status: "todo", session: "impl", check: "T-01〜03の集計・描画を先に検証。rows.jsとgantt.cssを変更し、下記の単体・結合・wheelで比率・高さ・欠落時の観測が一致する。"}
 "S-02": {title: "固定列と操作を仕上げ、813に端点を渡す", realizes: ["R-01","R-02","R-03","F-01","F-02"], status: "todo", after: ["S-01"], session: "impl", check: "T-04〜05を先に検証。gantt.js、選択・端点・固定列を統合し全Tを下記の単体・結合・wheelで確認。"}
}
tests: {
 "T-01": {title: "第8版 #22の先頭は緑1黄2、次は黄3。#3は灰3から灰2緑1、#30は全緑、#70の空の3・4列は2列目と同じ。開閉で幅・面不変、境界±12pxと制御点、72%と透明枠、縁幅を照合。", verifies: ["R-01","F-02"]}
 "T-02": {title: "Initiative配下の複数Epicに5状態を同列で96・1・1・1・1件。紫最下、少数は各2pxで和は内高、円は実比。先頭空、未定混在、全未定、空Epic #90 の破線と0/0、子なしInitiativeも確認。", verifies: ["R-01","R-02","F-02"]}
 "T-03": {title: "完了・取りやめ（共にdone）と未完の3件を全体からこれからに切替。円は2/3、帯は残る1件だけ。範囲内0件でも全体ありなら破線と非空円。閉じ待ちと完了を区別。graph_parents の #98→#95 は3範囲で現行の行集合と診断を保ち、#95の帯・円とも#98を除外。親欠落・自己参照・循環・別リポジトリ親と、正常Issue→未所属Epicでも正常辺だけを数える。通信失敗、異版・別repo、応答逆転を模擬し混在せず復帰。", verifies: ["R-01","R-02","F-01"]}
 "T-04": {title: "5状態のIssueの枠・印と18%、親の末尾に別箱なし、440/216px、円12pxと順序、長い題名、狭幅で分数と札が消え説明に残ることを確認。開閉後もエージェント専用操作を維持。", verifies: ["R-02","R-03"]}
 "T-05": {title: "親の左端・中間・末尾・未定を押し、行と押した列の矩形を照合。キーは末列。名前との混用で2回目に詳細、Esc、空マス2回、代理端点、選択消失、並行辺の数と末列接続を可変幅でも確認。", verifies: ["R-03","F-02"]}
}
verification: """
  sdd。実装前に先行変更との重複を照合し、各手順で該当する観測を先に失敗させてから実装。tests/js/dashboard_gantt.mjs と tests/browser/gantt.py・gantt.mjs を拡張。tests/integration/test_dashboard_gantt.py と tests/support/dashboard_gantt.py の隔離した人工データを使い、実HTTPの応答とDOMの対応を照合。置き換える旧期待を記録し、既存の負荷・入力・境界・配布検査を維持する。
  各手順の確認は uv run pytest tests/unit/presentation/test_dashboard_gantt_view.py tests/integration/test_dashboard_gantt.py と下記 wheel 試験。tests/browser/README.md に従い毎回新しい隔離環境で実施。Playwright で1440pxと390×844のタッチ模擬、明暗、全体・いま・これからを確認。配布した画面で click・tap・Enter・Space、開閉、スクロール、列幅調整、再描画を操作。矩形・計算色・件数・SVG・フォーカスとPNG、通信の観測、終了値、Red→Greenを report.md に残す。画面例外・ラベルのはみ出し・行の増高は0件。
  隔離 HOME、模擬Orca、loopback port=0、人工データのみ。pytest は tests/ 内だけ。常駐47800、実canonical同期、実todo、実サービス管理には触れない。tests/外で手動の spec-dock は launchctl・systemctl・loginctl の身代わり（表示し exit 1）をPATH先頭に置き command -v launchctl を確認。Chrome は初回から require_escalated、--disable-features=MacAppCodeSignClone、CDP Browser.close。
  """
rollback: "当該表示と対応する試験を一緒に戻す。814を戻す場合は依存する813を先に戻す。保存データの変更なし。"
exit: "全Tと同一候補の全検証・最終審査に合格し証跡を引き継ぐ。PRのCI合格後に統括が統合。公開・導入は別判断。"
execution: {
	sessions: {
		spec: {task: "Phase A 仕様作成", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "Orca 統括が指定して起動した値"}
		impl: {task: "Phase B の両手順を1人で実装", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "フロントエンドの既定より統括の明示指定を優先。人工例で照合可能"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "統括指定。依頼書で指定された別担当"}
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
	merge_permission: "2026-12-14 本人（統括依頼 ctx_5dce6c3ae542、iss-00757/plan.cue 参照）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。当リポジトリで最終品質ゲートと PR の CI 合格後に統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
