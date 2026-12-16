package spec

current: "domain/todo_record.py の validate と cue/todo/v1/todo.cue は人の body=null、options=[]、recommendation=null を許す。共通の読取検査を強めると既存記録が読めず、check も失敗する。"
design: {
	"D-01": {
		title: "v1 の妥当性と書き込み時の不足を分ける"
		satisfies: ["R-01","R-02","F-01"]
		text: """
			todo_record.py に副作用のない不足判定を集約。body は null または既存 _text が偽（空、半角空白・タブ・改行・CR・FF のみ）。decide はさらに options が2要素未満、recommendation が null または key か reason が空白なら、それぞれ options、recommendation を加える。重複キー、空の選択肢文、未知の推奨先は既存の problems で不正とする（件数を満たす場合など、不足がなければ missing=[]）。
			application/todo_commands.py の add_todo と親 update_todo だけが検査を要求。new_record と transition の最終 require_valid に既定オフの引数を渡し、候補が decide なら validate の問題と不足を併合する。update は --kind、--body/--body-file、--option、--recommend/--reason の明示で起動し、同値の早期 return 前も検査する。自動で渡す scopes 等は数えない。agent_missing の既存分も残し、同じ欄の重複を除く。_write 内の build で止め、保存と changes.add の前に返す。
			推奨の片方だけは _recommendation で先に拒否し missing=[recommendation]（全種類。保存済みの片方とは合成しない）。この単独診断以外の既存の先行エラー（本文の二重指定、読めないファイル、KEY=TEXT の構文違反等）はそのまま。候補が作れた場合は全不足を報告する。
			"""
	}
	"D-02": {
		title: "ファイルの検査結果に警告を追加する"
		satisfies: ["R-03"]
		text: "application/todo_check.py の check_todos でパスと記録を保持し、重複・CUE 検査後、errors にその file がない v1 の未完了親に D-01 を適用。Diagnostic の code は TODO_CONTENT_MISSING、message に相対パスと不足欄、details に path（todos/ から）、id、missing（body, options, recommendation の順で該当分）、next_step（todo update と補う引数）。JSON は warnings と data.result.warnings の双方、通常は stderr に warning [TODO_CONTENT_MISSING] と message。stdout の集計、errors、checked_files と終了判定は従来どおり。"
	}
	"D-03": {
		title: "配布元を更新する"
		satisfies: ["R-04"]
		text: "runtime/cli/catalog.py と assets/spec_dock/docs/{reference_cli,todo}.md、assets/install_root/.agents/skills/spec-dock/SKILL.md を更新。判断シートの本文には決めること、背景と根拠、各案の影響、分析と推奨理由、止まる仕事と続ける仕事、期限と回答後の担当・行動を書くよう案内。静的資産は static-inventory.json に旧ハッシュを残して新ハッシュを登録する。S-02 の静的資産の反映工程は AC7 の追跡対象3点に限る。配布元を先に直し、候補 wheel で隔離した新規利用先に配置して検証後、そこから同じ相対パスに反映する。既存環境での installation update や他の投影・実行状態の変更は行わない。"
	}
}
risks: ["iss-00782 と重なるため、モデルの差分は候補検査と不足判定に限定する。todo_store、v1 の Python/CUE 読取条件、表示モデルは変えない。後続統合時に同じ CLI 例を再確認する。"]
