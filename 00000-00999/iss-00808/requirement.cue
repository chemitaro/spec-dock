package spec

schema: "specdock/v1"
assurance: {
	level:  "standard"
	reason: "変更の前の停止条件という安全の境界を文言で変えるため、配布のスキル・案内・help の一致を試験で確かめる"
}
purpose: "所管の Scope に凍結の台帳がないだけで、変更の担当が作業を止める誤りを防ぐ。"
background: "2026-12-17 に3件の停止が発生。discussions/origin.md の CTO 決定と統括回答（msg_aa6a63c660ad、msg_7f429594536f）に従う。"
includes: [
	"配布する spec-dock と spec-dock-grill-with-docs の SKILL.md、migration.md、canonical.md、reference_cli.md、対応する dogfood の写しと static-inventory.json",
	"catalog.py の installation update・installation uninstall・work finish・canonical sync の help、version_guidance.py の checkout_older の更新案内2通り、各回帰試験",
]
excludes: ["台帳の作成・追記（他 repository を含む）、CLI による台帳の読取りや判定、コマンド動作・版判定・権限の変更、実環境への配布、0.9.19 への版更新"]
requirements: {
	"R-01": {
		title: "台帳の不在と対象行の不在を、それぞれ未凍結とする"
		acceptance: [
			"所管の GM・PM の共有 Scope 直下に discussions/freeze-ledger.json がないと確認できたら、対象 repository は未凍結として進める。",
			"正常な台帳が空配列、または他の repository の行だけでも未凍結として進める。どちらの不在にも台帳の新設、released の追記、別の解除証跡を求めない。",
			"正常な台帳に対象行がある場合はその repository の最後の行で決める。released なら進め、frozen なら全 clone・worktree で変更を止める。",
		]
	}
	"R-02": {
		title: "確認不能を不在扱いせず、同じ判断をどの入口からも読めるようにする"
		acceptance: [
			"破損・矛盾・競合、所管不明、読取不能、根拠不足や未同期で不在または正常性を確認できない場合は変更を止め、統括（いなければ利用者）に照合を返す。",
			"両スキル・移行手順に R-01 と停止条件を明記する。短い案内・help・診断にも台帳なしと正常な台帳で対象行なしの両方を未凍結と明示し、凍結・破損・矛盾・確認不能なら停止と分かる。旧文による一律停止が残らない。",
			"依頼・割当・実行（既存割当、変更の dry-run、更新・削除、直接編集、PR 反映を含む）に適用し、閲覧は続けられる。未凍結でも版・改変・承認など独立の制約を守る。CLI は台帳を読まない。",
		]
	}
	"R-03": {
		title: "配布と自リポジトリの案内を揃え、既知の旧資産を更新できる"
		acceptance: ["静的5点は配布元・dogfood・新規導入先でバイト一致し、inventory の sha256 と一致する。既存の known_old_sha256 を保持し直前の sha256 を一度だけ加える。旧内容は known-old として更新でき、未知の編集は上書きしない。"]
	}
}
failures: {
	"F-01": {title: "共有先が読めず台帳が見えない場合は停止する。正常な台帳に他の repository の frozen だけがある場合は進める。"}
}
