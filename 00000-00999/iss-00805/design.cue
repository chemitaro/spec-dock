package spec

design: {
	"D-01": {title: "版の固定", satisfies: ["R-01"], text: "pyproject.toml、uv.lock の spec-dock、双方の system/spec-dock-version を合わせる。現行版の検査を issue756 から issue805 へ移す。"}
	"D-02": {title: "移行案内", satisfies: ["R-02"], text: "提供側 migration.md に工程表、todo、休止、依存、launchd の変更を書く。凍結先を除外し、本体と資産の照合、更新、復旧を既存の版切替手順に結び付け、dogfood に写す。issue756 と issue767 の履歴検査は新節の挿入だけを許す。"}
	"D-03": {title: "更新と退避", satisfies: ["R-03"], text: "edf8ac841 の両 SKILL.md、README.md、canonical.md、cli-redesign-guide.html、reference_cli.md、todo.md、migration.md、spec-dock-version を tests/fixtures/issue805 に固定する。末尾2件の inventory を実体から更新し全件の旧値を保持する。隔離先で公開 CLI の JSON、更新先と退避先のバイトを照合する。"}
}
