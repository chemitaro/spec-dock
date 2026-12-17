package spec

goal: "工程表の点から担当と指揮の関係を追う"
phase_a_base: "8fa924ce41fea3faaa64f200ae96da312c14591a"
steps: {
 "S-01": {title: "811・812・814との接続を確認し配置と左列・詳細を実装する", realizes: ["R-01","R-02","R-03","F-01","F-02"], status: "todo", session: "impl", check: "T-01〜03の配置・一覧とT-05を先に検証。rows.js、agents.js、gantt.js、gantt.cssを統合し下記の単体・結合・wheelで照合。点の色は次手順。"}
 "S-02": {title: "本人確認済みの色と統括の曲線を仕上げる", realizes: ["R-01","R-02","R-03","R-04","F-01","F-02"], status: "todo", after: ["S-01"], session: "impl", check: "色の実装前にD-02の第9版確認記録が必須。T-03の色とT-04を先に検証。commands.js等を更新し全Tを下記の単体・結合・wheelで確認。"}
}
tests: {
 "T-01": {title: "第8版の11体（#4に1、#58に2、#221・303・507に各1、#512に3、#513に2）を全閉・部分開・全開でID照合。#50の2列目は4+1、#4自身は末列。各点中心と上辺を1CSS px以内で照合。Issue多人数・同列9体以上も全数、22px、非重複。", verifies: ["R-01","R-02","F-02"]}
 "T-02": {title: "左の2/3/4/5体で上限と+残数、長い題名、非展開、PR・マージ・CI・人・作業場所・保証・状態と狭幅の省略を検査。終了2・未完1・欠落1の先行は2、後続は全辺。通常2回目、専用印、+Nで隠れた全員と経過・欠測を確認し閉じて復帰。", verifies: ["R-03","R-01","F-02"]}
 "T-03": {title: "人工の6種と監視中を並べ、確認済み原本と同じ期待値を持つ模擬部品で左の既定色・ロゴ・輪と点の計算色・縁を照合。緑・黄・灰の同色面、紫の層、暗色でも輪郭と状態語を確認。", verifies: ["R-01","R-03"]}
 "T-04": {title: "初期0、#58選択で#4から2本、閉じた#4選択で同じ帯の2本と#22側へ1本。無関係な子ペアは除く。各曲線の両端を点上端と1CSS px以内で比較。同じ末列のInitiativeから別行のEpic各1体へ2本以上、左右端列と上端でも実測し、各SVG経路の内点列が直線でなく、共通始点から別々に膨らみ区間を共有せず、両端は不変と確認。詳細、解除、空マス、列だけ、選択変更、幅変更、スクロール、Unscoped、依存なしと指揮なしを検査。", verifies: ["R-04","F-02"]}
 "T-05": {title: "未定・範囲外・集約、他repo、曖昧、重複ID、正常0、無効、切断・前回観測、部品例外、再接続時の所属変更を通知。不明告知、代理先、選択時のみの代替線、人数、旧IDの線と操作の消失、依存操作の継続を確認。", verifies: ["R-02","R-03","R-04","F-01","F-02"]}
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
