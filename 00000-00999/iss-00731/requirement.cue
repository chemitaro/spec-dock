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
	reason: "SpecDock の完了手順の不備を分析し、判断材料だけを残す。実装や設定変更は伴わない。"
}

purpose: "マージ後の完了忘れで後続が止まる問題について、早すぎる完了も防ぐ運用を選べるようにする。"
excludes: ["実装、設定変更、他の Issue の処理"]
requirements: {
 "R-01": {title: "事例と現行の完了条件を照合する", acceptance: ["10件と依存の時系列、finish の効果と判定元、手順の空白を区別できる"]}
 "R-02": {title: "対策を比較し判断材料を残す", acceptance: ["6案、例外、権限、段階導入、本人の選択肢を report.md に記す"]}
}
