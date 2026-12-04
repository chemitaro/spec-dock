package spec

// 設計（Issue）。型 specdock/v1。

goals: [
	"サーバーは、設定と接続元から `server.vscode`（`{enabled, client, authority, problem}`）を作って返すだけにし、プロセスを起動しない。",
	"画面は、`server.vscode` と構造の `scope.worktrees` から、純粋な関数で URL を作り、普通の `<a href>` を置く。",
]

current: """
- `dashboard_server.py` の `_Handler._dispatch()` は `Request(method, path, query, headers, body)` を作り、接続元（`self.client_address`）を渡さない。
- `DashboardHttp` は受ける名前（`hosts`）と埋め込みの名前（`embed_hosts`）を持つが、Tailscale のアドレスと MagicDNS の名前を別の値としては持たない。`add_tailscale()` が後から名前を足す。
- `_repositories()` は `server.orca_web` を返す。画面（app.js）は `state.server` に持ち、`viewCtx()` が `orcaProblem` などを渡す。
- 設定は `user_config.py` の `read_user_orca_web()` と、`domain/orca_web.py` の `parse_orca_web()` が読む。`dashboard_site.py` の一覧の読みで、節の問題を `config_problems` に足す。
- 横の欄（panel.js）は見出しに `.pn-orca` の場所を作り、`createOpenButton`（orca_marks.js）で orca-web のボタンを置く。表示の条件は `orca_logic.js` の `openTarget`（純粋）。
- 構造の JSON は、Scope ごとの `worktrees`（`{path, branch}`）と、全体の使える worktree の `worktrees.paths`（`worktrees.status`）を持つ（orca_match.js の matchWorktrees が使う）。
- app.js の `interceptLinks` は、オリジンの違うリンクを `window.open(url, "_blank")` で開く。`vscode:` のリンクは空のタブを開いてしまう。
"""

target: """
```text
GET /api/v1/repositories ──(接続元のアドレス)──▶ classify_client ─┐
config.json の vscode ──▶ parse_vscode ─────────────────────────────┼─▶ vscode_target ─▶ server.vscode
Tailscale の IPv4 と MagicDNS（DashboardHttp が持つ） ──────────────┘
                                                                         │
画面: viewCtx().vscode ─▶ vscode_logic.vscodeLink(vscode, structure, scopeId, embed) ─▶ panel.js の .pn-vscode に <a href>
```
"""

design: {
	"D-01": {
		title: "設定の節 `vscode` の読み（domain/vscode.py、infra/user_config.py）"
		text: """
			`VsCodeSettings(enabled: bool = True, ssh_host: str | None = None, problem: str | None = None, section_problem: bool = False)` と `parse_vscode(payload, *, read_error=None)` を `domain/orca_web.py` と同じ形で作る（同じ `_document` と `USER_SCHEMA` を使う）。
			- ファイルがない、節がない → 既定（有効、`ssh_host` なし）。
			- 読めない（read_error）、文書の形の誤り → `enabled=False`、`problem` あり（section_problem は False。orca_web と同じ）。
			- 節がオブジェクトでない、知らない鍵、`enabled` が bool でない、`ssh_host` が null でも `^(?:[A-Za-z0-9._-]+@)?[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?$` に合う文字列でもない → `enabled=False`、`section_problem=True`。
			`user_config.py` に `read_user_vscode(path=None)` を、`read_user_orca_web` と同じ境界で足す。
			"""
		satisfies: ["R-05", "F-02"]
	}
	"D-02": {
		title: "一覧の読みに設定を載せ、節の問題を config_problems に出す（application/dashboard_site.py）"
		text: """
			`_Listing` に `vscode: VsCodeSettings` を足し、`orca_web` と同じ場所で読む（設定のファイルの署名が変われば読み直すので、起動し直さずに効く）。
			`section_problem` のとき `ConfigProblem("user", <設定のパス>, problem)` を足す。`DashboardSite.vscode()` で今の値を返す。
			"""
		satisfies: ["R-05", "F-02"]
	}
	"D-03": {
		title: "接続元のアドレスと、ホストの Tailscale の値を、アプリへ渡す（infra/dashboard_server.py、application/dashboard_http.py）"
		text: """
			- `Request` に末尾の既定つきの項目 `peer: str | None = None` を足し、`_dispatch()` で `self.client_address[0]` を渡す（既存の `Request(...)` の呼び出しは変えずに動く）。
			- `DashboardHttp` に `tailscale_address: str | None`、`tailscale_dns: str | None` を足す（既定 None）。`start()` は見つけた `address` と `dns` を渡し、`add_tailscale()` は後から見つけた値を書く。
			"""
		satisfies: ["R-04"]
	}
	"D-04": {
		title: "判定と接続先の決め（domain/vscode.py）と、`server.vscode` の返事"
		text: """
			純粋な関数を2つ置く。
			- `classify_client(peer, local_addresses) -> "local" | "remote"`：`ipaddress.ip_address` で読み、IPv4 を写した IPv6 は `ipv4_mapped` に直す。loopback か `local_addresses` にあれば `local`。ない・読めないは `remote`（F-04）。
			- `vscode_target(settings, *, client, dns, address, host=None) -> {enabled, client, authority, problem}`：`enabled` が False なら `{enabled: False, client, authority: None, problem: settings.problem}`。接続先は `ssh_host` > `host`（`address` か `dns` と一致するときだけ。ほかの値は捨てる） > `dns` > `address`。どれもなければ `authority: None`、`problem: "SSH の接続先が決まりません（ssh_host を設定するか Tailscale を動かしてください）"`（F-01。ローカルでも返すが、画面はローカルなら authority を使わない）。
			`_repositories(request)` の `server` に `"vscode": vscode_target(self.site.vscode(), client=classify_client(request.peer, {LOCAL_HOST, self.tailscale_address}), dns=self.tailscale_dns, address=self.tailscale_address, host=<要求の Host の名前を小文字にし、番号を除いたもの>)` を足す（Host はすでに `_host_allowed` で受けた名前に限られている）。返事は今までどおり `Cache-Control: no-store`。
			"""
		satisfies: ["R-03", "R-04", "F-01", "F-04"]
	}
	"D-05": {
		title: "URL を作る純粋な部品（assets/dashboard/views/_shared/vscode_logic.js）"
		text: """
			- `folderPath(path)`：絶対パスでない、NUL を含む、`..` の部分を含むなら null。末尾の `/` を除き、`/` で区切った各部分を `encodeURIComponent` にしてつなぎ、末尾に `/` を1つ付ける（R-06）。
			- `pickWorktree(structure, scopeId)`：`structure.worktrees.status` が `ok` でなければ null。Scope の `worktrees` の順に、`normPath(path)` が `structure.worktrees.paths` にある最初のものの path（F-03、F-05。orca_match.js の `normPath` を使う）。
			- `vscodeLink({vscode, structure, scopeId, embed})` → `{href, title, key}` か null：`vscode?.enabled` でない、`embed`、worktree がない → null。`client === "local"` → `vscode://file` + folderPath。そうでなく `authority` があれば `vscode://vscode-remote/ssh-remote+` + `encodeURIComponent` しない authority（形はサーバーが確かめた値か Tailscale の値）+ folderPath。authority がなければ null。`key` は href と title をつないだ文字列（描き直しの判定に使う）。
			"""
		satisfies: ["R-02", "R-03", "R-06", "F-01", "F-03", "F-05"]
	}
	"D-06": {
		title: "横の欄のボタン（panel.js、orca_marks.js の隣の vscode_button.js、panel.css、アイコン）"
		text: """
			- panel.js の見出しに `<span class="pn-vscode"></span>` を `.pn-orca` のすぐ後に足し、`parts.vscode` に持つ。`build()` で `createVsCodeButton(parts.vscode, {doc: document})` を作る。
			- `createVsCodeButton(slot, {doc})` は `update(input)` と `reset()` を持つ（createOpenButton と同じ形）。`update` は `vscodeLink(input)` を呼び、key が前と同じなら何もしない。null なら slot を空にする。あれば `<a class="pn-vscode-open" href=… title=… aria-label="Open（VS Code で開く）">` に VS Code のロゴ（インラインの SVG、`aria-hidden`）と `Open` を DOM の API で作って置く（文字列の HTML に href を差し込まない）。
			- `refreshOrca()` の中で、`openButton.update` の後に `vscodeButton.update({vscode: ctx.vscode, structure: ctx.data, scopeId: scope.id, embed: ctx.embed})` を呼び、その後に `fitHead()`（見出しの幅が変わるため）。
			- app.js の `viewCtx()` に `vscode: state.server?.vscode ?? null` を足す。
			- 見た目は panel.css に `.pn-vscode-open`：Orca のボタンの sm と同じ寸法（高さ 24px、横の余白、1px の線、角丸 `--ds-radius-s`、字の太さ 700、背景は透明、色はデザインシステムの文字と線の色）。幅 390px 以下では `.pn-vscode` を `display: none`。
			"""
		satisfies: ["R-01"]
	}
	"D-07": {
		title: "リンクの横取りが外部の protocol に手を出さない（app.js）"
		text:  "`interceptLinks` で `new URL(anchor.href, location.href)` の後、`url.protocol` が `http:` でも `https:` でもなければ、`preventDefault` せずに返す。ブラウザーが外部の protocol の扱い（確認を含む）を行う。"
		satisfies: ["R-07"]
	}
	"D-08": {
		title: "参照文書の節（assets/spec_dock/docs/reference_cli.md）"
		text:  "「orca-web との連携」の節の後に「VS Code で開く」の節を足す。設定の3段の説明（`config.json` の節の並び）にも `vscode` を足す。例のアドレスは 192.0.2.0/24、名前は `host.example.ts.net`。"
		satisfies: ["R-08"]
	}
}

compatibility: """
- `Request` の新しい項目は末尾の既定つきなので、テストや他の呼び出しの `Request(...)` は変えずに動く。
- `server` に `vscode` の鍵が増えるだけで、既存の鍵は変えない。設定の節がなければ既定で有効になる（既存の利用者にもボタンが出る。前提は利用者の決定）。
- orca-web の部品と契約は変えない。
"""

risks: [
	"`ssh-remote+` の URL の形は、汎用の形（`vscode-remote/{remoteName}+{authority}/{path}`）だけが公式で、SSH の例は公式にない。実機で確かめ（S-06）、合わなければ設計に戻す。",
	"新しい窓で開くかは、利用者の VS Code の `window.openFoldersInNewWindow` に従う（`?windowId=_blank` は公式でないので使わない）。",
	"押した後に開けたかを画面は知れない（ブラウザーと VS Code の確認、Remote-SSH 拡張がない端末）。参照文書に前提を書く。",
	"VS Code のロゴは利用者の決定で使う。形は小さなインラインの SVG とし、外から読まない。",
]
