package spec

current: "reference_cli.md C15〜17。active clear は選択だけ、Start は選択後にラベルと担当者を追加、Finish は保存と完了を確認する。"
target: "2026-12-16 統括決定（Orca msg_4a816d5da397）。work pause <明示 Scope ID> --yes を採用。3種の open、同一選択又は empty、別選択・別 worktree の対象予約は拒否。--dry-run 可。他PCで作業していないことは実行者が確認。完了・branch 変更・保存待ちなし。work start --branch で再開。"
alternatives: "active clear の拡張はローカル限定という期待を崩し、--from では既に empty の事例を扱えない。finish のフラグは完了との取り違えを招く。独立した動詞なら共有ラベルへの作用が明示できる。"
design: {
	"D-01": {
		title: "入口と保護条件"
		satisfies: ["R-01","R-03","F-01"]
		text: """
			runtime/cli の catalog・options、commands/canonical_dispatch、版分類 change、出力型と presentation に追加。通常の共通引数と --yes を使い、既存の大小文字・ゼロ埋め規則の ID だけを許す。context.require_writer と canonical_writes.open_write_session(link=False) を通し、期待値・repository・種類を照合する。親子の暗黙解除なし。
			application で選択（empty 又は対象の handle）を捕捉。StartLock 内で root・clone、canonical_worktree_rows と start_plan.check_inventory、選択の同一性を再確認。異常・読取不能・競合なら書かない。対象の live GET で番号・種類・open とラベルを確認してから計画又は適用。ロックは選択解除まで保持し、外部呼出は既存 timeout で制限する。リンク追随は解放後に最新選択で行う。
			"""
	}
	"D-02": {
		title: "ラベルを先に確かめ、捕捉した記録だけを解除"
		satisfies: ["R-01","R-02","R-03","F-01","F-02"]
		text: """
			Finish の _unmark_in_progress は失敗を警告にするため流用しない。live に印があれば WriteSession.write と client.remove_label で1件だけ削除し、GET で再確認。元からなければ最初の GET を使う。古い node の値に頼らず、open・同じ種類・印なしの事実と構造 snapshot への反映を確認する。reflect の skipped・反映欠落も成功扱いしない。
			選択を再照合し、同じ handle だけを条件付きで解除。失敗は WriteSession の効果記録に従い、削除拒否は failed、応答不明は unknown、未着手の解除は partial 時 not_attempted。変更前の不整合は3、外部障害は5、実施済み又は不明なら6。自動再送・巻戻しなし。リンクだけの失敗は既存 ACTIVE_LINK_NOT_UPDATED 警告。テキストでも対象と結果を示す。
			"""
	}
	"D-03": {
		title: "観測と配布"
		satisfies: ["R-02"]
		text: "scope show と domain/dashboard_model.build_model で同じ更新済み snapshot を検証。常駐画面は次の更新時に反映する。assets 配下の install_root/.agents/skills/spec-dock/SKILL.md、spec_dock/docs/reference_cli.md と static-inventory.json の該当項目を揃える。新規の隔離 consumer で確認。iss-00782 の todo は触らず共通登録表の差分を pause に限る。"
	}
}
risks: ["印には所有者がない。別 clone や Start のロック解放後の印付けまで含む同時実行は排他できない。開始・終了処理が終わり、他PCでも作業していないと確認してから実行する。"]
