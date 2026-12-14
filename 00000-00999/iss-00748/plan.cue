package spec

goal: "測定前の依頼を固定し、試行の判断を追記して、一つの参照から両方を再確認できることを配布 CLI まで検証する。"
phase_a_base: "4055eb6de198587bb3ee8c3e95e5c8225c091d6d"

// 実装 step。各 step は指定 T がすべて意図した理由で Red になり、実装後に通り、観測結果を記録したところで完了。区切りは S-04 だけ。
steps: {
	"S-01": {title: "依頼の全項目を一つの版として検査する", realizes: ["R-01","R-02","R-04","F-01"], status: "todo", session: "impl", text: "D-02。T-01・02。domain で受理と着手不可の境界を確認。許可の判定を持ち込まない。", command: "uv run pytest -k 'issue748 and terms'"}
	"S-02": {title: "依頼と判断を一意にたどれる行にする", realizes: ["R-01","R-03","R-05","F-01","F-02"], status: "todo", after: ["S-01"], session: "impl", text: "D-03・05。T-03〜05。行の生成と全履歴検査を独立の期待バイト・参照と比較し、別版・別試行を区別。", command: "uv run pytest -k 'issue748 and rows'"}
	"S-03": {title: "同じ clone で検証済みの一行だけを公開する", realizes: ["R-01","R-03","R-05","F-01","F-02","F-03"], status: "todo", after: ["S-02"], session: "impl", text: "D-04〜06。T-06〜08。application と infra の呼出結果・効果を実 Git、実ファイル、障害注入で照合。CLI の公開は次の手順。", command: "uv run pytest -k 'issue748 and store'"}
	"S-04": {title: "通常側の CLI で提案を固定し、判断を記録・参照できる", realizes: ["R-01","R-02","R-03","R-04","R-05","F-01","F-02","F-03"], status: "todo", after: ["S-03"], session: "impl", text: "D-01〜06。T-09〜12・14。入口、help、文字・JSON と実終了値、既存7操作と隔離を照合。全件を列挙する CLI 試験にも3操作を追加する。文書との突合は S-05 で完結する。ここでコードレビュー。", command: "uv run pytest -k 'issue748 or issue715 or issue716 or issue717 or issue440_g1_contract or issue440_schema3 or issue436_every_command or cli_vnext_contract or help_completion_vnext'"}
	"S-05": {title: "配布した手順で提案止まりと判断の追跡を再現する", realizes: ["R-01","R-02","R-03","R-04","R-05","F-01","F-02","F-03"], status: "todo", after: ["S-04"], session: "docs", text: "D-07。T-13。提供元、目録、新規 consumer、最後にこの worktree の対象4文書を照合。iss-00747 の保全先・診断に依存しない。", command: "uv run pytest -k 'issue748 or provider_distribution or issue436_docs or cli_docs_vnext or experiment_docs'"}
}
tests: {
	"T-01": {title: "terms の正常入力を再現", verifies: ["R-01","R-02","R-04"], text: "通常依頼の参照と H、全ヘッダ、七欄と統括確認を全値比較。40桁・64桁の Git ID と sha256 の混在、費用ゼロ、負と小数の閾値を受理。許可を示す入力の追加は拒否。"}
	"T-02": {title: "terms で一項目ずつ不足を検出", verifies: ["R-01","R-02","F-01"], text: "頭、B1〜B7、入れ子の各項目を個別に削除・空白・異型にする。適宜、未確定、十分に小さい、反証条件なし、保持と変更の外形の重複（正規化差も）、非正回数、負費用、各 check が false、相対パス・短い SHA・余分なキー・重複・bool・異常文字・深度8と9を検査。"}
	"T-03": {title: "rows で三結果と全項目を保持", verifies: ["R-03","F-01"], text: "原文の別々の実験で10 mm→7 mm、9 mm、3行目欠測を用い、証拠の版・2行目と3行目、判断者、次の処置まで全値比較。Z、+09:00、負の時差を保存。各項目の欠落、時差なし、存在しない日、未知の結果、無効な基準と支持、欠測と反証を拒否。stop の証拠の各組の有無、片方だけ欠ける組、停止以外の判断、支持・反証への変更、予約試行 ID の測定への流用も正負両面で確認。"}
	"T-04": {title: "rows の版と消費の推移", verifies: ["R-01","R-03","F-01"], text: "初版、同一試行の複数判断、別試行、予算だけ変更した新版、同名試行を順に追加。旧判断の参照不変。重複 ID、飛び版、旧版追記、別依頼の H、累計減少、残りの増量を拒否。到達と超過の累計を保ち残り0を確認。"}
	"T-05": {title: "rows の正規バイトと連鎖", verifies: ["R-03","R-05","F-02"], text: "多言語・引用符を含む履歴を独立に直列化し行数・LF・全 H と --ref 相当の抽出を照合。空、末尾途中、空行、入替え、他 ID 行、未知版、再ハッシュした不正対応、旧 H 指定時の末尾喪失は正しい履歴として返さない。"}
	"T-06": {title: "store と提案・台帳を照合", verifies: ["R-01","R-03","R-05","F-01","F-02"], text: "登録前に提案のみ保存、予約なし、登録前の測定判断不可。実 clone で create 後に両基点の Git ID と生の commit 本文 H を別々に確認。ID、Issue、W、code、base の各不一致、initial との混同、印・リンク・実体・remote の異常、未完了・removed は測定判断を拒否。登録前の異なる提案を保存したまま一致する新版に記録できる。stop は台帳・実験実体・正本の読取を失敗させる代役を置き、呼出なしを検査する。"}
	"T-07": {title: "store の保護・競合・容量", verifies: ["R-05","F-02"], text: "親・ファイルの symlink、hardlink、特殊物、権限、所有者、別 mount、別名、直前差替えを実体又は境界の代役で再現し外の目印を照合。1・2・64 MiB の境界と超過を各検査単位で確認。別プロセスから同時追記、remove との競合で排他拒否、元行不変、重複なし。"}
	"T-08": {title: "store の失敗段階と履歴を照合", verifies: ["R-05","F-03"], text: "親作成途中、一時物の作成・書込・同期・再読、rename 前後、親 fsync、再読、後片付けに障害を注入。元履歴又は完全な一行追加だけ。効果なしの5と適用済み・不明の6を区別し、残存物、応答喪失後の参照照合、同じ版・判断の再投入拒否を確認。"}
	"T-09": {title: "CLI の受付と実験内拒否", verifies: ["R-02","R-04","R-05","F-01","F-02"], text: "help、completion、全件表、schema 3 拒否（既存77件に3件追加）、ID・H、重複・不足・期待値指定、TTY、stdin の複数 object、各オプションの組合せ。W、S、配下、双方への --project、壊れた印でも入力を読む前に拒否。許可4操作と worktree 保護を維持。"}
	"T-10": {title: "CLI で固定・記録・参照を区別", verifies: ["R-01","R-02","R-03","R-04","R-05","F-01"], text: "計画、--yes と dry-run の併用、実行、history 全件と --ref を文字と JSON で照合。T-02 の不足は --yes でも拒否。計画で場所を作らず、実行後の判断参照で当時の版が返る。いずれも許可なし、worker 起動なし。"}
	"T-11": {title: "CLI の拒否・秘匿・途中失敗", verifies: ["R-03","R-05","F-01","F-02","F-03"], text: "未知の履歴・参照、未登録、削除済み、破損、競合、Git 障害、公開後の障害で2/3/4/5/6の該当する終了値、原因、段階、effects と現物を比較。認証情報風の人工文字列と URL を入力・既存行・パス・例外に混ぜ、変形保存も stdout/stderr への漏れもない。"}
	"T-12": {title: "CLI の正本と既存操作の独立性", verifies: ["R-01","R-03","R-04","R-05","F-02"], text: "同一 clone の通常 checkout 二つと同じ Issue の二実験で参照を往復。別 clone に同じ ID だけあっても行 H が違えば参照できない。新操作前後の records、両印、W・S、正本、Git の index・ref、選択・登録・同期状態、diff・compare の固定値、adopt 計画、通信記録を比較。履歴の有無を変え既存7操作を回帰。clean・save・discard の各 remove 後、show は未知、history は以前と同じ、測定判断の追記は拒否。"}
	"T-13": {title: "新しい配布先で架空の記録を一巡", verifies: ["R-01","R-02","R-03","R-04","R-05","F-01","F-02","F-03"], text: "pytest 内で新しい wheel を一時環境に非 editable 導入。installation init した同じ consumer で案内の JSON 例を使い、提案だけの状態と、登録済み fixture での判断追記から削除後の参照までを再現。stop の未照合と証拠の例、B1〜B7、観測不能・矛盾の文意確認、許可なし、再照合、証拠保全、部分失敗、日誌は参照のみの記述を確認。全84件、目録の旧値保持、提供元・配布物・dogfood の一致を検査。"}
	"T-14": {title: "CLI で未測定と実体異常の停止を一行に残す", verifies: ["R-02","R-03","R-04","R-05","F-01","F-02","F-03"], text: "提案固定後の不足、成果作成前の時間切れ、測定途中の隔離喪失、壊れた印、別リンク、S 欠損、台帳の破損・途中・削除済みを再現。通常側で停止の根拠、欠落の null、実際の消費と残り（不明な軸の対の null と下限維持を含む）、判定不能と未照合、次の処置を history --ref で確認。測定の要件を満たさない行の自動変換なし。stop でも根拠欠落、誤 ID・版・H、再送、履歴破損、競合、実験内呼出を拒否し、公開後の失敗は6。"}
}
verification: """
	新規試験は test_issue748_*.py。S-01〜03 は指定の -k で対応する T を拾う名にする。S-04 では test_cli_vnext_contract.py、test_help_completion_vnext.py、test_issue436_every_command.py、test_issue440_schema3_stops.py、test_issue440_g1_contract.py を含める。S-05 で test_issue436_docs.py と test_cli_docs_vnext.py の全件照合を84件に更新する。既存検査は弱めない。
	試験専用の一時 HOME・XDG・state root、使い捨てのローカル Git と gh 代役で外部通信を遮断。架空データだけを使い、実際の実験・実験 worker・利用者環境の更新は行わない。各 step の Red→Green、コマンド、件数、終了値、確認した実体を report.md に記録。必要な試験の未収集・skip は合格にしない。
	"""
rollback: "新規記録を停止し、履歴と既知の参照、証拠を非公開で保全。製品側を戻しても従来の台帳に移し替えず、既存履歴の削除・再生成・自動再送を行わない。"
exit: "Phase A は spec-review 合格を report.md に記録して引き渡す。製品は全 T、区切り、最終品質ゲート、PR の CI の合格と統括の確認・マージで完了。"

// モデルと推論。~/.agents/libexec/model-effort/policy.md §2（2026-12-14）
execution: sessions: {
	spec: {task: "Phase A 仕様化のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_4e0ca55ad174 で起動した値の記録"}
	impl: {task: "Phase B S-01〜04", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "CLI と記録の境界を自動試験で検証できる"}
	docs: {task: "Phase B S-05", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "配布案内とその契約試験を担当"}
	gate: {task: "Phase C 最終品質ゲートと PR 作成", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "検証可能な実装と同じ基準で A・B とは別起動"}
}
reviewers: {
	specification: {primary: "anthropic claude-opus-5-5 high", additional: "openai gpt-6.3-astra high", substitute: "なし"}
	checkpoint: {after: "S-04", primary: "anthropic claude-opus-5-5 high"}
	final: {primary: "anthropic claude-opus-5-5 high", additional: "ChatGPT Latest Extra High", substitute: "openai gpt-6.3-astra high"}
}
// 関門
gates: {
	checkpoints: [{after: "S-04", scope: "基点から S-04 までの全差分。記録の同一性、公開途中の障害と実験内拒否を code-review で確認し、合格後に配布案内へ進む。"}]
	scope: "4055eb6de198587bb3ee8c3e95e5c8225c091d6d から S-05 完了までの全差分。実装は OpenAI の4手順が多数なので区切りと最終の合否は Anthropic。全 T を含む同一 SHA の全コマンド exit 0 と合否担当の合格が必要。追加の P0/P1 も修正又は証拠で反論する。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","security-baseline","api-contract","compatibility-regression","reliability-recovery","integration-boundaries"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	second_opinion: "chatgpt"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_4e0ca55ad174）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。同一 SHA の最終品質ゲートと PR の CI の合格を確認した統括だけがマージする。仕様・実装担当はマージしない。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
