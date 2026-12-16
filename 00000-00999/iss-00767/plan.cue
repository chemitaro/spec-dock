package spec

phase_a_base: "708f15795bd7445365ca94444cdcbc71feb11eaa"
goal: "epic-00763 の D として、配布物で判断し、許可された対象だけを切り替えて元に戻すところまでを隔離して再現する。"
method: "sdd。依存 iss-00766 までの公開契約と既存の wheel、偽 GitHub、常駐・CI 試験を使用できる。判断の変更や新たなサービスは不要。手順とその実証を一つの Issue とし、別 Issue には分けない。"

steps: {
	"S-01": {title: "配布文書と両スキルで変更可否と切替順を判断できる", realizes: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","F-01","F-02","F-03","F-04","F-05","F-06"], status: "todo", session: "docs", text: "D-01 の5資産、inventory と限定投影を整え、D-02〜06 を T-01 で照合。uv run pytest tests/unit/infra/test_issue767_docs.py tests/unit/infra/test_issue436_docs.py tests/unit/infra/test_issue551_todo_rules.py tests/unit/infra/test_provider_distribution.py tests/integration/test_issue756_release_0_9_17.py tests/integration/test_issue761_distribution.py が通り、見本と記入例に従い各分岐を説明できれば完了。区切りなし。"}
	"S-02": {title: "実行中の CLI の help から判断手順に到達できる", realizes: ["R-01","R-02","R-03","R-04","R-05","R-06","F-01","F-02","F-03","F-05"], status: "todo", after: ["S-01"], session: "impl", text: "D-01 の help 変更を T-02 で照合。uv run pytest tests/integration/test_issue767_distribution.py tests/unit/commands/test_issue765_routes.py tests/unit/infra/test_issue436_docs.py で wheel の help と新規導入、実出力・文書の整合を確認。区切りなし。"}
	"S-03": {title: "見本の一覧から切替表を作り、許可のない発行を検出できる", realizes: ["R-01","R-02","R-03","R-04","R-05","R-07","F-01","F-02","F-03","F-06"], status: "todo", after: ["S-02"], session: "impl", text: "T-03〜05 で混在、確認の時点、延期を再現。uv run pytest tests/integration/test_issue767_rollout.py tests/cli_runtime/test_issue765_resident.py tests/cli_runtime/test_issue440_g1_work_finish.py で表と実行記録を照合し禁止操作ゼロ、許可行での正の対照を確認。区切りなし。"}
	"S-04": {title: "許可した既存利用先に PR を届けて再開し、切り戻せる", realizes: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","F-01","F-02","F-03","F-04","F-05","F-06"], status: "todo", after: ["S-03"], session: "impl", text: "T-06〜09 を同じ隔離演習に結合し、T-10 と合わせ全体の証拠を記録。uv run pytest tests/integration/test_issue767_distribution.py tests/integration/test_issue767_rollout.py tests/integration/test_issue764_installation.py tests/integration/test_issue434_ci_check.py tests/integration/test_issue434_workflow_sample.py tests/cli_runtime/test_issue765_commit.py tests/cli_runtime/test_issue766_switch.py tests/cli_runtime/test_issue766_worktrees.py が成功し、観測表と回復後の照合を統括に渡せれば最終品質ゲートへ。中間区切りなし。"}
}
tests: {
	"T-01": {title: "配布内容と履歴", verifies: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","F-01","F-02","F-03","F-04","F-05","F-06"], text: "新しい test_issue767_docs.py で5資産の直前 SHA と過去値を基点から独立に固定し、現行バイト・履歴・投影と照合。新規導入の見本で台帳 JSON 例を読み、手順、条件、診断表と既存の84 leaf を突合。歴代記事、実験隔離と Artifact 公開条件を保持。"}
	"T-02": {title: "新しい wheel からの到達", verifies: ["R-01","R-02","R-03","R-04","R-05","R-06","F-01","F-02","F-03","F-05"], text: "test_issue767_distribution.py で D-01 の各 help と --help、同梱の版印、metadata、inventory、init した実ファイルを照合。show の JSON と分類、診断からの次手、単独と登録同期・commit 検査の違いを配布文と照らす。同版で直前の既知バイトを更新でき、未知編集は残る。"}
	"T-03": {title: "登録行を落とさず数える", verifies: ["R-01","R-05","R-07","F-01","F-03","F-05","F-06"], text: "test_issue767_rollout.py で dashboard list と個別の show から D-04 の表を作る。現行、旧版、逆方向、不正、欠損、同版改変、非表示、名前不明、読めない root、同一 repository の別 clone、linked worktree、未登録申告を含める。事前の正解行と独立に突合し、登録・repository・root 数と旧版∩凍結を含む内訳を確認。登録簿破損は別例で母数不明、集計中の GitHub 要求ゼロ。"}
	"T-04": {title: "凍結・未確認は発行ゼロ", verifies: ["R-02","R-03","R-07","F-06"], text: "同版と旧版それぞれで凍結、台帳未確認を再現。別 clone と linked にも適用し、割当後の凍結、根拠と矛盾、未同期も含める。閲覧は成立。禁止期間の依頼・割当・変更 argv（計画、削除を含む）と対象差分がゼロ。別例で意図的に禁止発行を記録したら検査が失敗する。解除決定だけ、追記したが共有前の各段階とも保留し、共有確認後に初めて更新対象に戻す。"}
	"T-05": {title: "未完了 worker と作業の区切り", verifies: ["R-02","R-03","R-04","R-07","F-03","F-06"], text: "変更可能な旧版で選択と未完了作業を用意。継続手段なしで延期、独立した対応 CLI があれば保存・選択と継続経路を確認。候補での finish 停止時は選択を維持し要求ゼロ。既存 test_finish_after_authorized_version_repair で復旧後の明示 finish も確認。"}
	"T-06": {title: "方向と実行先を取り違えない", verifies: ["R-01","R-02","R-03","R-04","F-01","F-02","F-03"], text: "外部 CLI と shim で明示 root と cwd を逆にし、版印だけ旧版、逆方向、判定不能の閲覧と通常変更・計画の出力と副作用を比較。許可済みの故障試験専用対象で逆更新の適用・計画、未知改変、不正な保全先は置換ゼロ。固定先だけずれた停止、実験と schema 3 の優先は既存回帰で照合。"}
	"T-07": {title: "更新と PR 検査", verifies: ["R-01","R-02","R-03","R-04","R-06","R-07","F-02","F-04","F-05"], text: "通常の旧版と解除済み旧版で D-05 を追う。別の更新用 branch で既知の複数資産を更新し、計画、backup/static の旧 bytes・mode、effects の版印末尾、差分の範囲を確認。ローカル PR 相当の commit を検査し利用 branch に反映。取り込み前の linked と別 clone は旧版のまま。更新後の dry-run は planned でも effects 空、残差なし。"}
	"T-08": {title: "タグとコミットの取り違え", verifies: ["R-05","R-06","F-05"], text: "見本の Install SpecDock を pipx stub で受け、要求したタグから対応する隔離環境を選び Check の実コマンドを走らせる。未提供なら検査未実施、同名で不対応の内容なら保留。提供側の SHA 固定は #434 の script 試験、未コミット差分を逆転させた指定 commit の警告0、不正資産7は #765 と合わせる。"}
	"T-09": {title: "切替・部分停止・復旧", verifies: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","F-03","F-04","F-05","F-06"], text: "子プロセスの PATH を切り替え D-05 の再開検査を通常先と解除先で通す。未更新先の警告と凍結先の不変を確認。別例で #764 の退役前後と #766 の checkout 後交換による部分結果を D-06 に照合。一巡の対象は更新差分全体の revert commit を対応本体で検査・反映し、元のバイト、版と分類、閲覧、通常変更の計画を再照合。"}
	"T-10": {title: "親の全受け入れを閉じる", verifies: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","F-01","F-02","F-03","F-04","F-05","F-06"], text: "最終全件で A の版比較・読取競合・保全と順序、B の全経路・既存失敗・HTML・常駐・同期・CI、C の主対象・切替先・hook・remove・部分結果と T-01〜09 を親 R/F 別に対応付ける。未実行の必須例を合格扱いしない。"}
}
verification: """
	各手順で対象を絞り、変更する振る舞いは Red → Green を記録。既存動作の実証には対照例を置く。#748、#761、#764 の配布試験を参考に、候補ソースから新規 wheel を作り全作業ツリー外の新規 venv に非 editable で導入。checkout の import を排し、絶対パスと shim の委譲先を確認。tmp_path の Git、ローカル bare、専用 HOME・状態・登録簿・保全先、偽 gh と常駐代替を使う。実サービスを起動せず、Dashboard 稼働版、公開範囲と既読、登録同期、終了75 の境界は #765・#691 の fake と合わせて判定する。
	本試験の候補は無加工。対応する旧本体も必要な一巡には、隔離したソース複製でのみ版を 0.9.16 にし、#756 の8資産を同 fixture の旧バイトに、必要な他の変更資産を基点バイトにそろえ、inventory の現行値と履歴を整合させた試験専用 wheel を別に作る。旧側 init で既存先を作り commit し、候補側で既知旧版と実測する。両輪とも版・metadata・inventory を検証。実タグや Git 履歴に依存しないよう必要な旧バイトをテストに固定する。これは切替手順の見本で、過去の CLI の実装や公開タグの互換性を主張しない。試験専用のタグ→wheel 対応は実環境と切り離す。
	演習では配布された例を入力にして担当の判断をテスト内で再現し、独立に作った期待表と比較する。全依頼、割当、実行前の argv、対象、時点、承認根拠を記録し、拒否された呼出しも発行に数える。履歴・対象バイト・選択・HEAD・偽通信・hook 記録で確かめる。許可後の通常変更の計画には、成功条件を整えた branch create --dry-run 等を用いる。別 root の不変は各操作の対象外の checkout、選択、利用者ファイルを比較し、同一 clone の共有 ref 更新と区別する。
	report.md に各手順の変更・検証と、候補 SHA、両 wheel の識別・ハッシュ、匿名の切替表、発行数、更新前後・復旧後の版と資産分類、PR 相当の検査 SHA と終了値、延期・解除・保留と他 root の比較を残す。試験の一時領域は結果を記録して片付ける。A〜C との契約不一致は検査を弱めず統括へ返す。
	"""
rollback: "演習では D-06。提供側の不具合は配布を止め、当 Issue の変更を依存の逆順に戻す。資産、投影と inventory を組で戻し、外部 wheel と全検査を再実行。実環境に適用しない。"
exit: "統括が親 R-01〜07・F-01〜06、先行3件と本件の審査・試験・統合証跡を突合する。実際の切替日、公開と製品別の適用は別作業。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様作成と審査", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "Orca 統括の今回の起動指定。実装を兼ねない。"}
		docs: {task: "Phase B S-01", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "親計画と model-effort/policy.md §2 の手順・スキル執筆担当。配布内容の検査も担う。"}
		impl: {task: "Phase B S-02〜04", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "同方針の自動試験可能な CLI と配布・結合試験担当。3手順で実装の主担当。"}
		gate: {task: "Phase C 最終品質ゲートと PR 作成", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "同方針により自動試験中心の実装と同じ選択基準。別セッション。"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "仕様と最終の各回の並行追加審査（Gemini 4 Neon）", provider: "google", backend: "gemini-web", model: "neon", effort: "指定なし"}
	}
}
gates: {
	checkpoints: "なし。新たな実行制御や移行を導入せず、配布内容を一巡の実証と合わせて最終審査する。"
	scope: "phase_a_base から S-04 完了候補までの全差分。仕様と最終は各回同じ対象で review-run を並行実行。主審合格、追加の全 P0/P1 の修正または証拠による反論、未審査範囲なし。最終は同一 clean SHA で make lint && uv run pytest が exit 0。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	records: "正本 report.md に自動保存。Git の記録専用変更なし。"
	second_opinion: "review-run"
	route: "統括指定と実装の主担当により追加は openai gpt-6.3-astra high。さらに Gemini 4 Neon を review-execution.md §1 に従い予約、preview 照合後に承認し並行実行。effort と billing 引数なし。中断時は recover のみ。各結果の場所か未取得理由と送信対象外を記録。ChatGPT・Oracle・Deep Research は使わない。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_28c9587ffb8d）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。同一候補の最終品質ゲートと PR の CI 合格を確認した統括だけがマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
