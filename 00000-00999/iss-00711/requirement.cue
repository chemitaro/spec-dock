package spec

// 要件（Issue）。型 specdock/v1。

schema: "specdock/v1"

assurance: {
	level:  "standard"
	reason: "版の番号、移行の手引き、配布資産の inventory と固定の試験だけを変える。機能のコードは変えず、戻しはタグ前の PR の revert と前の wheel の再導入"
}

purpose: "SpecDock 0.9.14 を出し、iss-00709（#710）の「VS Code で開く」を、この環境の道具（uv tool）と常駐のダッシュボード（47800）に届け、実画面で動くことを確かめる。"

background: """
	利用者の依頼（2026-12-05、Claude Code の会話）：「この環境のスペックドックに対して VS Codeで開くをの機能を追加してください。動作確認までしてほしいです」。
	タスク担当の調べ（2026-12-05）：道具の環境と常駐のダッシュボード（launchd `io.github.chemitaro.spec-dock.dashboard`、47800、Tailscale あり）は 0.9.13。v0.9.13 から main（205301353）までの配布資産の変更は `spec-dock/docs/reference_cli.md` だけで、inventory の行は #710 で今のハッシュと v0.9.13 のバイトを既知の古い版として持つ。リリース前の main の build を道具の環境に入れると、ほかのリポジトリの `canonical check` が止まった前例（2026-11-04）があるため、リリースしたタグの wheel だけを入れる。前の版上げ（iss-00706、0.9.13）と同じ手順で行う。
	"""

includes: [
	"版を 0.9.14 にする（pyproject.toml、uv.lock、版のファイルの提供側と dogfood）",
	"migration.md（提供側と dogfood）に「## 0.9.14 への更新」の節",
	"static-inventory.json の migration.md と版のファイルの行、v0.9.13 のバイトの fixture、統合テスト",
	"マージの後：タグの確かめ、wheel、道具の環境への導入、常駐の版の確かめ、実画面での「VS Code で開く」の確かめ",
]

excludes: [
	"機能のコードの変更",
	"各リポジトリの installation update（必須ではない）",
	"ほかの Mac からの確かめ（人のタスク t-vhzk のまま）",
]

requirements: {
	"R-01": {
		title: "版が 0.9.14 になる"
		text:  "`pyproject.toml`、`uv.lock` の spec-dock の版、`system/spec-dock-version`（提供側と dogfood）が 0.9.14 になる。0.9.13 の版を固定するテスト（`test_issue706_release_0_9_13.py` の `test_the_version_is_0_9_13_in_every_place`）は外し、同じ試験の見出しの並びの検査は「0.9.12 の直後に 0.9.13」だけにする。"
		acceptance: [
			"4つの場所の版がすべて 0.9.14 で、統合テストが確かめる",
			"タグのきれいな取り出しから作った wheel で `spec-dock --version` が `spec-dock 0.9.14` を返す",
		]
	}
	"R-02": {
		title: "migration.md が 0.9.14 の変更を説明する"
		text:  "提供側と dogfood の `docs/migration.md`（バイト一致）に「## 0.9.14 への更新」の節が「## 0.9.13 への更新」の直後にある。#710 の利用者に見える変化（横の欄の「VS Code で開く」、ホストではローカル、ほかの端末では Remote-SSH、接続先の順、設定の節 `vscode`、出ない条件、VS Code の側の前提）、API の追加（`server.vscode`）のほかに契約が変わらないこと、変わる配布資産は3つ（reference_cli.md、migration.md、版のファイル）、`installation update` が必須でないこと、常駐が自動で起動し直すこと、戻し方を書く。0.9.13 以前の節は変えない。"
		acceptance: [
			"見出しの順（0.9.13 の直後に 0.9.14）と、主な語（#710、VS Code で開く、Remote-SSH、ssh_host、vscode、server.vscode、installation update、必須ではありません、0.9.13 に戻）が節にあることを統合テストが確かめる",
			"0.9.13 の節とそれより前の部分が fixture（v0.9.13 のバイト）と同じであることを統合テストが確かめる",
			"提供側と dogfood の写しがバイトで一致する",
		]
	}
	"R-03": {
		title: "0.9.13 以前の配布資産を持つリポジトリが受け入れられ、installation update で上がる"
		text:  "`static-inventory.json` の `spec-dock/docs/migration.md` と `spec-dock/system/spec-dock-version` の行が今のハッシュと、v0.9.13 のバイトを既知の古い版として持つ。`spec-dock/docs/reference_cli.md` の行は #710 のまま（v0.9.13 のバイトを既知の古い版として持つ）。ほかの行は変えない。"
		acceptance: [
			"v0.9.13 のバイトの fixture（migration.md、版のファイル、reference_cli.md）を置いた consumer が `installation update` で3つのファイルだけ変わって成功する",
			"前の版の consumer の更新の試験（test_issue706 ほか）も通る",
		]
	}
	"R-04": {
		title: "マージの後、道具の環境と常駐のダッシュボードが 0.9.14 になり、実画面で「VS Code で開く」が動く"
		text:  "マージで `release-tag.yml` が `v0.9.14` をマージのコミットに作ることを確かめ、タグのきれいな取り出しから wheel を作って `uv tool install --force` で道具の環境に入れ、常駐のダッシュボードが 0.9.14 で動くことを確かめる。実画面（47800）で、worktree のある Issue の横の欄に「VS Code で開く」が出て、押すとこのホストの VS Code でその worktree が開くことを確かめる。"
		acceptance: [
			"`git rev-parse v0.9.14^{commit}` がマージのコミット",
			"`spec-dock --version` が `spec-dock 0.9.14`、`spec-dock dashboard service status --json` の server の版が 0.9.14 で running",
			"47800 の実画面で、worktree のある Issue の横の欄に「VS Code で開く」が「Orca で開く」の並びに出て、押すとこのホストの VS Code でその worktree の窓が開く（画像と VS Code の窓の題名）",
			"Tailscale の IP（http://<Tailscale の IP>:47800）で開いた画面でも、このホストの画面はローカルと判定され `vscode://file/…` になる",
		]
	}
}

failures: {
	"F-01": {title: "タグのワークフローが失敗したら、マージのコミットに手で `v0.9.14` を作って push する（iss-00700 の手順）"}
	"F-02": {title: "常駐が導入から2分たっても 0.9.14 でなければ、`launchctl kickstart -k gui/$(id -u)/io.github.chemitaro.spec-dock.dashboard` で一度だけ起動し直す"}
}

constraints: [
	"機能のコードを変えない。",
	"道具の環境に入れるのはリリースしたタグの wheel だけ。",
	"確かめで開いた VS Code の窓は、確かめの後に閉じる（利用者が開いていた窓は閉じない）。",
]

decisions: [
	"2026-12-05 利用者：この環境のスペックドックに「VS Code で開く」を追加し、動作確認まで行う（会話）。→ リリースからこの環境への導入、実画面の確かめまでをタスク担当が行う。",
]
