package spec
goal: "0.9.21 向けに CLI の省略条件と利用手順を揃える。版の更新は別作業。"
steps: {
 "S-01": {title:"T-01 の省略誤保存を再現し、D-01・02 の主体判定と診断を実装", realizes:["R-01","R-02","F-01"], status:"todo", session:"impl"}
 "S-02": {title:"T-02・03 で CLI と Dashboard 境界を固定し、既存の非対話 fixture・呼出元を実行者ごとに移行。省略の負例を残す", realizes:["R-01","R-02","R-03"], status:"todo", after:["S-01"], session:"impl"}
 "S-03": {title:"T-04 で help・配布文書・skill・inventory を更新し、隔離配布後に承認済みの dogfood 更新工程で写しを同期", realizes:["R-04"], status:"todo", after:["S-02"], session:"docs"}
}
tests: {
 "T-01": {title:"一時カタログの6操作ごとに正しい入力で stdin 非TTY 単独、TTY＋各フラグ単独・併用、-y、dry-run 併用を試す。終了2、診断と再試行案内、全ファイルの名前と bytes 不変を検査。None・閉鎖・例外は単体で確認", verifies:["R-01","F-01"]}
 "T-02": {title:"擬似端末で6操作の省略と stdout のみ転送、非端末と端末で両明示値を検査。親・子・一括の履歴、本文ファイル更新、題だけの agent 親拒否、明示 dry-run の不変、無効値の構文拒否を確認", verifies:["R-01","R-02"]}
 "T-03": {title:"隔離 Dashboard の DOM と一時記録で回答→訂正→旧版回収拒否→最新版回収→反映完了を確認。list/show、未回収・human・古い ID の拒否と最新 ID の agent 成功を対照", verifies:["R-03"]}
 "T-04": {title:"6 help と配布例の実行、inventory 検査、新規 wheel の隔離導入と dogfood 3ファイルの内容比較。配布元以外の手編集を避ける", verifies:["R-04"]}
}
verification: "手順ごとに対象 pytest で変更前後を記録。保持契約は既存成功を確認。実データと常駐サーバーは使わない。dogfood は対象・配布版を照合して公式 installation update の工程に限定し、未承認なら同期未完と報告。"
rollback: "変更をまとめて戻し、配布済みなら直前の配布元で写しを再同期。保存済み履歴は書き換えない。"
exit: "全受入条件、配布照合、同一候補の最終審査と全検査に合格。"
// モデルと推論
execution: {
 sessions: {
  spec: {task:"Phase A", provider:"codex", model:"gpt-6.3-astra", effort:"medium", rationale:"統括の起動値"}
  impl: {task:"S-01・02", provider:"codex", model:"gpt-6.3-astra", effort:"low", rationale:"standard の CLI 実装と回帰試験"}
  docs: {task:"S-03", provider:"claude", model:"claude-opus-5-5", effort:"medium", rationale:"配布 skill と文書"}
  gate: {task:"Phase C", provider:"codex", model:"gpt-6.3-astra", effort:"low", rationale:"3手順中2手順が OpenAI のため実装側は OpenAI"}
 }
 reviews: {
  spec_primary: {role:"仕様合否", provider:"anthropic", model:"claude-opus-5-5", effort:"high"}
  spec_secondary: {role:"仕様追加", provider:"openai", model:"gpt-6.3-astra", effort:"high"}
  final_primary: {role:"最終合否", provider:"anthropic", model:"claude-opus-5-5", effort:"medium"}
  final_secondary: {role:"最終追加", provider:"openai", model:"gpt-6.3-astra", effort:"high"}
 }
}
gates: {
 checkpoints:"S-01 後に公開 CLI の拒否範囲と互換性を code review で確認。主審 Opus 5.5 high、追加 GPT-6.3 Astra high。"
 scope:"91b502579bc46d8213fe377e48eb16b85c1fee23 から全手順完了候補まで。各審査は主審合格、追加の P0/P1 は修正または証拠付き反論。"
 perspectives:["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
 test_commands:["make lint","uv run pytest"]
 record_paths:[]
 second_opinion:"review-run"
 route:"全審査で追加 GPT-6.3 Astra high と Gemini 4 Neon（google、gemini-web、neon、effort・billing なし）を並行。Gemini 不在時は理由を記録。"
 merge:"agent"
 merge_permission:"2026-12-14 本人「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。同一候補の最終品質ゲートと PR CI 合格後に統括が実施。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
