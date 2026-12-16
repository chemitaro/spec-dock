package spec

schema: "specdock/v1"
assurance: {level: "standard", reason: "依存を再指定したときの誤表示が作業判断に響く。保存形式は変えず、人工データで検証できる。"}
purpose: "依存の予行だけで、実行したら直接の宣言が変わるかを人とスクリプトが判断できる。"
decisions: ["2026-12-16 統括回答 msg_4d05690f45e7。iss-00761 の planned を維持し、重複 add の変更なしを明示する。同根の remove --missing-ok も含める。"]
excludes: ["初回の実行失敗の別件、todo、版更新、利用先への導入"]
requirements: {
	"R-01": {
		title: "dependency add / remove の成功する予行で変更予定を明示する"
		acceptance: [
			"AC1 有効な A、B で A→B が直接登録済みの add、未登録の remove --missing-ok は --dry-run --json で終了0、status=planned、error=null、effects=[]。data.result は scope_id=A、changed=false、can_apply=true、would_change=false。通常表示も終了0で planned の見出しを保ち、順に「登録済み・変更なし」「未登録・変更なし」を表示する。",
			"AC2 許可される新規 add と登録済み remove の予行も終了0、planned、error=null、changed=false、can_apply=true。would_change=true、effects は kind=dependency-edge、status=planned、target=A->B の1件（正規ID）。変更なしの案内は出さない。",
			"AC3 予行を繰り返しても変更APIは0件。直接の保存内容と dependency list A --view declared、予行の declared は一致し、B は登録済みなら1件、未登録なら0件。カタログ不変。観測キャッシュ更新は許す。",
		]
	}
	"R-02": {
		title: "実行時の結果と拒否条件を保つ"
		acceptance: [
			"AC4 同じ4例の実行は終了0。変更不要なら unchanged、changed=false、unchanged の辺効果1件、書込0。必要なら succeeded、changed=true、succeeded の辺効果1件、書込1で辺が増減する。実行に would_change は出さない。",
		]
	}
}
failures: {
	"F-01": {title: "未登録 remove で --missing-ok なしは終了4 SCOPE_NOT_FOUND、新しい循環を作る add は終了3 PRECONDITION_FAILED（DEPENDENCY_CYCLE）。予行・実行とも failed、effects=[]、would_change なし、変更APIなし、辺は不変。"}
}
questions: []
