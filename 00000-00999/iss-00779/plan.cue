package spec

goal: "第21回の4点を工程表に限って反映し、同じ人工入力で配布画面の前後を比較する。"
phase_a_base: "d33e3df9a5d702dce98a8765e96b5e3bec4a7376"
steps: {
	"S-01": {title: "最後の作業の列に親の枠と接点をそろえる", realizes: ["R-01","R-04","F-01","F-02"], status: "todo", session: "impl", text: "最初に基点でD-04の旧試験を走らせT-05の基準を保存。D-01、凡例の段の説明、既存の列・端点検査を更新。T-01・02のDOMと配布画面で列・実辺・操作が一致すれば完了。", command: "uv run pytest -q tests/unit/presentation/test_dashboard_gantt_view.py と D-04", checkpoint: false}
	"S-02": {title: "状態色の枠と左列の進捗を見分けられるようにする", realizes: ["R-02","R-03","R-04","F-02"], status: "todo", session: "impl", after: ["S-01"], text: "D-02〜04。凡例・撮影手順をそろえ、T-01〜05の比較、計測と写しがそろえば完了。", command: "uv run pytest -q tests/unit/presentation tests/unit/infra tests/integration -k dashboard と D-04、make lint", checkpoint: false}
}
tests: {
	"T-01": {title: "各範囲の列を独立に数える", verifies: ["R-01","R-04","F-01","F-02"], text: "tests/js/dashboard_gantt.mjs で band_observation は従来の枠1〜3・1〜2から両方1〜1、.gt-diamond と◇は0、箱3、番号列1。親を待つ後続、途中の他枝、子なし・範囲外・未所属・未定混在・全件未定・空も追加。全体・いま・これからの応答から子を持たないScopeの確定段集合を独立集計し、旧max(stage)の期待を置換。枠と箱、行順、判明分、診断、更新での列減少・未定維持、遅着・再試行を照合。"}
	"T-02": {title: "親と隠れた実端を選び直す", verifies: ["R-01","R-04","F-01","F-02"], text: "Nodeで全範囲の全選択の実辺照合を維持。tests/browser/gantt.mjs の checkFrames・geometry で colors の #4 は1〜1、#22・#1は1〜未定。既定48と交互48/72pxで全枠の左右端（内寄せ込み）・箱中心・帯・代理・指揮の実座標誤差1px未満。checkColors の #218 選択で #4 を畳む前・後・再展開の全てで 58→218 は待ち実線、59→218 は終了破線、各1本。畳み時だけ欄外2対の間に計2本、内訳から各対へ移動可能。前後は欄外0対で実バー間に計2本。auditArrows で各時点の全ペア、接続座標と線形状を検査し、PNGも残す。別に最終列より前の子を隠した非衝突例では表内の代理から実バーに結び、欄外0対を確認。行名・バーは行だけと詳細、列は列だけ、空セルは両方。再選択・Escape・Enter・Space・範囲変更、crowd の通常と密集、直接3px・間接2px・終了破線、全経路の向きと折れ、既存の負の対照、格子、循環通知、配置6体・指揮5組・折返し・切断と復帰を再検証。"}
	"T-03": {title: "明暗で状態色・印と薄さを照合する", verifies: ["R-02","R-04"], text: "人工例で2階層×5状態×明暗の20組を作り、同一Scopeの構造の図と工程表で印のSVG形状（動きは固定）と計算色、枠四辺の色・線幅>0を比較。開閉・選択前後を確認。未選択時にdoneの配下だけバーのopacity .45、二重でも.45、他は1。行数・開閉と格子、選択強調と解除をDOM・PNGで確認。構造の図の既存試験、基点と同入力の写し・状態印・選択を照合。"}
	"T-04": {title: "分数と札を行ごとに数える", verifies: ["R-03","R-04","F-02"], text: "0/0・0/2・1/4・2/2、完了1と取りやめ1で閉じ待ち1/2、同数で親done、孫と直下の数が異なる例。札・輪・数字の数と文字、弧の比、表内.sbarなしをDOM検査。明暗、通常幅・390px、固定列縮小、選択・範囲変更・再取得後に可視矩形とPNGで欠け・重なり0。凡例の開閉、旧説明の消失、選択保持、行情報の全文も確認。"}
	"T-05": {title: "同じ配布条件で密度と速さを比べる", verifies: ["R-01","R-02","R-03","R-04"], text: "D-04で基点と候補の large_observation（537件・宣言626本）、同一機材・Chrome・明1440×900・倍率1・キャッシュ無効。全体の全展開直後と個別印6体を開いた後を別々に、左上・未選択で全537番号、完全行・うちScope・完全な番号列・scrollHeight/Widthを比較。列数は全番号列が収まる場合は全列表示を合格とする。初期、展開、連続選択・置換・詳細・解除、縦横末尾、再集約、3範囲、通知中の入力と復帰を各3回以上。反映後の描画までの各ms・中央値・最大、50ms超のフレーム数と最長、操作感と最終状態を記録。悪化を調べ、操作不良は修正・再測定。"}
}
verification: "各手順で tdd の Red→Green、変更パス・終了値・観測・手順別コミットを記録。既存試験の段とそれに伴う代理端の位置の期待を新契約に合わせ、実辺・線形状・印と性能の検査を残す。仕様変更は統括に戻す。"
rollback: "工程表の表示と対応試験を一緒に基点へ戻す。データ移行なし。"
exit: "Phase A は scope check と仕様審査の合格記録で終了。実装後は全試験、最終品質ゲート、PRのCIを統括が確認。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_d51d78ed4cc1 で起動した値"}
		impl: {task: "Phase B S-01・02", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "policy.md §2 のロジック中心の例外。外観は本人の案Dと共通部品に固定。主な判断は列の圧縮と依存・代理端の座標検証。"}
		gate: {task: "Phase C 最終品質ゲートとPR", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "同じ座標と実辺の検証を別セッションで担う。"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終の合否。依頼指定、実装と別会社", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終の追加。依頼指定", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "仕様・最終の各回で並行追加する Gemini 4 Neon", provider: "google", backend: "gemini-web", model: "neon", effort: "指定なし"}
	}
}
// 関門
gates: {
	checkpoints: "なし。工程表だけの変更を完成状態で一括審査。"
	scope: "phase_a_base から S-02 完了候補までの全差分。仕様は2回まで。主審合格、未確認範囲なし、追加の全P0/P1の修正または証拠付き反論。残れば統括へ。最終は同じclean SHAで全試験exit 0、実画面の記録を照合。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest","d=\"$(mktemp -d \"$PWD/.workbench/gantt.XXXXXX\")\" && uv build --wheel --out-dir \"$d/dist\" && uv venv --python 3.11 \"$d/env\" && uv pip install --python \"$d/env/bin/python\" \"$d\"/dist/*.whl pytest playwright && \"$d/env/bin/python\" -m tests.browser.gantt \"$d\""]
	record_paths: []
	records: "正本 report.md は自動保存。Gitの記録専用変更なし。"
	second_opinion: "review-run"
	route: "依頼指定により主審とGPT-6.3 Astra highを並行。別に review-execution.md §1 の共通FIFOで Gemini を予約。--provider google --backend gemini-web --model neon、effort・billingなし。診断・previewと全入力、canonical_head・git_blob・SHA-256確認後approve-input。canonicalは実体パスとハッシュで許可されたCUEのみ。復旧はrecoverのみ。未取得の理由と除外範囲を残して他の審査で進める。ChatGPT・Oracle・Deep Researchは使わない。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_d51d78ed4cc1）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。closure.md の合格SHAとPR headの一致、github-pr-checks で1件以上のCI合格とマージ可能を確認した統括だけがマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
