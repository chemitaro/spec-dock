package spec

current: "最新行の確認を一律に要求するため、台帳自体がなくても、台帳に対象行がなくても「未確認」と読める。migration.md の「記載が見えないだけでは許可にしません」は両者と読取不能を区別しない。"
design: {
	"D-01": {
		title: "所管と共有状態を確かめ、台帳の有無、正常性、対象行の順に読む"
		satisfies: ["R-01", "R-02", "F-01"]
		text: """
			src/spec_dock/assets/spec_dock/docs/migration.md「1. 凍結の台帳を確かめる」の読み方・許可・停止の段落を R-01、R-02 の順序に合わせる。確認できない時点で停止し、壊れた台帳から行なし・解除を推定しない。正常時は host/owner/name で絞って最後の行を見る。台帳の管理者・解除手順・確認時点を維持する。0.9.18 の更新案内、切替表の未確認例、更新前と再開の「台帳を確認済み」も、不在確認を含むよう揃える。復旧全般の未確認や集計は維持する。
			同じ docs の canonical.md「エラーと次の1手」STATIC_ASSET_INVALID と reference_cli.md「版の確認と変更の可否」の next_step に短い条件を書く。版不一致や版切替からの migration.md 参照は維持する。
			src/spec_dock/assets/install_root/.agents/skills/ の spec-dock/SKILL.md「版と凍結」冒頭と spec-dock-grill-with-docs/SKILL.md の Read-only bootstrap preflight 10 に同じ分岐を書く。後者の Zero-write の cannot confirm はこの停止条件を参照させ、版警告時の停止と書込み回数の制約を保つ。
			"""
	}
	"D-02": {
		title: "help と診断の既存の文だけを差し替える"
		satisfies: ["R-01", "R-02", "F-01"]
		text: """
			src/spec_dock/runtime/cli/catalog.py の _help_spec で4コマンド共通の Preconditions「If frozen or unconfirmed」を含む2文を英語で改める。canonical sync は単独同期だけに適用し、--registered の説明を保つ。
			src/spec_dock/runtime/application/version_guidance.py の version_diagnostic で checkout_older の condition 両枝の「凍結・未確認」を具体化する。message と details.next_step に反映し、reading または location がある側の改変除外と installation show、両側の承認・退避・パス秘匿、診断の構造と分岐を維持する。
			"""
	}
	"D-03": {
		title: "5点の静的資産の変更を配布履歴に残す"
		satisfies: ["R-03"]
		text: "iss-00782（PR #798）取込後の実装起点で reference_cli.md と catalog.py の該当文を再確認し、並行変更を保つ。src/spec_dock/assets/static-inventory.json の該当5行で変更直前の値を履歴末尾に加え、新しい内容のハッシュを設定する。統括承認済みの同一 worktree の .agents/skills/ 以下2点と spec-dock/docs/ 以下3点だけを配布元に揃える。"
	}
}
