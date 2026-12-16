package spec

current: """
	0.9.17 は変更不要の予行に unchanged の効果を混ぜ、OperationResult.__post_init__ が planned result cannot contain executed effects で拒否した。main の d48ac639a（iss-00761）で add は空の効果に修正済み。remove --missing-ok には同じ誤りが残る。changed は予行では常に false なので変更予定を表せない。
	初回 add 実行時の failed 報告は別件。両版で人工の新規 Issue 間の実行は succeeded、書込1件。実行は planned の検査を通らず、WriteSession.write の失敗は incomplete が既知失敗と結果不明を区別する。当時の応答・書込記録がなく原因未確定。再送や補償処理を足さない。
	"""
design: {
	"D-01": {
		title: "再読後の判定をそのまま予行に返す"
		satisfies: ["R-01","R-02","F-01"]
		text: """
			src/spec_dock/runtime/application/canonical_dependency_write.py の mutate_dependency で取得・両端と blocked-by の再読・種類・期待値・欠落・依存検査を維持する。直接の辺の有無で決めた changed（add は不在、remove は存在で真）を、予行時だけ _result に would_change として渡す。継承だけなら直接登録済みとはしない。
			_result は省略と false を区別し、予行時だけ data.result に can_apply=true と would_change（真偽値）を加える。効果は真なら planned の辺1件、偽なら空。_data の applied=false、現在の宣言・観測を保つ。実行と失敗経路はそのまま。最上位 unchanged への変更は既存の予行契約に反し、共通の効果検査の緩和は他コマンドの誤りを隠すため採らない。
			"""
	}
	"D-02": {
		title: "通常表示と公開契約をそろえる"
		satisfies: ["R-01","R-02","F-01"]
		text: """
			runtime/presentation/envelope.py の通常表示で dependency add/remove の planned、FamilyData、would_change が明示的に false の場合だけ AC1 の該当行を追加。既存の見出し、データ、効果、警告を残す。todo には触れない。
			runtime/cli/catalog.py の両コマンドの JSON help と src/spec_dock/assets/spec_dock/docs/reference_cli.md C23/C24 に予行の意味を明記。assets/static-inventory.json の該当ハッシュを更新し旧値と履歴を known_old_sha256 に維持。配布元を先に直し、隔離導入を確認後、同じ手順で当 worktree の spec-dock/docs/reference_cli.md だけを配布元とバイト一致させる。他の箇所に差があれば上書きせず統括に戻す。iss-00782 と共有する文書・inventory は依存の節と該当ハッシュだけを変更し、統合時は双方の内容を保って再計算する。
			"""
	}
}
compatibility: "specdock.cli/v2 の成功した依存変更の予行だけに項目を追加。保存形式・通信回数・選択状態を変えない。"
