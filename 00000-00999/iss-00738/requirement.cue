package spec

schema: "specdock/v1"
assurance: {level: "strict", reason: "複数端末の選択と共有カタログに継続的に書き込むため"}
purpose: "同期後に選択と異常を安全に照合する。"
constraints: ["epic-00733 の D-06 と共通の制約に従う。iss-00734 の成立確認が必須。外部 skill と利用先は変更しない。"]
prerequisites: ["iss-00735"]
requirements: {
	"R-01": {title: "本人が操作していない間の完了を反映する", acceptance: ["同期済み completed の捕捉 token だけ解除する。未保存、再開、別選択、停止、実験、未導入では解除ゼロ。"]}
	"R-02": {title: "人が確認すべき異常を区別する", acceptance: ["通常マージ後の open と作業中の未解消依存が todo list に別々に出る。例外・未マージは誤登録なし。反復、再発、複数端末、再起動で記録を失わない。"]}
}
failures: {"F-01": {title: "保存不能、選択交代、API 不明、重複通知", impact: "別作業の選択を失う、または異常を見失う", recovery: "元の選択と記録を維持し、別の診断を残して新鮮な次回に再試行する。"}}
