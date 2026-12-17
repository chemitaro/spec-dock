package spec

phase_a_base: "8fa924ce41fea3faaa64f200ae96da312c14591a"
goal: "784 完了後、782・783・789・784 の取込と786・808 等の共通文書の差分を再確認し、配布された例で登録から完了まで実証する。"
steps: {
 "S-01": {title: "D1 登録と回収の手順を配布する", realizes: ["R-01","R-02","R-05","F-03","F-04","F-05"], status: "todo", session: "docs", text: "D-01・02・05。T-01〜03、U。隔離先で確認後に限り指定先を静的更新し、差分照合と CTO 引継ぎを記録して完了。"}
 "S-02": {title: "D2 隔離した親の訂正から反映・完了を追う", realizes: ["R-01","R-02","R-03","R-04","R-05","F-01","F-02","F-03","F-04","F-05"], status: "todo", after: ["S-01"], session: "d", text: "D-03・04。T-04〜10、I。新規先で実ブラウザと外部 CLI を動かし両幅の履歴・反映・拒否と隔離を確認。"}
 "S-03": {title: "D3 直前版からの更新でも同じ手順を保証する", realizes: ["R-01","R-02","R-03","R-04","R-05","F-05"], status: "todo", after: ["S-02"], session: "d", text: "D-05。T-03〜12、I と U。新規と更新で同じ通し試験を通し、配布一覧・容量・保全と再計画を記録。"}
}
tests: {
 "T-01": {title: "両方の登録例の六見出し、表・図・リンク、引数と本文の対応、単独画面と秘密・旧版・同期の注意を照合", verifies: ["R-01","F-05"]}
 "T-02": {title: "着手・再開の2検索から ID 付き完了までの順序、外部回答と束、衝突・応答不明の復旧、C55 の例外、CTO 宛て2か所を突合", verifies: ["R-01","R-02","F-03","F-04"]}
 "T-03": {title: "既知旧版と現行ハッシュ、隔離先の配布とバックアップを比較。未知編集の反例で適用前停止、元 bytes 不変", verifies: ["R-05","F-05"]}
 "T-04": {title: "1440×900 と390 CSS px で配布例を登録。本文原文、図2枚の可視 SVG、リンク先の分離、推奨と入力順、scrollWidth ≤ clientWidth、下端移動と選択・改行で未送信を確認", verifies: ["R-01","R-03"]}
 "T-05": {title: "題だけの旧親の無変更読取と回答、壊れた図だけの代替、未信頼 HTML 無実行、埋込に入力なし、異なる Origin は非成功で無変更", verifies: ["R-03","F-01","F-02"]}
 "T-06": {title: "甲→乙で同じ親だけ更新。別 repo 同 ID と区別し横断検索、show REF と ID、旧 revision の collect は終了3 TODO_ANSWER_STALE、正しい版で乙を回収", verifies: ["R-02","R-03","R-04","F-03"]}
 "T-07": {title: "再開時 open から回収済みを発見。丙の追記中の done は終了3 TODO_ANSWER_STATE、別担当が再回収後 U1 では終了3 TODO_ANSWER_STALE。両拒否とも無変更", verifies: ["R-02","R-04","F-03"]}
 "T-08": {title: "D-03 の全段で一覧と親 JSON、時刻、履歴区切り、未完了・blocks を照合。反映先と原文を比較して U2 で完了、resolution.record と閉状態、両先 check の終了0を確認", verifies: ["R-04"]}
 "T-09": {title: "POST 成功の応答だけを失わせ5秒更新を越える。下書き保持、送信1回、再読で同じ原文1件。別タブの旧版送信は拒否され先の履歴を保持", verifies: ["R-03","R-04","F-03","F-04"]}
 "T-10": {title: "第三の登録先を壊し警告と正常行の両方を確認。旧 CLI は新履歴を拒否。通信試行とプロセス・書込先を検査し実環境への接触0", verifies: ["R-02","R-05","F-05"]}
 "T-11": {title: "旧版 init→候補 update と候補 init の一覧・bytes、dry-run、バックアップ、保護ファイル、再計画を D-05 で突合し更新先でも T-04〜10 を実行", verifies: ["R-01","R-02","R-03","R-04","R-05","F-05"]}
 "T-12": {title: "wheel と実配信の欠落、静的資産への混入、同梱部品の重複・版・ライセンス・容量を D-05 で検査", verifies: ["R-05"]}
}
verification: """
 sdd。U は uv run pytest tests/unit/infra tests/cli_runtime -k 'todo or distribution'。test_issue551_todo_rules.py と test_issue550_todo_aggregate.py の一致検査を維持。I は uv run pytest tests/integration -k todo。新設 tests/integration/test_todo_consumer.py と tests/browser の操作を含む。T-10 の旧 reader は S-02 から D-05 の旧版を使う。
 各手順で欠落例や誤った期待値を検出することを先に確認し正常例と反例を通す。Chrome 起動は初回から require_escalated。失敗時も D-04 に従う。各経路・幅・操作を試験名か出力で識別し、report.md に実行 SHA、コマンド、終了値と件数、wheel と導入・保全の照合、人工例の状態列と成否、隔離の確認を記録。未実行やブラウザ skip は同一 SHA で実行可能な環境に戻す。
 """
execution: {
 sessions: {
  spec: {task: "Phase A のみ", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "統括が ctx_34a6592436ce で起動した値"}
  docs: {task: "S-01", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "Epic plan と policy §2 の配布文書・指示担当"}
  d: {task: "S-02・03 を連続担当", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "Epic plan と policy §2 の自動試験担当"}
  gate: {task: "Phase C", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "実装と別セッションで統合結果を検証"}
 }
 reviews: {
  spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
  spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
  final_primary: {role: "最終の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
  final_secondary: {role: "最終の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
  gemini: {role: "仕様・最終の全回で並行追加", provider: "google", backend: "gemini-web", model: "neon", effort: "指定なし"}
 }
}
gates: {
 checkpoints: "途中のコードレビューなし。Epic 指定。全3手順を最終で一括審査。実装は2手順の Codex が多数で主審は別会社。"
 scope: "784 取込後の実装開始時 base から clean な最終候補までの全差分と受理した仕様。試験と審査は同一 HEAD。"
 perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
 test_commands: ["make lint","uv run pytest"]
 record_paths: []
 records: "canonical report.md。報告だけの Git 変更なし。"
 second_opinion: "review-run"
 route: "統括指定により仕様・最終とも Opus 5.5 high 主審、GPT-6.3 Astra high 追加。Gemini は別枠で review-execution §1 の共有予約、preview 全件照合、承認、recover のみ。effort と billing を渡さず未取得は理由を記録。"
 pass: "主審の検証済み合格、追加全 P0/P1 を修正または証拠で反論、未確認範囲なし。2回で残れば統括へ。最終は全試験 exit 0。"
 merge: "agent"
 merge_permission: "2026-12-14 本人（統括依頼 ctx_34a6592436ce に引用）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。最終品質ゲートと PR CI 合格後に統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
