package spec

// 要件（Issue）。型 specdock/v1。書き方は spec-dock/docs/authoring/ のガイドにある。

// 型の版。消さない。
schema: "specdock/v1"

assurance: {
	level:  "standard"
	reason: "ダッシュボードの表示と読み取りの経路に、VS Code を開くリンクと接続元の判定を足すだけ。データ・CLI・書き込みは変えず、誤りは開けない・別の窓が開くに留まり戻しやすい"
}

purpose: "ダッシュボードの Scope の横の欄から、その Scope の worktree を、押した端末の VS Code で1回の押しで開ける。ホストの画面ならホストの VS Code で、Tailscale でつながる別の端末なら Remote-SSH でホストの worktree を開く。"

background: """
横の欄の見出しには orca-web の「Orca で開く」があるが、エディターで開くには、パスを写して `code` を打つか、Remote-SSH の接続とフォルダの選びを手で行う必要がある。
ダッシュボードは 127.0.0.1 と、ホストの Tailscale のアドレス（と MagicDNS の名前）だけで受ける。調査（2026-12-04、ChatGPT Extra High と VS Code の公式文書の突き合わせ。`.workbench/vscode-open/answer.md`）で、VS Code の URL（`vscode://file/…`、`vscode://vscode-remote/{remoteName}+{authority}/{path}`）を押した端末の OS に渡す方式が、サーバーに実行の権限を足さずに済むと分かった。
"""

includes: [
	"横の欄（Initiative、Epic、Issue の詳しい欄。panel.js）の見出しの、「Orca で開く」と同じ並びの「VS Code で開く」のボタン",
	"接続元の TCP のアドレスによる、ホスト自身かほかの端末かの判定と、その結果を画面に伝えるサーバーの返事（`server.vscode`）",
	"利用者の設定 `config.json` の節 `vscode`（`enabled`、`ssh_host`）",
	"出荷する参照文書（reference_cli.md）の説明",
]

excludes: [
	"Remote Tunnels（vscode.dev）と、iPad・iPhone で開くこと（後の Issue で扱う）",
	"Dev Containers（worktree はコンテナの中にない）",
	"サーバーが `code` や `open` を実行してホストの VS Code を開く方式",
	"VS Code Insiders、Cursor など、ほかのエディターへの一般化",
	"ブラウザごとに「ローカル／SSH」を手で切り替える上書き",
	"指揮の帯や Unscoped の worktree の欄（command_view.js の renderWorktreePanel）へのボタン",
	"SSH の到達の確かめ、Remote-SSH 拡張の自動の導入、`ssh_user` の項目（ユーザーは `ssh_host` に `user@host` で書くか、各端末の SSH の設定に任せる）",
]

constraints: [
	"前提（利用者の決定）：ダッシュボードが見える端末は、Tailscale でホストとつながっていて、ホストに SSH で接続できる。SpecDock は到達や鍵を確かめない。",
	"ダッシュボードの読み取り専用の設計を保つ。新しい書き込み、プロセスの起動、外への要求を足さない。",
	"ボタンは orca-web の有無と関係なく出る（worktree のパスは SpecDock の構造の `scope.worktrees` から得る）。",
	"判定に `Host` の頭や `location.hostname` を使わない（ホストが自分の MagicDNS の名前で開くと誤る）。",
	"リンクは画面にあらかじめ置く普通の `<a href>` とし、押してから非同期に URL を求めない（Safari などの利用者の操作の制約）。",
]

decisions: [
	"2026-12-04 利用者：調査の方針（vscode:// の URL、接続元の TCP のアドレスで判定、リモートは Remote-SSH、Tunnels は後の段）で Issue を作り仕様にする（会話）。",
	"2026-12-04 利用者：ダッシュボードが見えるのは Tailscale で連携しているからで、その端末からホストへ SSH 接続できる前提で作る（会話）。→ 既定で有効、SSH の接続先の既定はホストの MagicDNS の名前、到達は確かめない。",
	"2026-12-04 利用者：ボタンは VS Code のロゴと `Open`（Orca で開くと同じ形）（会話）。",
	"2026-12-04 タスク担当：Epic を init-00423 の下に新しく作り（epic-00708）、この Issue をその下に置く。小さな不具合の Epic（epic-00080）は機能の追加に合わないため。",
	"2026-12-04 タスク担当：worktree が複数あるときは、構造の順の最初の使える worktree を開く（Orca で開くと同じ選び）。選ぶメニューは足さない。",
	"2026-12-05 タスク担当：実ブラウザーの確かめ（S-06）で、ホストが Tailscale の DNS を使わない設定（CorpDNS false）だと MagicDNS の名前を引けず、Remote-SSH が「ホスト名を解決できません」で止まった。ダッシュボードの記録の URL は Tailscale の IP なので、接続先の既定を、ブラウザーが届いた名前（`Host`）を MagicDNS の名前より先にする。判定（R-04）には今までどおり `Host` を使わない。",
	"2026-12-04 タスク担当：接続元が分からないときはリモートとして SSH の URL を出す（ホスト自身が SSH で自分に入っても開けるため、誤っても害が小さい）。",
]

requirements: {
	"R-01": {
		title: "横の欄の見出しに「VS Code で開く」のボタンを出す"
		text: """
			Scope の横の欄の見出しの、「Orca で開く」（`.pn-orca`）のすぐ後に、VS Code のロゴと `Open` のボタンを置く。見た目は Orca のボタンの仲間（SpecDock の `.chip` の仲間、1px の線、角丸 `--ds-radius-s`、字の太さ 700、背景は透明、高さ 24px）。
			読み上げの名前は「Open（VS Code で開く）」、title はローカルで「VS Code で開く」、リモートで「VS Code（SSH: <接続先>）で開く」。
			"""
		acceptance: [
			"使える worktree がある Scope の横の欄に、ボタンが1つ出る",
			"worktree がない Scope では、ボタンも場所も出ない",
			"orca-web の連携を切っている（`orca_web.enabled: false`）か届かないときも、ボタンは出る",
			"`?embed=1` の画面と、幅 390px 以下の画面には出ない",
			"別の Scope の欄に移ると、ボタンはその Scope の worktree を指す（前の Scope のリンクが残らない）",
		]
	}
	"R-02": {
		title: "ホストの画面で押すと、ホストの VS Code で worktree を開く"
		text:  "接続元がホスト自身のとき、ボタンのリンクは `vscode://file/<worktree の絶対パス>/` とする。"
		acceptance: [
			"127.0.0.1、ホストの Tailscale のアドレス、ホストの MagicDNS の名前のどれで開いた画面でも、リンクは `vscode://file/…/` になる",
			"ホストの実ブラウザーで押すと、ホストの VS Code がその worktree のフォルダを開く（実機で確かめる）",
		]
	}
	"R-03": {
		title: "ほかの端末の画面で押すと、Remote-SSH でホストの worktree を開く"
		text: """
			接続元がホスト自身でないとき、ボタンのリンクは `vscode://vscode-remote/ssh-remote+<接続先>/<worktree の絶対パス>/` とする。
			接続先は、設定の `ssh_host`、なければその画面を開いた要求の `Host` の名前（サーバーが受けた名前のうち、ホストの Tailscale の IPv4 のアドレスか MagicDNS の名前のとき。番号を除く）、なければホストの MagicDNS の名前（末尾の `.` を除き小文字）、なければホストの Tailscale の IPv4 のアドレスの順に選ぶ。
			ブラウザーがその名前でダッシュボードに届いたので、その端末はその名前でホストに届く（Tailscale の DNS を使わない端末でも、IP で開いていれば IP になる）。
			"""
		acceptance: [
			"設定がなく、画面を Tailscale の IP で開いたら接続先はその IP、MagicDNS の名前で開いたらその名前になる",
			"設定がなく、`Host` がそのどちらでもない（127.0.0.1 や localhost の転送など）ときは、MagicDNS の名前になる",
			"`ssh_host` を書くと、その値（`user@host` や SSH の設定の別名も可）が接続先になる",
			"MagicDNS の名前が読めなければ、Tailscale の IPv4 のアドレスが接続先になる",
			"`ssh-remote+<接続先>/<パス>/` のリンクが VS Code に受け入れられ、Remote-SSH がそのホストとフォルダに接続を始める（ホストの実ブラウザーで確かめる）。ほかの Mac の画面で押して開くことは、人のタスクとして確かめる",
		]
	}
	"R-04": {
		title: "ホスト自身か、ほかの端末かを、接続元の TCP のアドレスで決める"
		text: """
			サーバーは、`GET /api/v1/repositories` の要求の接続元のアドレスが、loopback か、ホストが待ち受ける Tailscale のアドレスなら `local`、ほかは `remote` とする。IPv4 を写した IPv6（`::ffff:…`）は IPv4 として比べる。
			結果を `server.vscode.client` で画面に伝える。`Host` の頭は使わない。
			"""
		acceptance: [
			"接続元 127.0.0.1 と、ホストの Tailscale のアドレスは `local` になる",
			"ほかの Tailscale のアドレスは `remote` になる",
			"`Host` の頭を変えても判定は変わらない",
		]
	}
	"R-05": {
		title: "利用者の設定の節 `vscode` で、有効と SSH の接続先を変えられる"
		text: """
			`config.json` の最上位の節 `vscode`：`{"enabled": true, "ssh_host": null}`（どちらも省ける。既定は有効で、接続先は自動）。
			`ssh_host` は空でない文字列で、`[user@]host` の形（使える字は英数字と `.`、`_`、`-`。user には `.`、`_`、`-` も可）。
			変えると、起動し直さずに次の要求から効く（orca_web の節と同じ読み方）。`enabled: false` ならボタンを出さない。
			"""
		acceptance: [
			"節がないとき、`server.vscode.enabled` は true",
			"`enabled: false` で、`server.vscode.enabled` は false になり、ボタンが出ない",
			"`ssh_host` を変えると、次の `GET /api/v1/repositories` から接続先が変わる",
		]
	}
	"R-06": {
		title: "パスを URL の道筋として正しく符号にする"
		text:  "worktree の絶対パスを `/` で区切り、各部分を URL の符号（パーセント符号）にしてつなぎ、末尾に `/` を1つ付ける（フォルダとして開く）。"
		acceptance: [
			"空白、日本語、`#`、`%`、`?` を含むパスが、各部分だけ符号になり、`/` は残る",
			"末尾の `/` は、元のパスの末尾の `/` の有無によらず1つになる",
		]
	}
	"R-07": {
		title: "ボタンを押したとき、画面が空のタブを開いたり、画面の中で移動したりしない"
		text:  "画面のリンクの横取り（app.js の interceptLinks）は、`http:`、`https:` でないリンクに手を出さず、ブラウザーの外部の protocol の扱いに任せる。"
		acceptance: [
			"`vscode:` のリンクを押しても、`window.open` で新しいタブを開かない",
			"`vscode:` のリンクを押しても、画面の中の移動（navigate）が起きない",
		]
	}
	"R-08": {
		title: "出荷する参照文書に、使い方と前提を書く"
		text:  "reference_cli.md に「VS Code で開く」の節を足し、設定の節、既定、判定、接続先の決め方、出ない条件、利用者の側の前提（VS Code と Remote-SSH 拡張、初めての接続のプラットフォームの選び、`window.openFoldersInNewWindow` の勧め、ブラウザーと VS Code の確認）を書く。"
		acceptance: [
			"参照文書に `\"vscode\": {\"enabled\": true, \"ssh_host\": null}` と既定の説明がある",
			"参照文書に、本物の Tailscale のアドレスや MagicDNS の名前を書かない（例は 192.0.2.0/24 と example の名前）",
		]
	}
}

failures: {
	"F-01": {
		title: "リモートで接続先が決まらないときは、ボタンを出さない"
		text:  "`ssh_host` がなく、MagicDNS の名前も Tailscale のアドレスも読めないとき、`server.vscode.authority` は null、`problem` に理由を書き、リモートの画面にはボタンを出さない。ローカルの画面には出る。"
		impact: "リモートの端末から開けない。ほかの表示は変わらない。"
		recovery: "`ssh_host` を書くか、Tailscale を動かす。"
	}
	"F-02": {
		title: "壊れた節 `vscode` は、出さない側に倒し、ほかの節に影響しない"
		text:  "形や値の誤り（オブジェクトでない、知らない鍵、`enabled` が真偽でない、`ssh_host` の形の誤り）は `enabled: false` として扱い、理由を `server.vscode.problem` と `dashboard list` の `config_problems` に出す。`dashboard`、`todo`、`orca_web` の節は今までどおり読む。ファイル全体が読めないときは、ほかの節と同じく連携しない側に倒す。"
		impact: "ボタンが出ない。"
		recovery: "`config_problems` の理由のとおりに節を直す。"
	}
	"F-03": {
		title: "worktree の記録が読めない、または使えない worktree だけのときは、ボタンを出さない"
		text:  "構造の `worktrees.status` が `ok` でない、または Scope の worktree のパスが、構造の使える worktree の一覧（`worktrees.paths`。bare、prunable、内部のカタログを除いたもの）にないときは、ボタンを出さない。"
	}
	"F-04": {
		title: "接続元が分からないときは、リモートとして扱う"
		text:  "接続元のアドレスがない、または読めないときは `remote` とする（ホストが SSH で自分に入っても開けるため、誤っても害が小さい）。"
	}
	"F-05": {
		title: "worktree が複数あるときは、構造の順の最初の使える worktree を開く"
	}
}
