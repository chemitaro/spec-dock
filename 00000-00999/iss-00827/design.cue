package spec

// 設計（Issue）。型 specdock/v1。

// 設計目標、今の状態と、この Issue の後の状態（任意）。
// goals: ["..."]
// current: "..."
// target:  "..."

// 設計の単位（責務、interface、data など）。番号（D-01、…）をキーにする。
// title と satisfies（満たす要件・失敗の条件の番号）が必須。
// standard 以上では、すべての要件に、それを満たす設計が要る。
design: {
	"D-01": {title: "work finish に --reason を追加", text: "scope close と語彙を揃え、保存と選択解除を再利用する。保存前後とも異なる終了理由は拒否する。", satisfies: ["R-01"]}
	// "D-01": {
	// 	title:     "〜の部品"
	// 	text:      "責務と interface"
	// 	satisfies: ["R-01"]
	// }
}

// 移行・互換性、リスク（任意）。
// compatibility: "..."
// risks: ["..."]
