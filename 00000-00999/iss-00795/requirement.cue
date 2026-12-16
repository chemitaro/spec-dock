package spec

schema: "specdock/v1"
assurance: {level: "standard", reason: "共有の作業中ラベルを外すため誤解除を防ぐ必要がある。Issue とブランチは残り、再開できる。"}
purpose: "途中で手を止めた Scope を、完了させずに作業中の一覧から外す。"
background: "0.9.17 では active clear 後も GitHub に spec-dock:in-progress が残る。選択が既に空でも復旧したい。"
requirements: {
	"R-01": {
		title: "明示した open の Initiative・Epic・Issue を休止できる"
		acceptance: [
			"直接選択が対象自身または empty のとき、spec-dock work pause ID --yes --json は正常時に終了0。v2 の command は work pause、data.kind は work-pause、scope_id は正規化した ID。status はラベルか選択を変えれば succeeded、双方ともなければ unchanged。再実行で二重に削除しない。",
			"対象の spec-dock:in-progress だけが外れ、open、他ラベル、担当者、依存、子孫、仕様、HEAD と branch が保たれる。保存・同期を要求しない。対象の直接記録だけを消し active リンクを未選択に揃える。元から empty ならローカル選択とリンクは触らない。",
			"effects に github.issue.label と selection.clear の結果（succeeded 又は unchanged）を区別して返す。--dry-run は --yes 不要、同じ適用条件で終了0 planned、各効果は planned 又は unchanged。GitHub・選択・リンク・仕様・Git の変更なし（読み取り用キャッシュ更新は可）。",
		]
	}
	"R-02": {
		title: "表示が追随し、同じブランチで再開できる"
		acceptance: [
			"休止成功直後の active show は empty、scope show ID --json の data.result.scope.in_progress は false。更新済み観測からの Dashboard で通常の依存なしの葉は ready、未解消の依存があれば blocked。配下の作業で親が doing になる既存集計は保つ。",
			"通常の開始条件を満たす葉で work start ID --branch 既存名 が終了0、選択・ラベル・in_progress=true・doing が戻る。active clear は従来どおり GitHub 不変、work finish の完了契約も保つ。",
			"help、配布する spec-dock スキルと reference_cli.md で3操作の違い、他PCでの作業確認、empty からの解除と再開例、失敗時の確認先を読める。",
		]
	}
	"R-03": {
		title: "対象を安全に決められないとき、または休止を確認できないときは成功を返さない"
		acceptance: [
			"ID 省略は使用法エラー2。@current・GitHub ref、適用時の --yes 欠落、--offline、closed、別の直接選択（親子を含む）、同じ clone の他 worktree で対象を選択中は終了3 failed。事前拒否ではラベル・選択とも変更しない。通常の版・期待値・種類のガードも有効。",
			"GitHub が削除を明確に拒否すれば終了5 failed。実行結果不明又は変更後の確認・選択解除失敗は終了6 partial。effects と recovery.instructions に判明した効果と確認手順を残す。解除が確認できるまで選択を消さず、新しい選択は常に保護する。",
		]
	}
}
failures: {
	"F-01": {title: "選択・一覧の破損や競合は安全側で停止する", recovery: "全 worktree の active show と対象 ID を確認する。"}
	"F-02": {title: "ラベルと選択の片方しか変わらない", recovery: "GitHub、scope show、active show を照合し、他で作業中でないことを再確認して明示的にやり直す。"}
}
excludes: ["他PCの自動判定、永続的な休止状態、Dashboard の新表示、todo、版更新、既存環境への配布"]
