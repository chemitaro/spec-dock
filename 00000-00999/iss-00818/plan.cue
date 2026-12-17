package spec

goal: "長い名前も最後のリポジトリも選べるようにする"
phase_a_base: "8fa924ce41fea3faaa64f200ae96da312c14591a"
method: "sdd。承認済みの見本を人工データの操作試験に落とし、実装は1人で進める。"
steps: {
	"S-01": {title: "上の帯を直す", realizes: ["R-01", "F-01"], status: "todo", session: "impl", text: "D-01・03、T-01。789と並行可。外した群は人工入力でも検証する。", command: "uv run pytest tests/integration/test_dashboard_repositories.py -k issue818"}
	"S-02": {title: "横断の人のタスクの選択を置換する", realizes: ["R-02", "F-01"], status: "todo", after: ["S-01"], session: "impl", text: "iss-00789 と iss-00784 の両方のマージ後に限定。D-02・03、T-02。819未統合なら9件の人工入力で検証。", command: "uv run pytest tests/integration/test_dashboard_repositories.py -k issue818"}
}
tests: {
	"T-01": {title: "下端から個別へ", verifies: ["R-01", "F-01"], text: "長い名前3件を含む14件を高さ480でも開く。窓を縮めて最後まで送り、全行の全文、折り返し、窓内の境界とページの横あふれなしを測る。5秒更新をまたいで最後の行を選び、正しい個別画面へ移る。9件と薄い5件でも全件に届き、埋込は切り替えなし。"}
	"T-02": {title: "積と解除", verifies: ["R-02", "F-01"], text: "14件と9件の各入力で全件数・字下げ・末尾への到達を確認。390の下部シートで最長名を選び、種類・タグ付き一覧→詳細→戻る→すべてで repo だけが消える。外側・Esc・矢印・Enter、個別と回答欄の回帰も検査。"}
}

verification: "各手順で該当Tを先に追加し Red→Green、整理後に再確認。上のコマンドは累積。tests/integration/test_dashboard_todo_body.py と tests/browser/todo-body.mjs に倣い、上記新設・共用ファイルから tests/browser/repositories.mjs を起動。tmp_path、人工登録・入れ子・架空タスク、DashboardServer(port=0)、Node 22以上と実Chromeの一時プロファイル。1440×900と390×844、明暗、タッチとキーボードで判定。Macは --disable-features=MacAppCodeSignClone、CDP Browser.close。実データ・同期・47800・サービス管理に接続しない。pytestは tests/ 配下のみ。各手順で scope check、対象・終了値・SHAを report.md に残す。"
rollback: "後続の連携を先に戻し、ページ内選択、帯の順で戻す。保存の移行なし。"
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
