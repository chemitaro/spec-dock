package spec

// 設計（Issue）。型 specdock/v1。

design: {
	"D-01": {
		title: "版の4か所と試験"
		text:  "pyproject.toml の version、uv.lock の spec-dock の version、`src/spec_dock/assets/spec_dock/system/spec-dock-version` と `spec-dock/system/spec-dock-version`（`0.9.13\\n`）。`test_issue700_release_0_9_12.py` の版固定の試験を外し、見出しの検査を「0.9.11 の直後に 0.9.12」に緩める（iss-00700 が test_issue688 にしたのと同じ）。新しい `tests/integration/test_issue706_release_0_9_13.py` が版の4か所を確かめる。"
		satisfies: ["R-01"]
	}
	"D-02": {
		title: "migration.md の 0.9.13 の節"
		text:  "提供側に節を足し、dogfood に同じバイトを写す。中身は iss-00702・iss-00704 の要件と report.md（構造の図：図のレイアウトの幅で折り返し、行の下の端を保つ、「整えて収める」も候補の幅ごとに測る。『横断の構造』：枠の中身の幅・外側の棚の幅で折り返す、探索も同じ幅で測る。+N の畳みや押したときの動きは変わらない）。契約の変更なし、変わる配布資産は2つ、installation update は必須でない、常駐は 0.9.12 のサーバーなら版の変化で自動で起動し直す、戻し方。統合テストが見出しの並び、語、v0.9.12 の前置きの一致を確かめる。"
		satisfies: ["R-02"]
	}
	"D-03": {
		title: "inventory と fixture"
		text:  "`static-inventory.json` の2行の sha256 を今のハッシュにし、v0.9.12 のバイトのハッシュを known_old_sha256 の末尾に足す。`tests/fixtures/issue706/` に v0.9.12 の migration.md と版のファイル（`git show v0.9.12:<path>` のバイト）。統合テストが inventory の行と、v0.9.12 の consumer の `installation update` で2つだけ変わることを確かめる。"
		satisfies: ["R-03"]
	}
	"D-04": {
		title: "マージの後の配布"
		text:  "iss-00700 の report の手順どおり：`gh run list --workflow release-tag.yml` とタグの一致、`git archive --prefix=src/ v0.9.13` を一時のディレクトリに展開して `uv build --wheel`、`uv tool install --force <wheel>`（前後に pyvenv.cfg の version_info を控える）、2分の後に `spec-dock dashboard service status --json`、必要なら kickstart を一度、47800 の実画面を Playwright で撮る。"
		satisfies: ["R-04"]
	}
}
