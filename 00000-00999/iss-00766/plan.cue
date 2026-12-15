package spec

goal: "変更の受付から切替先の確定、途中停止と再開までを、操作結果と現物の両方で確かめる。"
phase_a_base: "e049501bcd0c6d29adb0d5cbaa1cb37f84ccf133"
method: """
	sdd。epic-00763 の slices.iss-00766。after は完了した iss-00765（PR #772）。親 R-02 は子 R-01〜04、親 R-03・05 は子 R-06、親 R-04 は子 R-05、親 F-01〜04 は同番号、親 F-06 は子 F-05 で対象部分を扱う。
	同じ版判定と結果の境界を使い、既存の入口と5操作の検査点に限定できる。分割せず一人が順に実装し、途中で切替と部分結果を審査する。iss-00767 へ配布手順と全体の切替演習を渡す。
	"""
steps: {
	"S-01": {title: "現物の観測から変更停止の診断と復旧を組み立てる", realizes: ["R-01","R-04","R-05","F-01","F-02"], status: "todo", session: "impl", text: "D-01・06。T-01・02。新しい診断と既存の閲覧・更新の表示を対照する。", command: "uv run pytest tests/unit/application tests/unit/presentation tests/unit/domain/test_issue764_versions.py tests/unit/infra/test_issue764_marker.py"}
	"S-02": {title: "通常変更41経路と uninstall を業務処理前に止める", realizes: ["R-01","R-05","R-06","F-01","F-02","F-03","F-05"], status: "todo", after: ["S-01"], session: "impl", text: "D-01・02・06。T-03〜06。成功 fixture の版印を整え、受付、例外と撤去後の契約を確認する。", command: "uv run pytest tests/unit/commands tests/cli_runtime/test_issue436_every_command.py tests/cli_runtime/test_issue765_reads.py tests/cli_runtime/test_issue440_schema3_stops.py tests/cli_runtime/test_issue715_experiment_guidance.py tests/integration/test_issue413_assets.py tests/integration/test_issue764_installation.py"}
	"S-03": {title: "通信せず固定 commit の版を判定する", realizes: ["R-02","R-05","F-01","F-02","F-03"], status: "todo", after: ["S-02"], session: "impl", text: "D-03・06。T-07。実 Git と異常応答の両方で読取りと診断を確認する。", command: "uv run pytest tests/unit/infra tests/unit/application -k 'version or marker or issue766'"}
	"S-04": {title: "Start と switch の切替前後で版と選択を確認する", realizes: ["R-02","R-04","R-05","F-03","F-04"], status: "todo", after: ["S-03"], session: "impl", text: "D-04・06。T-08〜10。変更前と操作済みの違いを固定し K1 へ。", command: "uv run pytest tests/cli_runtime/test_issue440_g1_work_start.py tests/cli_runtime/test_issue440_g1_branch_lock.py tests/cli_runtime/test_issue440_g3_branch.py tests/integration/test_issue440_g3_git_boundary.py tests/integration/test_issue440_g1_start_processes.py"}
	"S-05": {title: "作業ツリーの作成・hook・削除で対象を固定し後続を止める", realizes: ["R-02","R-03","R-04","R-05","F-01","F-03","F-04"], status: "todo", after: ["S-04"], session: "impl", text: "K1 合格後。D-04〜06。T-11〜14。配置、実行先、解除済みの状態とリンクの有無を確認する。", command: "uv run pytest tests/cli_runtime/test_issue440_g3_worktree.py tests/cli_runtime/test_issue440_g3_worktree_bootstrap.py tests/cli_runtime/test_issue440_g3_worktree_remove.py tests/cli_runtime/test_issue429_canonical_link.py"}
	"S-06": {title: "外部 CLI と shim から拒否、保全と再開を実証する", realizes: ["R-01","R-02","R-03","R-04","R-05","R-06","F-01","F-02","F-03","F-04","F-05"], status: "todo", after: ["S-05"], session: "impl", text: "D-01〜06。T-15〜17、全 T と親指定の回帰を実行し、同一候補の検証に渡す。", command: "uv run pytest tests/unit/commands tests/unit/application tests/cli_runtime tests/integration/test_issue413_shim.py tests/integration/test_issue440_g3_git_boundary.py"}
}
tests: {
	"T-01": {title: "比較の全結果", verifies: ["R-01","R-05","F-01","F-02"], text: "同版、0.9.9 と 0.9.10 の両方向、版印だけ違う例、本体欠落・不正、missing、invalid（LF なし・過大・不正文字）、unsafe（親・末端リンク、複数リンク）、unreadable、changed を表にし、公開値と拒否の有無を照合。全資産列挙・通信は呼ばれない。"}
	"T-02": {title: "一行と v2、復旧", verifies: ["R-04","R-05","F-01","F-02","F-04"], text: "全 location と向きで D-06 の code、両版・null、理由、正しい root、該当時の SHA、next_step と復旧一件、false 二つを照合。空白、引用符、改行、非 UTF-8 パス、秘密らしい値を含む例で無害化、stderr の版行一つ、JSON 一つと stderr 空を検証。部分結果と既存警告も対照。"}
	"T-03": {title: "全経路と入口での効果ゼロ", verifies: ["R-01","R-06","F-01"], text: "test_issue765_routes の独立表と LEAF_PATHS、MUTATING_LEAF_PATHS、VERSION_POLICY を突合。通常 change 全41件を通常・dry-run、両方向・不明・一致で駆動し、解決後のハンドラ呼出しを計数。不適合は failed / 3、effects 空、GitHub・Git 変更・hook・保存処理ゼロ。一致の対照は到達を確認。新規未分類・誤分類を検出する。"}
	"T-04": {title: "実際の root と拒否順序", verifies: ["R-01","R-05","F-03"], text: "二つの root で cwd の配下から --project を指定し旧版と一致を反転。無指定、厳密でない root、Git 外、構文エラー、非対応 OS、実験（cwd と明示先）、不正宣言、schema 3、catalog 内を対照。先行拒否に版案内なし。一致でも writer、期待値、offline、確認、予約の既存拒否を維持。"}
	"T-05": {title: "撤去と復旧の分離", verifies: ["R-01","R-06","F-01","F-02","F-03"], text: "uninstall の --target と --project の競合、片方だけ、両者同一を確認。--expect-current 有無、適用・計画、両方向・欠損で期待値照会・資産列挙・退役・保全ゼロ。同版で既存の保全と撤去に成功し、再撤去は test_issue413_assets の unchanged を missing / 3 に更新。保護対象、退役数、バックアップの検査は残す。"}
	"T-06": {title: "閲覧・独立・例外経路の回帰", verifies: ["R-01","R-06","F-02","F-03"], text: "二経路6件の両側を照合。単独 sync の停止と --registered、loop、detach の独立、先行例外での再分岐なしを確認。閲覧成功・失敗・HTML、settings、raw 診断、実験の許可済み診断、utility、init、show、update を比較。既存の警告数と終了値、成功した閲覧 dry-run の planned、逆更新拒否、改変・保全・確認不足の拒否を維持。"}
	"T-07": {title: "commit 内の版印の境界", verifies: ["R-02","R-05","F-01","F-02","F-03"], text: "40・64桁 OID、両方向と一致、欠損、リンク・親の異種・gitlink、64 / 65 バイト、壊れた本文、応答不正・長さ違い・timeout を試す。過大時本文取得ゼロ。OID と実行環境を記録し、replace、外部 Git 環境、欠損 object の promisor と偽 remote で置換・通信なし。作業中の現物を参照しない。"}
	"T-08": {title: "切替前の拒否と同版の対照", verifies: ["R-02","R-05","F-03"], text: "元だけ一致させ、新規 --base と既存 --branch の Start、branch switch で先だけ旧・新・不明にする。計画・適用とも固定 SHA 付き終了3。照会と書込みを区別し branch、HEAD、選択、リンク、ラベルの変更ゼロ。同版の成功と unchanged、branch create が別版起点でも版では止まらない例、CANONICAL_BASE_HAS_SPECS の優先を確認。"}
	"T-09": {title: "起点の移動とロック", verifies: ["R-02","R-04","F-03","F-04"], text: "解決後に base の名前を移しても固定 SHA を使用。対象 branch の移動・消失をロック内で検出し checkout なし。Start の作成後に tip が変われば作成済み効果を残す。既存の競合、timeout、native stderr、不明な Git 効果と選択保持を回帰。"}
	"T-10": {title: "checkout 後と選択の途中での変化", verifies: ["R-04","R-05","F-04"], text: "実 Git の post-checkout または境界への注入で現物だけ旧版・欠損にし Start と switch の partial / 6 と固定 SHA、checkout succeeded、現物の HEAD を照合。Start は選択消去前・後、公開後にも注入し、該当する選択だけ残り、未着手の公開・リンク・GitHub 変更なし。変更前なら終了3。"}
	"T-11": {title: "配置前と add 後", verifies: ["R-02","R-04","R-05","F-03","F-04"], text: "worktree create で先だけ旧・新・不明なら計画も適用も親ディレクトリ、ref、登録、リンクを作らない。作成 branch の移動と add 後の版交換では実施済み効果、実在パス、終了6、リンク未実行を確認。同版のリンク成功と未移行起点の既存警告も確認。"}
	"T-12": {title: "実行先だけ不適合", verifies: ["R-03","R-05","F-01","F-03"], text: "bootstrap は元一致・対象のみ旧・新・不明を計画と適用で確認。Makefile 再捕捉中の版交換を含め偽 make の開始ゼロ、対象の root を表示。同版で明示確認と offline 制約を残し、成功と開始後の失敗を対照。"}
	"T-13": {title: "削除先だけ不適合", verifies: ["R-03","R-04","F-03","F-04"], text: "remove は対象のみ旧・新・不明、--unlock、--discard-ignored、計画・適用でも対象とロックを維持。解除後だけの版交換では unlock succeeded、remove not_attempted、登録と現物あり、終了6。同版で dirty、ignored、確認、main・自分自身の拒否と正常削除を確認。"}
	"T-14": {title: "保護と観測の区別", verifies: ["R-01","R-03","F-03"], text: "bootstrap と remove は元一致のとき実験・catalog 対象を従来の固有診断で拒否し、対象再解決時の交換も検出する。第三の旧版 worktree は一覧・予約観測だけでは阻害しない。canonical link / remove の元不一致では他 root のリンクも無変更。元一致では従来の付随処理と保護を確認。"}
	"T-15": {title: "二つの入口から同じ結果", verifies: ["R-01","R-02","R-03","R-05","F-01","F-02","F-03"], text: "新規 wheel の非 editable 導入先を PATH 先頭にし外部 console と薄い shim で両方向・欠損・一致、--project と cwd の逆転、--target 競合、切替先・hook 先だけ不適合を照合。対応する leaf で --offline、--yes、--dry-run、CI=true、確認前の計画、text と JSON を試し、mock の呼出し記録と現物の前後差も確認。"}
	"T-16": {title: "進行中の finish と再試行", verifies: ["R-01","R-06","F-02","F-05"], text: "隔離した進行中の選択で版差を作る。finish は保存待ち・GitHub 照会と変更・選択解除ゼロ。許可済みの既知旧版の見本だけ show、update の計画、外部保全付き適用、show で再確認し、明示した再試行で既存の完了条件と解除を確認。別 root は拒否のまま。台帳参照や凍結免除なし。"}
	"T-17": {title: "常駐・CI と既存成功経路", verifies: ["R-06","F-05"], text: "test_issue765_resident、test_issue765_commit、test_issue436_every_command を含め、混在登録の保存と表示、本体交換時の終了75、commit の既知旧版警告と不正資産終了7、同版で全 leaf の既存業務判定を維持する。"}
}
verification: """
	各手順で該当する T の失敗を先に確認し、最小の変更後に同じ試験と command を通す。既存の回帰は通った状態を保持する。追加試験は tests/{unit,cli_runtime,integration} の test_issue766_*.py 等に置き、command の外に置いた分も対象パスを明示して実行。Red、Green、実行範囲、差分、SHA、未完了を report.md に残す。
	一時 Git・bare remote、偽 gh、隔離した HOME と XDG、偽 hook・時計を用いる。実 GitHub、個人の登録・常駐、実製品への操作は行わない。正常 fixture は対象の初回 commit に配布版印を含める。元からある欠損、旧 schema、実験、履歴や差分を比較する反例は保持し、版以外が目的の検査を入口で失敗させたまま合格としない。
	各段階で spec-dock scope check iss-00766 を通す。S-06 の command は親指定回帰。最終は同一の clean な候補で make lint と uv run pytest の終了0、審査、PR の CI を確認する。
	"""
rollback: "展開を止め、後続依存を解消した上でこの Issue の変更を逆順で戻す。先行の版観測と閲覧通知は残す。実行済み操作は effects と保全先を照合し、選択・Git・正本・版印を自動で戻さない。"
exit: "Phase A は scope check と仕様審査、正本 report.md への記録後に統括へ返す。実装後は全 T、K1、最終品質ゲートと PR の CI に合格して統括がマージする。実環境の更新は含まない。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様作成と仕様審査", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が今回の仕様担当に指定した起動値。"}
		impl: {task: "Phase B S-01〜06", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "親計画と model-effort/policy.md §2。自動試験で確かめられる CLI と Git の変更を一人が担当する。"}
		gate: {task: "Phase C 最終品質ゲートと PR 作成", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "同方針の実装と同じ選定基準で別担当を置く。"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		code: {role: "K1 の合否", after: "S-04", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		code_secondary: {role: "K1 の追加審査", after: "S-04", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終の追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "仕様・K1・最終の各回の並行追加審査", provider: "google", backend: "gemini-web", model: "neon", effort: "指定なし"}
	}
}
gates: {
	checkpoints: "K1 のみ。phase_a_base から S-04 完了 SHA までを審査。共通受付と固定 commit、操作済みの効果が残る契約を確認してから S-05 へ進む。"
	scope: "最終は phase_a_base から S-06 完了候補までの全差分。仕様・K1・最終は review-run で各回同じ対象を並行審査。主審合格、未審査範囲なし、追加の全 P0/P1 の修正または証拠による反論、最終は同じ SHA の全試験 exit 0 を要する。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	records: "正本 report.md で自動保存。Git の記録専用変更なし。"
	second_opinion: "review-run"
	route: "統括指定で各関門の追加は openai gpt-6.3-astra high。さらに Gemini 4 Neon を review-execution.md §1 に従って予約・入力確認・承認し並行実行。effort と billing 引数なし。中断時は recover のみ。結果の場所か未取得理由と対象外資料を記録。ChatGPT・Oracle・Deep Research は使わない。"
	merge: "agent"
	merge_permission: "2026-12-14 本人「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。同一候補の最終品質ゲートと PR の CI 合格を確認した統括だけがマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
