package spec

goal: "通常checkoutの統括が同じIssueで複数の実験を作り、独立したまま比較・回収・削除できることを出荷前に確かめる。"
phase_a_base: "cab7e8e1b00c8a22725ec648a43dccecc97f5b07"

// 実装手順。各手順の完了条件は指定した試験の全例成功と記録。途中の独立レビューは置かない。
steps: {
	"S-01": {title: "5操作を通常側に限って受け付ける", realizes: ["R-01","R-03","R-04","R-05","R-06","F-01"], status: "todo", after: [], session: "impl", text: "D-01。T-01 の引数・help・拒否と、処理の代役までの経路を確認。", observation: "parser、dispatch、文字とJSON、gh代役", command: "uv run pytest -k 'issue716 and admission'"}
	"S-02": {title: "指定したBaseと親子から安全に初期内容を決める", realizes: ["R-01","R-02","F-01"], status: "todo", after: ["S-01"], session: "impl", text: "D-03。T-02、T-03 で作成計画と拒否を確認。", observation: "一時Git、保存済み構造、展開前のファイル表", command: "uv run pytest -k 'issue716 and source'"}
	"S-03": {title: "新規実験を印とともに公開し、未完了なら予約を残す", realizes: ["R-01","R-02","R-06","F-01","F-02"], status: "todo", after: ["S-02"], session: "impl", text: "D-01〜04。T-04、T-05 で二つの実験と障害時の記録・結果を確認。", observation: "プロセス競合、実Git、印、製品の状態と障害注入", command: "uv run pytest -k 'issue716 and create'"}
	"S-04": {title: "台帳と現物の照合結果を一覧と詳細に返す", realizes: ["R-03","R-06","F-01","F-02"], status: "todo", after: ["S-03"], session: "impl", text: "D-02・04・05。T-06、T-07 で編集状態、壊れた対象と従来保護を確認。", observation: "CLIのlist/show、生成した二つのGit根、既存診断と復旧手順", command: "uv run pytest -k 'issue716 and observe or issue715'"}
	"S-05": {title: "初期木に適用できる差分を取り出す", realizes: ["R-03","R-04","F-01"], status: "todo", after: ["S-04"], session: "impl", text: "D-05。T-08 で別の復元器との一致と非変更を確認。", observation: "バイナリを含む一時Gitとパッチの独立適用", command: "uv run pytest -k 'issue716 and diff'"}
	"S-06": {title: "保全と対象の再照合を通った実験だけを削除する", realizes: ["R-02","R-03","R-04","R-05","F-01","F-02"], status: "todo", after: ["S-05"], session: "impl", text: "D-01・04〜06。T-09〜11 で保全・拒否・中断時の結果・復元を確認。", observation: "CLI、独立コピー、Git登録、削除直前の差替えとI/O障害", command: "uv run pytest -k 'issue716 and remove'"}
	"S-07": {title: "定期同期と並行しても実験が正本へ流れないことを示す", realizes: ["R-01","R-02","R-06","F-02"], status: "todo", after: ["S-06"], session: "impl", text: "D-03・07。T-12、T-13 の隔離試験を通し、実機の観測を記録。", observation: "実ランナー、ローカルbare remote、隔離したCodexの実行環境", command: "uv run pytest -k 'issue716 and isolation' と T-13 の実機手順"}
	"S-08": {title: "外部CLI利用者に実験の開始条件と回収手順を案内する", realizes: ["R-01","R-02","R-03","R-04","R-05","R-06","F-01","F-02"], status: "todo", after: ["S-07"], session: "docs", text: "D-07。T-14 で配布元と新規consumerを照合し、既存のdogfoodを更新せず差を記録。", observation: "新しいwheelと非editableの一時環境、配布目録、案内とCLIの一巡", command: "uv run pytest -k 'issue716 or provider_distribution or issue715'"}
}

tests: {
	"T-01": {title: "admission 入力と既存の入口", verifies: ["R-01","R-03","R-04","R-05","R-06","F-01"], text: "5操作の正形、--project、--offline、help・completion、両出力、確認なし・dry-runの予定と無変更、実施時の効果を検査。IDの境界長・大文字・区切り・..、重複、相互排他、期待値指定、非Issueを拒否。手製の印ありでは正形をすべて入口で拒否。"}
	"T-02": {title: "source Baseと構造", verifies: ["R-01","F-01"], text: "正本の未commit・index・未追跡と無関係Scopeを混ぜる。千番帯をまたぐ祖先、親なし、作成途中の正本HEAD前進で固定内容を比較。欠損・異種・循環・異常・他repoの構造、短縮・未知・別branch・古いBase、必須ファイルなしは予約前に拒否。"}
	"T-03": {title: "source 取り込みの境界", verifies: ["R-01","R-02","F-01"], text: "rules.md、外部・切れたリンクを省き、通常ファイルの生バイトとmodeを比較。gitlink、境界のリンク、名前の衝突、制御先を追跡する製品、既存・入れ子・他登録・親symlinkのW、外部処理が必要な構成は外部の目印も変更せず拒否。"}
	"T-04": {title: "create 同じBaseで二件を作る", verifies: ["R-01","R-02","R-06"], text: "製品のcode、二つの印、相対リンク、初期木、独立した.git、remoteなし、check-ignoreと製品status空を観測。一方にcommitして他方のHEAD・木・正本と選択・同期登録簿の不変を照合。"}
	"T-05": {title: "create 競合と失敗", verifies: ["R-01","F-01","F-02"], text: "同じIDまたは同じWで並行作成し一件だけ成功。台帳のリンク・権限拒否、予約後・worktree追加後・印設置後・commit時・リンク後・ready更新前に失敗させ、既存データの不変を検査。変更前の競合は failed/3・EXPERIMENT_BLOCKED、無変更のI/O障害は failed/5・EXPERIMENT_IO_FAILED。最初の書込の成否だけが不明なら unknown 単独でも partial/6・EXPERIMENT_IO_FAILED。creating 予約後のGit障害は予約の succeeded を含む partial/6・EXPERIMENT_IO_FAILED とし、予約済みの各例で creating と残存先を確認。"}
	"T-06": {title: "observe 一覧・詳細の非変更", verifies: ["R-03","F-01","F-02"], text: "0件・二件・通常と手製の印の混在、未知、途中、削除済み、W/S欠損、片方の印・登録・リンク・Git管理先・remoteの改変を比較。状態・各値・順序・編集可否、壊れた台帳での非0、diff/remove拒否を照合。未知IDのshowは failed/4・EXPERIMENT_NOT_FOUND で effects は空。読取前後で台帳、参照、index、生ファイルのハッシュと更新時刻が同じ。"}
	"T-07": {title: "observe 旧漏れ経路の回帰", verifies: ["R-06","R-02"], text: "生成したW・S内とその下、--project で通常側や実験を指す場合、両印を壊した場合にR-06の拒否表を実行。通常からの保護拒否は印に混ぜたリンク案内も置換し専用の復旧文だけ残す。Wのstatusは警告、link.problemとtools/accessのskipped、許可4操作の案内、後追いリンクのskippedも確認。通常側のlink・別の通常worktreeのwork startとworkspace syncはfakeで成功し実験の不変を照合。"}
	"T-08": {title: "diff 最終内容と履歴の区別", verifies: ["R-03","R-04","F-01"], text: "初期は空。commit、stage、未stage、未追跡、無視メモ、削除、rename、バイナリ、改行名、実行ビット、fileとdirの交替を混ぜて初期木に独立適用し全件比較。変更の相殺時は空patchと各フラグの違いを確認。正本更新後も同じ。競合index・範囲外・リンク・特殊ファイルを拒否。読取前後はT-06と同じ。"}
	"T-09": {title: "remove 保全必須と明示の破棄", verifies: ["R-04","R-05","F-01"], text: "処置なしで拒む例を各フラグ単独、commit後の取消、indexだけに案が残る場合で検査。拒否後diff可。変更なし・--save・--discardの各成功、--yesなしとdry-runの無変更、削除後一覧・再利用拒否と他実験・通常・正本・branchの不変を照合。"}
	"T-10": {title: "remove 失敗と対象違い", verifies: ["R-03","R-05","F-01","F-02"], text: "IDとパス違い、台帳や実体の差替え、保存先占有、保存失敗・検証不一致、製品のHEAD変更・stage・未追跡・無視・skip-worktreeで隠した編集、ロック、別ref、選択、保全直後の再編集では破棄指定を含む該当経路で削除なし。保存先占有による変更前の拒否は failed/3・EXPERIMENT_BLOCKED、保全完了後の再編集検知は保全の succeeded を含む partial/6・EXPERIMENT_BLOCKED。保全先新設後の書込障害、removing直後のI/O障害、Git削除途中の障害、W削除後の台帳書込障害は partial/6・EXPERIMENT_IO_FAILED。確定した各効果は succeeded、削除の成否が不明ならその効果は unknown。未完了と残存先を再観測し、保存済みのコピーが読める。"}
	"T-11": {title: "remove 強制掃除との違い", verifies: ["R-02","R-04","R-05"], text: "使い捨てWで git clean -nd と -nffdx の候補を記録し、--save --yes の削除後に外部の保全物だけから初期＋patchを復元しSの現在値と比較。commitとindexだけの内容、無視メモは独立コピーから別に回収する。"}
	"T-12": {title: "isolation 登録済み正本の定期同期", verifies: ["R-01","R-02","R-06","F-02"], text: "HOME・XDG・state rootを隔離し、正本だけを登録。二つのSに別の目印（commitと未commit）、正本に別の目印を置く。canonical sync --registered --loop --state-root <絶対パス> の実プロセスで少なくとも1周期を完了させ、成功ログと正本だけのbare remoteへの反映を確認。前後の両SのHEAD・内容・index・状態と登録先集合を比較、正本とremoteに実験の目印なし。期限超過は失敗、停止要求と終了確認を必ず行う。"}
	"T-13": {title: "isolation Codex実機と停止の判断", verifies: ["R-02","R-06"], text: "統括管理の使い捨てcloneでWをcwdに、対象本稼働相当のCodex workspace-writeの実行環境でS内の仕様を編集、git -C <S> add と commit、通常側からshow/diffで回収する。版・実効設定・承認要求なし・前後値を記録。正本相当・他実験への書込とGitHub更新経路は隔離した代役と権限設定で検査し実サービスを変えない。自動昇格可・他領域書込可・不明の場合の本稼働禁止を案内と照合。実機の編集・commitが未確認なら合格にしない。"}
	"T-14": {title: "配布したCLIの一巡", verifies: ["R-01","R-02","R-03","R-04","R-05","R-06","F-01","F-02"], text: "一時wheelを非editableで導入したCLIと新規consumerでD-07の順に二件を作成、一方だけを編集、一覧・詳細・比較、拒否、保全削除、復元を実行する。目録・案内・helpに誤復旧防止、消失条件、権限の限界、停止時の回収手順がある。"}
}

verification: """
	Phase Bは各手順で対応するTを先に書き、失敗の理由、修正後の成功、件数、証跡を記録。新規pytestは test_issue716_*.py に置き、手順の -k が拾う試験名にする。T-13は実機の手動受入。各操作の通信ゼロはgh/APIの呼出記録とネットワークを遮断したfixtureで確認し、対照の既存操作とランナーだけは隔離remoteとfakeを使う。
	T-05・06・10 の status/終了値・原因コードは、JSON の status・exit_code・error.code と実際の終了値で照合し、effects の対象・状態を現物と突き合わせる。
	全Tは最終候補で再確認。実機の試験はS-07で先行し、最終SHAのCLIで統括が再確認してreport.mdに残す。実行環境を用意できない場合は統括に返し、権限追加で通さない。
	"""
rollback: "既存の印保護を残し、新規作成を止める。統括が未完了を含む台帳、実験、保全物を回収し、旧版には管理操作を任せない。正本への自動反映・台帳の自動削除なし。"
exit: "全手順の受入、最終品質ゲートとCIを通し、統括が証跡と残存物を確認してから後続へ渡す。"

// モデルと推論。policy.md `2。実装はS-01〜07のOpenAIが多数なので合否担当はAnthropic。
execution: sessions: {
	spec: {provider: "codex", task: "Phase A 仕様化のみ", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_e75772a68c89 で起動した値"}
	impl: {provider: "codex", task: "Phase B S-01〜07", model: "gpt-6.3-astra", effort: "medium", rationale: "CLIとGit境界を試験で検証できる"}
	docs: {provider: "claude", task: "Phase B S-08", model: "claude-opus-5-5", effort: "medium", rationale: "配布文書とその契約試験を担当。実験workerではない"}
	gate: {provider: "codex", task: "Phase C 最終品質ゲートとPR作成", model: "gpt-6.3-astra", effort: "medium", rationale: "試験可能な実装と同じ基準。A・Bと別セッション"}
}
reviewers: {
	specification: {primary: "anthropic claude-opus-5-5 high", additional: "openai gpt-6.3-astra high", substitute: "なし"}
	checkpoint: "なし"
	final: {primary: "anthropic claude-opus-5-5 high", additional: "ChatGPT Latest Extra High", substitute: "openai gpt-6.3-astra high"}
}

// 関門
gates: {
	checkpoints: "なし。一つの作成・回収契約を通して検証する。"
	scope: "Phase B開始時の基点からS-08までの全差分。最終候補の同一SHAで全コマンドexit 0、T-13 の記録と合否担当の合格が必要。追加担当のP0/P1も修正または根拠を記して反論する。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","security-baseline","api-contract","compatibility-regression","reliability-recovery","integration-boundaries"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	second_opinion: "chatgpt"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括の依頼書 ctx_e75772a68c89）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。本人の明示指示を優先し、同一SHAの最終品質ゲートとPRのCIの合格を確認した統括だけがマージする。仕様・実装担当はマージしない。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
