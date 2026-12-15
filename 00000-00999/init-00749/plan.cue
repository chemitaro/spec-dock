package spec

goal: "全体の順と前後の関係を固定し、同じ観測を使う工程表で本人が判断できるところまでを一組として受け入れる。"
slices: {
	"epic-00750": {covers: ["R-01", "R-02", "R-03", "R-04", "R-05", "R-06", "F-01", "F-02"], text: "1リポジトリの全体計算と JSON。既存の structure と照合するキーを保証する。甲・乙の交差例、親の完了、継承、異常伝播、両方向と上流集合、人工の大規模例を検証して渡す。", session: "coord"}
	"epic-00751": {covers: ["R-01", "R-02", "R-03", "R-04", "R-05", "R-06", "R-07", "R-08", "F-01", "F-02", "F-03"], after: ["epic-00750"], text: "工程表タブと結合確認を担当。3範囲の切り替え、段の振り直し、別 Initiative との両方向の依存線、構造の図との外観の一致、Orca の配置・稼働・集約と指揮線を確認する。500件規模の実測結果を統括の公開判断に渡す。", session: "coord"}
}
verification: """
	各 Epic の plan.cue に採番済みの Issue と受け入れの観測点を置く。方式は sdd。既存の判定、案Cの観測、本人の追記により範囲と数え方が定まった。
	統括は init と両 Epic で spec-dock scope check <ID> を行う。実装時は各 Issue で make lint と uv run pytest を同じ候補で確認。750 の人工データと期待値を 751 の HTTP・画面結合でも使い、交差例で段1と2、親の◇、選択の両方向、閉じ待ちと不明、境界の本数を照合する。実データは使わない。
	iss-00759 が人工の537 Scope・宣言626本と Orca の模擬通知で描画の速さと操作感を記録する。統括は iss-00757・00758・00759 の完了と検証を確認してから一つの版で公開し、版・対象の変更・確認結果を report.md に記録する。個別の取り込み・完了は公開や導入の許可にしない。本人の承認がなければ導入を保留し、承認の対象版・日時・根拠を記録してから導入する。
	"""
exit:     "両 Epic の受け入れと結合が完了し、3範囲の期待値、検証結果が残り、既存画面・判定・保存への影響がないことを確認する。統括がまとめて公開した版と導入の承認状況を記録する。仕様審査だけでは完了にしない。"
rollback: "画面の公開と入口を先に戻し、利用者がなくなった後に専用 GET と計算を戻す。既存の構造と作業記録は触らない。"

execution: {
	sessions: {
		spec: {task: "仕様作成", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "2026-12-15 に Orca 統括が指定して起動。実装は担当しない。"}
		coord: {task: "子の割り当てと統合確認", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "model-effort/policy.md §2 の統括。子の実装手順の割り当ては各 Issue の計画で確定する。"}
	}
	reviews: {
		primary: {role: "仕様審査の合否。依頼指定の review-run", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		secondary: {role: "追加の仕様審査。同じ文書で並行実行", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}
gates: {
	checkpoints: "この親計画には実装手順・中間コード審査なし。子の実装計画で担当、最終品質ゲートと記録先を確定する。"
	test_commands: ["make lint", "uv run pytest"]
	record_paths: ["report.md"]
	scope: "実装時、各子の変更と結合を同じ候補で検証。親は子の証跡と全体の受け入れを照合する。"
}
