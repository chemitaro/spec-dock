package spec

design: {
	"D-01": {title: "版の固定", satisfies: ["R-01"], text: "pyproject.toml と uv lock による uv.lock、双方の system/spec-dock-version をそろえる。現行版固定を test_issue726 から test_issue740_release_0_9_16.py に移し、旧見出し間の順序検査は残す。"}
	"D-02": {title: "移行案内", satisfies: ["R-02"], text: "提供側 docs/migration.md の新規導入の前に節を挿入して dogfood に写す。experiment.json、2つの診断、リンクを直さず統括に返すこと、保護拒否時の印の案内置換、CLI と資産の更新の違い、旧版で保護を失うことを書く。"}
	"D-03": {title: "旧版と更新の比較", satisfies: ["R-03"], text: "tests/fixtures/issue740 にタグの migration.md、spec-dock-version、canonical.md、SKILL.md を固定。後二者の旧ハッシュは #728 で登録済み。static-inventory.json の前二者だけ現行値を更新し旧値を一度追加。隔離した consumer の installation update で変更集合とバックアップを比較する。"}
	"D-04": {title: "統括による配布", satisfies: ["R-04"], text: "本人承認後、release-tag.yml の v0.9.16 とマージ SHA を照合し、タグのクリーンな展開から uv build --wheel、uv tool install --force で導入。CLI と dashboard service status --json の running・版、127.0.0.1:47800 の /assets/views/graph.css と /assets/core/orca.js の応答をタグに照合。不一致なら配布を止める。"}
}
