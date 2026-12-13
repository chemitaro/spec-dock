package spec

// 要件（Issue）。型 specdock/v1。書き方は spec-dock/docs/authoring/ のガイドにある。
// 文章の項目には Markdown を書いてよい。型にない項目は、必要に応じて足してよい。

// 型の版。消さない。
schema: "specdock/v1"

// 保証レベル（light、standard、strict、critical）と、その理由。
// 失敗したときの影響と回復の難しさで選ぶ（工数や作業の難しさでは選ばない）。
// 具体化や作業の途中で、上げても下げてもよい。正本はここだけで、ほかの場所に写さない。
assurance: {
	level:  "light"
	reason: "既存の拒否結果に既存の表示処理を適用するだけで、保護判定や永続状態を変えず、CLIで回帰を確認できる。"
}
purpose: "iss-00715（PR #728）の R-01・R-04 を満たし、実験の保護で拒否された利用者が正本へのリンクを張り直すのを防ぐ。"
requirements: {
	"R-01": {
		title: "実験を保護する拒否結果でもリンク案内を置き換える"
		text:  "通常の checkout から実験への worktree remove / bootstrap を拒むとき、error.details に写した印の値にも iss-00715 の R-04 を適用する。"
		acceptance: ["例として run spec-dock canonical link という sidecar は EXPERIMENT_RECOVERY になり、通常の experiment_id は残る。", "exit 3、CANONICAL_EXPERIMENT_PROTECTED、空の effects、EXPERIMENT_PROTECTED_RECOVERY のみの復旧手順を保ち、対象を変更しない。", "印のない環境の挙動・出力・I/O は変えない（iss-00715 の R-06）。"]
	}
}
failures: {}
