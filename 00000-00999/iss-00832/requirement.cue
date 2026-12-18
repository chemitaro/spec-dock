package spec

schema: "specdock/v1"
assurance: {
	level:  "standard"
	reason: "外部の CLI を呼ぶが、送れなくても答えの保存は失敗させない。保存の経路と記録に触れる"
}
purpose:    "0.9.20 では、本人が Dashboard で親 todo に答えるだけで担当に回収を促す。本人による別途の連絡を省く。"
background: "2026-12-18 CTO 決定（discussions/origin.md）。0.9.19 の iss-00785 は保存まで。担当の次の巡回まで判断が待たされる。"
excludes: ["CLI や同期による通知、常駐キュー、自動再送、配達・起動の保証、回答の自動回収", "agents#60 の coord-pulse の実装、既存 todo の移行、Orca の導入"]
requirements: {
	"R-01": {title: "保存の確定後だけ担当を起こす", acceptance: ["有効な reply_to の親に回答・訂正・回収後の追記を保存すると各新 revision に stub の handoff が1回。呼出時に既に answered の履歴を読め、catalog の排他は解放済み。", "同じ旧 revision の並行 POST は成功1件と409。再読込、再起動、同じ要求の再送、拒否、部分失敗、CLI collect/done では追加呼出し0件。"]}
	"R-02": {title: "宛先と知らせる内容を限定する", acceptance: ["session と bot の許可例では argv の --to が保存した親の reply_to に一致し、本文は repository、親 ID、詳細 URL と定型文だけ。答え、題名、自由記述、認証情報は含まない。", "未設定・不正・非対応なら起動0回、POST は200で理由を返す。POST に宛先を足すと400。"]}
	"R-03": {title: "通知が失敗しても回答を使える", acceptance: ["実行ファイルなし、起動拒否、非0、時間切れ、記録障害でも POST 200。保存済み revision と履歴は変わらず、todo show --json は answered、pending。返った revision で todo collect が成功する。", "送信待ちは2秒で打ち切る。応答消失時も保存や送信を自動で繰り返さない。"]}
	"R-04": {title: "本人が保存と通知の結果を区別できる", acceptance: ["POST の notification、ローカル記録、同一 revision の詳細 GET と再表示した DOM が D-03 の結果で一致。記録不能なら直後にその旨を別記。記録なし・破損は不明。", "受理を回収済みと表示しない。別版・別 repository の結果を流用せず、旧データも開ける。"]}
}
failures: {
	"F-01": {title: "応答前に中断して配達の有無が分からない", impact: "担当が起きない可能性", recovery: "再送せず、詳細と todo show を確認。統括が answered を巡回して現行版を回収する。"}
	"F-02": {title: "通知記録を作れない", impact: "再表示で成否が分からない", recovery: "保存済みの答えは残す。不明を明示し同じ巡回で拾う。"}
}
