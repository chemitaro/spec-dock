package spec

schema: "specdock/v1"
assurance: {level: "strict", reason: "複数階層の依存と完了の誤集計は計画全体に伝わる。既存の判定との照合と画面へのデータ契約を固定する。"}
purpose: "一つの構造スナップショットから、表示範囲に左右されない順序と、任意の行の前後を説明できるデータを渡す。"
decisions: ["init-00749/discussions/owner-decision-04.md・05相当の owner-decision-05.md（本人、2026-12-15）と本 Epic の discussions/restructure-2026-12-15.md を採用。"]
excludes: ["Milestone、日付・見積もり、書き込み CLI、構造の取得・保存形式と readiness の変更、画面の絞り込み・座標・描画"]
requirements: {
	"R-01": {
		title: "有効な依存を先行から後続へ一意に向ける"
		acceptance: ["同じ相手を本人・親・祖先が宣言しても待つ Scope ごとに1本、最も近い宣言元を残す。祖先だけなら継承。逆引きで同じ辺が取れる。兄弟には本人だけの宣言が移らない。", "階層差と境界、同一リポジトリの通常 Issue を区別し、親子の包含を宣言本数に含めない。"]
	}
	"R-02": {
		title: "閉じた仕事も含めてリポジトリ全体の段を一度で決める"
		acceptance: ["甲に A・B、乙に C・D があり A→D と C→B の場合、A=C=1、B=D=2、両 Epic の完了=3。両 Epic を含むだけの Initiative の完了=4。入力順を逆にしても同じ。", "単独の子 X が段1なら親 P の完了は段2、P を待つ Y は段3。P 自身が X と別系統の Z を待てば X も Z より後になる。空の親も未詳細として完了点を持つ。"]
	}
	"R-03": {
		title: "開始判定と終了の内訳を位置と別に渡す"
		acceptance: ["対象と祖先、前提の open・completed・not-planned、通常 Issue の open・closed、不明を組み合わせて既存の state・ready・理由と照合できる。完了済みの前提のさらに先が再開しても独自に開始を拒まない。", "子孫が completed と not-planned だけで親が open なら閉じ待ち。子が再開すれば閉じ待ちが消える。親自身が not-planned なら親を待つ側の前提を満たさない。"]
	}
	"R-04": {
		title: "直接の両方向と前提の帯をどの階層からも取得できる"
		acceptance: ["A→B・A→C・B→D・C→D で D の直接は B,C、間接は A、合計3。A→D もあれば直接3、間接0。D→E があれば下流は E。", "親を待つときの子孫を完了の説明として識別でき、その子孫の待ち先もたどれる。親行自身とその配下の辺を混同しない。"]
	}
	"R-05": {
		title: "表示に依存しない Dashboard 用 JSON を返す"
		acceptance: ["人工の537 Scope・宣言626本を含む観測で、全 Scope の識別子、関係、段、状態、前提集合を同じ版で取得できる。端点が解決でき、表示の選択・座標・日付を要さない。", "非表示・未登録のリポジトリを拒み、GitHub への追加通信や永続書き込みがなく、既存の structure・summary を変更しない。"]
	}
}
failures: {
	"F-01": {title: "実際の循環、壊れた階層、不正な依存、未観測の相手", impact: "架空の順序と本数が生じる", recovery: "原因と影響先の段は null。分かる関係と診断を残し、独立した枝は計算する。"}
	"F-02": {title: "モデルが使えない、または古い", impact: "空の計画や最新の事実と誤認する", recovery: "取得不能と正常な空集合を区別し、古い観測には取得時点と警告を付ける。"}
}
questions: ["本人未回答の Q1・Q2 は init-00749 の questions を参照。推奨は接続行だけを下枠に表示、全体番号を保って空段圧縮。どの回答でも本 Epic は全体を返す。"]
