package spec

schema: "specdock/v1"
assurance: {
	level: "standard"
	reason: "判定の1か所の修正と試験。安全側（赤）の挙動は変わらず、理由と終了コードを設計に合わせる"
}
purpose: "pr gate の利用者が、ラベルを再取得しても解消しない違反を見分け、PR を直せるようにする。"
background: "iss-00735 の追加レビュー FQG-005。iss-00003 で本文・手動・終了対象が #7 のとき、通常も例外も拒否するのに、ラベル欄だけ欠けると READ_FAILED になる。複数 ID の拒否も失われる。"
decisions: [
	"2026-12-14 本人「推奨のオプションAを採用します」（統括依頼 ctx_d497b7383ac2、iss-00735 の closure.md）。PR #743 を先にマージし、残件をこの Issue で直して iss-00736 に渡す。",
	"epic-00733 D-02・D-03、iss-00735 R-01・D-01・D-02 を継承する。確定した違反を保ち、観測不能と区別する。",
]
includes: ["GitHub から Pull を構成でき、labels が不完全な場合の関連付け判定、一括結果と単件 JSON、回帰試験。"]
excludes: ["Pull を構成できない場合の救済の拡張、GitHub の読取方式、pr link、依存・仕様検査、CI 投稿、配布資産、外部環境の変更。"]
requirements: {
	"R-01": {
		title: "ラベルが不明でも全ての可能なモードで確定する違反を返す"
		acceptance: [
			"AC1 通常と spec-dock:no-close の拒否理由が異なっても、観測済みの事実で双方が必ず拒否なら verdict=fail、error.code=PR_GATE_REJECTED、exit 3。再現例の reason は WRONG_LINK。両方で不正なブランチは INVALID_BRANCH。優先順位は D-01 に従う。",
			"AC2 一方でも違反が確定しなければ、独立の拒否理由や競合がない限り unknown、READ_FAILED、PR_GATE_UNKNOWN、exit 5。不完全な入力で exit 0 はない。",
		]
	}
	"R-02": {
		title: "一括でも単件でも、判明した事実だけを示す"
		acceptance: [
			"AC3 同じ観測で PR ごとの理由と判定が一致する。モード未確定なら JSON の mode と target は null。例外ラベルを既に読めたときは例外として判定する。完全なラベル集合での結果は変えない。",
			"AC4 他の欄も部分取得のとき、既知の拒否と他 PR との競合を消さない。未取得分を空と解釈せず、再読・安定判定の条件を緩めない。副作用や生の入力の出力を増やさない。",
		]
	}
}
failures: {
	"F-01": {title: "違反を取得失敗として返す", impact: "再試行を繰り返しても修正に進めない", recovery: "ブランチや関連付けを直して再検査する"}
	"F-02": {title: "未確定のモードを決め打ちする", impact: "片方で許される入力を拒否したり、不完全なまま通したりする", recovery: "取得状態を確認し、全件を再取得するまでマージを保留する"}
}
questions: []
