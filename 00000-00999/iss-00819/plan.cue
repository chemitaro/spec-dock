package spec

goal: "ブラウザーごとに横断の画面で見るリポジトリを選ぶ"
phase_a_base: "8fa924ce41fea3faaa64f200ae96da312c14591a"
method: "sdd。承認済みの見本を人工データの操作試験に落とし、実装は1人で進める。"
steps: {
	"S-01": {title: "共有状態と帯、概況、構造をつなぐ", realizes: ["R-01", "R-02", "R-03", "R-04", "F-01"], status: "todo", session: "impl", text: "818 S-01 の帯と統合。D-01〜03・04の検索、T-01〜03。todo本体に触れず先行可。", command: "uv run pytest tests/integration/test_dashboard_repositories.py -k issue819"}
	"S-02": {title: "横断タスクの積と詳細からの移動を合わせる", realizes: ["R-01", "R-02", "R-03", "R-04"], status: "todo", after: ["S-01"], session: "impl", text: "789・784両マージと818 S-02後。D-04、T-04と3画面の全例。", command: "uv run pytest tests/integration/test_dashboard_repositories.py -k issue819"}
}
tests: {
	"T-01": {title: "選択と0件", verifies: ["R-01", "R-03"], text: "14件から5件外し9/14、検索中にすべて外して0/14、選び直して1件、すべて表示で印が消えることを確かめる。各画面で説明、全解除からの復帰、狭幅の下部シートと横あふれなしを確認。"}
	"T-02": {title: "保存の境界", verifies: ["R-02", "F-01"], text: "同じオリジンの2タブ、別ポート、別プロファイルを比較。再読込、初登場、除外の個別直行、キー削除、壊れたJSON、読書き拒否、格納容量超過で表示と通知を照合し、設定を送る通信がないことを確認。"}
	"T-03": {title: "祖先と遅着", verifies: ["R-02", "R-03", "R-04"], text: "A→B→C→D でB,Cを外すとDはA直下、さらにAを外すと根。枠・札・検索・パネルを照合。遅延応答、親循環、埋込、母数0、取得失敗、復帰も比較。"}
	"T-04": {title: "同じ積で数える", verifies: ["R-01", "R-02", "R-03", "R-04"], text: "別repoの同じID、種類・タグ混在、延期・回答済みで対象の行・帯・次・戻るを照合。?repo対象を別タブで外し0件→条件解除、詳細で入力途中に選択変更と5秒更新をまたぎ、回答下書きと急ぐ順、個別起点の独立を検査。"}
}

verification: "各手順で該当Tを先に追加し Red→Green、整理後に再確認。上のコマンドは累積。tests/integration/test_dashboard_todo_body.py と tests/browser/todo-body.mjs に倣い、上記新設・共用ファイルから tests/browser/repositories.mjs を起動。tmp_path、人工登録・入れ子・架空タスク、DashboardServer(port=0)、Node 22以上と実Chromeの一時プロファイル。1440×900と390×844、明暗、タッチとキーボードで判定。Macは --disable-features=MacAppCodeSignClone、CDP Browser.close。実データ・同期・47800・サービス管理に接続しない。pytestは tests/ 配下のみ。各手順で scope check、対象・終了値・SHAを report.md に残す。"
rollback: "利用側の変更を戻してから購読を外す。無視できる新キーを残し、ほかの好みを消さない。"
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
