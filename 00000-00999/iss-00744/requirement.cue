package spec

schema: "specdock/v1"
assurance: {
	level: "standard"
	reason: "registry のロックのもとでの登録と状態フォルダの除去。ほかの catalog と scheduler を変えないことを試験で確かめる"
}
purpose: "廃止した checkout の登録が残って定期同期が失敗し続けるとき、利用者が CLI からその1件を確認して外せるようにする。"
background: "2026-12-14 の CTO 報告（Orca msg_c803c55643f7）。hostgate の宣言と catalog が消え、sync は毎分 CANONICAL_NOT_LINKED、todo は TODO_REPOSITORY_UNREADABLE。通常の remove は宣言の検査で止まった。現地の復旧は完了済み。"
includes: ["この利用者の registry に絶対パスで残る登録とその同期状態", "CLI の復旧案内、配布する操作説明と回帰試験"]
excludes: ["実環境の整理、全件の自動掃除、registry の修復、同期の成否判定の変更", "既存の canonical remove の変更、復元コマンド、scheduler の停止"]
requirements: {
	"R-01": {
		title: "失われた対象を1件ずつ予行する"
		acceptance: [
			"AC1 リポジトリ外から spec-dock canonical unregister --catalog PATH で、登録の main_checkout、そこにある spec-dock/workspace.json、catalog のいずれかが消えた場合に限り、登録パスの完全一致で選ぶ。宣言だけ、catalog だけ、checkout 全体、宣言と catalog の両方の欠落を扱う。",
			"AC2 --yes なし、または --dry-run（--yes 併用時も）なら exit 0 planned。text と --json の双方で registry ファイル、選んだ行、欠落箇所、状態フォルダと有無、失う同期情報、復元の限界を事前確認できる。ファイルやロックを作らない。",
		]
	}
	"R-02": {
		title: "明示した登録と同期状態だけを除去する"
		acceptance: [
			"AC3 --yes かつ予行でないときに限り、registry の排他中に対象を再確認して1行とその状態フォルダを除去し、各結果を返す。状態なしでも成功。再実行は未登録として拒否する。",
			"AC4 同一 repository の別 clone を含む他の登録・状態、最後の登録でも scheduler の値と実ジョブ、残る checkout・catalog・リンク・Git 管理領域・snapshot は不変。以後の登録一覧からの同期・todo 集約に当該行は出ない。",
		]
	}
	"R-03": {
		title: "同期と todo の復旧案内から予行を見つけられる"
		acceptance: [
			"AC5 canonical sync の CANONICAL_NOT_LINKED と todo の TODO_REPOSITORY_UNREADABLE で、通常の復旧に加え、廃止を確認した場合の unregister の予行を text と JSON に示す。複数失敗でも対象を混ぜない。既存の終了値、診断、他行の処理を保つ。",
		]
	}
}
failures: {
	"F-01": {title: "対象不明、稼働中、観測不能なら拒否", impact: "別の同期を止める危険がある。", recovery: "AC6 対象不一致、重複、状態の所有者不一致、リンクによる転送、権限不足、三者が現存する場合は登録・状態を変更しない。接続、権限、パスを確認し、現役なら通常の status、link、必要時に通常の remove の予行へ戻る。"}
	"F-02": {title: "競合、書込失敗、結果不明を成功にしない", impact: "登録だけが消えたり状態の一部が残ったりする。", recovery: "AC7 排他取得失敗や再確認での不一致なら削除しない。変更開始後は確定済み・不明・未実行を区別し、残存物と登録を点検してから判断する。自動再実行しない。"}
}
constraints: ["AGENTS.md の canonical remove と同じ破壊操作の境界を適用する。エージェントは対象の登録パスと登録・状態の削除が依頼または承認済み計画に明記された場合だけ適用する。診断や --yes は許可の代わりにならない。"]
decisions: [
	"2026-12-14 CTO（msg_c803c55643f7）が対象、排他、予行、復旧案内、試験、マージ前通知を指定。統括依頼 ctx_87ca0fb6c576 で設計を委任。",
	"同日、仕様担当が専用コマンドと登録文字列の完全一致を採用。自動バックアップは作らない。適用前に保存が必要な情報と再登録の限界を示す。取り外したボリュームと恒久廃止は自動識別できないので、利用者が廃止と保存の要否を判断する。",
]
questions: []
