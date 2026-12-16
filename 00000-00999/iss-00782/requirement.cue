package spec

schema: "specdock/v1"
assurance: {
	level: "standard"
	reason: "Dashboard と CLI の todo の機能追加で、本人の回答を保存する書き込みを含む"
}
purpose: "担当が本人の回答を見つけ、どの訂正まで受け取ったかを確かめて反映し、追記を取りこぼさずに閉じる。"
background: "現在は会話などで回答を受けて閉じる。本人の回答と担当の回収を親の履歴に残し、未回収と対応中を区別する。"
includes: ["0.9.19 向け epic-00781 の A。親と同じ番号で R-03〜07、F-03〜05 の記録・共通保存・CLI 部分を扱う。全 kind、human / agent 登録、checklist も親単位。"]
excludes: ["子ごとの回答、回答用 CLI、通知・自動完了、GitHub API への送信、版更新・公開・常用環境の変更", "本文の描画は iss-00783、回答 POST・画面と DOM は iss-00784、使い方と通し検証は iss-00785。decide 登録検査・その警告は iss-00786。"]
decisions: [
	"2026-12-16 統括回答 msg_105721e4747b・改訂 Epic D-10。A の実装時に限り公開契約3文書と inventory・列挙試験を更新し、A 実装 worktree だけに静的更新。利用手順と最終同期は D1。",
	"2026-12-16 本人依頼（init-00780/discussions/origin.md）と統括決定 msg_e8cac8cb71b1（Epic decisions）。未回収の間だけ answered。collect は open に戻し、追記を認める。完了は反映後の別操作。",
	"同日、本人の追加決定 msg_b867c8ede117 と coordinate references/questions.md §4。問い・事実・選択肢の影響・分析と推奨理由・止まる仕事と進む仕事・期限と回答後の担当行動を一枚にする。A は本文と選択肢等を保存したまま引き継ぐ。",
]
constraints: ["既存のローカル排他と信頼できる利用者環境が前提。human は経路を表し本人認証ではない。訂正前の文も canonical 同期で GitHub に残り得る。秘密を書かず、表示では既存のマスクを優先する。"]
questions: ["スマホ幅は仮置き・未採用（t-5cwq の答え待ち）。本人が iphone / mac を決め、統括が反映。A の保存・CLI に幅依存の条件はない。"]
requirements: {
	"R-03": {
		title: "本人の回答を同じ親に残す"
		acceptance: [
			"開いた親の版と前後の空白・改行を含む回答を共通処理に渡すと、親の history 末尾に原文、UTC 秒、human が一度だけ加わる。status=answered、resolution と snooze_until は null。子・問い・他の記録は不変。",
			"題だけの旧親と六項目の判断シートの両方で成功する。期限の来た延期は回答可。延期中・閉状態・子・空白だけ・NUL・不正な Unicode・版欠落は書き込まない。",
		]
	}
	"R-04": {
		title: "訂正と回収後の追記を分ける"
		acceptance: ["同秒の甲→乙→回収1→丙→回収2でも、保存順に回答・訂正・回収・回答・回収が残る。最初の受取版は乙。丙で再び回収待ちとなり、2回目の受取版は丙。各回収の識別子は異なる。"]
	}
	"R-05": {
		title: "未回収のまま消さず、反映した回収分だけで閉じる"
		acceptance: [
			"未回収は未完了数、blocks、該当する上限・Scope の印に残る。親の完了・取消・延期・更新、子の追加・変更・一括完了でも回収を飛ばせず、完了を促す案内が出ない。",
			"回収で open に戻り、再び追記できる。回答後の問いの差替えと回収後の延期はできない。回答歴のある親は最新の回収 ID を指定した done --by agent または理由付き cancel でだけ閉じる。再回収後の古い ID では一括指定でも親子とも無変更。再開後も履歴が残る。",
			"未回答の親への従来の会話経由の完了、子の直接完了、未完の子が残るときの一括指定の要否を維持する。",
		]
	}
	"R-06": {
		title: "回収待ちを横断して探し、対象 checkout で受け取る"
		acceptance: [
			"todo list --status answered --json の data.result.items に未回収だけが並び、repository・ref・todo.id と履歴から最新本文を特定できる。--all-repositories で同じ ID の別 repo を区別し、--repository で絞れる。既定一覧は open のまま件数と回収待ちの探し方を表示する。",
			"todo show ID と show REF は text と JSON で全版・時刻・主体・回収区切りと版を返す。todo collect ID はロック内の最新回答を返し、その親が answered 一覧から消える。--expect-revision で古い版を拒否。--dry-run は予定だけ。横断書込・子の回収・二重回収は不可。",
		]
	}
	"R-07": {
		title: "一つの記録を検査し、互換性を保つ"
		acceptance: [
			"既存 todos/YYYY-MM/t-xxxx.json だけを置換し、成功1回につきその相対パスだけの changeset が1件。読取、予定、公開前の拒否で対象 bytes と changeset は変化しない。直接の外部通信は0件。",
			"旧 v1 は移行不要で未知欄を保持。todo check と Python・CUE の共通例で正常・不正の集合が一致し、不正な新操作や状態を拒否する。旧 CLI が回答歴を読めない条件を確認できる。",
			"公開コマンド一覧と help・補完に collect が1件加わる。reference_cli.md・README.md・cli-redesign-guide.html の公開契約、inventory、wheel、新規・更新先、A 実装 worktree が一致する。他の静的資産は変えない。",
		]
	}
}
failures: {
	"F-03": {title: "競合・古い版・異なる親・衝突の写し", impact: "別の判断を反映する", recovery: "書込を止め、show と check で親、版、回収と反映先を照合する。写しは両方を保全し原文を統合してから再検査。"}
	"F-04": {title: "置換途中や同期記録の失敗、応答消失", impact: "二重処理や見落とし", recovery: "成功とせず、再送しない。同じ親の show・check、canonical status と反映先を照合して再開する。"}
	"F-05": {title: "旧版混在・壊れた親や登録先", impact: "一覧にない回答を見落とす", recovery: "正常な他の行と警告を分け、問題の登録先を確認する。初回答前に全台の CLI・Dashboard を更新して再起動する。"}
}
