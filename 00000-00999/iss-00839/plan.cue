package spec

phase_a_base: "132c1013d24f5dc09d2b324e9b73e1cfbe84440d"
goal: "0.9.20 で正本 Git の時間切れと残留 lock を安全に扱う。"
steps: {
 "S-01": {title: "T-01〜02 を Red にし、D-01 の期限処理と内部計測を実装", realizes: ["R-01","F-01"], status: "todo", session: "impl"}
 "S-02": {title: "T-03〜04 で停止・復旧と旧状態を固定し、D-02 の案内を実装", realizes: ["R-02","R-03","F-02"], status: "todo", after: ["S-01"], session: "impl"}
 "S-03": {title: "T-05 を先に追加し D-03 のログと版 0.9.20（pyproject.toml、ロックファイル等の版整合）を確認", realizes: ["R-03","F-01"], status: "todo", after: ["S-02"], session: "impl"}
}
tests: {
 "T-01": {title: "一時 Git に遅い clean filter を置き、実 index.lock 取得を合図で確認して run_catalog_git の add を期限切れにする。TERM 後の消失と次の add 成功、通常の stdin、pathspec、環境、出力と終了値を検査", verifies: ["R-01"]}
 "T-02": {title: "偽 Git で TERM 無視、終了競合、期限後 exit 0、孫の pipe 保持、部分出力と mutation 両値を試し、2秒猶予、kill 対象、回収、再送なしを照合。update-ref 済みの reset 失敗後も次周期に重複保存しない", verifies: ["R-01","F-01","R-02"]}
 "T-03": {title: "一時 linked worktree とローカル bare remote、隔離 registry で手動と --registered を競合・反復。生きた保持者、古い空、非空、リンク、差し替え、検査拒否、MERGE_HEAD 併存で停止理由と lock の inode・bytes、index、HEAD、作業内容を照合。管理者役が静止した fixture の残骸だけ退避後、追記と保留の blob と履歴を照合", verifies: ["R-02","F-02"]}
 "T-04": {title: "新旧 last_error と他の操作を入れ status の text・JSON 全体で R-03 の案内と旧削除指示の不在、状態の不変を確認。explanation.html の DOM に ds-source が一つ、停止・排他・再同期の順で説明がある", verifies: ["R-03","F-02"]}
 "T-05": {title: "同期ログで TERM・kill・通常失敗・残留停止を比較。T-05 の経路表に従い設定30/60秒と短い明示値、経過、操作、誘導、秘密を模した引数と出力の非混入、ログ書込失敗時の元診断、版を確認", verifies: ["R-03","F-01"]}
}
verification: "各段階で対象 pytest の Red→Green と既存の関連回帰を記録。試験は一時領域だけで HOME、state、Git 設定、時計、外部通信を隔離し、実在の正本、launchd、Dashboard に触れない。"
rollback: "実装差分を戻す。残留物を自動で変更せず、管理者が排他下で D-02 に従う。"
exit: "全要件と失敗条件の試験、scope check、下記の関門が通り report.md に証拠がある。"
execution: {
 sessions: {
  spec: {task: "Phase A 仕様", model: "gpt-6.3-astra", effort: "medium", rationale: "統括の起動指定 ctx_23816db0fcfd"}
  impl: {task: "Phase B 全手順", model: "gpt-6.3-astra", effort: "low", rationale: "model-effort 方針第2節の自動試験可能なバックエンド"}
  gate: {task: "Phase C 最終品質ゲート", model: "gpt-6.3-astra", effort: "low", rationale: "同方針の最終品質ゲート担当"}
 }
 reviews: {
  spec_primary: {role: "仕様合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
  spec_secondary: {role: "統括指定の仕様追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
  final_primary: {role: "実装と別会社の最終合否", after: "S-03", provider: "anthropic", model: "claude-opus-5-5", effort: "medium"}
  final_secondary: {role: "統括指定の最終追加", after: "S-03", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
 }
}
gates: {
 checkpoints: "途中のコード審査なし。既存契約と形式を維持する一連の変更。"
 scope: "phase_a_base から S-03 完了までの全差分。仕様と最終は review-run の主審合格、追加の P0/P1 は修正か証拠で反論。各回 google gemini-web neon も並行追加し effort と billing は渡さず、未取得理由を記録。最終は同一 clean SHA の全試験 exit 0。"
 test_commands: ["make lint","uv run pytest"]
 record_paths: []
 second_opinion: "review-run"
 route: "両関門の追加は openai gpt-6.3-astra high。ChatGPT・Oracle・Deep Research は使わない。"
 merge: "agent"
 merge_permission: "2026-12-14 本人「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。最終品質ゲートと PR CI 合格後に統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission

timeout_cases: """
 T-05 の経路表。実際の同期から各経路へ到達させ、Popen 境界で対象だけを時間切れにする。通常の _git_error へ届く reset_index、_check_remote の ls-remote と fetch、_merge の fast_forward（merge --ff-only）と reset_keep、競合解決 write_resolution 内の Git、initial_baseline と _descends の抑制経路、push と認証用 dry-run を個別に通す。各行で処理の継続・停止・一時停止と既存コードを照合し、対象の時刻・正本・実際の操作名と計測値を含む専用行を期限切れ呼び出しごとにちょうど1件確認。fast_forward と reset_keep の診断は編集を促さず結果未確定と確認先を示す。各通常失敗では専用行0件。複数回の期限超過、別正本の同時実行、例外終了後の同期外呼び出しでも混線・重複・通知先の残留がない。
 """
