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
	"D-01": {title: "work start の照合時だけ schema 3 の物理識別不一致を未選択として扱う", satisfies: ["R-01"]}
	// "D-01": {
	// 	title:     "〜の部品"
	// 	text:      "責務と interface"
	// 	satisfies: ["R-01"]
	// }
	"D-02": {title: "観測した記録名と作業ツリーから error.details の両パスを作る", satisfies: ["R-02"]}
}

// 移行・互換性、リスク（任意）。
// compatibility: "..."
// risks: ["..."]
