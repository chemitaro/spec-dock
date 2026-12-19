package spec

// 要件（Issue）。型 specdock/v1。書き方は spec-dock/docs/authoring/ のガイドにある。
// 文章の項目には Markdown を書いてよい。型にない項目は、必要に応じて足してよい。

// 型の版。消さない。
schema: "specdock/v1"

// 保証レベル（light、standard、strict、critical）と、その理由。
// 失敗したときの影響と回復の難しさで選ぶ（工数や作業の難しさでは選ばない）。
// 具体化や作業の途中で、上げても下げてもよい。正本はここだけで、ほかの場所に写さない。
assurance: {
	level:  "standard"
	reason: "answered と collect が人とエージェントの区別に依存し、CLI の既定の振る舞いを変える"
}

purpose: "本人への依頼をエージェントが作成・編集しても、その操作を本人の履歴に紛れ込ませない。"
background: "discussions/origin.md の2件の本文更新で省略が human と記録され、作成時には依頼先を human と指定した例もある。0.9.21 向け。"
includes: ["todo add・update・done・snooze・cancel・reopen（対応する子・一括操作を含む）と配布案内"]
excludes: ["本人認証、過去の履歴補正、保存形式・回答状態機械・Dashboard 実装・版番号の変更、共有 questions.md の再編集"]
requirements: {
 "R-01": {title:"非対話では操作主体を明示する", acceptance:["有効なプロジェクトで他の入力が正しい6操作は、--json、--non-interactive、--yes（-y）、標準入力が端末以外のいずれかで --by を省くと dry-run を含め TODO_INVALID、終了2。人のスクリプトも同じ。","JSON は stdout の単一文書で error.code、error.details.missing に --by を確認。テキストは stderr にコード。どちらのメッセージにも --by agent と --by human と操作した者という意味があり、再実行前に選べる。拒否でレコードの集合・内容・変更記録は不変。"]}
 "R-02": {title:"本人の通常入力を保ち、指定された操作主体で記録する", acceptance:["stdin が端末で上のフラグなしなら省略は human。題だけの親 add と既存の有効な編集・遷移が従来どおり成功する。","全モードで明示値を優先。実変更の親作成では origin.by、編集・遷移・子追加では親 history の該当項目の by が操作主体と一致する。編集で元の origin.by は変わらない。agent の親作成に必要な情報の検査と dry-run の無保存は保つ。"]}
 "R-03": {title:"回答・回収と閲覧の境界を保つ", acceptance:["単独 Dashboard の親詳細で従来の回答欄から送信・訂正でき、主体の入力欄は増えない。再読込後の一覧で回収待ち、回収後は対応中を確認し、保存履歴は answered・answer_edited が human、answer_collected が agent。","todo collect は --by 不要で従来の版照合を行い、list・show も --json で主体不要。未回収の閉鎖、回収後の human による done と古い回収 ID による done は従来どおり拒否。"]}
 "R-04": {title:"依頼先と作成者を区別して移行できる", acceptance:["6操作の --help に省略可能条件と両値の意味があり、add は本人への依頼をエージェントが作る例で --by agent を示す。無条件の human 既定という記述がない。","新規配布と dogfood の reference_cli.md・todo.md・spec-dock skill で人の通常入力、人の自動処理、エージェントの本文編集の例と collect 等の例外を照合できる。inventory が配布内容と一致する。"]}
}
failures: {
 "F-01": {title:"stdin が無い、閉じている、端末判定不能のときも省略して書けない", recovery:"操作した者を --by で明示して再実行する。"}
}
