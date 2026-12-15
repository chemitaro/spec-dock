package spec

goal: "閲覧で版を一度知らせる。常駐・登録同期・コミット検査の判断材料が増えていないことも同じ変更で確かめる。"
phase_a_base: "936abe701cc6e0ad4ca4cea5398ddf5f1d2004ca"
method: """
	sdd。epic-00763 の slices.iss-00765、after は完了した iss-00764（PR #769）。親 R-01・03・04・05・06 と F-01・03・05 の担当分を requirement.cue の各見出しで対応付けた。本人の決定、基点の二つの経路表・設定内部の解決、版観測と描画、常駐の時計と CI の二種類の起動試験から方式を決めた。実環境で版をずらす実験は不要。
	一人の実装担当が既存の観測と共通の描画を使い、同じ経路表で例外側まで検証できる。常駐と CI は回帰確認に限定できるので分割しない。iss-00766 には通常変更と撤去の分類および対象閲覧との境界を渡す。
	"""
steps: {
	"S-01": {title: "全経路を分類して通知の対象を識別できる", realizes: ["R-01","R-02","R-04","R-05","F-02"], status: "todo", session: "impl", text: "D-01。T-01・02 で全行・両経路・未分類検出を確認し、既存のハンドラ選択は不変。", command: "uv run pytest tests/unit/commands tests/cli_runtime/test_issue436_every_command.py"}
	"S-02": {title: "一回の版観測から方向に合う一行の案内を作れる", realizes: ["R-01","R-03","F-01","F-03"], status: "todo", after: ["S-01"], session: "impl", text: "D-03・04。T-03・04 で版の表、文脈ごとの引用と出力を照合し、A の回帰も通す。", command: "uv run pytest tests/unit/application/test_issue765_guidance.py tests/unit/presentation tests/unit/domain/test_issue764_versions.py tests/unit/infra/test_issue764_marker.py tests/integration/test_issue764_installation.py"}
	"S-03": {title: "通常の閲覧で失敗時にも版を一度知らせる", realizes: ["R-01","R-02","R-03","F-01","F-02","F-03"], status: "todo", after: ["S-02"], session: "impl", text: "D-01〜04。T-05〜07 と T-09 の通常経路で root、呼出し数、既存結果と版警告が一致し、実験・早期診断はそのまま。", command: "uv run pytest tests/unit/commands tests/unit/application/test_canonical_experiment.py tests/cli_runtime/test_issue765_reads.py tests/cli_runtime/test_issue476_scope_render.py tests/cli_runtime/test_issue440_schema3_stops.py tests/cli_runtime/test_issue715_experiment_guidance.py"}
	"S-04": {title: "設定と二経路の閲覧を、実際に選ばれた対象に結び付ける", realizes: ["R-01","R-02","R-03","R-04","F-01","F-02","F-03"], status: "todo", after: ["S-03"], session: "impl", text: "D-01〜04。T-02・08・09 と既存全 leaf を通し、対象なし・先行・解決後失敗の区別を確認。ここで K1。", command: "uv run pytest tests/unit/commands tests/cli_runtime tests/integration/test_issue413_shim.py tests/integration/test_issue765_reads.py"}
	"S-05": {title: "登録先の版差と本体交換が独立であることを確認する", realizes: ["R-02","R-04","F-02","F-04"], status: "todo", after: ["S-04"], session: "impl", text: "D-05。T-10〜12 で公開範囲、既読、登録別の保存、終了75の有無を対照し、既存のサービス境界も通す。", command: "uv run pytest tests/cli_runtime/test_issue765_resident.py tests/unit/application/test_dashboard_http.py tests/cli_runtime/test_issue529_dashboard_server.py tests/cli_runtime/test_issue530_serve_service.py tests/cli_runtime/test_issue430_canonical_sync.py tests/integration/test_issue691_service_version_missing.py"}
	"S-06": {title: "二つの CI 起動経路でコミットだけが判定されると確認する", realizes: ["R-02","R-03","R-05","F-03","F-05"], status: "todo", after: ["S-05"], session: "impl", text: "D-04・06。T-13〜15 の SHA、警告・違反、終了値を照合し、親指定回帰を通して全 T の証跡を揃える。", command: "uv run pytest tests/unit/application/test_canonical_check.py tests/cli_runtime/test_issue765_commit.py tests/integration/test_issue434_ci_check.py tests/integration/test_issue434_workflow_sample.py"}
}
tests: {
	"T-01": {title: "経路表の全件照合", verifies: ["R-01","R-02","R-04","R-05","F-02"], text: "D-01 の期待行を実装の分類から生成せず、LEAF_PATHS、MUTATING_LEAF_PATHS、CANONICAL_HANDLERS、REPOSITORY_INDEPENDENT_HANDLERS と双方向に照合。84・通常27+41・先行16・交差6、通常外の変更4、installation、utility、raw と設定の枝を確認。仮の未登録 leaf、片方の経路の欠落、重複や変更区分の入替えで差を検出できること。"}
	"T-02": {title: "先行の応答・辞退と通常の選択", verifies: ["R-02","R-04","R-05","F-02"], text: "D-01 の6件すべてで実引数の両側を通す。sync は registered 単発・loop・detach と単独、dashboard 3種は名前あり・なし、todo list は全件・指定・省略、show は owner/name/id と host 付き、/ を含む不正値、単一 id。先行のエラーは通常に流さない。S-01 は選択と分類、S-04 は対象閲覧だけ観測1回、他は0回まで検証。個人設定や起動処理は隔離・代替する。"}
	"T-03": {title: "版の向き、判定不能と読取量", verifies: ["R-01","R-03","F-01"], text: "版印だけ違う 0.9.9 と 0.9.10 の両方向、同版で他資産だけ改変、未知のハッシュの正式な旧版、末尾 LF なし、64・65バイト境界、不正 UTF-8、欠損、リンク、読取拒否・交換注入、0.0.0+unknown と欠損の同時発生。D-03 の無通知または全コード・全キー・null・理由優先を照合。既存の上限・リンク試験に加えて観測1回、追加の資産走査・通信・書込なし。"}
	"T-04": {title: "安全な次手と引用", verifies: ["R-03","F-01","F-03"], text: "D-03 の全分岐を通常と HTML 成功の描画、JSON で比較。更新候補の事前照合、凍結等の除外、計画と保全条件、逆向き・不明時の更新案内禁止を検査。空白・両引用符・逆斜線・シェル記号を含む root は実行せず shlex で対象引数を復元。改行、行区切り、疑似資格情報と引数境界で秘匿が起きる例は一行と ROOT への退避、JSON の秘匿、未検証バイト不出力を確認。"}
	"T-05": {title: "選択先と再実行", verifies: ["R-01","R-02","R-03","F-01","F-02"], text: "通常閲覧27件で解決後に業務処理を代替して観測順・一度の実行と警告を照合。通常変更41件は同じ入口で追加観測も新規拒否もなし。実際の active show 等で cwd の下層、--project と cwd の版を逆にした2組、別 worktree 列挙、--offline、CI=true、版印の欠損→一致→旧版の連続呼出しを試す。対象外に警告を持ち越さず、既存の snapshot 条件と Git・正本・通信記録を対照。"}
	"T-06": {title: "成功、計画、失敗、部分結果と例外の保持", verifies: ["R-01","R-03","F-01","F-03"], text: "同じ業務結果に一致と不一致を与え、版警告一件以外の v2 全項目、終了値、stdout、既存 stderr を対照。dry-run の成功・失敗、元から複数警告のある結果、失敗の戻り値、partial / 6 と効果は注入も使う。解決後に CanonicalCommandError、GitProcessError、OSError 等を発生させて recovery と native Git 表示を保持。実際の scope render 成功と不完全なページで stdout は HTML のみ、版行は stderr に一度。--json は各例で一つかつ stderr 空。"}
	"T-07": {title: "版より前の受付と実験診断", verifies: ["R-02","R-03","F-02","F-03"], text: "Git 外の -V / --version、-h / --help、help、completion 3種、構文違反、OS 非対応、非 root の --project、catalog 内、宣言欠損・不正・schema 3 は既存結果。doctor --raw は早期診断と正常宣言の通常診断を分ける。実験印ありの許可4件・禁止例、実験の cwd と指定先を変えた例、保護エラーを確認。実験案内に版補修なし。通常 checkout からの experiment list は通常閲覧。"}
	"T-08": {title: "todo settings の内部解決", verifies: ["R-01","R-02","R-03","F-02","F-03"], text: "利用者層のみ（Git 外・解決不能）、schema 3、実験、解決済みの一致と旧版、別の --project、リンク不備、設定警告・例外で既存の層、診断と終了値を対照。解決は一度、成功した root だけ観測し、open_repository 失敗にも一件。"}
	"T-09": {title: "外部 CLI と shim で入口を確認", verifies: ["R-01","R-02","R-03","F-01","F-02","F-03"], text: "一時 wheel の非 editable 導入先を PATH の先頭に置き、外部 console と薄い shim から同じ旧版の見本を閲覧。版・対象・終了値・警告の数を比較し、同版・逆方向も確認する。installation show と update の既存の計画・拒否診断は expect-current の有無で二重化せず、init / uninstall も今回の観測対象外。S-03 では通常の入口、外部確認は S-04。"}
	"T-10": {title: "混在した登録先の一覧と閲覧", verifies: ["R-02","R-04","F-04"], text: "専用の登録簿と snapshot で一致・旧版・凍結扱いの旧版・欠損を同時登録し、版だけをそろえた対照と比較。起動、一覧、公開と非表示、名前付き閲覧、HTTP の表示内容と既読 POST の成功・不正 Origin の拒否、既読の永続先、サーバー記録の作成と停止後の消去を確認。非表示を凍結の代用にしない。"}
	"T-11": {title: "本体再読と配布物変更の区別", verifies: ["R-04","F-04"], text: "T-10 の混在で偽時計を進める。起動版 A に対して配布物だけ交換し再読 A、A→不明→A は再起動も交換通知もなし。A→別版、A→不明→再確認でも不明はサービスで停止後75、前面は同種の通知一度で次の tick に進み明示停止で0。起動版不明も確認。実パッケージ交換の既存隔離試験を併用。"}
	"T-12": {title: "登録同期が旧版を飛ばさない", verifies: ["R-02","R-04","F-04"], text: "同じ4区分を一時 Git・専用登録簿と bare remote で構成。登録の単発と loop の周期（偽時計で有限回、run_cycle_once）で保存可能な変更の反映・状態を登録別に照合。凍結例は既存の自動保存対象だけとする。別途一件を保留にして理由と他の保存を確認。登録解除と独立管理は実処理を代替して追加観測なし。"}
	"T-13": {title: "作業ツリーとコミットを逆転", verifies: ["R-02","R-05","F-05"], text: "他の違反がない Git で、指定コミットが現行・作業中が既知旧版と、その逆を作る。HEAD 既定と HEAD 以外の --commit で解決 SHA、version_file、valid、warnings、終了0を確認。旧版コミットだけ既存形式の警告一件。作業中の宣言を壊しても検査結果に混ぜない。"}
	"T-14": {title: "CI の警告と違反を分ける", verifies: ["R-03","R-05","F-03","F-05"], text: "版印に inventory で確認した既知旧版、未知の別版、同じ版に空白を追加、デコード不能、欠損、リンクを使う。D-06 の順に版警告数1/1/0/1/0/0、終了0/7/7/7/7/7。別資産の改変と既知旧版の併存でも違反と警告を残す。text と v2 の既存の形、分類、failures と recovery を確認。"}
	"T-15": {title: "検査を起動した本体の出所", verifies: ["R-02","R-05","F-05"], text: "提供側 workflow とスクリプトの SHA 検証、dirty・不一致の拒否、wheel の digest 行、検査対象 HEAD と JSON を確認。利用側見本から抽出した導入行を偽 pipx で実行し v タグと版印の一致、タグなし相当の導入失敗を確認。後続は通常の成功時のみの step であることを照合し、検査行は隔離 wheel を使って別に実行する。実際のタグ取得や Actions 実行はしない。"}
}
verification: """
	S-01 の表と受付試験は tests/unit/commands、S-02 の新規試験は指定の application と tests/unit/presentation、以降は各 command の test_issue765_* と既存の該当試験に置く。各手順で新動作は対象例の Red → 最小変更 → Green → 整理後再確認。保存すべき動作は既存試験と対照例を使い、初めから通る回帰も区別して記録する。必要な例の skip・未収集は完了に数えない。
	一時 Git、偽 GitHub、専用の利用者設定と状態領域、隔離した wheel とサービス代替を使う。実製品、共有 CLI、個人の常駐、実 GitHub には試験で触れない。既存の等値・件数・順序検査を緩めず、正常例に不足する版印だけを補う。手順ごとに status と report.md に変更パス・実行結果・終了値・コミットを記録し scope check で照合する。進捗変更と審査時の pin は区別する。
	親の指定は uv run pytest tests/unit/commands tests/unit/presentation tests/unit/application/test_canonical_check.py tests/cli_runtime tests/integration/test_issue434_ci_check.py tests/integration/test_issue434_workflow_sample.py tests/integration/test_issue691_service_version_missing.py。最終は同一 SHA で全件。
	"""
rollback: "後続が依存する前に展開を止め、提供側の変更を依存の逆順で戻す。後続があれば先にその依存を解消する。既存の登録簿・設定・版印・保存状態は書き換えない。iss-00764 の調査と逆更新防止は残す。"
exit: "Phase A は scope check と仕様審査を通し report.md に記録して統括へ返す。実装後は全 T、K1、最終品質ゲートと PR の CI を経て統括がマージする。変更停止、運用手順と切替は後続。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様化のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_953e36258957 で起動した値。"}
		impl: {task: "Phase B S-01〜06", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "親計画と model-effort/policy.md §2。全経路、出力、偽時計と Git の対照で自動検証できる。"}
		gate: {task: "Phase C 最終品質ゲートと PR 作成", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "同方針の実装と同じ基準で別担当を置く。"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		code: {role: "K1 閲覧と例外経路のコードレビュー", after: "S-04", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_primary: {role: "最終の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終の追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}

// 関門
gates: {
	checkpoints: "K1 のみ。phase_a_base から S-04 完了 SHA までを execution.reviews.code が review-run で審査する。共通の受付、例外と描画の誤分類・漏れを常駐と CI の回帰確認に進む前に検出する。合格後 S-05 へ。"
	scope: "phase_a_base から S-06 完了候補までの全差分。経路と表示の互換性、観測の安全性、常駐と CI の独立性を含む。仕様と最終は review-run で同じ対象を両者が並行審査。主審合格、未審査範囲なし、追加の全 P0/P1 は修正または証拠付き反論。最終は同じ clean SHA で全試験 exit 0。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	records: "report.md を正本で自動保存する。Git の記録専用変更なし。"
	second_opinion: "review-run"
	route: "統括の明示指定と model-effort/policy.md §2。仕様と最終の合否は実装・仕様作成と別会社、追加は openai gpt-6.3-astra high。ChatGPT・Oracle・Deep Research は使わない。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_953e36258957）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。リポジトリ固有の明示指示に従い、同一候補の最終品質ゲートと PR の CI 合格を確認した統括だけがマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
