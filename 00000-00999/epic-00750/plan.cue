package spec

goal: "継承と完了を含む順序の正しさを、画面なしで再現できる読み取り契約にする。"
proposal: {
	"A1": {
		title: "有効な依存と親の完了から全体の段・前提集合を求める"
		covers: ["R-01", "R-02", "R-03", "R-04", "R-06", "F-01"]
		after: []
		questions: []
		acceptance: "D-01〜04・06。3範囲での再計算、交差、合流、宣言の重複、祖先、親待ち、取りやめ、再開、通常 Issue、空の親、実循環とその先・独立枝を人工 snapshot で照合。入力順を逆にしても同一。既存の有効辺・readiness・完了条件の期待と一致する。"
		check:      "uv run pytest tests/unit/domain"
	}
	"A2": {
		title: "工程表の範囲別データを Dashboard の読み取り API で渡す"
		covers: ["R-01", "R-02", "R-03", "R-04", "R-05", "R-06", "F-01", "F-02"]
		after: ["A1"]
		questions: []
		acceptance: "D-05・06。3範囲の対象を tests/unit/presentation/test_dashboard_graph_range.py の例と照合。実際の HTTP 境界で A1 の人工例を往復し、番号・状態・版・診断・入出辺・帯の集合を検証。空・古さ・503・404・405、既存 API 不変、追加通信と書き込みなし。537 Scope・宣言626本の人工例を B1 に渡す。"
		check:      "uv run pytest tests/unit/application tests/unit/presentation tests/integration"
	}
}
slices: "iss-00000": {
	covers: ["R-01", "R-02", "R-03", "R-04", "R-05", "R-06", "F-01", "F-02"]
	text:    "未採番の提案全体を示す検査用のゼロ番。実在の子ではない。A1 の計算を A2 が HTTP で検証する。両方が3範囲を扱う。"
	session: "coord"
}
verification: """
	宣言を待つ側から数え、人工例は同親 Issue 417、同親 Epic 40、同一 Initiative 別 Epic の Issue 同士156、Issue が Epic を待つ3、逆1、別 Initiative の Issue 同士9。合計626。継承分は別集計し、同じ端点対を二度数えない。元の ID・題名は使用しない。
	計算の判定表を API の実装前に確定し、HTTP のアクセス制御・既存応答との互換性を別に検証する。A2 が結合責任を持つ。全体・いま・これからで対象と番号を照合し、「これから」に完了端の依存が混じらないことを確かめる。
	"""
rollback: "表示が利用中なら先に入口を戻し、次に GET、最後に計算を戻す。データ移行なし。"
exit:     "A1・A2 の全条件を満たし、同一観測の人工例と JSON の読み方を表示側に引き渡す。"

allocation: "proposal の記号は計画内だけで使う。specdock/v1 は子の番号形式を必須とするため、採番前だけ slices に正の Scope 番号にならない iss-00000 を集約用に置く。CLI の対象・実依存には使わない。統括が子の作成後、実装開始前に実 ID ごとの covers・同一親内の after・session に置換し、親をまたぐ依存を別途照合して scope check と再審査を行う。"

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
implementation: "A1・A2 各1担当を想定。codex gpt-6.3-astra medium。計算と API は人工データで自動検証できる。"
gates: {
	checkpoints: "この親計画には実装手順・中間コード審査なし。子の実装計画で担当、最終品質ゲートと記録先を確定する。"
	test_commands: ["make lint", "uv run pytest"]
	record_paths: ["report.md"]
	scope: "実装時、各子の変更と結合を同じ候補で検証。親は子の証跡と全体の受け入れを照合する。"
}
