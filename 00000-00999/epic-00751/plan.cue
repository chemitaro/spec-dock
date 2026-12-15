package spec

goal: "一つのリポジトリの全 Initiative を3範囲でたどり、依存と Orca の動きを読める工程表を結合・実測して統括に渡す。"
slices: {
	"iss-00759": {
		covers: ["R-01", "R-02", "R-03", "R-04", "R-05", "R-06", "R-07", "R-08", "F-01", "F-02", "F-03"]
		after: []
		session:    "coord"
		text:       "B1 は構造の図の外観、Orca の既存購読からの取得と描画を含む工程表の表示、結合確認と実測を担当する。別の Epic の iss-00758 を直接待ち、親 epic-00751 から epic-00750 への依存も継承する。実装の開始には両方の completed が必要。"
		acceptance: "D-01〜08。直接 URL・タブ・埋め込み、3範囲の対象と振り直した番号、別 Initiative の同列表示、畳み、全階層の選択・変更・解除、束と実端点、閉じ待ち、不明、失敗復旧、別尺度を確認。537 Scope・宣言626本で未選択の依存線は0本、選択時は依存の束の本数の和が範囲内の本人の入出辺数と方向ごとに一致。両テーマで構造の図と照合。配置と稼働、集約・展開、行選択に依存しない黄色い指揮線、切断と回復、他リポジトリの除外を確認。実ブラウザで描画時間・操作感を記録する。"
		check:      "uv run pytest tests/unit/presentation tests/unit/application tests/integration"
	}
}
verification: """
	既存の購読と指揮線の部品を共用し、開閉に伴うノード・印・線の移動と応答性を同じ画面で検証するため、B1 の中で入口と描画、配置と集約、指揮線、結合と実測に手順を分ける。B1 が結合責任を持つ。after は同じ Epic の子だけを指すため空とし、別の親に属する先行作業は spec-dock dependency list iss-00759 --view effective --json で宣言と継承を照合する。
	A2（iss-00758）の人工例で行・座標変換、DOM 操作、配布物の HTTP からの読み込みとタブ移動を検証。全体→いま→これから→全体で、完了端の除外、共有前提、候補と枠、不明、循環、対象なし、遅着した別範囲・別版、選択の消失を照合。狭い幅でもスクロールで行名と端点を追えることを確認する。
	構造の図と工程表に同じ人工データを与え、明暗両方で5状態の印・配色・箱と親枠、依存線の終了・待ち・混合の束・矢尻・強調を比較する。Orca の模擬購読で配置なし・待機のみ・混在、複数 worktree、同名の他リポジトリ、親不在、同じ枠の2体、集約と展開、範囲外と未所属、動きを減らす設定、切断・最終正常取得から299999/300000ミリ秒・復帰・画面破棄を照合する。
	537 Scope・宣言626本を使い、複数の Epic・Issue に稼働と待機、指揮の親子を配置する。実ブラウザで初期表示、全体の展開・折り畳み、連続選択と解除、3範囲の切り替え、縦横スクロール、Orca 通知中の操作を確認する。候補版・機材・ブラウザ・画面幅・データと配置数・キャッシュ条件・測定方法を固定して記録し、各操作を3回以上測った中央値と最大値、長いフレームと体感、最終表示の一致、問題の修正と再測定を iss-00759/report.md に残す。
	"""
rollback: "工程表の画面と入口を戻す。既存タブ・データは維持する。"
exit:     "B1 の結合と既存画面の回帰確認が済み、3範囲で段・実端点・表示本数、外観・Orca の照合と実測記録がそろう。iss-00757〜00759 を一つの版で公開し本人の承認後に導入する判断は init-00749 の統括に渡す。"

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
