package spec

goal: "一つの root で版の向きと資産分類を確かめ、逆更新を止め、許可された順方向の修復を途中失敗まで検証する。"
phase_a_base: "687ea9002cc6b61d857fe0b7548c12072b165f8a"
method: """
	sdd。親 epic-00763 の slices.iss-00764 は after なし。本人決定と CLI の実測、既存の FileSnapshot、更新の verify・保全・退役および失敗注入試験を確認した。方式を決める未解決の仮説はない。旧版の実在に依存しない。
	版印の一回の観測を show と update で共用し、同じ試験用の利用先で復旧まで確認できる。既存の公開・保全境界を使えるので一つの Issue に保つ。後続 iss-00765 に比較・観測・診断の契約と例を渡す。
	"""
steps: {
	"S-01": {title: "正式版を両方向に比較できる", realizes: ["R-01","F-01"], status: "todo", session: "impl", text: "D-01。T-01・02 の表と domain の戻り値が全件一致する。", command: "uv run pytest tests/unit/domain -k issue764"}
	"S-02": {title: "危険な版印を読まずに欠損と交換を区別できる", realizes: ["R-01","R-02","F-01","F-03"], status: "todo", after: ["S-01"], session: "impl", text: "D-02。T-03・04 で読取量、実体、親、snapshot と理由を照合し、既存の通常ファイルの検査も通る。", command: "uv run pytest tests/unit/infra"}
	"S-03": {title: "show で版と資産分類と安全な次手を読める", realizes: ["R-01","R-02","R-03","F-01","F-02"], status: "todo", after: ["S-02"], session: "impl", text: "D-03・04。T-05〜07 の show で text と JSON の値、行数、対象と無変更を照合する。", command: "uv run pytest tests/unit/presentation tests/integration/test_issue413_assets.py tests/integration/test_issue764_installation.py"}
	"S-04": {title: "逆更新と本体不明を対象の他資産検査前に止める", realizes: ["R-01","R-03","R-04","F-01","F-02","F-03"], status: "todo", after: ["S-03"], session: "impl", text: "D-04・05。T-06〜10 で update の先行拒否、同一入力の再検査、診断と無変更を確認する。ここで K1。", command: "uv run pytest tests/unit/application tests/unit/presentation tests/integration/test_issue413_assets.py tests/integration/test_issue764_installation.py"}
	"S-05": {title: "退役を終えてから版印を公開し、部分結果にも順序を残す", realizes: ["R-03","R-04","R-05","F-02","F-03"], status: "todo", after: ["S-04"], session: "impl", text: "D-05・06。T-10〜13 の計画・適用・中断を同じ列で比較し、保全物、実績、残差、再適用の結果まで一致する。", command: "uv run pytest tests/integration/test_issue413_assets.py tests/integration/test_issue421_claude_skill_retirement.py tests/integration/test_issue756_release_0_9_17.py tests/integration/test_issue764_installation.py"}
	"S-06": {title: "外部の本体で調査から更新後の再検査まで再現できる", realizes: ["R-01","R-02","R-03","R-04","R-05","F-01","F-02","F-03"], status: "todo", after: ["S-05"], session: "impl", text: "D-01〜06。T-14 と全 T を照合し、隔離した wheel と利用側で版・分類・効果が一致する。verification の親指定回帰も通す。", command: "uv run pytest tests/integration/test_issue764_installation.py tests/cli_runtime/test_issue431_worktree.py tests/cli_runtime/test_issue440_schema3_stops.py"}
}
tests: {
	"T-01": {title: "完全一致と数値順", verifies: ["R-01"], text: "0.9.9 と 0.9.10 の両方向、0.10.0 と 0.9.99、1.0.0 と 0.99.99、0.0.0 同士。relation と reason=null、検証済みの両値を確認する。"}
	"T-02": {title: "正規化による誤一致を防ぐ", verifies: ["R-01","F-01"], text: "空、空白、符号、v、先行ゼロ、成分過不足、全角数字、BOM、不正 UTF-8、NUL、開発・候補版、0.0.0+unknown。本体の末尾改行、版印の LF なし・複数・CRLF、64バイトちょうどの正式な版印と65バイト。片方・両方が不正、かつ本体不正と欠損の組も D-01 に照合。"}
	"T-03": {title: "読み取り上限と安全な実体", verifies: ["R-01","R-02","F-01"], text: "空の Git root、親だけ欠損、末尾欠損、末尾・各親のリンク（壊れたリンクを含む）、複数リンク、ディレクトリ、FIFO、親がファイル、権限拒否と I/O 例外の注入。D-02 の分類を確認。短い分割読取と巨大な通常ファイルで要求長・累積実読量を計測し、最大65バイト、超過時に部分 digest なし、リンク先の内容読取なしを確認。"}
	"T-04": {title: "観測中の交換を欠損にしない", verifies: ["R-01","R-02","R-04","F-01","F-03"], text: "読取前後の決まった位置で同じバイトの別 inode へ交換、同一 inode の編集、親交換、末尾消失、欠損再確認時の出現を別々に注入。changed・unsafe 分類、show の値 null、update の補充・置換なし。時刻待ちに依存しない。"}
	"T-05": {title: "show の版と全資産の分類を分離する", verifies: ["R-01","R-02","R-03","F-01"], text: "隔離した Git で未導入、版印のみ既知旧版、未知の旧版・新版、同版で他の一資産だけ改変、欠損、形式違反、上限超過、unsafe、unreadable、本体版不明を作る。D-01〜03 の全追加値と既存項目、全行の順と分類、版印内容の取得1回、終了0、effects 空と tree 不変を確認する。各例で通常の succeeded と --dry-run の planned・can_apply=true・blockers=[]、版の値・分類・警告の一致を text と JSON で確認。T-07 の先行失敗も --dry-run で失敗のまま。"}
	"T-06": {title: "一行の次手と機械出力", verifies: ["R-02","R-03","R-04","F-01","F-02"], text: "D-04 各枝の show と版拒否の update を text / --json で対照。stderr の版行数0または1、次手の重複なし、JSON 一つと stderr 空、details 全キー、停止時 recovery と false 2項目を確認。空白・引用符・逆斜線・シェル記号入り root は引数に分解して一致を検査し、改行・行区切り・疑似資格情報は実行例に展開しない。生の不正版印を出さない。コマンドは実行しない。"}
	"T-07": {title: "対象の選択と先行拒否", verifies: ["R-02","R-03","R-04","F-02"], text: "cwd と --project / --target の版を逆にした2組、--offline、--expect-current ありとなしの合流、期待値不一致、対象競合、非 Git、実験印、schema 3、update の非対応 writer を比較。先行失敗は既存の診断・終了値で版案内なし。正常時は指定 root だけで比較し追加通信ゼロ。"}
	"T-08": {title: "逆方向と本体不明の拒否を先に観測する", verifies: ["R-03","R-04","F-01","F-02"], text: "未知の新版と他資産の未知改変を重ねる。本体不明と欠損・不正・読取拒否も組み合わせる。dry-run、適用（確認・保全先ありとなし）とも指定の版コード、failed / 3、effects 空。対象の他資産の読取・保全・公開・退役の呼出し0、保全先なし、tree 不変。配布元検証と宣言読取は計数外。"}
	"T-09": {title: "版で既存の更新制約を外さない", verifies: ["R-04","F-01","F-02"], text: "同版や既知旧版に他資産・退役対象の改変を重ねる。未知の旧版、形式違反、過大、リンク、読取失敗、同梱版印と本体の矛盾、保全先違反、確認なしも個別に計画・適用で該当する検査を比較。D-05 の固有失敗で置換・退役なし。計画には確認不要。"}
	"T-10": {title: "初回の観測と保全物を再照合する", verifies: ["R-04","R-05","F-02","F-03"], text: "初回観測後の版印を同一内容で交換、巨大化、欠損から出現、同版で変更予定なしでも交換。検査を通さず、更新の再読にも上限が効くことを確認。保全前・保全中・復元検証失敗・検証済み保全物の改変を分け、対象の置換ゼロ、外部効果の有無に対応する failed / partial、保全の真偽・未試行順と現物を照合。"}
	"T-11": {title: "計画列と公開順を一致させる", verifies: ["R-03","R-04","R-05","F-02"], text: "既知旧版または欠損の版印、版印より辞書順で後の通常資産の欠損、別の既知旧資産、既知の旧スキルと退役ファイルを混在させる。同版の対照も置く。予定配列・effects、実呼出し順、mode と保全内容、実績配列、リンク経由の除外、旧スキル警告と版警告なしを確認。"}
	"T-12": {title: "退役前・退役中・退役直後の障害", verifies: ["R-05","F-03"], text: "保全後の通常変更中、退役開始前、退役未確認と確認後の例外、全退役後の版印着手前で停止。D-06 の partial / 6、backup、各対象の順・状態・重複なし、残る候補、旧版または欠損のままの版印と not_attempted、退役の実績と警告、再診断の残差を照合。"}
	"T-13": {title: "版印が見えても完了と決めない", verifies: ["R-05","F-03"], text: "版印の作成・置換について公開結果不明、確認後の後処理失敗、最終 verify 失敗を注入。partial / 6、unknown と succeeded の区別、実績配列、保全・退役の効果、現物、再送・自動復元なしを確認。"}
	"T-14": {title: "独立した利用先で往復を確認する", verifies: ["R-01","R-02","R-03","R-04","R-05"], text: "新規 wheel を非 editable で隔離導入し、絶対パスの CLI で Git 外の --version、パッケージのメタデータ、同梱版印・inventory と新規導入先の show を比較。別の見本で 0.9.16 の既知バイトを使い、計画→保全付き更新→show の match と非 init_only 全 current→dry-run の変更・退役予定ゼロ→再適用 unchanged・effects 空・追加保全なし。未来版の人工例は拒否。別 root、宣言、利用者ファイルの不変も確認。"}
}
verification: """
	新規の単体例は tests/unit/{domain,infra,application,presentation}/ の該当層に test_issue764_* として置き、結合は tests/integration/test_issue764_installation.py に置く。隔離した一時 Git、既存の test_issue413_assets.py、test_issue421_claude_skill_retirement.py、test_issue756_release_0_9_17.py の例と fixture、偽の GitHub を使う。外部 CLI 試験は一時環境への wheel 導入を試験内で行う。実製品、共有ツール、実 GitHub、個人の常駐に触れない。
	各手順は対応する T の意図した Red → 最小変更 → Green → 整理後の再確認。指定 command に加えて当該手順で追加した単体試験を実行し、必要な例の未収集・skip は完了としない。手順の status と report.md に結果・終了値・変更パス・コミットを記録し scope check。審査時の pin と進捗更新を区別する。
	親指定の回帰は uv run pytest tests/unit/domain tests/unit/infra tests/unit/application tests/integration/test_issue413_assets.py tests/integration/test_issue421_claude_skill_retirement.py。最終は同一 SHA で全件。並行の工程表と循環の変更が入った場合も既存の表示・診断を保持する。
	"""
rollback: "提供側の変更を依存の逆順で戻す。単独配布や消費側の移行はしない。更新中断時は D-06 に従い保全物と実績を照合し、旧 CLI の逆更新や版印だけの修正を行わない。"
exit: "Phase A は scope check と仕様審査の合格記録で統括に返す。実装後は全 T、K1、最終品質ゲート、PR の CI と統括によるマージまで。通常コマンドへの適用、配布ガイドと切替は後続。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様化のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_9bbf47c3e53d で起動した値の記録。"}
		impl: {task: "Phase B S-01〜06", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "親計画と model-effort/policy.md §2。全手順を版の表、実ファイルと障害注入で自動検証できる。"}
		gate: {task: "Phase C 最終品質ゲートと PR 作成", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "同方針の実装と同じ選択基準で別担当にする。"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		code: {role: "K1 更新の判定を公開順変更前に審査", after: "S-04", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_primary: {role: "最終の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終の追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}

// 関門
gates: {
	checkpoints: "K1 のみ。phase_a_base から S-04 完了 SHA までを review-run で execution.reviews.code が審査。欠損の誤認と方向拒否の抜けをファイル公開順の変更前に検出する。合格して S-05 へ進む。"
	scope: "phase_a_base から S-06 完了候補までの全差分。版印の安全な再読、退役と部分結果、共有の描画の回帰を含む。仕様と最終は各回同一対象で review-run の両審査を並行実行。主審合格、未確認範囲なし、追加 P0/P1 の修正または証拠付き反論、最終は同じ clean SHA の全試験が exit 0。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	records: "report.md は正本の自動保存。Git の記録専用変更はない。"
	second_opinion: "review-run"
	route: "統括指定と model-effort/policy.md §2 により仕様と最終の追加は openai gpt-6.3-astra high。ChatGPT・Oracle・Deep Research は使わない。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_9bbf47c3e53d）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。このリポジトリ固有の明示指示により同一候補の最終品質ゲートと PR の CI 合格を確認した統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
