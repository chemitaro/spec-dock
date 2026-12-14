package spec

schema: "specdock/v1"
assurance: {level: "strict", reason: "既存の依存変更と通知失敗の区別が公開 CLI の互換性に関わるため"}
purpose: "依存の変更を維持したまま再検査を要求する。"
constraints: ["epic-00733 の D-05 と共通の制約に従う。iss-00734/report.md の実測と統括の採択（msg_d1549d81e2c1）を前提とする。外部 skill と利用先は変更しない。"]
prerequisites: ["iss-00736"]
requirements: {
	"R-01": {title: "実変更の成功から一度だけ通知する", acceptance: ["導入済みの追加・解除は既定 ref に各一回。未導入・dry-run・不変・変更失敗・不明の送信はゼロ。", "複数 PR に影響しても変更一回につき全件巡回の受付一回まで。既定が develop でも動く。"]}
	"R-02": {title: "通知の部分成功を復旧できるようにする", acceptance: ["権限拒否、判別不能な 404、無効化、応答喪失で changed=true と辺の成功が残り、通知の失敗・不明と exit 6 がわかる。", "受付済み、巡回の成否、対象の最新 status を区別する。受付後に検査が赤・未実行・集約・時間切れでも、受付だけでマージ可と案内せず自動再送しない。"]}
}
failures: {"F-01": {title: "再検査の受付失敗を辺の変更失敗と誤認する", impact: "辺の二重操作や再判定の放置につながる", recovery: "partial と変更済みの辺を表示し、巡回だけ起動する。"}}
