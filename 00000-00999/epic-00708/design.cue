package spec

// 設計（Epic）。型 specdock/v1。

design: {
	"D-01": {
		title: "VS Code の URL を押した端末に渡す方式"
		text: """
			サーバーは設定と接続元の TCP のアドレスから `server.vscode`（`{enabled, client, authority, problem}`）を返すだけにする。
			画面は構造の `scope.worktrees` のパスから `vscode://file/…/` か `vscode://vscode-remote/ssh-remote+<接続先>/…/` を作り、普通のリンクとして置く。
			退けた案：サーバーが `code` を実行する（リモートの端末から押すとホストの画面が動き、ダッシュボードに実行の権限が増える）。`location.hostname` で判定する（ホストが自分の MagicDNS の名前で開くと誤る）。
			"""
		satisfies: ["R-01"]
	}
}
