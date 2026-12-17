package spec

goal: "0.9.19 向けに、途中のリンクを通る明示先と直指定で同じ保全結果を得る。"
phase_a_base: "66b22984d8db2db85a841d8227c30865e5843c80"
steps: {
	"S-01": {title: "実親の固定・保護領域の判定と作成時の識別子照合を一緒に導入する", realizes: ["R-01","R-02","F-01","F-02","F-03"], status: "todo", session: "impl", text: "T-01〜04 を先に書き、安全な別名の拒否と差し替え時の不足を Red で確認。D-01 と D-02 を一単位で実装し、D-03 のうち作成前の例外を終了3に変換する部分もここで実装して Green。"}
	"S-02": {title: "拒否時の案内と help を整え、公開 CLI の互換性を確認する", realizes: ["R-01","R-02","R-03","F-01","F-02","F-03"], status: "todo", after: ["S-01"], session: "impl", text: "T-05〜08 の不足を Red で確認。D-03 の残りの案内と help を実装し全対象を再検証。"}
}
tests: {
	"T-01": {title: "tests/integration/test_issue413_assets.py の symlink-parent 一律拒否を安全な外部への成功と内部への拒否に分ける。既知旧 shim・欠損・退役を使い、実親直指定、tmp→private/tmp、相対多段リンクで計画と適用の JSON・旧バイト・モード・新設分の不在を R-01 と照合", verifies: ["R-01","R-02"]}
	"T-02": {title: "全保護根ごとに同一・内側・祖先・別名経由を拒否し、類似名の兄弟は通す。別 worktree、保護根側のリンク、根の消失、同じ dev/ino の別表記も単体で検査", verifies: ["R-02","F-01"]}
	"T-03": {title: "相対・..・ルート・欠損親・通常ファイル親・循環・権限エラー注入・末尾のファイル、空ディレクトリ、生きたリンク、切れたリンクで計画と適用の終了3、空 effects、前後の木とリンク不変を確認", verifies: ["R-02","F-01"]}
	"T-04": {title: "判定直後に別名だけを保護内へ付け替えても元の実親だけに作成。実親を別ディレクトリ又はリンクに置換、mkdir 直前に先取りした場合は終了3、書込なし。作成後の復元比較失敗と公開途中の失敗は終了6、実パス・検証値・各 effect と残置物を照合", verifies: ["R-01","R-02","F-01","F-02"]}
	"T-05": {title: "help、各拒否原因の JSON と通常表示で R-03 の指定例・条件・理由を確認し、既存ファイルの秘密のダミー本文が混入しないことを確認", verifies: ["R-03","F-01"]}
	"T-06": {title: "引数の片方・両方不足、指定なし計画、差分なしの省略・不正指定、uninstall のリンク拒否と直指定成功、改変・資産リンク・版の拒否と版印最後の既存回帰を実行", verifies: ["R-03"]}
	"T-08": {title: "別 worktree の登録を残して退避移動し prunable と locked の両方を作る。明示の直指定・別名×計画・適用×差分有無で F-03 の終了3・診断・無変更を確認。未指定計画は通り、元に戻した locked のままでも正常な明示先が通ることを確認", verifies: ["R-02","R-03","F-03"]}
	"T-07": {title: "新規 wheel を隔離環境に非 editable 導入し、使い捨て clone で T-01 の別名成功と内部拒否を外部 console から再確認", verifies: ["R-01","R-02","R-03"]}
}
verification: "各手順で関連単体と uv run pytest tests/integration/test_issue413_assets.py を実行。新規単体も明示して report.md に Red・Green と結果を残す。Linux と macOS で同じ一時木を使えるよう実ホストの /tmp の構造には依存しない。実利用先・共有本体を操作しない。"
rollback: "未配布の提供側差分を手順単位で戻し再試験。利用先の partial は自動再試行せず F-02 に従う。"
exit: "全受入条件・回帰・隔離 wheel を確認し、同一候補の最終品質ゲートと PR CI が合格する。"
execution: {
	sessions: {
		spec: {task: "Phase A 仕様化", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "統括の起動指定と policy §2"}
		impl: {task: "Phase B 実装と試験", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "policy §2 の試験で確かめられるバックエンド変更"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "実装と同じ選択基準の別担当"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "実装と別会社の最終合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}
gates: {
	checkpoints: "途中のコードレビューなし。保全の変更を一体で試験し、最終で全差分を審査する。"
	scope: "phase_a_base から S-02 完了候補まで。仕様・最終とも統括指定の review-run 主審 Opus 5.5 high と追加 GPT-6.3 Astra high、別枠の Gemini 4 Neon（google、gemini-web、neon、effort と billing なし）を毎回並行実行。主審合格、未確認範囲なし、追加 P0/P1 全件の修正または根拠付き反論、Gemini 未取得時は理由を記録。最終は同一 clean SHA の試験終了0も必須。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","security-baseline"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	second_opinion: "review-run"
	route: "統括指定。両関門の second_opinion は openai gpt-6.3-astra high。"
	merge: "agent"
	merge_permission: "2026-12-14 本人「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。当リポジトリに限り同一候補の最終品質ゲートと PR CI 合格を確認した統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
