package spec

// iss-00719 で採用された exp-00719-a の案を、0.9.16 の契約に合わせて具体化。
schema: "specdock/v1"

assurance: {
	level:  "strict"
	reason: "置き場が自動同期・pushの対象に入らないことと、保全の検査が要る"
}

purpose:    "統括が指定した仕様の版から実験ごとの編集場所を用意し、Codexの実験workerが編集した案を手元で比べ、採否を決めるまで回収できるようにする。"
background: """
	iss-00718（0.9.14、使い捨て環境）では独立Gitの仕様は別実験や正本のremoteへ漏れなかったが、実験内での canonical link と work start がリンクを正本に戻し、scope close 等も GitHub の代役を変更した。
	別の通常checkoutからのリンク操作は実験を張り直さなかった。正本への直接の書き込みは同期でpushされた。
	0.9.16 は iss-00715・00729 により印のある実験での誤操作を拒む。診断の canonical status は許可される。印のない手運用の記録を現行保護の証明には使わない。
	iss-00719 は通常の統括が Base を記録し、新しい worktree 内の無視される独立Gitに仕様を展開し、リンク、Codexによる編集・commit、前後照合、比較、片側変更の採用、外部保全、片付けまで1件実施した。
	同時実験、実際の定期同期、実効権限の強制までは確かめていない。
	"""
includes: ["同じcloneの通常checkoutで統括が行うIssue単位の実験。新規worktreeと仕様用の独立Git（sidecar）の作成、Baseと印の記録、experiment create/list/show/diff/remove、削除前の保全、配布する利用案内"]
excludes: [
	"既存の拒否・診断・復旧案内の変更、実験内の許可コマンドの追加、実験内での scope check、既存worktreeの取り込み",
	"正本の最新状態を含む三方向比較と正本への採用は iss-00717",
	"workerの起動、実行権限の設定、ホスト上の任意のGit操作やGitHubの直接操作の制御",
]
constraints: [
	"本稼働での編集は、実験worktreeをcwdとするCodex workspace-writeで行う。置き場のためのsandbox権限の追加や承認を前提にしない。",
	"sidecarはremoteを持たない独立したGitリポジトリとし、定期同期の登録対象から外す。5コマンドはGitHubに接続せず、正本のファイル・参照、製品の既存ブランチ、同期登録簿、既存の選択記録を変えない。製品の新しいdetached worktreeとその管理情報、clone内の実験記録、指定した保全先だけを変える。",
	"実験の仕様はsidecarの実パスで利用できる。spec-dock/initiativesは検証済みのsidecarへのsymlinkとする。実ディレクトリの写しは iss-00718で製品側Gitの未追跡ファイルに現れた。",
]

requirements: {
	"R-01": {
		title: "指定したBaseから実験を作成できる"
		text:  "createは一意の実験IDに、実験worktree、対象Scope、元カタログの完全SHA、sidecarの初期コミットの完全SHAを結び付ける。対象Scopeと必要な親ScopeをBaseから取得し、正本とsidecarが書き込み先を共有しないようにする。"
		acceptance: [
			"コミット済みのBaseと、Baseにはない変更を含む正本の作業ツリーを用意してcreateすると、対象Issueと保存済みの構造で特定した祖先の通常ファイルはBaseの内容で作られ、正本の未コミット変更は入らない。作成直後のdiffは空で、両SHAとsidecarの実パスをshowで確認できる。",
			"同じBaseとScopeで異なるIDの実験を2つ作り、一方を編集してコミットする。もう一方の内容・HEAD、正本のHEAD・ファイル、製品worktreeの追跡ファイルは作成・編集前と一致する。両sidecarのremote一覧は空で、GitHubへの呼び出しは0件である。",
			"シンボリックリンクを含むBaseの作成では、外部のファイルを編集対象へ取り込まず、実験の仕様として返すパスは実験内を指す。安全な対象を確定できない場合は実験を公開せずに失敗する。",
		]
	}
	"R-02": {
		title: "既定の置き場で編集とコミットができ、定期同期の対象に入らない"
		text:  "実験worktree内で製品Gitが無視する spec-dock/.agent/experiment-spec/ を採用する。実験の維持中はsidecarを削除する掃除やworktree削除を避ける運用とし、削除に先立ち回収できる差分の保全を求める。"
		acceptance: [
			"本稼働相当のCodex workspace-writeで、実験worktreeからsidecarの仕様を編集してコミットできる。sidecarは製品側のgit check-ignoreに一致し、製品側のgit statusに仕様が現れない。",
			"使い捨ての環境で正本を登録した定期同期の実ランナーを1周期以上実行し、正本側だけの目印の変更が同期されることを確認する。その前後で、未コミット変更を持つsidecarのHEAD・内容・状態は一致し、正本とそのremoteに実験の目印が現れない。登録簿に実験のエントリは増えない。",
			"使い捨ての実験worktreeで、通常のcleanのdry-runと、無視対象および入れ子のGitを掃除するgit clean -nffdxの候補を確認する。強制掃除やworktreeの強制削除で失われる仕様を、実験の外に保全した差分から再現できる。CLIの利用案内に、失われる条件と保全手順が示される。",
		]
	}
	"R-03": {
		title: "listとshowで正しい実験と編集先を特定できる"
		acceptance: [
			"同一Scopeの実験が2つあり、通常のworktreeもある状態でlistすると、実験だけを別々のIDで認識できる。0件のときは空の一覧になる。",
			"showはID、対象Scope、実験worktree、sidecarの実パス、元カタログのBase、sidecarの初期コミット、現在の編集状態を返す。sidecarが失われていれば、その欠損を示す。作成・削除途中や印と登録の矛盾も識別し、編集可とは返さない。",
			"既知、未知、欠損の各ケースで、list/showの前後に登録内容・Git参照・ファイルが変わらず、GitHubへの呼び出しは0件である。",
		]
	}
	"R-04": {
		title: "diffで初期状態からの案を回収できる"
		text:  "比較の起点はcreate時のsidecarの初期コミットとし、現在の編集結果を回収できるパッチにする。"
		acceptance: [
			"コミット済み・ステージ済み・未ステージの変更と、Gitに無視されていない新規の仕様文書を含む実験からdiffを得る。初期状態の複製にその機械可読パッチを適用すると、変更・新規作成・削除後の内容と一致する。無視される作業メモは含まれない。",
			"作成後に正本だけを更新しても同じ実験のdiffは変わらない。diffの前後でsidecarのHEAD、インデックス、作業ツリーは一致する。",
		]
	}
	"R-05": {
		title: "指定した実験だけを確認の上で片付けられる"
		text:  "removeは対象IDと削除される実験worktree・sidecarを明示する。現在のファイルに表れないcommit・indexだけの変更も無断で捨てない。差分がある場合は実験外への保全、または利用者による明示の破棄指定を求める。"
		acceptance: [
			"差分のある実験について、保全も破棄指定もないremoveは拒否される。コミット済みの変更だけの場合も同様に扱い、拒否後にdiffを回収できる。",
			"変更のある実験を実験外へ保全する指定で対象を確認してremoveすると、その実験のworktreeとsidecarが消え、listから外れる。正本、別の実験、通常のworktreeと既存のブランチは事前と同じである。保全済みの差分は実験の外に残る。",
			"保全先の衝突・検証失敗、実験worktreeに製品コードの変更がある、または登録先と実パスが一致しない場合、削除前に停止し、残っているデータと回復に必要な対象を示す。",
		]
	}
	"R-06": {
		title: "印による保護と、実行環境で確かめる隔離を両立する"
		acceptance: [
			"作成した実験と入れ子のsidecarの双方から、通常checkoutを --project で指した場合も含め、5コマンド・canonical link・work start/finish・scope close・dependency add は CANONICAL_EXPERIMENT_CHECKOUT（exit 3、effects 空）で止まる。通常側からの worktree remove/bootstrap は CANONICAL_EXPERIMENT_PROTECTED で止まり、リンク修復を促さない。",
			"実験の製品ルートの canonical status は警告と印を表示し、設定変更やリンク修復を促さない。通常側のリンク、別の通常worktreeでの開始・同期は実験を変えない。印が壊れても従来の保護を解かない。",
			"配布案内と使い捨て環境で、統括が開始前に実効権限を確認し、確認不能・過大権限なら本稼働workerを起動しないと判断できる。終了後の差異は比較・削除を止めて調べられる。",
		]
	}
}

failures: {
	"F-01": {
		title:    "不正な対象や重複で別の領域を上書きしない"
		text:     "未知ID、存在しないBase、既存ID、想定外の既存パス、symlinkで実験の外へ出る配置を拒否する。変更前の拒否は effects を空にし、failed で未知IDは exit 4（EXPERIMENT_NOT_FOUND）、不正な対象・重複・競合は exit 3（EXPERIMENT_BLOCKED）を返す。"
		impact:   "対象の取り違えにより、正本や別の実験の仕様を失うおそれがある。"
		recovery: "失敗した対象と理由を示す。既存データを保持したまま、正しいID・Base・パスで再試行できる。"
	}
	"F-02": {
		title:    "作成・削除の途中で失敗した実験を成功扱いしない"
		text:     "作成・保全・削除に失敗したときは原因コードを保ち、適用済み（succeeded）または適用の有無が不明（unknown）の効果が一つでもあれば partial（exit 6）を返す。変更がないと確定した場合は failed とし、I/O・Gitの障害は exit 5（EXPERIMENT_IO_FAILED）、拒否はF-01に従う。list/showは作成・削除の途中状態を利用可能な実験として扱わない。"
		impact:   "未完成のsidecarを編集したり、一部だけ消えた実験を見失ったりするおそれがある。"
		recovery: "未完了の操作と残存先を示し、誤った領域に触れずに回収または再試行できるようにする。"
	}
}

decisions: [
	"本人、2026-12-12。Company OS content/governance/decisions/20261212-adaptive-sdd-pstack-initial-decisions.md の1・3・4。固定した依頼書での実験だけを認め、直接の書込権限はハーネスで検証し、全体の権限は広げない。成立性検証、漏れ止め、手運用を経てCLIを確定する。採用は通常のPhase A/B/Cで扱う。",
	"仕様担当、2026-12-14。iss-00718/report.md と iss-00719/report.md に基づきworktree内とする。state root配下なら掃除から独立するが、Codex 0.174.0 組み込み :workspace はそこへのリンク経由の書込を拒否した。cwd内は書け、手運用の .workbench/experiment-spec ではcommitもできた。全セッションの保証ではない。clone固有の .workbench の除外に頼らず、配布済みの .agent/ 除外を用い、新しい位置の権限と消失時の復元を再検証する。",
	"仕様担当、2026-12-14。作成から削除まで同じ登録と照合が必要なため一つのIssueで検証する。手運用の追加資料は必須の親子に含めない。自動適用や三方向の判断はしない。",
]
