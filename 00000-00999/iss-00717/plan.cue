package spec

goal: "比較から採否の検査、通常の保存・同期、保存版の照合までを一つの Issue で検証する。"
phase_a_base: "3a730c5b0099c1a87b8b7158bee7d566bb42222d"

steps: {
	"S-01": {title: "三方向の比較と固定値を作る", realizes: ["R-01","R-02","F-01","F-02"], status: "todo", session: "impl", text: "D-02・03。純粋な分類と実 Git の読取を分け、T-01〜03 で全行と無変更を検査する。", command: "uv run pytest -k 'issue717 and compare'"}
	"S-02": {title: "通常側の比較と採否の計画を公開する", realizes: ["R-01","R-02","R-03","R-06","F-01","F-02","F-03"], status: "todo", after: ["S-01"], session: "impl", text: "D-01・04・07。T-04〜06 で CLI 入口、候補検査と証跡を確認。実行側の完成までは書込要求を拒否する。", command: "uv run pytest -k 'issue717 and plan'"}
	"S-03": {title: "再照合して選択分だけを置換し、途中の効果を記録する", realizes: ["R-03","R-04","F-02","F-03","F-04"], status: "todo", after: ["S-02"], session: "impl", text: "D-05・07。T-07〜09 で排他と finally の挙動を確認。内部処理までとし同期確認のない成功経路を公開しない。", command: "uv run pytest -k 'issue717 and publish'"}
	"S-04": {title: "同期と事後照合までを結び、失敗時の回復を確かめる", realizes: ["R-04","R-05","R-06","F-01","F-02","F-04"], status: "todo", after: ["S-03"], session: "impl", text: "D-01・05〜07。T-10〜12 で本物の同期、期限・部分失敗と回帰を検査。ここでコードレビュー。", command: "uv run pytest -k 'issue717 or issue716 or issue715 or issue430 or issue432 or issue473'"}
	"S-05": {title: "配布手順と新規 consumer の一巡を検証する", realizes: ["R-01","R-02","R-03","R-04","R-05","R-06","F-01","F-02","F-03","F-04"], status: "todo", after: ["S-04"], session: "docs", text: "D-08。T-13。提供元と目録を更新し、隔離 consumer の確認後、D-08 の手順でこの worktree の dogfood 静的文書も同期・照合する。並行する iss-00747 の案内と両立することを確認する。", command: "uv run pytest -k 'issue717 or provider_distribution or issue716 or issue436_docs'"}
}

tests: {
	"T-01": {title: "compare で分類表を全件照合", verifies: ["R-01","R-02","F-02"], text: "欠落・空・異なる2内容・実行ビット違いを各軸にした直積で、独立した期待表と全行を比較。削除対編集、別追加、同じ変更、改名、同一文書の別行、異なる文書の片側変更、祖先・Markdown・省略リンク・バイナリ・改行名の可否と順序、固定値を確認する。"}
	"T-02": {title: "compare の原値と読取専用性", verifies: ["R-01","R-02","R-06"], text: "同じ Base の二実験を作り、一方に commit、stage、取消、未ステージ、未追跡、無視メモを混在。diff v1 を別実装で初期木に適用して E と照合。正本だけ前進した時の比較値と diff 不変を確認。繰返しと dry-run の前後でファイル・台帳・参照・index・選択・登録・同期要求・通信記録を照合する。"}
	"T-03": {title: "compare で不確かな入力を拒否", verifies: ["R-01","R-02","F-01","F-02"], text: "未知・removed、途中・印不一致・別リンク・remote 追加、不正な系譜や initial の別木、省略一覧の違い、構造異常、正本の未保存・競合・隠した変更、HEAD 観測中の更新を注入。秘匿で衝突する名前、変形する patch 値と物理パスを compare と adopt に通し、未変形の値・誤った操作先・本文が stdout/stderr にないこと、効果なし、終了値を検査する。"}
	"T-04": {title: "plan の入口と既存の保護", verifies: ["R-01","R-03","R-06","F-01"], text: "help、completion、JSON と文字、ID 境界、重複、相対パス、--expect-current/--expect-backend、--offline、--yes、--dry-run の組合せと終了値。W・S・配下・逆向きの --project、壊れた印で両操作を入口で拒否。通常側の未知 ID が remove へ流れないことを検査。"}
	"T-05": {title: "plan で採否から候補を再構成", verifies: ["R-02","R-03","R-04","F-02","F-03"], text: "採否混在、全保留、未指定・重複・余分・空理由、JSON 重複キー、他実験、リンク・権限異常、Markdown・祖先・追加・削除・mode 変更の選択、不採用行に conflict がある場合を含める。採用分だけでは対応が欠ける組と3文書で通る組、型変更、保証引下げ、import、秘密、容量境界を検査。審査前の有効な計画から候補の各 H を独立に再現する。"}
	"T-06": {title: "plan と実行で受け入れ条件の書換えを検出", verifies: ["R-03","R-04","F-03"], text: "実 CUE で閾値を緩める、要件ごと消す、改番、並替え、他文書の参照値だけ変える、正本側だけの変更を含める。各 ID と3値を照合。証跡なし、否決、同一人物の ID、根拠・旧結果・対象 ID の欠落、別選択・別の型・記録差替え・過去の合格を --yes で拒否。独立者の全件記録が揃う例と条件不変の例も検証する。"}
	"T-07": {title: "publish の置換先と変更集合", verifies: ["R-03","R-04","F-02"], text: "1件・2件・3件の選択を実カタログで行い、変更前後の生バイト・mode と changeset の origin、command、paths、deletions、件数を別に読む。非選択・祖先・別実験・他 Scope の未保存分・製品・選択不変を確認する。"}
	"T-08": {title: "publish の再照合を競合させる", verifies: ["R-03","R-04","F-01","F-02","F-03"], text: "比較後と排他直前に正本の HEAD、実体、S、印、親列、型、両記録を個別に変える。ロック競合、登録違い、hold、停止、重複 changeset、非対応形式、親や対象のリンク・hardlink・マウント・別名を試す。最初の置換なし、外の目印不変を検査。別プロセスの同期と二重採用が排他中に割り込めないことを確かめる。"}
	"T-09": {title: "publish の失敗位置と実際の効果を照合", verifies: ["R-04","F-02","F-04"], text: "準備失敗で無変更の5、先頭の置換成否不明だけで6、1件成功後の次の変更検出、fsync・再読・changeset 公開前後と finally の二重障害で6を確認。既済分だけの変更記録、原因と二次障害、残存物、未着手分、再実行・自動復元なしを現物と照合する。"}
	"T-10": {title: "実ランナーで保存と push を確認", verifies: ["R-04","R-05","R-06"], text: "HOME、XDG、state root を隔離し、ローカル bare remote と gh 代役で登録済み正本の canonical sync --registered --loop を実行。対象だけの採用、changeset 消費、保存版・remote と候補の全3文書、scope check、双方の sidecar 不変を確認する。古い記録の再投入は無変更。期限を設けランナー終了と片付けも確認。"}
	"T-11": {title: "保存しただけでは通さない", verifies: ["R-05","F-04"], text: "仮想時計で促進失敗後の成功、古い周期・別 changeset・未 push・期限切れ・保留・停止・状態読取不能を再現。実 remote から同じパスを別内容で進め、競合コピーと上書きされた元名を検査。保存後の別バイト、型変更、事後 CUE エラーでも partial/6、原因、確認段階、再試行なし。"}
	"T-12": {title: "既存コマンドと障害時の診断の回帰", verifies: ["R-05","R-06","F-01","F-02","F-04"], text: "既存5操作と診断4操作、保護拒否のリンク案内置換、work finish の保存確認・選択解除を既存試験と照合する。新操作は Issue 更新や選択解除なし。成功、拒否、途中失敗で JSON の実終了値・status・error.code・effects と文字の案内を比較する。"}
	"T-13": {title: "配布先で利用手順を一巡", verifies: ["R-01","R-02","R-03","R-04","R-05","R-06","F-01","F-02","F-03","F-04"], text: "新しい wheel を一時環境に非 editable 導入し、installation init した同じ consumer で二実験を作る。比較、競合拒否、採否と独立再審査の例、計画、明示採用、保存結果確認、別操作の remove --save を実行。提供元・目録・配布物・help の整合と dogfood の対応文書のバイト一致（test_issue716_experiment_docs.py と test_issue436_docs.py の検査を維持）、秘匿・部分失敗・回収手順と保全先表記からの独立を確認。"}
}

verification: """
	各手順で対応する T を先に追加し、期待した失敗と修正後の成功、実行コマンド・件数・終了値・証跡を report.md に残す。新規 pytest は test_issue717_*.py とし、手順ごとの -k で該当 T が実行されたことを確かめる。既存の閾値や検査は緩めない。
	本番のカタログ、登録簿、GitHub、実際の利用者設定に触れず、使い捨て clone と隔離環境で行う。同期先と GitHub 代役以外の通信を遮断する。CUE v0.17.1 以上を用い、必要な実試験の skip は合格に数えない。
	"""
rollback: "新しい採用を停止し、比較値、両記録、応答、保存版と実験を保全する。配布前の変更は製品側だけを戻せる。公開済みの正本は統括が差を調べ通常の仕様変更として再検証する。自動巻戻し・強制 push はしない。"
exit: "全 T と区切りのレビュー、同一候補での最終品質ゲート、PR の CI が合格し、統括が記録を照合してマージする。Phase A は仕様レビューの記録で引き渡す。"

// モデルと推論（~/.agents/libexec/model-effort/policy.md §2、2026-12-14）
execution: sessions: {
	spec: {task: "Phase A 仕様化", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括の起動指定 ctx_9a0be9952a1c の記録"}
	impl: {task: "Phase B S-01〜04", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "CLI、Git、同期を試験で検証する"}
	docs: {task: "Phase B S-05", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "配布文書とその契約試験を担当"}
	gate: {task: "Phase C 最終品質ゲート実行と PR 作成", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "試験で確認できる実装。仕様・実装担当とは別起動"}
}
reviewers: {
	specification: {primary: "anthropic claude-opus-5-5 high", additional: "openai gpt-6.3-astra high", substitute: "なし"}
	checkpoint: {after: "S-04", primary: "anthropic claude-opus-5-5 high"}
	final: {primary: "anthropic claude-opus-5-5 high", additional: "ChatGPT Latest Extra High", substitute: "openai gpt-6.3-astra high"}
}
gates: {
	checkpoints: [{after: "S-04", scope: "基点から S-04 まで。書込境界、再審査、部分失敗、同期の実試験を code-review で確認し、合格後に S-05 へ進む。"}]
	scope: "3a730c5b0099c1a87b8b7158bee7d566bb42222d から S-05 完了までの全差分。実装は S-01〜04 の OpenAI が多数のため合否担当は Anthropic。最終候補の同一 SHA で全コマンド exit 0、全 T の確認と合否担当の合格が必要。追加担当の P0/P1 は修正又は証拠で反論する。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","security-baseline","api-contract","compatibility-regression","reliability-recovery","integration-boundaries"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	second_opinion: "chatgpt"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_9a0be9952a1c）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。同一 SHA での最終品質ゲートと PR の CI の合格を確認した統括だけがマージする。仕様・実装担当はマージしない。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
