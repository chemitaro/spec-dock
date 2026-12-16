package spec

schema: "specdock/v1"
assurance: {level: "standard", reason: "利用先（退去費用）で見つかった不具合。実態と表示のずれを直す"}
purpose: "進捗や待ち理由を、題名や状態を変えずに記録できるようにする。"
background: "2026-12-16 の統括依頼と discussions/origin.md。0.9.17 では todo update に --note だけを渡すと終了0でもメモが消える。"
requirements: {
	"R-01": {
		title: "更新を許された親とサブタスクに、メモだけでも履歴を1件追加する"
		acceptance: [
			"todo update ID --note メモ --json は終了0、上位 status と todo の effect は succeeded。data.result.todo と保存した親 JSON が一致する。既存履歴を保ち、末尾に note 原文、実行者 by・role、fields=[]、親なら action=updated・target=null、子なら action=subtask_updated・target=子の完全な ID を残す。",
			"親の updated_at と子指定時の対象子の updated_at は末尾の at と同じ実行時刻。前回より後の秒なら進む。同じ秒でも同文でも実行ごとに1件。ほかの欄（状態、解決記録、兄弟、未知欄を含む）は変えない。",
			"同値の欄を併記しても同様。実際に欄が変わるときは従来の1件にメモと変更欄名だけを記録する。--note の明示は空文字・空白だけでも文字列のまま扱う。未指定で欄の差がなければ終了0、unchanged、保存なし。",
		]
	}
	"R-02": {
		title: "保存前に結果を確認でき、案内と挙動が一致する"
		acceptance: [
			"同じ有効入力に --dry-run を付けると終了0、上位 status と todo の effect は planned。data.result.todo に同じ規則で履歴・時刻を反映し、ファイルも同期用 changeset も増減・変更しない。",
			"todo update --help、配布する spec-dock スキルと reference_cli.md の C65 は、親・子のメモだけの追記、変更なしとの違い、dry-run の予定と非保存を説明する。",
		]
	}
}
failures: "F-01": {title: "メモを添えても既存の検査を免除しない", text: "子への --body や、不完全な decide に同じ --kind decide を指定した場合は、通常・dry-run とも終了2、error.code=TODO_INVALID。保存・履歴の追記なし。"}
excludes: ["他コマンドや回答の仕様変更、過去のメモの復元、利用先への適用、版更新（0.9.18 に間に合わなければ 0.9.19）"]
questions: []
