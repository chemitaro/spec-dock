package spec
goal: "91b502579 を基点に provider の保存・照合と回帰試験だけを直す。"
steps: {
 "S-01": {title: "D-01、D-02 の fd 観測・版別 codec・両側の照合を T-01、T-02 で実装", realizes: ["R-01","R-02","R-03","F-01","F-02"], status: "todo", session: "impl"}
 "S-02": {title: "D-03 の全経路と公開時検証を T-03、T-04 で接続し D-04 を T-05 で実証", realizes: ["R-01","R-02","R-03","F-01","F-02"], status: "todo", after: ["S-01"], session: "impl"}
}
tests: {
 "T-01": {title: "fd 取得を fake にして macOS の短い応答・返却ビット欠落・零値、Linux の一致・対応なし・重複・読取失敗を検査。macOS では実 fd でも非零と再現性を確認", verifies: ["R-01","F-01","F-02"]}
 "T-02": {title: "v1/v2・片側 null の往復と余分なキー・欠損・未知版・異常 UUID を表で検査。両側ごとに device のみ変化、別 inode、同番号別 UUID、取得不能を交差", verifies: ["R-01","R-02","R-03","F-01","F-02"]}
 "T-03": {title: "一時 clone の2 worktree で記録後に観測 device だけ 16777244→16777240 とし、active show、一覧、別 Scope 開始の JSON・記録のバイトと重複拒否を確認。差し替え時は開始前後の branch・記録・gh stub の書込ゼロを比較", verifies: ["R-01","R-02"]}
 "T-04": {title: "clear の確認要否、direct と canonical の source capture、publish の root 交換、lock 後の変化を注入し保存比較とライブ比較の違いを検査。複数・破損を自動削除しない", verifies: ["R-01","R-02","F-01"]}
 "T-05": {title: "隔離 fixture で旧版2種の marker と v1 を用意し、版不一致拒否→--yes 単独拒否→外部の未使用 --backup-dir ABS と --yes で静的更新→明示解除と empty を CLI で検証。別の clean な現行版 root で開始成功、元の旧 tip では拒否、fixture 内だけ更新を commit して clean・先端版一致後に再選択成功を確認。dry-run 無変更、隣の記録・作業ファイル保持も照合", verifies: ["R-03","F-02"]}
}
verification: "各手順で対象 pytest の Red と Green を report.md に記録。実 repository・実 GitHub を使わない。説明資料は ds-source に再接続、差し替え、旧記録の復旧手順があることを確認。"
rollback: "公開前は変更を戻す。導入後に旧 CLI に戻す場合、先に新版で v2 の対象を控えて明示解除し、版を揃えた環境で再選択する。"
exit: "全要件と失敗条件の検証、同一 clean SHA の関門と PR CI 合格。"
execution: {
 sessions: {
  spec: {task: "仕様化", model: "gpt-6.3-astra", effort: "medium", rationale: "統括指定、standard"}
  impl: {task: "Python 実装と試験", model: "gpt-6.3-astra", effort: "low", rationale: "policy §2 standard"}
  gate: {task: "最終品質ゲート", model: "gpt-6.3-astra", effort: "low", rationale: "policy §2 standard"}
 }
 reviews: {
  final: {role: "最終合否", after: "S-02", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
  final_secondary: {role: "最終追加", after: "S-02", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
 }
}
gates: {
 phase_a_base: "91b502579bc46d8213fe377e48eb16b85c1fee23"
 scope: "基点から全差分。仕様と最終は統括指定で review-run の Opus 5.5 high 主審、GPT-6.3 Astra high と Gemini 4 Neon（google gemini-web、effort・billing なし）を並行追加。主審合格かつ全追加 P0/P1 を修正又は証拠で反論。Gemini 不取得理由を記録。"
 test_commands: ["make lint","uv run pytest"]
 record_paths: []
 second_opinion: "review-run"
 merge: "agent"
 merge_permission: "2026-12-14 本人「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。同一候補の最終品質ゲートと PR CI 合格後に統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
