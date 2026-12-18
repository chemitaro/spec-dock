package spec

design: {
	"D-01": {title: "版の固定", satisfies: ["R-01"], text: "pyproject.toml、uv.lock の spec-dock、双方の system/spec-dock-version を合わせる。現行版の検査を issue805 から issue838 へ移す。"}
	"D-02": {title: "移行案内", satisfies: ["R-02"], text: "提供側 migration.md に本人の回答と担当の回収、todo の編集と図、工程表、依存表示、リポジトリ選択、退避先、常駐 Dashboard の再起動 の変更を書く。凍結先を除外し、本体と資産の照合、更新、復旧を既存の版切替手順に結び付け、dogfood に写す。issue805 と issue767 の見出し検査に新節を加え、0.9.18 までの前置きは #808 の台帳判定の変更だけを許す。"}
	"D-03": {title: "更新と退避", satisfies: ["R-03"], text: "42e65fb6d の両 SKILL.md、README.md、canonical.md、cli-redesign-guide.html、reference_cli.md、todo.md、migration.md、spec-dock-version を tests/fixtures/issue838 に固定する。末尾2件の inventory を実体から更新し全件の旧値を保持する。隔離先で公開 CLI の JSON、更新先と退避先のバイトを照合する。"}
}
