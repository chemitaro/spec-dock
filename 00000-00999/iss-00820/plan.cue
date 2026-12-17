package spec

goal: "よく見るリポジトリを先に並べる"
phase_a_base: "8fa924ce41fea3faaa64f200ae96da312c14591a"
method: "sdd。承認済みの見本を人工データの操作試験に落とし、実装は1人で進める。"
steps: {
	"S-01": {title: "手動順とすべての表示先をつなぐ", realizes: ["R-01", "R-02", "R-03", "F-01"], status: "todo", session: "impl", text: "819の共有口と818 Q1が揃い789・784マージ後。D-01〜03、T-01〜03。", command: "uv run pytest tests/integration/test_dashboard_repositories.py -k issue820"}
}
tests: {
	"T-01": {title: "兄弟と子孫", verifies: ["R-01", "R-02", "F-01"], text: "親の下の billing、devices、notify をつまみで devices、notify、billing に変える。devices の子 keyboard も一緒に動く。最上位も上下で入れ替え、端・異親・取消・途中更新では保存値が変わらないことを確認。"}
	"T-02": {title: "除外と復元", verifies: ["R-01", "R-02", "R-03"], text: "A(B(C),D),E でBを外し、薄いBをDの下へ動かすと A(D,C),E。Bを戻して A(D,B(C)),E。概況・構造の枠・両選択・絞り込み・埋込で比較。新規2件を逆名前順で順次加え末尾を確認。再読込、別タブ、別プロファイル、保存拒否、名前順復帰と除外維持を検査。"}
	"T-03": {title: "急ぐ順を保つ", verifies: ["R-03"], text: "期限切れと後回し、同群の別リポジトリを混ぜ、順を反転して選択の変化と行キー列・帯・次の未回答の不変を比較。"}
}

verification: "各手順で該当Tを先に追加し Red→Green、整理後に再確認。上のコマンドは累積。tests/integration/test_dashboard_todo_body.py と tests/browser/todo-body.mjs に倣い、上記新設・共用ファイルから tests/browser/repositories.mjs を起動。tmp_path、人工登録・入れ子・架空タスク、DashboardServer(port=0)、Node 22以上と実Chromeの一時プロファイル。1440×900と390×844、明暗、タッチとキーボードで判定。Macは --disable-features=MacAppCodeSignClone、CDP Browser.close。実データ・同期・47800・サービス管理に接続しない。pytestは tests/ 配下のみ。各手順で scope check、対象・終了値・SHAを report.md に残す。"
rollback: "順の操作と適用を戻す。819の excluded はそのまま残す。"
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
