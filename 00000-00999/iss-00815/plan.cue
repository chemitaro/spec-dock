package spec

goal: "F1 の回答に一致する人工例で原因を特定し、単独と横断の図で修正を確認する。t-65y2 の回答を反映し、再現、設計、期待値を確定して仕様審査に合格するまで実装を開始しない。"
steps: {
	"S-01": {title: "外からの統括線を直し、単独と横断の表示を確認する", realizes: ["R-01","R-02","R-03","F-01","F-02"], status: "todo", session: "impl", text: "AC1〜4 と確定した F1 の再現例を T-01〜03 で検査。基点の失敗を記録し、D-01〜03 の対象箇所に限って修正する。verification の全コマンド成功、画面と測定値の一致、結果の記録で完了。中間コードレビューなし。"}
}
tests: {
	"T-01": {title: "親子、所属、座標の計算を切り分ける", verifies: ["R-01","R-02","R-03","F-01","F-02"], text: "tests/unit/presentation/test_dashboard_graph_command.py と test_dashboard_allgraph_command.py の Node 呼び出しを使う。D-02 の確定例、直接1組、内同士、無関係な外同士、同名ブランチ、親欠落・自己参照・形式不正、一覧の未読と回復を比較。親子 ID、場所、経路と矢先を照合する。"}
	"T-02": {title: "単独と横断に渡る人工の構造を照合する", verifies: ["R-01","R-02","F-02"], text: "tests/integration/test_dashboard_external_command.py を追加。A のみと A・B の2構成で構造の HTTP 応答の paths、Scope に結び付いた worktree と同じ番号の別リポジトリを照合する。未読時の応答も検査する。Orca の要約はブラウザー側の別入力。"}
	"T-03": {title: "実ブラウザーで線本体と矢じりと更新を見る", verifies: ["R-01","R-02","R-03","F-01","F-02"], text: "新設 tests/browser/external_command.py と専用の模擬通知で D-03 を実行。確定例、AC1〜4、親欠落後の復帰、未読から既知への変化、切断中の保持を確認。失効は既存の画面試験の仮想時計で補完する。工程表の既存試験も通す。"}
}
verification: """
	S-01 の対象試験は uv run pytest tests/unit/presentation/test_dashboard_{graph,allgraph}_command*.py tests/unit/presentation/test_dashboard_graph_unscoped.py tests/unit/presentation/test_dashboard_gantt*.py tests/integration/test_dashboard_external_command.py tests/integration/test_dashboard_gantt.py と下記 browser_check。最終は gates.test_commands の全件。pytest は tests/ 内のみ。Chrome は最初からサンドボックス外で新しい一時プロファイル、--disable-features=MacAppCodeSignClone を使い、finally で CDP Browser.close と両サーバーの終了を行う。実際のサービスの起動・停止、47800、canonical 同期を使わない。tests/ の外で spec-dock を実行する場合は launchctl・systemctl・loginctl を表示して exit 1 する身代わりで遮り、PATH 先頭を command -v launchctl で確認する。
	同じ候補で wheel と配布元の JS・CSS の一致、SHA、Chrome 版、終了値、失敗時と修正後の画面・測定値の場所を report.md に記録。テスト未収集、必要例の skip や画面の未確認を合格に数えない。
	"""
browser_check: """
	set -eu
	d="$(mktemp -d "$PWD/.workbench/f1.XXXXXX")"
	uv build --wheel --out-dir "$d/dist"
	uv venv --python 3.11 "$d/env"
	uv pip install --python "$d/env/bin/python" "$d"/dist/*.whl pytest playwright
	"$d/env/bin/python" -m tests.browser.external_command "$d"
	"""
rollback: "対象変更を戻し、既存の単独・横断・工程表の試験を再確認する。永続データは変更しない。"
exit: "Phase A は回答反映、scope check と spec-review の合格・記録で統括に引き渡す。実装後は全試験、最終品質ゲート、PR の CI が成功してから統括がマージ。版更新は含めない。"

execution: {
	sessions: {
		spec: {task: "Phase A 仕様化のみ", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "統括が ctx_d931c3f6571a で起動した値の記録"}
		impl: {task: "Phase B S-01", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "統括指定と model-effort/policy.md §2。単一の不具合と同じ人工例を一人で検証する。"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "統括指定と同方針の最終ゲート担当。実装者と分ける。"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終の追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}
gates: {
	checkpoints: "なし。1手順で完結し、対象の全差分を最終品質ゲートで審査する。"
	scope: "phase_a_base e0e8c16e312ed89c5efdaa1ea2cf3b62286b2eb7 から S-01 完了候補まで。仕様と最終の各回で主審と追加を並行し、主審合格、追加の全 P0/P1 の修正または根拠付き反論を要する。最終は同じ clean SHA で全試験の終了値0を確認する。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest tests/",browser_check]
	record_paths: []
	records: "正本 report.md は Git の対象外。審査ごとの packet、入力の SHA-256、結果と検証のパスを記録する。"
	second_opinion: "review-run"
	route: "統括指定により仕様と最終の通常の追加は openai gpt-6.3-astra high。ChatGPT・Oracle・Deep Research は使わない。仕様は2回で未解消の P0/P1 があれば統括へ返す。"
	gemini: "別枠の並行追加は各回 Gemini 4 Neon。review-run --provider google --backend gemini-web --model neon、effort と billing 指定なし。review-execution.md §1 の共通 FIFO、preview、全コピーと pin の検査、approve-input、復旧は recover のみ。canonical は許可された仕様だけを送る。結果または未取得の理由、対象外の資料を記録する。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_d931c3f6571a、iss-00757 plan.cue の記録）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。同一候補の最終品質ゲートと PR の CI 合格後に統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
