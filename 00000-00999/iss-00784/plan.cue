package spec

phase_a_base: "d33e3df9a5d702dce98a8765e96b5e3bec4a7376"
goal: "iss-00782・00783・00789 の完了と取込を確認後、親の単独詳細から保存、回収、再回収までを統合する。"
steps: {
 "S-01": {title: "回答経路で不正な要求を保存前に止める", realizes: ["R-06","F-02"], status: "todo", session: "impl", text: "D-01。T-01・02、U・H。正常入力は検査済み引数まで。保存先検査が揃う S-02 まで公開しない。"}
 "S-02": {title: "読んだ親の版にだけ回答を保存する", realizes: ["R-03","R-05","R-06","F-02","F-03","F-04"], status: "todo", after: ["S-01"], session: "impl", text: "D-02・03。T-03〜05。U・H で HTTP と親 bytes、変更記録、CLI、Scope の印を突合。"}
 "S-03": {title: "同じ詳細で案を選び自由文を送る", realizes: ["R-01","R-02","R-03","R-06","R-07","F-01","F-02","F-03","F-04"], status: "todo", after: ["S-02"], session: "impl", text: "D-04・05・07。T-06〜08・10。U・I。誤送信防止と草稿保護を操作公開前から適用。"}
 "S-04": {title: "回収に応じて訂正と追記を切り替える", realizes: ["R-01","R-02","R-04","R-05","R-06","R-07","F-03","F-04"], status: "todo", after: ["S-03"], session: "impl", text: "D-03〜07。T-09〜11、U・H・I。新状態全てで実 GET と画面・履歴・競合結果が一致。"}
}
tests: {
 "T-01": {title: "生の HTTP で Host・Origin・専用ヘッダー・型の欠落、重複、null、別ポート、長さ欠落・競合・短読・転送符号化、65536 と65537 bytes を区別", verifies: ["R-06","F-02"]}
 "T-02": {title: "重複キー・配列・余分な欄・空白・NUL・不正 UTF-8・孤立サロゲート・版・子・query・パス異常を拒否。GET/HEAD、seen、他 POST、CORS/CSP 回帰", verifies: ["R-06","F-02"]}
 "T-03": {title: "非表示・未知・同キー重複・別 repo 同 ID・登録差替え・実験・リンク・月不一致・退避値だけ・ロック内の可視性変更で拒否先と無変更を検査", verifies: ["R-03","R-06","F-02","F-03"]}
 "T-04": {title: "有効 open・延期明け・閉・延期中・同秒の古い版・衝突コピー、排他・置換前後・changeset 失敗を注入しステータス、原文非露出、確定と不明を比較", verifies: ["R-03","R-06","R-07","F-02","F-03","F-04"]}
 "T-05": {title: "人工2 repo で前後空白・日本語・絵文字・改行を POST。200 と GET、保存 JSON、変更記録1件、revision と show、一覧 status 別、未完了・Scope 集計を照合", verifies: ["R-03","R-05","R-06"]}
 "T-06": {title: "両幅で六項目・図と失敗・長文・題だけ・全 kind・束、右欄のスクロール前後の座標、390の帯・フォーカス・小さい可視高・送信到達を検査", verifies: ["R-01","R-02","R-03","F-01"]}
 "T-07": {title: "選択、再選択、自由記入後・訂正・追記での押し直し、空行・末尾改行・IME、自由文のみ、送信連打を textarea 値、要求数・本文で比較", verifies: ["R-02","R-03","R-04","R-07"]}
 "T-08": {title: "embed 指定と実 iframe、子、閉、延期中、偽メッセージ、本文・札・回答中の HTML と危険な URL から実行・回答・外部通信が起きない", verifies: ["R-01","R-06","F-01","F-02"]}
 "T-09": {title: "同秒の甲乙丙、CLI collect、丁、再回収、done、reopen で履歴順、線、対象の印、初期値、CLI answered、過去の期限がある pending、2段と Scope を照合。両幅の写しを保存", verifies: ["R-01","R-03","R-04","R-05"]}
 "T-10": {title: "5秒監視・失敗・画面復帰、次・戻る・別親への移動取消、GET 逆着・POST 遅着・応答消失・不正200、入力と選択範囲、明示再開と再送0を検査", verifies: ["R-03","R-07","F-02","F-03","F-04"]}
 "T-11": {title: "2タブの同版送信は1成功。版指定 collect と訂正、追記と done の両順序で後着拒否。別担当の再回収後は古い回収 ID の完了と取消を拒否し最新だけ通す", verifies: ["R-04","R-05","R-06","R-07","F-03","F-04"]}
}
verification: """
  sdd。手順ごとに対象テストを先に失敗させ、最小変更後に同じ試験を通す。U は uv run pytest tests/unit/application tests/unit/infra -k 'dashboard or todo'、I は uv run pytest tests/integration -k todo。完了条件は指定した T の観測一致と指定コマンドの成功。
  一時 checkout、専用 HOME と登録簿、人工データ、固定時計、偽外部境界、loopback 空きポート。実在 todo・常駐47800・launchd を使わない。I は専用 Chrome、--disable-features=MacAppCodeSignClone、外部通信を遮断して試行も記録、finally で CDP Browser.close とサーバー停止・一時物撤去。1440×900 と390×844 CSS px の DOM、座標、通信、同じ状態での画面の写しを残し、見本の指定箇所と並べて確認。ブラウザなしの skip は代替にならず同じ SHA で実行証拠が必要。
  H は uv run pytest tests/integration -k todo_answer_http（S-01 で新設する実サーバー試験）。I に H を含むため併記時は I 一回でよい。失敗例では全カタログの前後 bytes、変更記録、要求回数を比較。D-03 の公開結果不明は前後両方を再読して記録する。CLI は隔離した同じ候補で駆動。配布物の通し確認は785。
  """
rollback: "回答 POST と入力を先に止める。新履歴を読める CLI を維持し、未回収・同期・衝突を確認して原文を保全する。履歴を消さず修正版へ進む。"
exit: "Phase A は scope check と仕様合格を report.md に記録し統括へ。製品は全試験、最終品質ゲート、PR CI 合格と統括のマージ後、785 に渡す。"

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
