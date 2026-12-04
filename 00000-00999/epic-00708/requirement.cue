package spec

// 要件（Epic）。型 specdock/v1。

schema: "specdock/v1"

assurance: {
	level:  "standard"
	reason: "ダッシュボードの表示と読み取りの経路に、VS Code を開くリンクを足すだけ。データ・CLI・書き込みは変えず、誤りは開けない・別の窓が開くに留まり戻しやすい"
}

purpose: "ダッシュボードから、Scope の worktree を、押した端末の VS Code で開ける。ホストではローカルで、Tailscale でつながる別の端末では Remote-SSH で開く。"

constraints: [
	"前提（利用者、2026-12-04）：ダッシュボードが見える端末は Tailscale でホストとつながり、SSH で入れる。",
	"ダッシュボードは読み取り専用のまま。サーバーはエディターを起動しない（VS Code の URL を押した端末の OS に渡す）。",
]

excludes: [
	"Remote Tunnels（vscode.dev）での iPad・iPhone からの編集。必要になれば、この Epic に Issue を足す。",
	"VS Code のほかのエディター（Insiders、Cursor など）。",
]

decisions: [
	"2026-12-04 利用者：調査の方針（vscode:// の URL、接続元の TCP のアドレスで判定、リモートは Remote-SSH、Tunnels は後の段）で Issue を作り仕様にする（会話）。",
]

requirements: {
	"R-01": {
		title: "Scope の横の欄に「VS Code で開く」を出し、ホストではローカル、ほかの端末では Remote-SSH で worktree を開く"
		acceptance: ["iss-00709 の受け入れの条件がすべて満たされる"]
	}
}
