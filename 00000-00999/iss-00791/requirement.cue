package spec

schema: "specdock/v1"
assurance: {level: "standard", reason: "利用者の常駐のジョブを壊す事故の再発防止"}
purpose: "試験や手動再現で、利用者の自動保存や常駐 Dashboard が止まらないようにする。"
background: "2026-12-16 の discussions/origin.md。tests/ 外の pytest と、一時 HOME での導入済み CLI の実行で、同じ利用者の launchd の登録が置き換わった。"
requirements: {
	"R-01": {
		title: "試験から実サービス管理コマンドに届かない"
		text: "起動場所・試験ファイルの位置を問わず、pytest 下の SpecDock の実行（収集・実行・終了処理、通常の環境を継承する子 CLI）を保護する。"
		acceptance: [
			"launchctl、systemctl、loginctl の照会を含む外側の記録用代替への到達は全て0件。両ジョブの plist・unit は作成も変更も削除もしない。試験専用の偽物には記録できる。",
			"リポジトリ直下の conftest が適用される範囲では、収集から PATH 上の3コマンドを身代わりにし、直接呼び出すと身代わりが拒否し pytest も非0で終わる。"
		]
	}
	"R-02": {
		title: "macOS の固定 label を一時環境に渡さない"
		text: "io.github.chemitaro.spec-dock.canonical-sync と io.github.chemitaro.spec-dock.dashboard が対象。OS の本人 HOME・正規の plist・許された state root の一つでも確認できなければ拒否する。"
		acceptance: [
			"他の前提を満たす canonical link（予行を含む）、ジョブを消す canonical remove、dashboard service install / uninstall は終了3、--json の error.code は LAUNCHD_CONTEXT_MISMATCH。理由と正しい環境での再実行方法を示す。変更済み効果なし。起動、照会、停止の呼出し0件。リンク、Git 設定、登録簿、基準、plist、ログの内容と有無は不変。",
			"成功した work start 等の後続リンクで拒否したら本体の終了0・直接選択等は保ち warnings に同じコードを返す。リンク処理の変更なし。単独の即時起動依頼も実ジョブを起こさない。"
		]
	}
	"R-03": {
		title: "通常の登録・再登録と定期実行なしの利用を残す"
		acceptance: [
			"本人 HOME・正規の plist で、既定 root の新規登録、既定または同じ label に記録済みの同一独自 root の更新は可能。正常時 link は終了0、登録簿に対象、plist に従来の Label と指定 root。読み込み済みで内容が変われば bootout 後に bootstrap。同条件の Dashboard も install が終了0で指定 port が保存される。",
			"別 root の既存登録を守る CANONICAL_STATE_ROOT_MISMATCH は維持する。一時環境でも新規 canonical link --no-schedule は終了0、リンクと基準（schedule=none）を保存し定期登録なし。直接の canonical sync の動作を変えない。"
		]
	}
}
failures: {
	"F-01": {title: "本人の特定、パス解決又は独自 root の証明に失敗", impact: "推測で許すと他の登録を失う。R-02 と同じ拒否にする。", recovery: "本人の HOME と既定または当該ジョブに登録済みの root に戻す。試すだけなら隔離した環境で --no-schedule を使う。"}
}
constraints: ["既知の制限（統括回答 Q3）。第三者の任意コード、絶対パス等で防護を迂回する直接実行、環境を消して起動する子、他プロセスによる悪意ある同時差替えは保証外。pytest 自体を示す情報のない通常の手動操作は R-02 の条件で判定する。"]
excludes: ["手動 Linux 運用の変更、label の移行、実ジョブの復旧、版の更新、導入先の変更。0.9.18 に収録予定。"]
