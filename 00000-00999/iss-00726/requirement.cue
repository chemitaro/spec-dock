package spec

// 要件（Issue）。型 specdock/v1。

schema: "specdock/v1"

assurance: {
	level:  "standard"
	reason: "版の番号、移行の手引き、配布資産の inventory と固定の試験だけを変える。機能のコードは変えず、戻しはタグ前の PR の revert と前の wheel の再導入"
}

purpose: "SpecDock 0.9.15 を出し、#722（流れる線の実線、Orca を読めない間の保持）と #725（時刻だけの要約で作り直さない、重い間は点を止める）を、この環境の道具（uv tool）と常駐のダッシュボード（47800）に届ける。"

background: """
	利用者の依頼（2026-12-12、Claude Code の会話）：「もしアップデートの対応が必要なのであれば、アップデートを実施してほしいです」。前の問いは「ブラウザの更新ボタンを押せば適用、反映される状態という認識で良いですか」。
	タスク担当の調べ（2026-12-12）：道具の環境は 0.9.14（`spec-dock --version`、uv tool の receipt は v0.9.14 の wheel）で、入っている dashboard の資産に `.cl-base` も `is-busy` もない。v0.9.14 から main（7355f9b44）までの間に、consumer へ写す配布資産（src/spec_dock/assets/spec_dock、install_root、static-inventory.json）の変更はない。変わったのはパッケージの中の dashboard の JS・CSS と docs だけ。リリースしたタグの wheel だけを道具の環境に入れる（iss-00711 の前例。リリース前の main を入れて他のリポジトリの canonical check が止まった前例が 2026-11-04 にある）。前の版上げ（iss-00711、0.9.14）と同じ手順で行う。
	"""

includes: [
	"版を 0.9.15 にする（pyproject.toml、uv.lock、版のファイルの提供側と dogfood）",
	"migration.md（提供側と dogfood）に「## 0.9.15 への更新」の節",
	"static-inventory.json の migration.md と版のファイルの行、v0.9.14 のバイトの fixture、統合テスト",
	"マージの後：タグの確かめ、wheel、道具の環境への導入、常駐の版の確かめ、47800 で新しい資産が配られていることの確かめ",
]

excludes: [
	"機能のコードの変更",
	"各リポジトリの installation update（必須ではない）",
	"高い負荷の下での見え方の確かめ（負荷は作らない。各 Issue の実ブラウザーの確かめで済んでいる）",
]

requirements: {
	"R-01": {
		title: "版が 0.9.15 になる"
		text:  "`pyproject.toml`、`uv.lock` の spec-dock の版、`system/spec-dock-version`（提供側と dogfood）が 0.9.15 になる。0.9.14 の版を固定するテスト（`test_issue711_release_0_9_14.py` の `test_the_version_is_0_9_14_in_every_place`）は外し、同じ試験の見出しの並びの検査は「0.9.13 の直後に 0.9.14」だけにする。"
		acceptance: [
			"4つの場所の版がすべて 0.9.15 で、統合テストが確かめる",
			"タグのきれいな取り出しから作った wheel で `spec-dock --version` が `spec-dock 0.9.15` を返す",
		]
	}
	"R-02": {
		title: "migration.md が 0.9.15 の変更を説明する"
		text:  "提供側と dogfood の `docs/migration.md`（バイト一致）に「## 0.9.15 への更新」の節が「## 0.9.14 への更新」の直後にある。利用者に見える変化（構造の図と横断の構造の指揮の線：流れる線の下に実線、Orca を読めない間も最大5分は最後の要約で線と帯を描く、時刻だけが違う要約では作り直さない、ページが重い間は点を止めて1枚にする）、公開の JSON・CLI・設定は変わらないこと、変わる配布資産は2つ（migration.md、版のファイル）、`installation update` が必須でないこと、常駐が自動で起動し直すこと、0.9.14 への戻し方を書く。0.9.14 以前の節は変えない。"
		acceptance: [
			"見出しの順（0.9.14 の直後に 0.9.15）と、主な語（#722、#725、実線、5分、installation update、必須ではありません、0.9.14 に戻）が節にあることを統合テストが確かめる",
			"0.9.14 の節とそれより前の部分が fixture（v0.9.14 のバイト）と同じであることを統合テストが確かめる",
			"提供側と dogfood の写しがバイトで一致する",
		]
	}
	"R-03": {
		title: "0.9.14 以前の配布資産を持つリポジトリが受け入れられ、installation update で上がる"
		text:  "`static-inventory.json` の `spec-dock/docs/migration.md` と `spec-dock/system/spec-dock-version` の行が今のハッシュと、v0.9.14 のバイトを既知の古い版として持つ。ほかの行は変えない。"
		acceptance: [
			"v0.9.14 のバイトの fixture（migration.md、版のファイル）を置いた consumer が `installation update` で2つのファイルだけ変わって成功する",
			"前の版の consumer の更新の試験（test_issue711、test_issue706 ほか）も通る",
		]
	}
	"R-04": {
		title: "マージの後、道具の環境と常駐のダッシュボードが 0.9.15 になり、新しい画面の資産が配られる"
		text:  "マージで `release-tag.yml` が `v0.9.15` をマージのコミットに作ることを確かめ、タグのきれいな取り出しから wheel を作って `uv tool install --force` で道具の環境に入れ、常駐のダッシュボードが 0.9.15 で動くことを確かめる。47800 が配る dashboard の JS・CSS に、#722 と #725 の変更（`.cl-base`、`commandSummary`、`summaryKey`、`is-busy`）があることを確かめる。"
		acceptance: [
			"`git rev-parse v0.9.15^{commit}` がマージのコミット",
			"`spec-dock --version` が `spec-dock 0.9.15`、`spec-dock dashboard service status --json` の server の版が 0.9.15 で running",
			"127.0.0.1:47800 から読んだ `views/graph.css` に `.cl-base` と `is-busy`、`core/orca.js` に `commandSummary`、`views/graph/command.js` に `summaryKey` がある",
		]
	}
}

failures: {
	"F-01": {title: "タグのワークフローが失敗したら、マージのコミットに手で `v0.9.15` を作って push する（iss-00700 の手順）"}
	"F-02": {title: "常駐が導入から2分たっても 0.9.15 でなければ、`launchctl kickstart -k gui/$(id -u)/io.github.chemitaro.spec-dock.dashboard` で一度だけ起動し直す"}
}

constraints: [
	"機能のコードを変えない。",
	"道具の環境に入れるのはリリースしたタグの wheel だけ。",
]

decisions: [
	"2026-12-12 利用者：アップデートが必要なら実施する（会話）。→ リリースからこの環境への導入、常駐の確かめまでをタスク担当が行う。",
	"2026-12-12 利用者：spec-dock は社内のツールなので、検証済みの PR はエージェントがマージしてよい（会話）。",
]
