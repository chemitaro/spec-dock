package spec

schema: "specdock/v1"
assurance: {
	level: "standard"
	reason: "todo の登録の入口の検査を強める変更で、既存の登録の流れに影響する"
}
purpose: "判断を求められた人が、何を比較し、なぜその案を勧めるのかを同じ todo で読めるようにする。"
background: "2026-12-16 本人決定と CTO 依頼（discussions/origin.md）。現行 C62 は人の decide を題だけでも受け付ける。"
requirements: {
	"R-01": {
		title: "登録者を問わず decide の判断材料を必須にする"
		text: "親の todo add で kind=decide なら、空でない本文（--body または --body-file）、異なるキーの --option KEY=TEXT が2件以上、そのうちの1キーを --recommend で指定し、--reason に理由を書く。空白判定とキーの形式は v1 の #Text と選択肢の規則に従う。"
		acceptance: ["AC1 既定、人指定、agent の各々で不足なら F-01。充足なら終了0、data.result.todo と保存 JSON の body、options、recommendation.{key,reason} が入力と一致する。", "AC2 人の種類省略は題だけで終了0、kind=todo。agent の role、kind、body、reply_to、effort の要件やサブタスクの制約は維持する。"]
	}
	"R-02": {
		title: "判断材料を編集したら更新後の全体を確かめる"
		acceptance: ["AC3 親の todo update で kind、本文、選択肢、推奨のいずれかを指定し、結果が decide なら状態・操作者によらず R-01 と同じ検査。未指定欄は維持し、選択肢指定は全置換。種類変更だけで不足、本文の空化、1択化、推奨先消失は F-01。全不足を一度で補えば終了0、変更欄と history を保存する。", "AC4 旧データの題名や期限だけの変更、decide から他種への変更、状態操作、サブタスク操作には新条件を課さない。既存の v1 制約は常に維持する。"]
	}
	"R-03": {
		title: "todo check で未完了の不足を知らせる"
		acceptance: ["AC5 open と snoozed の有効な親ごとに、全種類で本文不足、decide ではさらに2択未満・推奨なしを独立に調べる。1項目以上不足なら TODO_CONTENT_MISSING を1件。done、cancelled、子、充足した親には出さない。", "AC6 警告だけなら終了0、data.result.valid=true、errors=[]。CUE 不在時は TODO_CUE_SKIPPED と共存。別のファイルに形式違反があれば警告も残し終了7、TODO_CHECK_FAILED、valid=false。検査は全ファイルを読み、何も書かない。"]
	}
	"R-04": {
		title: "配布される説明と実際の挙動をそろえる"
		acceptance: ["AC7 新規の隔離先で add、update、check の help と reference_cli.md（C62、C65、C70）、todo.md、配布 spec-dock スキルの該当説明が必須条件・更新範囲・警告と一致する。開発ブランチの追跡対象3ファイル（spec-dock/docs/reference_cli.md、spec-dock/docs/todo.md、.agents/skills/spec-dock/SKILL.md）は隔離先と同一バイトにする。"]
	}
}
failures: {
	"F-01": {title: "判断材料の不足・不正は終了2、TODO_INVALID", text: "error.details.problems に対象欄と理由、missing に不足欄を重複なく返す。通常実行も --dry-run も todo の新設・変更、履歴追加、変更記録なし。"}
}
decisions: ["2026-12-16 仕様担当（統括の委任）。未完了には保留中も含める。完了した判断の追記は求めない。旧記録は無関係な操作を妨げず、判断材料に触れるときにまとめて直す。"]
excludes: ["本文の六項目の意味解析、画面と回答機能、実データの修正、保存形式変更、版更新・公開・既存環境への導入"]
questions: []
