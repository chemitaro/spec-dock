package spec
goal: "91b502579 を基点に provider の保存・照合、旧版での限定解除と回帰試験を実装する。"
steps: {
 "S-01": {title: "D-01、D-02 の fd 観測・版別 codec・両側の照合を T-01、T-02 で実装", realizes: ["R-01","R-02","R-03","F-01","F-02"], status: "todo", session: "impl"}
 "S-02": {title: "D-03 の全経路と公開時検証を T-03、T-04 で接続し D-04 の版判定・全件検査・限定解除を T-05、T-06 で実証", realizes: ["R-01","R-02","R-03","F-01","F-02"], status: "todo", after: ["S-01"], session: "impl"}
}
tests: {
 "T-01": {title: "fd 取得を fake にして macOS の短い応答・返却ビット欠落・零値、Linux の一致・対応なし・重複・読取失敗を検査。macOS では実 fd でも非零と再現性を確認", verifies: ["R-01","F-01","F-02"]}
 "T-02": {title: "v1/v2・片側 null の往復と余分なキー・欠損・未知版・異常 UUID を表で検査。両側ごとに device のみ変化、別 inode、同番号別 UUID、取得不能を交差", verifies: ["R-01","R-02","R-03","F-01","F-02"]}
 "T-03": {title: "一時 clone の2 worktree で記録後に観測 device だけ 16777244→16777240 とし、active show、一覧、別 Scope 開始の JSON・記録のバイトと重複拒否を確認。差し替え時は開始前後の branch・記録・gh stub の書込ゼロを比較", verifies: ["R-01","R-02"]}
 "T-04": {title: "clear の確認要否、direct と canonical の source capture、publish の root 交換、lock 後の変化を注入し保存比較とライブ比較の違いを検査。複数・破損を自動削除しない", verifies: ["R-01","R-02","F-01"]}
 "T-05": {title: "隔離 clone の旧版2種と gh stub で、Scope は正常で device だけ旧値の v1 を単数・複数用意。静的更新なしで R-03 の2コマンドの終了値、警告の両版・relation、予定と実績、empty を照合。前後の git diff HEAD、index、追跡・静的ファイルのバイト、リンク先、隣の記録、GitHub 書込ゼロを比較。現行版の別 root で開始成功、旧 root は版拒否を確認", verifies: ["R-03","F-02"]}
 "T-06": {title: "旧版で有効・stale（物理不一致との同時発生も）・読取不能・未知名・破損・UUID 取得不能・追跡・無視外を各々混在させ、空集合も含め計画と適用の両方で版拒否と全件保持を確認。v2 の UUID 不一致だけは解除可。引数逸脱・他 leaf・逆の版差・版不明・同版の通常解除を回帰検査。削除直前の handle 交換、途中失敗で残件保護と effects を確認", verifies: ["R-03","F-01"]}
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
