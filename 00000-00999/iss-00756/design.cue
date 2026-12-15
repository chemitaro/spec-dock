package spec

design: {
	"D-01": {title: "版の固定", satisfies: ["R-01"], text: "pyproject.toml、uv.lock の spec-dock、双方の system/spec-dock-version を合わせる。現行版の検査を test_issue740 から test_issue756 に移し、過去の見出し順と旧版の更新検査を維持する。"}
	"D-02": {title: "移行案内", satisfies: ["R-02"], text: "提供側 docs/migration.md に実験の作成から削除、compare と独立審査を伴う adopt、saved_ref と ID による回収確認、request・record・history を記す。CLI 更新と任意の installation update、8資産の復元と旧 wheel への戻し方を分け、dogfood に写す。"}
	"D-03": {title: "更新と退避", satisfies: ["R-03"], text: "v0.9.16 の SKILL.md、README.md、canonical.md、cli-redesign-guide.html、reference_cli.md、todo.md、migration.md、spec-dock-version を tests/fixtures/issue756 に固定。前6件は旧値登録済み。後2件の inventory を更新し旧値を一度残す。隔離先で公開 CLI の JSON と更新先、退避先のバイトを検査する。"}
}
