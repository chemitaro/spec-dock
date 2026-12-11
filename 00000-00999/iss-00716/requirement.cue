package spec

// exp-00719-a の要件案。採否は統括が判断する。
schema: "specdock/v1"

assurance: {
	level:  "strict"
	reason: "置き場が自動同期・pushの対象に入らないことと、保全の検査が要る"
}

purpose:    "統括が指定した仕様の版から実験ごとの編集場所を用意し、Codexの実験workerが編集した案を手元で比べ、採否を決めるまで回収できるようにする。"
background: "iss-00718では、独立したsidecarの変更が別の実験・正本の作業ツリー・正本のremoteへ伝わらないことを、使い捨ての環境で観測した。Codex 0.174.0の組み込み :workspace では、実験worktree内のファイルに書けた一方、リンクを経由したstate root配下のsidecarへの書き込みは拒まれた。"
includes: ["実験の仕様の置き場、Baseの記録、experiment create/list/show/diff/remove、削除前の差分保全"]
excludes: [
	"実験worktreeでの既存SpecDockコマンドの拒否と回復案内は iss-00715",
	"正本の最新状態を含む三方向比較と正本への採用は iss-00717",
	"workerの起動、実行権限の設定、ホスト上の任意のGit操作やGitHubの直接操作の制御",
]
constraints: [
	"本稼働での編集は、実験worktreeをcwdとするCodex workspace-writeで行う。置き場のためのsandbox権限の追加や承認を前提にしない。",
	"sidecarはremoteを持たない独立したGitリポジトリとし、定期同期の登録対象から外す。実験CLIはGitHub、正本のファイル・Git参照、既存の選択記録に書き込まない。",
	"実験の仕様はsidecarの実パスで利用できる。spec-dock/initiativesから案内する場合は、検証済みのsidecarへのsymlinkとする。実ディレクトリの写しは iss-00718で製品側Gitの未追跡ファイルに現れた。",
]

requirements: {
	"R-01": {
		title: "指定したBaseから実験を作成できる"
		text:  "createは一意の実験IDに、実験worktree、対象Scope、元カタログの完全SHA、sidecarの初期コミットの完全SHAを結び付ける。対象Scopeと必要な親ScopeをBaseから取得し、正本とsidecarが書き込み先を共有しないようにする。"
		acceptance: [
			"コミット済みのBaseと、Baseにはない変更を含む正本の作業ツリーを用意してcreateすると、指定Scopeと親ScopeのファイルはBaseの内容で作られ、正本の未コミット変更は入らない。作成直後のdiffは空で、両SHAとsidecarの実パスをshowで確認できる。",
			"同じBaseとScopeで異なるIDの実験を2つ作り、一方を編集してコミットする。もう一方の内容・HEAD、正本のHEAD・ファイル、製品worktreeの追跡ファイルは作成・編集前と一致する。両sidecarのremote一覧は空で、GitHubへの呼び出しは0件である。",
			"シンボリックリンクを含むBaseの作成では、外部のファイルを編集対象へ取り込まず、実験の仕様として返すパスは実験内を指す。安全な対象を確定できない場合は実験を公開せずに失敗する。",
		]
	}
	"R-02": {
		title: "既定の置き場で編集とコミットができ、定期同期の対象に入らない"
		text:  "既定案は実験worktree内のGitに無視される場所とする。実験の維持中はsidecarを削除する掃除やworktree削除を避ける運用とし、削除に先立ち回収できる差分の保全を求める。"
		acceptance: [
			"本稼働相当のCodex workspace-writeで、実験worktreeからsidecarの仕様を編集してコミットできる。sidecarは製品側のgit check-ignoreに一致し、製品側のgit statusに仕様が現れない。",
			"使い捨ての環境で正本を登録した定期同期を1回以上実行し、正本側だけの目印の変更が同期されることを確認する。その前後で、未コミット変更を持つsidecarのHEAD・内容・状態は一致し、正本とそのremoteに実験の目印が現れない。登録簿に実験のエントリは増えない。",
			"使い捨ての実験worktreeで、通常のcleanのdry-runと、無視対象および入れ子のGitを掃除するgit clean -nffdxの候補を確認する。強制掃除やworktreeの強制削除で失われる仕様を、実験の外に保全した差分から再現できる。CLIの利用案内に、失われる条件と保全手順が示される。",
		]
	}
	"R-03": {
		title: "listとshowで正しい実験と編集先を特定できる"
		acceptance: [
			"同一Scopeの実験が2つあり、通常のworktreeもある状態でlistすると、実験だけを別々のIDで認識できる。0件のときは空の一覧になる。",
			"showはID、対象Scope、実験worktree、sidecarの実パス、元カタログのBase、sidecarの初期コミット、現在の編集状態を返す。指定したsidecarが失われていれば、その欠損を示す。",
			"既知、未知、欠損の各ケースで、list/showの前後に登録内容・Git参照・ファイルが変わらず、GitHubへの呼び出しは0件である。",
		]
	}
	"R-04": {
		title: "diffで初期状態からの案を回収できる"
		text:  "比較の起点はcreate時のsidecarの初期コミットとし、現在の編集結果を回収できるパッチにする。"
		acceptance: [
			"コミット済み・ステージ済み・未ステージの変更と、Gitに無視されていない新規の仕様文書を含む実験からdiffを得る。初期状態の複製にそのパッチを適用すると、変更・新規作成・削除後の内容と一致する。無視される作業メモは含まれない。",
			"作成後に正本だけを更新しても同じ実験のdiffは変わらない。diffの前後でsidecarのHEAD、インデックス、作業ツリーは一致する。",
		]
	}
	"R-05": {
		title: "指定した実験だけを確認の上で片付けられる"
		text:  "removeは対象IDと削除される実験worktree・sidecarを明示する。差分がある場合は実験外への保全、または利用者による明示の破棄指定を求める。"
		acceptance: [
			"差分のある実験について、保全も破棄指定もないremoveは拒否される。コミット済みの変更だけの場合も同様に扱い、拒否後にdiffを回収できる。",
			"対象を確認してremoveすると、その実験のworktreeとsidecarが消え、listから外れる。正本、別の実験、通常のworktreeと既存のブランチは事前と同じである。保全済みの差分は実験の外に残る。",
			"実験worktreeに製品コードの変更がある、または登録先と実パスが一致しない場合、削除前に停止し、残っているデータと回復に必要な対象を示す。",
		]
	}
}

failures: {
	"F-01": {
		title:    "不正な対象や重複で別の領域を上書きしない"
		text:     "未知ID、存在しないBase、既存ID、想定外の既存パス、symlinkで実験の外へ出る配置を拒否する。"
		impact:   "対象の取り違えにより、正本や別の実験の仕様を失うおそれがある。"
		recovery: "失敗した対象と理由を示す。既存データを保持したまま、正しいID・Base・パスで再試行できる。"
	}
	"F-02": {
		title:    "作成・削除の途中で失敗した実験を成功扱いしない"
		text:     "作成中の権限エラーや削除中のI/Oエラーでは非ゼロ終了となり、list/showが途中状態を利用可能な実験として扱わない。"
		impact:   "未完成のsidecarを編集したり、一部だけ消えた実験を見失ったりするおそれがある。"
		recovery: "未完了の操作と残存先を示し、誤った領域に触れずに回収または再試行できるようにする。"
	}
}

placementComparison: """
	| 候補 | Codex seatbelt | Gitの掃除・worktree削除 | 定期同期 |
	| --- | --- | --- | --- |
	| state root配下の `experiments/` | iss-00718の組み込み `:workspace` ではリンク経由でも書き込みを拒否された。本稼働セッション全般を実測した結果ではない | worktreeの実パス外に置けば、そのworktreeを対象とする掃除・削除の範囲外に残る（配置からの判断） | 登録簿に入れず `catalogs/<鍵>` の外に置けば対象外（iss-00718のコード確認）。同Issueの実測は手動同期で、定期ジョブは未実測 |
	| 実験worktree内の無視される場所 | iss-00718ではcwd内のファイルに書けた。この実験でもworktree内のsidecarで要件を編集した | `-x` はignoreを外す。入れ子の独立Gitには通常もう一段の強制が必要だが、`git clean -ffdx` やネイティブGitの `worktree remove --force` による消失を想定する（Gitの挙動に基づく判断。実際の削除は未検証） | sidecarを登録せず、正本の実パスとも共有しなければ対象外と見込む。定期同期を動かしてR-02で検証する |

	既定にはworktree内を推す。書き込みを許可済みの作業範囲内で完結させ、統括が実験を片付ける前に、実験外へ回収できることを条件にする。
	実験の印に基づく既存CLIの拒否と案内はiss-00715で確かめる。iss-00718でリンクを張り直したのは実験内でのcanonical linkとwork startで、mainや別worktreeからのリンク操作は実験のリンクを変えなかった。
	根拠は [iss-00718の実測と制約](../iss-00718/report.md) および [試験ログ](../iss-00718/artifacts/20261211t164250z--evidence-iss-00718.md)。
	"""
