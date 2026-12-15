package spec

goal: "全 Initiative の関係を3範囲でたどれる工程表を、読み取り API と結合して公開する。"
proposal: {
	"B1": {
		title: "工程表の3範囲を切り替え、選択行の両方向と前提の帯を描く"
		covers: ["R-01", "R-02", "R-03", "R-04", "F-01", "F-02"]
		after: ["epic-00750/A2"]
		acceptance: "D-01〜04。直接 URL・タブ・埋め込み、3範囲の対象と振り直した番号、別 Initiative の同列表示、畳み、全階層の選択・変更・解除、束と実端点、閉じ待ち、不明、失敗復旧、別尺度を確認。537 Scope・宣言626本で未選択0本、選択時は束の本数の和が範囲内の本人の入出辺数と方向ごとに一致。"
		check:      "uv run pytest tests/unit/presentation tests/unit/application tests/integration"
	}
}
slices: "iss-00000": {
	covers: ["R-01", "R-02", "R-03", "R-04", "F-01", "F-02"]
	text:    "未採番の提案 B1 を表す検査用のゼロ番。実在の子ではない。A2 の受け入れ後に着手する。"
	session: "coord"
}
verification: """
	範囲と番号は本人が決定済み。表示側の受け入れは切り替えと選択の組み合わせで決まるので1 Issue とし、入口、表示、選択、更新と回帰を子の手順にする。B1 が結合責任を持つ。
	A2 の人工例で行・座標変換、DOM 操作、配布物の HTTP からの読み込みとタブ移動を検証。全体→いま→これから→全体で、完了端の除外、共有前提、候補と枠、不明、循環、対象なし、遅着した別範囲・別版、選択の消失を照合。狭い幅でもスクロールで行名と端点を追えることを確認する。
	"""
rollback:   "工程表の画面と入口を戻す。既存タブ・データは維持する。"
exit:       "B1 の結合と既存画面の回帰確認が済み、3範囲で段・実端点・表示本数を照合した結果を残す。"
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
implementation: "B1 は1担当を想定。claude claude-opus-5-5 medium。画面の設計と実装を一緒に検証する。"
gates: {
	checkpoints: "この親計画には実装手順・中間コード審査なし。子の実装計画で担当、最終品質ゲートと記録先を確定する。"
	test_commands: ["make lint", "uv run pytest"]
	record_paths: ["report.md"]
	scope: "実装時、各子の変更と結合を同じ候補で検証。親は子の証跡と全体の受け入れを照合する。"
}
