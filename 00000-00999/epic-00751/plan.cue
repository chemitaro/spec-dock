package spec

goal: "全体の読解を先に成立させ、境界と段番号に関する本人の選択を後から安全に反映する。"
proposal: {
	"B1": {
		title: "工程表を入れ子で開き、選択行の両方向と前提の帯を描く"
		covers: ["R-01","R-02","R-03","R-04","F-01","F-02"]
		after: ["epic-00750/A2"]
		questions: []
		acceptance: "D-01〜03 と D-04 の全体表示。直接 URL、タブ、埋め込み、畳み、終了行の集約、全階層の選択・変更・解除、実端点一覧、閉じ待ち、未確定、遅着と失敗復旧、別尺度を確認。537 Scope・宣言626本で未選択0本、選択時は束の本数の和が本人の入出辺数と方向ごとに一致。範囲指定はまだ公開しない。"
	}
	"B2": {
		title: "絞り込みで範囲外の相手と矢印の端点を保つ"
		covers: ["R-02","R-03","R-04","F-01"]
		after: ["B1"]
		questions: ["Q1"]
		acceptance: "Q1 の回答後のみ。D-04 の範囲と端点の投影を独立に検証。別 Initiative から入る・出る・両方、同一 Initiative の別 Epic、畳んだ相手、共有前提で採用された行／印、方向、件数、選択を確認。表示番号はテスト用尺度を使い、公開は B3 に残す。"
	}
	"B3": {
		title: "範囲別の段番号を適用し、絞り込みと全体復帰を公開する"
		covers: ["R-01","R-02","R-03","R-04","F-01","F-02"]
		after: ["B2"]
		questions: ["Q1","Q2"]
		acceptance: "Q1 で対象行が決まり Q2 の回答が揃った後のみ。D-04 の番号投影と全体結合を担当。途中の段が空く例で採用した目盛りと座標、両方向、帯、更新・選択消失、全体復帰を照合。全体の段と関係は不変。"
	}
}
slices: "iss-00000": {
	covers: ["R-01","R-02","R-03","R-04","F-01","F-02"]
	text: "未採番の提案全体を示す検査用のゼロ番。実在の子ではない。B1 は全体、B2 は Q1 後の端点、B3 は両回答後の番号と公開。"
	session: "coord"
}
verification: """
	回答がなくても全体の閲覧は検証できる。別 Initiative の扱いで対象行が変わり、表示番号の期待値も変わり得るため、B2 と B3 を分離する。統括が該当する本人の回答を記録し、開始前に採用例と除外例を子の仕様に固定し審査する。回答が従来の決定と衝突すれば再確認する。
	各案で uv run pytest tests/unit/presentation tests/unit/application tests/integration。人工データを使い、純粋な行・座標変換、DOM 操作、配布物の HTTP からの読み込みとタブ移動を検証。B3 で A2 の人工例の全件と、直接・間接が重なる小例、循環、別版の遅着を再確認。狭い幅でもスクロールで行名と端点を照合する。
	"""
rollback: "範囲指定の公開を戻し、必要なら工程表の画面と入口を戻す。既存タブ・データは維持する。"
exit: "本人の両回答を反映し、B1〜B3 の結合と既存画面の回帰確認が済み、実端点と表示本数を照合した結果を残す。"

allocation: "proposal の記号は計画内だけで使う。specdock/v1 は子の番号形式を必須とするため、採番前だけ slices に正の Scope 番号にならない iss-00000 を集約用に置く。CLI の対象・実依存には使わない。統括が子の作成後、実装開始前に実 ID ごとの covers・同一親内の after・session に置換し、親をまたぐ依存と回答待ちを別途照合して scope check と再審査を行う。"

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
implementation: "B1〜B3 各1担当を想定。claude claude-opus-5-5 medium。画面の設計と実装を一緒に検証する。"
gates: {
 checkpoints: "この親計画には実装手順・中間コード審査なし。子の実装計画で担当、最終品質ゲートと記録先を確定する。"
 test_commands: ["make lint","uv run pytest"]
 record_paths: ["report.md"]
 scope: "実装時、各子の変更と結合を同じ候補で検証。親は子の証跡と全体の受け入れを照合する。"
}
