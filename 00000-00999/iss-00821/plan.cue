package spec

goal: "終わったリポジトリをこのPCの全ブラウザーで非表示にする"
phase_a_base: "8fa924ce41fea3faaa64f200ae96da312c14591a"
method: "sdd。承認済みの見本を人工データの操作試験に落とし、実装は1人で進める。"
steps: {
	"S-01": {title: "読み書きの契約をCLIと照合する", realizes: ["R-01", "R-02", "R-03", "F-01"], status: "todo", session: "impl", text: "優先1の818〜820・784マージ後。D-01〜04のサーバー、T-01〜02。実ブラウザーからも専用APIを検査。", command: "uv run pytest tests/integration/test_dashboard_repositories.py -k issue821"}
	"S-02": {title: "歯車と切り替えを接続する", realizes: ["R-01", "R-02", "R-03", "F-01"], status: "todo", after: ["S-01"], session: "impl", text: "D-01・04、T-03〜04と前段の再検証。", command: "uv run pytest tests/integration/test_dashboard_repositories.py -k issue821"}
}
tests: {
	"T-01": {title: "同じ記録で隠す・戻す", verifies: ["R-02", "R-03"], text: "人工の親子で、画面用APIで隠してCLIの一覧を読み、CLIで戻して画面用APIで確認する。逆方向も試し、他の印・同期設定が変わらず、通常の一覧に隠した名前がなく、子の親が更新され個別は404になることを確かめる。"}
	"T-02": {title: "拒否と競合", verifies: ["R-01", "R-02", "F-01"], text: "tests/unit/application と実サーバーの生HTTPでD-02の違反を各1件以上、境界長・重複・短読・別Origin・専用ヘッダーなしGET、未知・重複登録、設定競合、CLI同時更新と古い版、破損・排他・置換前後失敗を注入。状態・応答・非漏洩・他キー不変を照合。単体は uv run pytest tests/unit/application も実行。"}
	"T-03": {title: "設定と他ブラウザー", verifies: ["R-01", "R-02", "R-03"], text: "14件と非表示3件（設定由来含む）を別プロファイル2つで表示。表、鍵、札、長名、3件リンク、0件での消失、非表示全件からの復帰を検査。別ブラウザーの次回取得で3画面と各メニューから消え、解除後は各自の除外・順に戻る。"}
	"T-04": {title: "埋込と再試行", verifies: ["R-01", "R-02", "F-01"], text: "許可Hostと異なるOrigin、iframeとembed指定で設定操作なし。二度押し・応答喪失・再取得失敗で勝手に再送せず、警告から再読して確定。seenと784回答の既存試験も実行。"}
}

verification: "各手順で該当Tを先に追加し Red→Green、整理後に再確認。上のコマンドは累積。tests/integration/test_dashboard_todo_body.py と tests/browser/todo-body.mjs に倣い、上記新設・共用ファイルから tests/browser/repositories.mjs を起動。tmp_path、人工登録・入れ子・架空タスク、DashboardServer(port=0)、Node 22以上と実Chromeの一時プロファイル。1440×900と390×844、明暗、タッチとキーボードで判定。Macは --disable-features=MacAppCodeSignClone、CDP Browser.close。実データ・同期・47800・サービス管理に接続しない。pytestは tests/ 配下のみ。各手順で scope check、対象・終了値・SHAを report.md に残す。"
rollback: "画面と専用APIを戻しても印は残す。誤った印だけ対象を確かめ既存CLIで戻せる。設定ファイルと登録は書き換えない。"
exit: "Phase A は4件合同の仕様審査合格と scope check 無指摘まで。実装は全T実行成功（skip不可）、最終品質ゲートと同一候補のPR CI合格を確認。版更新は統括の別作業。"

execution: {
 sessions: {
  spec: {task: "Phase A 仕様", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "統括指定の起動値"}
  impl: {task: "全手順の実装と試験", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "本人決定を実ブラウザーで自動検証できる"}
  gate: {task: "Phase C 最終品質ゲートとPR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "実装と同水準の別担当"}
 }
 reviews: {
  spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
  spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
  final_primary: {role: "最終合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
  final_secondary: {role: "最終追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
 }
}
gates: {
 checkpoints: "なし。1人による可逆な変更を最終ゲートで一括審査。"
 scope: "phase_a_base と実装開始時の統合差分を記録し、着手時の統合済み基点から候補までの全変更を審査。主審合格、未確認範囲なし、追加の全P0/P1を修正または証拠で反論、同じclean SHAで全試験が成功。"
 perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
 test_commands: ["make lint","uv run pytest tests/"]
 record_paths: []
 records: "正本 report.md に自動保存。Git で仕様を扱わない。"
 second_opinion: "review-run"
 route: "仕様・最終とも追加は openai gpt-6.3-astra high。毎回 Gemini 4 Neon（google gemini-web neon、effort・billing指定なし）も review-execution §1 の予約と入力確認を経て並行。結果または未取得理由を記録。"
 merge: "agent"
 merge_permission: "2026-12-14 本人「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。ゲートとPR CI合格後に統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
