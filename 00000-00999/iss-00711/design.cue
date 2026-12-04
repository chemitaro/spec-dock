package spec

// 設計（Issue）。型 specdock/v1。

design: {
	"D-01": {
		title: "版の4か所と試験"
		text:  "pyproject.toml の version、uv.lock の spec-dock の version、`src/spec_dock/assets/spec_dock/system/spec-dock-version` と `spec-dock/system/spec-dock-version`（`0.9.14\\n`）。`test_issue706_release_0_9_13.py` の版固定の試験を外し、見出しの検査を「0.9.12 の直後に 0.9.13」に緩める（iss-00706 が test_issue700 にしたのと同じ）。新しい `tests/integration/test_issue711_release_0_9_14.py` が版の4か所を確かめる。"
		satisfies: ["R-01"]
	}
	"D-02": {
		title: "migration.md の 0.9.14 の節"
		text:  "提供側に節を足し、dogfood に同じバイトを写す。中身は iss-00709 の要件と report.md：横の欄の見出しの「VS Code で開く」（Orca の有無によらない、worktree のない Scope・`?embed=1`・幅 390px 以下では出ない）、ホストの画面は `vscode://file/…/`、ほかの端末は `vscode://vscode-remote/ssh-remote+<接続先>/…/`、判定は接続元の TCP のアドレス、接続先の順（`ssh_host` > 画面を開いた Host > MagicDNS の名前 > Tailscale の IPv4）、設定の節 `vscode`（`{\"enabled\": true, \"ssh_host\": null}`、壊れた節は出さない側）、VS Code の側の前提（Remote-SSH 拡張、`window.openFoldersInNewWindow`）。契約は `GET /api/v1/repositories` の `server` に `vscode` が増えることだけ、変わる配布資産は3つ、installation update は必須でない、常駐は版の変化で自動で起動し直す、戻し方。統合テストが見出しの並び、語、v0.9.13 の前置きの一致を確かめる。"
		satisfies: ["R-02"]
	}
	"D-03": {
		title: "inventory と fixture"
		text:  "`static-inventory.json` の migration.md と版のファイルの2行の sha256 を今のハッシュにし、v0.9.13 のバイトのハッシュを known_old_sha256 の末尾に足す。`tests/fixtures/issue711/` に v0.9.13 の migration.md、版のファイル、reference_cli.md（`git show v0.9.13:<path>` のバイト）。統合テストが inventory の3行と、v0.9.13 の consumer の `installation update` で3つだけ変わることを確かめる。"
		satisfies: ["R-03"]
	}
	"D-04": {
		title: "マージの後の配布と実画面の確かめ"
		text:  "iss-00706 の手順どおり：`gh run list --workflow release-tag.yml` とタグの一致、`git archive --prefix=src/ v0.9.14` を一時のディレクトリに展開して `uv build --wheel`、`uv tool install --force <wheel>`、2分の後に `spec-dock dashboard service status --json`、必要なら kickstart を一度。実画面は 127.0.0.1:47800 と Tailscale の IP の 47800 で、worktree のある Issue（例 iss-00709 の worktree）の横の欄を開き、ボタンの並びと href を確かめ、押して VS Code の窓の題名（`osascript`）で worktree が開いたことを確かめる。確かめで開いた窓は閉じる。"
		satisfies: ["R-04"]
	}
}
