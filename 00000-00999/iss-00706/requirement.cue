package spec

// 要件（Issue）。型 specdock/v1。

schema: "specdock/v1"

assurance: {
	level:  "standard"
	reason: "版の番号、移行の手引き、配布資産の inventory と固定の試験だけを変える。機能のコードは変えず、戻しはタグ前の PR の revert と前の wheel の再導入"
}

purpose: "SpecDock 0.9.13 を出し、構造の図（#703）と『横断の構造』（#705）の Unscoped の行の折り返しを、道具の環境と常駐のダッシュボードに届ける。"

background: """
	利用者の依頼（2026-12-01、Claude Code の会話）：iss-00702・iss-00704 の直しの後、「画面の方変わらないようです。ビルドし直す、サーバー再起動する等々必要があるのでしょうか。最後まで作業を完了させてください」。
	タスク担当の調べ（2026-12-01）：常駐のダッシュボード（47800、launchd `io.github.chemitaro.spec-dock.dashboard`）は道具の環境（uv tool）の SpecDock 0.9.12 で動く。v0.9.12 から main（6561e0c49）までの変更は、ダッシュボードの資産（`graph/command.js`、`graph.js`、`allgraph/command.js`・`compose.js`・`arrange.js`）と試験だけで、配布資産（`src/spec_dock/assets/spec_dock/`、`install_root/`、`static-inventory.json`）の変更はない。前の版上げ（iss-00700、0.9.12）の手順：migration.md の節、版の4か所、inventory の行と前の版のバイトの fixture、統合テスト、wheel の確かめ、マージで `release-tag.yml` がタグを作り、wheel を uv tool install し、常駐が版の変化で起動し直す。
	"""

includes: [
	"版を 0.9.13 にする（pyproject.toml、uv.lock、版のファイルの提供側と dogfood）",
	"migration.md（提供側と dogfood）に「## 0.9.13 への更新」の節",
	"static-inventory.json の migration.md と版のファイルの行、v0.9.12 のバイトの fixture、統合テスト",
	"マージの後：タグの確かめ、wheel、道具の環境への導入、常駐の再起動の確かめ、実画面の確かめ（利用者の依頼で、タスク担当が行う）",
]
excludes: [
	"機能のコードの変更",
	"各リポジトリの installation update（必須ではない）",
]

requirements: {
	"R-01": {
		title: "版が 0.9.13 になる"
		text:  "`pyproject.toml`、`uv.lock` の spec-dock の版、`system/spec-dock-version`（提供側と dogfood）が 0.9.13 になる。0.9.12 の版を固定するテスト（`test_issue700_release_0_9_12.py` の `test_the_version_is_0_9_12_in_every_place`）は外し、同じ試験の見出しの並びの検査は「0.9.11 の直後に 0.9.12」だけにする。"
		acceptance: [
			"4つの場所の版がすべて 0.9.13 で、統合テストが確かめる",
			"タグのきれいな取り出しから作った wheel で `spec-dock --version` が `spec-dock 0.9.13` を返す",
		]
	}
	"R-02": {
		title: "migration.md が 0.9.13 の変更を説明する"
		text:  "提供側と dogfood の `docs/migration.md`（バイト一致）に「## 0.9.13 への更新」の節が「## 0.9.12 への更新」の直後にある。#703（構造の図の Unscoped の行を図の幅で折り返す）と #705（『横断の構造』の枠の中の Unscoped の行と「ほかの場所」の行を枠・図の幅で折り返す）の利用者に見える変化、契約が変わらないこと、変わる配布資産は2つ、`installation update` が必須でないこと、常駐が自動で起動し直すこと、戻し方を書く。0.9.12 以前の節は変えない。"
		acceptance: [
			"見出しの順（0.9.12 の直後に 0.9.13）と、主な語（#703、#705、Unscoped、ほかの場所、折り返、整えて収める、契約、installation update、必須ではありません、0.9.12 に戻）が節にあることを統合テストが確かめる",
			"0.9.12 の節とそれより前の部分が fixture（v0.9.12 のバイト）と同じであることを統合テストが確かめる",
			"提供側と dogfood の写しがバイトで一致する",
		]
	}
	"R-03": {
		title: "0.9.12 以前の配布資産を持つリポジトリが受け入れられ、installation update で上がる"
		text:  "`static-inventory.json` の `spec-dock/docs/migration.md` と `spec-dock/system/spec-dock-version` の行が今のハッシュと、v0.9.12 のバイトを既知の古い版として持つ。ほかの行は変えない。"
		acceptance: [
			"v0.9.12 のバイトの fixture（migration.md、版のファイル）を置いた consumer が `installation update` で2つのファイルだけ変わって成功する",
			"前の版の consumer の更新の試験（test_issue700 ほか）も通る",
		]
	}
	"R-04": {
		title: "マージの後、道具の環境と常駐のダッシュボードが 0.9.13 になり、画面で直しが見える"
		text:  "マージで `release-tag.yml` が `v0.9.13` をマージのコミットに作ることを確かめ、タグのきれいな取り出しから wheel を作って `uv tool install --force` で道具の環境に入れ、常駐のダッシュボードが 0.9.13 で動くことを確かめる（自動で起動し直さなければ `launchctl kickstart -k` を一度だけ）。実画面（47800）で、構造の図と『横断の構造』の Unscoped の行が折り返していることを確かめる。"
		acceptance: [
			"`git rev-parse v0.9.13^{commit}` がマージのコミット",
			"`spec-dock --version` が `spec-dock 0.9.13`、`spec-dock dashboard service status --json` の server の版が 0.9.13 で running",
			"47800 の構造の図と『横断の構造』で、Unscoped の項目の多いリポジトリの行が折り返している（画像）",
		]
	}
}

failures: {
	"F-01": {title: "タグのワークフローが失敗したら、マージのコミットに手で `v0.9.13` を作って push する（iss-00700 の手順）"}
	"F-02": {title: "常駐が導入から2分たっても 0.9.13 でなければ、`launchctl kickstart -k gui/$(id -u)/io.github.chemitaro.spec-dock.dashboard` で一度だけ起動し直す"}
}

constraints: [
	"機能のコードを変えない。",
	"道具の環境に入れるのはリリースしたタグの wheel だけ。",
]

decisions: [
	"版を上げて常駐に届けるまでをタスク担当が行う（利用者、2026-12-01、会話：「最後まで作業を完了させてください」）",
]

questions: []
