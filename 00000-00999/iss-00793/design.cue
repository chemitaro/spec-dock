package spec

current: "runtime/application/todo_commands.py の update_todo は親・子とも note を渡す。runtime/domain/todo_record.py で親は変更欄なし、子は題名差なしで履歴の作成前に戻る。"
design: {
	"D-01": {
		title: "変更欄とメモの有無を別々に判定する"
		text: """
			transition と _subtask_transition の update 分岐だけを調整。実差分が空で note is None の場合だけ従来の無変更処理へ進む。同値指定でも必要な decide 検査を維持する。履歴の note は文字列または null なので、空文字も明示と区別せずそのまま保存し、未指定だけを null と扱う。
			子の title は指定されて値が違う場合だけ代入し fields=["title"]、それ以外は []。親も実差分だけを fields に渡す。既存の _history_entry と時刻代入を各1回通す。メモを架空の変更欄にせず、UTC 秒の精度を維持して未来時刻を作らない。
			iss-00782 と合流するときも、回答待ちの親とその子の変更禁止・回収後の制約を先に適用する。回答イベントを作らず、回答の判定・モデル・CLI 引数には触れない。
			"""
		satisfies: ["R-01","F-01"]
	}
	"D-02": {
		title: "保存・予定表示と配布物"
		text: """
			record != current が履歴の差を拾う。_write のロック、検証済みレコードの置換、changeset、dry-run と失敗の処理を再利用し、CLI で別途追記しない。出力と保存ファイルを同時に照合する。
			src/spec_dock/ の runtime/cli/catalog.py、assets/install_root/.agents/skills/spec-dock/SKILL.md、assets/spec_dock/docs/reference_cli.md と対応する assets/static-inventory.json のハッシュをそろえる。既存の decide の説明を保持。新規の隔離した配布先で照合し、作業ツリーの利用側は確認だけに留める。
			"""
		satisfies: ["R-01","R-02","F-01"]
	}
}
