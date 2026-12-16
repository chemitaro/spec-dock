package spec

phase_a_base: "d33e3df9a5d702dce98a8765e96b5e3bec4a7376"
goal: "iss-00783 後、読む画面を採用案にそろえ、回答の差込位置を784に渡す。"
steps: {
 "S-01": {title: "2段の分類と件数を揃える", realizes: ["R-01","R-05","F-01"], status: "todo", session: "impl", text: "D-01 の純粋関数と取得。T-01・02 の JSON と分類、U。"}
 "S-02": {title: "一覧を2行と期限の列で描く", realizes: ["R-01","R-02","R-05","F-01","F-02"], status: "todo", after: ["S-01"], session: "impl", text: "D-02 の一覧。T-03 の画面と要求数、U・I。"}
 "S-03": {title: "推奨理由と題だけの説明を詳細に置く", realizes: ["R-03","R-05","F-02"], status: "todo", after: ["S-02"], session: "impl", text: "D-02 の詳細。T-04 の DOM と写し、U・I。"}
 "S-04": {title: "次の未回答への移動と帯の取付位置を確かめる", realizes: ["R-04","F-01","F-02"], status: "todo", after: ["S-03"], session: "impl", text: "D-03。T-05・06 の遷移、全 T、U・I。"}
}
tests: {
 "T-01": {title: "横断・個別で options と recommendation のある実 GET、ない旧問、status=all と省略時の差を照合", verifies: ["R-01","R-02","R-05"]}
 "T-02": {title: "6件を2・1・1・2、別に pending 2・collected 1、延期明け・延期中・閉・再開、重複 Scope、空と部分障害で帯と順序を比較", verifies: ["R-01","R-05","F-01"]}
 "T-03": {title: "list-a 両幅で全4件数、短い行の上下位置・期限右辺の一致、長文の折返し、同一 ID、絞り込み、行別 GET なし・本文流出なし", verifies: ["R-01","R-02","R-05","F-01","F-02"]}
 "T-04": {title: "detail-a と detail-old 両幅で枠の computed style と理由の所属・個数、選択済み別案、推奨なし、部分欠落、六見出しと番号列、図失敗と未信頼タグの非実行", verifies: ["R-03","R-05","F-02"]}
 "T-05": {title: "横断・個別・直リンク、次と一覧復帰、同 ID 別 repo、末尾・1件・0件、更新による消失・失敗・逆順応答で href と到着先を照合", verifies: ["R-04","F-01"]}
 "T-06": {title: "両幅で長い URL・図・表、隔離とリンク、差込コメント各1、帯の表示と回答 POST と自動外部通信は0、カタログ bytes 不変", verifies: ["R-03","R-04","F-02"]}
}
verification: """
  sdd。手順ごとに対象テストを先に失敗させ、最小変更後に同じ試験を通す。U は uv run pytest tests/unit/application tests/unit/infra -k 'dashboard or todo'、I は uv run pytest tests/integration -k todo。完了条件は指定した T の観測一致と指定コマンドの成功。
  一時 checkout、専用 HOME と登録簿、人工データ、固定時計、偽外部境界、loopback 空きポート。実在 todo・常駐47800・launchd を使わない。I は専用 Chrome、--disable-features=MacAppCodeSignClone、外部通信を遮断して試行も記録、finally で CDP Browser.close とサーバー停止・一時物撤去。1440×900 と390×844 CSS px の DOM、座標、通信、同じ状態での画面の写しを残し、見本の指定箇所と並べて確認。ブラウザなしの skip は代替にならず同じ SHA で実行証拠が必要。
  782 未合流時の新状態だけは人工の応答で試し実 GET との区別を記録。保存後の統合は784。
  """
rollback: "789 の親画面・専用 CSS を一緒に戻す。データ移行なし。784 合流後は回答 POST を先に止めて履歴を読める版を維持。"
exit: "Phase A は scope check と仕様合格を report.md に記録して統括へ。製品の完了は全試験・最終品質ゲート・PR CI 合格と統括のマージ。"

// モデルと推論（model-effort/policy.md §2、上位 plan と統括指定）
execution: {
 sessions: {
  spec: {task: "Phase A 仕様のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_ec90a226453a で起動した実値"}
  impl: {task: "Phase B 全手順", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "採用済みの見本と Epic の設計に固定。既存部品を使い、DOM・HTTP と記録を自動で比較できる実装。上位の b・c と同じ選択"}
  gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "Epic の gate。実装と別セッションで同じ検証を再現"}
 }
 reviews: {
  spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
  spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
  final_primary: {role: "最終の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
  final_secondary: {role: "最終の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
  gemini: {role: "仕様・コード・最終の全回で並行追加", provider: "google", backend: "gemini-web", model: "neon", effort: "指定なし"}
 }
}
// 関門
gates: {
 checkpoints: "全手順とも途中のコードレビューなし。Epic に従い統合した全差分を最終で審査。"
 scope: "仕様は phase_a_base と正本一式。実装開始時に依存先が入った基点 SHA を記録し、そこから全手順後の clean な候補までの全差分と正本を最終で固定。並行変更の取込時は共通部を再照合。"
 perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
 test_commands: ["make lint","uv run pytest"]
 record_paths: []
 records: "各手順の Red・Green、写しと実行ログの場所を canonical report.md に記録。Git の報告専用変更なし。"
 second_opinion: "review-run"
 route: "統括指定と Epic の関門。仕様・最終とも Opus 5.5 high 主審、GPT-6.3 Astra high 追加。別途 Gemini 4 Neon を並行追加し effort・billing を渡さない。review-execution §1 に従い共通予約、preview の全件照合、承認、復旧は recover のみ。未取得理由を記録。"
 pass: "同じ対象で主審の検証済み合格、追加の全 P0/P1 を修正または証拠で反論、未確認範囲なし。仕様は2回で残れば統括へ。最終は同一 SHA の全試験 exit 0 と必須のブラウザ証拠。"
 merge: "agent"
 merge_permission: "2026-12-14 本人（統括依頼 ctx_ec90a226453a に引用、当リポジトリの AGENTS.md）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。当リポジトリで同一候補の最終品質ゲートと PR CI 合格を確認した統括がマージする。Phase A では行わない。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
