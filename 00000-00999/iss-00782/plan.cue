package spec

goal: "Epic A（前提 Issue なし）。共通保存の結果と CLI の読取・回収・完了が同じ親の履歴に一致し、C が接続できる。"
phase_a_base: "215e5cb7a70f16643d09f99b3d612aa3e6dd44fc"
method: "sdd。既存の履歴、排他、配布試験を使い、一つの状態遷移を固定時計と人工カタログで検証できる。書込と読取を同じ Issue に保ち、A1〜3 を順に確かめる。"
steps: {
	"S-01": {title: "A1 回答と回収の履歴を復元・検査する", realizes: ["R-03","R-04","R-07","F-05"], status: "todo", session: "impl", text: "D-01・07、T-01〜03。旧例と新例の Python/CUE の合否、派生値、検査時の原文保護が一致。", command: "uv run pytest tests/unit/domain tests/unit/cue tests/cli_runtime -k todo"}
	"S-02": {title: "A1 未回収の変更と古い完了を拒む", realizes: ["R-03","R-04","R-05","F-03"], status: "todo", after: ["S-01"], session: "impl", text: "D-01・02、T-01・04・05。全親子遷移の成否、履歴、拒否時の入力不変が一致。", command: "uv run pytest tests/unit/domain -k todo"}
	"S-03": {title: "A2 一つの親に版を照合して保存する", realizes: ["R-03","R-04","R-05","R-06","R-07","F-03","F-04"], status: "todo", after: ["S-02"], session: "impl", text: "D-03・04、T-06〜09。HTTP を使わず共通処理を呼び、排他、保存 bytes、効果、変更記録と復旧案内を照合。", command: "uv run pytest tests/unit/application tests/unit/infra tests/cli_runtime -k todo"}
	"S-04": {title: "A3 単独と横断で未回収を見つけて読む", realizes: ["R-04","R-05","R-06","R-07","F-05"], status: "todo", after: ["S-03"], session: "impl", text: "D-05・06、T-10〜12。list と show、件数、絞込、警告、テキストと JSON で同一の受取対象が分かる。", command: "uv run pytest tests/unit/domain tests/unit/application tests/unit/infra tests/cli_runtime -k todo"}
	"S-05": {title: "A3 CLI で回収して反映後に閉じ、公開契約を揃える", realizes: ["R-03","R-04","R-05","R-06","R-07","F-03","F-04","F-05"], status: "todo", after: ["S-04"], session: "impl", text: "D-02〜07、T-13〜16 と既出例。公開 leaf と3文書は同じ手順で追加し、下記 static_update を行う。隔離した CLI・保存結果・配布先が一致し、実装差分と引継ぎを確定。", command: "uv run pytest tests/unit/domain tests/unit/application tests/unit/infra tests/cli_runtime -k todo", extra: "uv run pytest tests/unit/cue tests/unit/commands tests/cli_runtime tests/unit/infra/test_issue436_docs.py tests/integration/test_cli_docs_vnext.py tests/integration/test_issue748_distribution.py"}
}
tests: {
	"T-01": {title: "同秒で訂正と追記を分ける", verifies: ["R-03","R-04","R-07"], text: "added だけの親で同秒に甲、乙、回収1、丙、回収2。history 全体の answer_index は null→1→2→2→4→4、answer_state は none→pending→pending→collected→pending→collected。ID は回収1から追記まで不変、回収2で更新。先頭末尾の空白、複数行、絵文字、同文の再入力、旧操作を挟む例も比較。"}
	"T-02": {title: "Python と実 CUE の拒否集合", verifies: ["R-03","R-04","R-07","F-05"], text: "tests/fixtures/todo の旧例と A、AE、AC、AECAC、ACAE、完了・取消・再開の例。E/C 開始、AA、ACC、ACE、状態逆転、pending で解決・延期、子 answered、誤主体・役割・target・fields・時刻・本文の型、空・Unicode 空白・NUL、C の note、UUID の欠落・版・variant・大文字・重複、A/E への ID 混入を一つずつ壊す。tests/unit/cue/test_todo_type_parity.py で全件の集合一致、unmatched なし。"}
	"T-03": {title: "破損と旧形式", verifies: ["R-07","F-05"], text: "todo check は正常0、不正7とファイル・欄、cue.status=checked を確認。cue 不在は警告と Python 判定。壊れた UTF-8、孤立サロゲート、誤型でもクラッシュ・回答の診断出力なし。旧 note は回答にならず、未知欄は書込後も残る。"}
	"T-04": {title: "回答可能な親と変更制限", verifies: ["R-03","R-05","F-03"], text: "全 kind と有効な登録主体の組、題だけ、六項目、束、延期中・境界時刻、閉状態、子を比較。pending で D-02 の全既存操作を親・子・一括の各入口から試し拒否。collected で延期と問いの各差替えは拒否、タグ更新と子の追加・編集・完了を許可。"}
	"T-05": {title: "回収した版に限り親を閉じる", verifies: ["R-04","R-05","F-03"], text: "pending で ID 不在・旧 ID は STATE、回収済みで欠落・古い ID は STALE。done の主体違い、無効 choice、cancel の理由欠落、未完の子を個別に検査。最新 ID で子を個別または一括処理、完了・取消を別例で成功させ、reopen 後に追記。従来の未回答完了と子には不要な ID を拒否。"}
	"T-06": {title: "対象と版を固定する", verifies: ["R-03","R-06","R-07","F-03"], text: "D-03 の4要素から独立に計算し、同一 bytes でも別 repo・別 catalog・別相対名で変わり、整形だけの変更でも変わること。repository 不明も試す。版欠落の回答、再確認関数の拒否、別版では変更なし。成功は置換した bytes からの版と次の show が一致。"}
	"T-07": {title: "同時書込の両順序", verifies: ["R-03","R-04","R-05","R-06","F-03"], text: "固定時計と排他の前後で同期し、同じ版での訂正2件は1件だけ成功。訂正先行なら旧版 collect は拒否、省略なら訂正後を回収。回収先行なら旧版の訂正を追記にしない。追記先行なら done は拒否、done 先行なら追記拒否。別担当が再回収した後、旧 ID の done/cancel は一括有無とも無変更、最新 ID なら従来の子規則で成功。"}
	"T-08": {title: "誤保存を防ぐ", verifies: ["R-03","R-06","R-07","F-03"], text: "未発見、月重複、id・月不一致、未知 schema、todos・月・ファイルのリンク、非通常ファイル、対象と別親の衝突の写しを独立に用意。対象の写しでは回答・回収・既存の回答歴ありの変更を拒否。別親の写しは妨げず警告。外側の読書きなし。"}
	"T-09": {title: "公開の前後で失敗を注入", verifies: ["R-06","R-07","F-03","F-04"], text: "ロック失敗、置換前に snapshot 差替え、公開途中不明、確認後の失敗、changeset の書込失敗、正常、予定で各々 bytes・changeset 件数・効果を比較。partial 6 は succeeded/unknown を区別。成功応答を捨てても show で1回だけ確認でき、自動再試行なし。"}
	"T-10": {title: "状態と集計", verifies: ["R-05","R-06"], text: "期限を過ぎた blocking の pending、回収後、延期、未回答、閉状態を混在。既定・open・answered・all の集合、先頭群と期限順、全絞込との積集合、該当0件でも絞込前の件数、上限・Scope・summary と overdue/due_soon を比較。"}
	"T-11": {title: "登録先の分離", verifies: ["R-06","R-07","F-05"], text: "別 repo に同じ親 ID と別文。横断・反復 --repository・単独で ref と本文を照合。hidden、重複、読取不能、未登録、不正な記録、登録簿破損を加え、D-06 の正常行・警告・停止を区別。"}
	"T-12": {title: "同じ親を ID と REF で再読", verifies: ["R-04","R-05","R-06","F-05"], text: "show ID、子経由、show REF の text・JSON を T-01 と照合。制御文字と合成のマスク対象を含め、旧文・回収区切り・版の出力、一覧の印、残りの子0件でも pending で完了案内がないこと、回収後に裸の done を出さないことを検査。"}
	"T-13": {title: "CLI で回収から完了まで通す", verifies: ["R-03","R-04","R-05","R-06","F-03","F-04"], text: "共通処理で回答と訂正。CLI で show→collect --expect-revision（予定→実行）→一覧から消失→追記→再回収→実際の受取内容を人工の反映先と照合→done --by agent --expect-collection と --record→再開。省略時の最新回収、予定 ID・古い ID、二重回収、失敗時の text・JSON・終了値と親子の保存結果も比較。"}
	"T-14": {title: "受付と経路", verifies: ["R-06","R-07"], text: "help・補完・全 leaf の列挙、change 経路、schema 3・実験 checkout の拒否。REF・子への collect、横断・主体指定、版・UUID 形式違反は exit 2。test_cli_vnext_contract、test_help_completion_vnext、issue436・440・765 等の独立検査を維持。"}
	"T-15": {title: "新旧の読み書き", verifies: ["R-07","F-05"], text: "実装前の固定版と候補の非 editable wheel を別々の隔離環境で使う。旧 CLI が旧親を読め、pending・回収済み・完了後の親を list で警告除外、show・変更で拒否し bytes を保つこと。候補は双方を読め、旧親で従来の操作が可能。"}
	"T-16": {title: "公開契約と静的資産", verifies: ["R-06","R-07"], text: "test_issue436_docs、test_cli_docs_vnext、test_issue748_distribution と下記手順で全 leaf、3文書、inventory の新旧ハッシュ、配布物、対象限定、保全の一致を確認。"}
}
static_update: """
	Phase B の S-05 のみ。実装開始時に基点と未変更の3文書の bytes を記録。作業ツリー外の未使用ディレクトリに候補 wheel と隔離 venv を作り非 editable で導入。隔離した新規 consumer と旧版からの更新 consumer で公開契約と復元可能なバックアップを検証する。実在の利用先・共有本体・他の作業 worktree は更新禁止。
	同じ候補の外部 console の版・help と対象を再確認。A の実装 worktree の絶対ルートだけを --target とし、既存の物理親の下に新しい外部 --backup-dir を指定して installation update --dry-run --json。変更が spec-dock/docs/ の reference_cli.md、README.md、cli-redesign-guide.html だけ、既存編集・作成・廃止なしと確認してから同じ指定で --dry-run を --yes に替える。版違い、対象外の差分、未知の編集なら適用前に統括へ。保存された旧 bytes、更新先と provider の bytes、Git 差分を照合。手編集や結果不明時の再実行をしない。
	"""
verification: """
	固定時計、一時 checkout と専用 state、偽の外部境界を使い、実在 todo・常駐 47800・launchd に触れない。直接通信0件、無変更は対象と周辺ファイルおよび changeset の前後比較。各手順で対象 T の Red→最小の実装→Green→整理、指定試験（extra 含む）と make lint の成功を確認。必要例の未収集・skip は不可。status と scope check、対象、コマンド、終了値、手順のコミットを report.md に記録する。
	C に共通保存・再確認関数・版の計算・状態と失敗の対応表・人工例を渡す。C が GET と保存履歴、一覧3群・時刻・訂正と追記・題だけの旧親・六項目直後の選択肢と推奨理由と回答操作の DOM を照合する。A の試験だけで画面を合格としない。D1 に文書3件の更新後のハッシュと利用手順の残りを渡す。
	"""
mobile: "採用（本人が t-5cwq で iphone を選択、2026-12-16）。統括が採用を記録した。以下は記録として残す戻し方：mac なら Epic plan.mobile に従い親と B・C・D の390px専用条件を外し check・再審査。A の通常試験はどちらでも維持。"
rollback: "新たな回答を止め、互換 reader を残して履歴と同期状態を保全し、未回収分を照合する。回答歴を削らず修正版に進む。静的更新の失敗は残存差分と外部バックアップを確認し、戻すときは3文書と provider・inventory・公開契約を一緒に戻す。"
exit: "Phase A は scope check と仕様審査を記録して統括へ。製品の完了は全 T、最終品質ゲートと PR CI の合格、統括のマージ。公開・実環境への導入は別管理。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様作成のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_132514aa5caf で起動した値"}
		impl: {task: "Phase B S-01〜05", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "Epic の a と model-effort/policy.md §2。保存と入出力を人工例で自動比較できる"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "同じ検証を独立した担当が再現する"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "仕様・コード・最終の各回に並行追加", provider: "google", backend: "gemini-web", model: "neon", effort: "指定なし"}
	}
}
// 関門
gates: {
	checkpoints: "全手順なし。親計画に従い記録と CLI の全差分を一括で最終審査する。"
	scope: "phase_a_base から S-05 後の clean な候補 HEAD までの全差分と受理仕様。並行作業取込時は共通部分の整合を再確認する。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	records: "canonical の report.md を自動保存。Git の記録専用変更なし。"
	second_opinion: "review-run"
	route: "統括指定により仕様・最終とも Opus 5.5 high 主審、追加 GPT-6.3 Astra high。別途 Gemini 4 Neon を並行実行（effort と billing は渡さない）。review-execution §1 の予約、preview 全件照合、承認、recover のみの復旧、未取得理由記録を守る。ChatGPT・Oracle・Deep Research は使わない。"
	pass: "同じ対象で主審検証済み合格、追加の全 P0/P1 の修正または証拠付き反論、未確認範囲なし。2回で残れば統括へ。最終は同一 SHA で全試験 exit 0、マージ前に PR CI 合格を確認。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_132514aa5caf に引用）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。本リポジトリで最終品質ゲートと PR CI の合格を確認した統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
