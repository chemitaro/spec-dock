package spec

// 設計（Issue）。型 specdock/v1。

design: {
	"D-01": {
		title: "版の4か所と試験"
		text:  "pyproject.toml の version、uv.lock の spec-dock の version（`uv lock` で更新）、`src/spec_dock/assets/spec_dock/system/spec-dock-version` と `spec-dock/system/spec-dock-version`（`0.9.15\\n`）。`test_issue711_release_0_9_14.py` の版固定の試験を外し、見出しの検査を「0.9.13 の直後に 0.9.14」に緩める（iss-00711 が test_issue706 にしたのと同じ）。新しい `tests/integration/test_issue726_release_0_9_15.py` が版の4か所を確かめる。"
		satisfies: ["R-01"]
	}
	"D-02": {
		title: "migration.md の 0.9.15 の節"
		text:  "提供側に節を足し、dogfood に同じバイトを写す。中身は iss-00721 と iss-00724 の要件と report.md：構造の図と横断の構造の指揮の線について、流れる線の下に細く薄い実線を描き点はその上で流れる（#722）、Orca を一時的に読めない間も最後に読めた要約で最大5分は線と帯を描き、過ぎたら今までどおり外す（#722。Orca の印と「Orca で開く」は変わらない）、取得の時刻だけが違う要約では線を作り直さない（#725）、ページの長いタスクが続く間は点を止めて1枚にし、静かになれば流れる（#725）。公開の JSON・CLI・設定は変わらない、変わる配布資産は2つ、installation update は必須でない、常駐は版の変化で自動で起動し直す、ブラウザーは再読み込みで新しい画面になる、戻し方（0.9.14 の wheel を入れ直す。配布資産を 0.9.15 に上げた後なら、その更新の PR（版のファイルを含む）を `git revert` して前のバイトに戻す。版のファイルだけを戻すと 0.9.14 の `canonical check` が止まる。0.9.14 の節と同じ書き方）。統合テストが見出しの並び、語、v0.9.14 の前置きの一致を確かめる。"
		satisfies: ["R-02"]
	}
	"D-03": {
		title: "inventory と fixture"
		text:  "`static-inventory.json` の migration.md と版のファイルの2行の sha256 を今のハッシュにし、v0.9.14 のバイトのハッシュを known_old_sha256 の末尾に足す。`tests/fixtures/issue726/` に v0.9.14 の migration.md と版のファイル（`git show v0.9.14:<path>` のバイト）。統合テストが inventory の2行と、v0.9.14 の consumer の `installation update` で2つだけ変わることを確かめる。"
		satisfies: ["R-03"]
	}
	"D-05": {
		title: "導入の後の戻し方"
		text:  "導入の後に戻すときは、この PR の revert を main にマージして dogfood の2つのファイルを 0.9.14 のバイトに戻してから（または同時に）、v0.9.14 の wheel を `uv tool install --force` で入れる。wheel だけを戻すと、0.9.14 の inventory が dogfood の 0.9.15 のバイトを知らず、`canonical check` が `STATIC_ASSET_INVALID` を返す。"
		satisfies: ["R-04"]
	}
	"D-04": {
		title: "マージの後の配布と確かめ"
		text:  "iss-00711 の手順どおり：`gh run list --workflow release-tag.yml` とタグの一致、`git archive --prefix=src/ v0.9.15` を一時のディレクトリに展開して `uv build --wheel`、`uv tool install --force <wheel>`、2分の後に `spec-dock dashboard service status --json`、必要なら kickstart を一度。47800 の資産は `curl http://127.0.0.1:47800/<資産のパス>` で読み、語を確かめる（資産のパスは index の HTML か service の応答から確かめる）。"
		satisfies: ["R-04", "F-01", "F-02"]
	}
}

compatibility: "公開の JSON・CLI・設定は変わらない。consumer の配布資産は migration.md と版のファイルだけが変わり、installation update は必須でない。"
risks: [
	"常駐が起動し直す間（数秒）、ダッシュボードが応答しない。",
]
