package spec

schema: "specdock/v1"
assurance: {
	level:  "standard"
	reason: "利用先（退去費用）で見つかった不具合。実態と表示のずれを直す"
}
purpose:    "0.9.19 で、判断から確認に変わった todo に不要な選択肢や推奨が残り、今も選択を求められているように見える問題を解消する。"
background: "discussions/origin.md の 0.9.17 での報告。種類とは独立して選択肢を持てるため、既存の更新で意図せず情報を消さない。"
includes: ["todo update の親 ID 用の明示的な解除、help、配布文書・スキル、回帰試験"]
excludes: ["種類変更による自動削除、個別の選択肢削除、todo add の変更、履歴の消去、Dashboard の改修、保存形式・回答回収仕様・版番号の変更"]
requirements: {
	"R-01": {title: "不要な判断材料を明示的に外す", acceptance: ["回答のない有効な decide の親（選択肢 a,b、推奨 a と理由）で todo update ID --kind check --clear-options --json は exit 0、status=succeeded。data.result.todo と保存 JSON は kind=check、options=[]、recommendation=null。todo show ID --json でも同じ。", "check へ変更済みの同内容の親にも種類指定なしで適用できる。--clear-recommendation のみならキーと理由を一緒に null（recommendation 全体）にし選択肢を保つ。両フラグ併用は --clear-options と同じ。", "--option c=C --clear-recommendation は check なら選択肢を c だけに置換し推奨を外す。"]}
	"R-02": {title: "既存更新と履歴を保つ", acceptance: ["解除指定なしの --kind check だけなら選択肢と推奨は残る。未指定欄保持、全置換、推奨と理由の対指定、空文字の拒否を維持。", "実変更時は history に updated を1件だけ追加し fields は実際に変わった欄名だけ、updated_at は更新時刻。既存履歴と無関係な欄を維持。既に空で --note なしなら exit 0 unchanged、保存なし。--note ありなら差分なしでも1件追記、fields=[]。", "有効な --dry-run は exit 0 planned、結果に予定値を表示し保存なし。失敗する入力は通常実行と同じ検査で拒否。"]}
	"R-03": {title: "判断材料・解決記録・回答を保護する", acceptance: ["F-01〜03 の拒否は error.code と終了値で区別し todo ファイル・changeset に変更なし。--note や別欄の変更も部分保存しない。", "回収後に保護欄の値を変えない解除は通常の同値更新として扱い、answer_state、answer_index、collection_id、回答イベントを保持。既存の collect と done/cancel の照合を維持。"]}
	"R-04": {title: "利用者が解除方法を確認できる", acceptance: ["todo update --help と配布 docs・skill に両指定、連動解除、種類だけなら保持、decide と回答による制約、例がある。todo add --help に両指定はない。"]}
}
failures: {
	"F-01": {title: "子への解除、設定と解除の競合", impact: "操作対象・意図が不明", recovery: "TODO_INVALID exit 2。親に対し D-01 の組合せで指定する。"}
	"F-02": {title: "更新後が decide のまま、または現行 resolution.choice が消える選択肢を参照", impact: "判断・解決に必要な情報を失う", recovery: "回答による禁止がない場合 TODO_INVALID exit 2。必要な選択肢を残し、判断が不要になったときだけ種類を併せて変える。"}
	"F-03": {title: "未回収中の更新、または回収後の保護欄の値変更", impact: "回答と問いの対応が失われる", recovery: "妥当な引数でも TODO_ANSWER_STATE exit 3。show で確認し、別の問いは新規に扱う。"}
}
