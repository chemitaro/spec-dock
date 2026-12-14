package spec

phase_a_base: "442f9dfba4769d97d8cbbdc4f1e2e07e0b147853"
goal: "廃止済みの登録を予行・解除し、次の登録同期と todo 集約で当該行による障害が消えることを隔離環境で示す。"
steps: {
	"S-01": {title: "対象を特定し予行と拒否を返す", realizes: ["R-01","F-01"], status: "todo", after: [], session: "impl", text: "AC1・2・6、D-01〜03。T-01・02 と公開コマンド一覧、help、引数、実験保護の試験合格で完了。適用は S-02 まで閉じる。途中レビューなし。", observation: "CLI の v2 と text、試験用ディレクトリの前後差分", command: "uv run pytest tests/cli_runtime/test_issue744_unregister.py tests/cli_runtime/test_cli_vnext_contract.py tests/cli_runtime/test_issue436_every_command.py && make lint"}
	"S-02": {title: "排他中に登録と状態だけを除去する", realizes: ["R-01","R-02","F-01","F-02"], status: "todo", after: ["S-01"], session: "impl", text: "AC1〜4・6・7、D-02〜04。T-01〜04 の適用、競合、障害注入と通常 remove 回帰が通れば完了。途中レビューなし。", observation: "registry と状態の実ファイル、ロック競合、scheduler fake の呼出履歴、effects", command: "uv run pytest tests/cli_runtime/test_issue744_unregister.py tests/cli_runtime/test_issue430_canonical_remove.py tests/cli_runtime/test_issue430_canonical_sync.py && make lint"}
	"S-03": {title: "同期・todo の復旧案内から解除までを検証する", realizes: ["R-01","R-02","R-03","F-01","F-02"], status: "todo", after: ["S-02"], session: "impl", text: "AC1〜7、D-01〜05。T-05・06、配布資料、全条件の対応と隔離 consumer での案内確認を担当し、下記コマンド成功で完了。途中レビューなし。", observation: "同期・todo の text と JSON、再集約、wheel からの配布内容", command: "uv run pytest tests/cli_runtime/test_issue744_unregister.py tests/cli_runtime/test_issue430_canonical_sync.py tests/cli_runtime/test_issue550_todo_aggregate.py tests/unit/infra/test_issue436_agent_rules.py tests/integration/test_cli_docs_vnext.py tests/integration/test_issue413_wheel.py && make lint"}
}
tests: {
	"T-01": {title: "欠落の組合せと予行（AC1・2）", verifies: ["R-01"], text: "宣言だけ消して未保存ファイルを含む catalog を残す、catalog だけ消す、両方消す、main ごと消す。各々リポジトリ外から --yes なし、--dry-run、--yes --dry-run で text と JSON を検査。D-03 の全項目と全ファイル不変を確認。予行の effects はフォルダありなら registry と state、なしなら registry だけで、全要素が planned。なしでも state_path と state_present=false を照合。XDG の既定と --state-root の別 registry を混同しない。"}
	"T-02": {title: "誤対象を拒否（AC6）", verifies: ["R-01","F-01"], text: "D-01 の引数違反を各々 2、D-02 の拒否を各々 3 とし、予行・適用とも削除なし。未登録・再適用、同じ行2件、別表記・別 main、キー衝突の fake、壊れた registry・未知項目・重複キー、現存（宣言不正やリンク欠落だけの場合も）、実験印、EACCES、途中と末端の symlink・dangling、catalogs の転送先、別 catalog の state.json・壊れた状態・余計なファイルを含め、転送先も不変。"}
	"T-03": {title: "適用後の保存範囲（AC3・4）", verifies: ["R-02"], text: "T-01 全例を --yes で適用。状態あり・なし、空、cycle.lock のみを含めて結果と消滅を照合。最後の行でも scheduler 値と実ジョブ相当の fake は不変。同一 repo の別 clone と別 repo がある場合は並び・全フィールドと各状態も比較。残存する catalog・リンク・除外・ref・snapshot 不変、通常 remove の未保存拒否と最後の scheduler 除去も維持。"}
	"T-04": {title: "競合と途中失敗（AC3・4・6・7）", verifies: ["R-02","F-01","F-02"], text: "別プロセスの flock または同期点で registry と cycle の各競合、事前観測後の対象差替え・消滅・復旧、他行追加を再現。競合は busy、対象変化は拒否、追加行は保持。両ロックが書込から状態除去まで有効なことと解放を検査。古い一覧の同期で skipped/unregistered、state.json なし。replace 前、後の fsync、再読不能、状態の一部削除後に失敗を注入し、D-04 の終了値、効果順、残存物、復旧文を照合。"}
	"T-05": {title: "復旧から再集約（AC4・5）", verifies: ["R-02","R-03"], text: "消えた catalog と健全な別 repo で sync --registered と todo list --all-repositories、--repository、show REF の前後を実行。解除前は各診断と予行、解除後は登録同期と全件一覧が exit 0 で健全な行のみ。単体 sync、同期の複数失敗・異種の先頭失敗・partial、空白や引用符のあるパス、別 ROOT、権限障害、todo の duplicate、dashboard への非波及も D-05 に照合。text と JSON の案内に --yes を含めず、予行例が該当行を選ぶことを検証。"}
	"T-06": {title: "公開面と配布物（AC2・5・6・7）", verifies: ["R-01","R-03","F-01","F-02"], text: "新しい leaf を公開一覧、全コマンド試験、help と参照表に反映。AGENTS.md と provider の spec-dock skill の破壊操作に unregister を明記。説明に許可境界、予行、消失と退避、再登録、競合と部分失敗を記す。static-inventory.json の変更前 digest を known_old_sha256 に保持し、新規 wheel を一時環境に非 editable で入れ、隔離 consumer の help・配布 docs・skill と provider の一致を検査する。"}
}
verification: "Phase B は各手順で tdd に従い Red と Green、件数・コマンド・残件を report.md に記録。test_issue744_unregister.py は新設。HOME・XDG_STATE_HOME・state-root を一時領域に隔離し、Git はローカル、gh・scheduler は fake。実データ、実ジョブ、実 GitHub、利用者環境のインストールと dogfood の静的投影は変更しない。"
rollback: "不一致時は配布を止めて当該変更を戻す。既に消した同期状態はコードの巻戻しでは復旧しない。D-03・04 に従って個別に点検する。"
exit: "全 AC と品質ゲート合格後、統括が PR 作成後の CTO 通知、CI とマージを確認する。"
execution: sessions: {
	spec: {provider: "codex", task: "Phase A 仕様化", model: "gpt-6.3-astra", effort: "high", rationale: "統括が ctx_87ca0fb6c576 で起動した値。policy.md §2"}
	impl: {provider: "codex", task: "Phase B S-01〜03 の実装・試験・配布説明", model: "gpt-6.3-astra", effort: "medium", rationale: "統括指定。隔離したファイル操作と CLI で検証できる。"}
	gate: {provider: "codex", task: "Phase C 最終品質ゲートと PR 作成", model: "gpt-6.3-astra", effort: "medium", rationale: "policy.md §2 で実装と同じ選択基準。"}
}
gates: {
	checkpoints: "なし"
	scope: "phase_a_base から S-03 完了までの全差分。候補の同一 SHA で合否レビュー合格と統合試験を含む全コマンドの exit 0 を要求。仕様・報告は自動保存。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","security-baseline","api-contract"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	second_opinion: "none"
	merge: "agent"
	merge_permission: "2026-12-14 本人（iss-00735/plan.cue、統括依頼 ctx_3622239ae857）「うん、引き続きあなたの方で統括を引き継ぎ、そしてうん、お願いします。あなたの方で、うんですね、まあワーカーにタスクのですね、実装など割り振りする。そしてマージをしながら進めてください。このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。統括だけが closure.md の合格 SHA と PR HEAD の一致、github-pr-checks の合格（CI 実績あり）を確認してマージする。"
	before_merge: "PR 作成後、マージ前に統括が CTO（Orca msg_c803c55643f7 の送り手）へ PR を知らせ、通知の記録を残す。通知未了ならマージしない。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
reviewers: {
	specification: {primary: "anthropic claude-opus-5-5 high", additional: "なし", substitute: "なし"}
	checkpoint: "なし"
	final: {primary: "anthropic claude-opus-5-5 medium", additional: "なし", substitute: "なし"}
}
