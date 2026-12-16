package spec

schema: "specdock/v1"
assurance: {
	level:  "standard"
	reason: "Dashboard と CLI の todo の機能追加で、本人の回答を保存する書き込みを含む"
}
purpose:    "本人が todo の根拠を読み、同じ親に自由文で回答する。エージェントは CLI から回収し、判断を作業に反映して閉じる。"
background: "init-00780/discussions/origin.md の本人依頼と CTO 案 R1〜R9 を R-01〜09 に対応させる。現在の Dashboard の todo は閲覧専用。"
includes: ["0.9.19。全 kind、登録者によらず親1件が単位。checklist は束で回答。既存の本文と CLI 操作、横断一覧、配布資産を含む。"]
excludes: ["0.9.18、サブタスク別回答、添付、通知・自動起動・自動完了、GitHub API 書込、外部 skill の直接変更、認証追加、実環境への適用"]
constraints: [
	"本人だけが Dashboard に届く運用（loopback のみの到達範囲または Tailscale ACL 等）が前提。個人認証はなく、到達できて同じリクエストを作れる第三者を識別しない。human は操作経路の記録。",
	"保存後の既存 canonical 同期により本文と回答の旧版も GitHub に残り得る。公開範囲はリポジトリと同じ。秘密を書かない。CLI の既存の秘匿処理を維持する。",
]
decisions: [
	"2026-12-16 本人の追加決定（company-os 20261216-no-block-on-owner.md「本人による追加」2回目、統括伝言 msg_b867c8ede117、coordinate references/questions.md §4）。判断に要る情報・分析・推奨を一枚の todo にそろえる。decide 登録検査とその check 警告は別の iss-00786。",
	"2026-12-16 統括回答 msg_e8cac8cb71b1。CTO の R4・R5 の open → answered → done 案から変更。未回収のときだけ answered。collect 後は open（回収済み・対応中）。done まで追記で再び answered。親単位、同梱描画、個人認証なし・単独画面を採用。",
	"同日、統括指定で 0.9.19。CTO 伝言 msg_039cddfb02a1 に従いスマホ幅も仮置きで審査する。",
]
questions: ["本人の t-5cwq（iphone / mac）。R-10 だけ仮置き・未採用（t-5cwq の答え待ち）。統括が回答を反映する。"]
requirements: {
	"R-11": {
		title: "判断シートを一枚で読んで答える"
		acceptance: ["同じ親の詳細に①何を決めるか、②背景と事実、③選択肢ごとの影響、④分析と推奨・理由、⑤止まる仕事と進める仕事、⑥期限と回答後の担当・行動がこの順に見出しまたは番号で区切られ、別ページを開かずに読める。", "本文の直後に選択肢と文字で強調した推奨・理由、その近くに回答欄があり、画面を切り替えずに回答できる。", "題だけの旧 todo（body が null、選択肢なし、推奨なし）も一覧・詳細で題と状態を読め、空の部品や例外がなく、開いた親に回答できる。"]
	}
	"R-01": {
		title: "本文を html-explain と共通の書式・見た目で読む"
		acceptance: ["--body と --body-file、update の保存値は原文。既存の日本語平文の改行、空行、記号を詳細の DOM で読め、前付け不要。見出し・表・コード・:::summary・:::warning・:::compare が配布 DS の構造と装飾で描かれる。", "plantuml の囲みを複数置くとシーケンス図と Graphviz を使う構成図の各図に読める SVG が1枚あり、原文も確認できる。前後の文・選択肢・推奨理由は残る。"]
	}
	"R-02": {title: "資料を明示的に開く", acceptance: ["本文の絶対 http/https リンク（Tailscale 配信を含む）はクリックで別タブに開ける。表示だけで先読みせず、開いた先に参照元と opener を渡さない。"]}
	"R-03": {title: "詳細から自由文で答える", acceptance: ["単独画面の開いた親にラベル付き textarea と「回答」ボタンが各1つ。改行で送らない。選択肢と推奨を併記し、選択を強制しない。", "成功後の GET と JSON に同じ複数行、サーバー UTC 時刻、human、status=answered、resolution=null がある。子・Scope・他の todo は変わらない。"]}
	"R-04": {title: "訂正と追記を分ける", acceptance: ["甲→乙と直すと両方の原文・時刻が履歴に残り、回収対象は乙だけ。回収後は乙を直せず、丙の追記で新しい回答が回収待ちになる。詳細と show で同秒でも順序と区切りが分かる。"]}
	"R-05": {title: "未回収の回答を隠さない", acceptance: ["本人の横断・個別の既定一覧で未回答、回答済み・回収待ち、回収済み・対応中が別の組になる。CLI の明示的な answered 一覧で回収待ちを先頭から読め、既定 list にも件数が出る。", "answered は未完了の数と blocks に残る。親の done（子をまとめる場合を含む）・cancel・snooze で回収を飛ばせない。collect だけでは閉じず、反映後に最新の回収 ID を指定した done で閉じ、履歴を保持する。追記を別の担当が再回収した後も古い回収 ID では閉じられない。回答歴のない従来の外部回答による完了は維持。"]}
	"R-06": {title: "CLI で探し、受け取った版を確かめる", acceptance: ["todo list --status answered --json と --all-repositories 併用時の data.result.items に対象の repository・id・未回収本文があり、別 repo の同じ ID を混同しない。--repository による絞り込み、部分障害の警告を維持。", "todo show ID と show REF のテキストと JSON が全回答・訂正・回収時刻を示す。todo collect ID は対象 checkout の最新の未回収版を返して回収済みにし、直後の answered 一覧から消える。dry-run は無変更。"]}
	"R-07": {title: "同じ記録を引き継ぐ", acceptance: ["既存の todos/YYYY-MM/t-xxxx.json だけに回答を含め、旧記録は読み出しで変化しない。未知欄を保持。todo check で Python と CUE が正常例を通し、不正な状態・履歴を拒否。直接の GitHub 通信、通知は0件。"]}
	"R-08": {title: "表示と保存の境界を守る", acceptance: ["本文・リンク・SVG・回答に含まれるスクリプトやイベントが実行されず、描画で外部リクエストと回答 POST は0件。図も外部へ送らない。", "単独画面で明示的に押した場合だけ送信。埋込、再描画、空白のみ、異なる Origin、専用ヘッダーなし、不正 JSON、非表示・曖昧な保存先、古い版の拒否で回答ファイルの変更は0件。"]}
	"R-09": {title: "登録から反映までの手順を配る", acceptance: ["配布 docs と spec-dock skill が例、公開範囲、回答を調べるタイミング、回収・反映・完了と競合復旧を案内する。隔離 consumer で例を辿れ、CTO 宛て変更要点が明示される。"]}
	"R-10": {title: "スマホ幅の詳細（仮置き・未採用）", acceptance: ["t-5cwq の答え待ち。390 CSS px でページの scrollWidth が clientWidth 以下。長い URL・図・表・選択肢・複数行入力が欠けず、タップで回答・訂正・追記ができる。"]}
}
failures: {
	"F-01": {title: "図の構文誤り・部品欠落・禁止記法", impact: "資料が読めない", recovery: "該当箇所に理由と安全な原文を表示し、残りの本文と回答操作を残す。"}
	"F-02": {title: "不正入力や送信元・保存先の不一致", impact: "誤記録", recovery: "保存前に拒否し、本人に入力修正か単独画面での開き直しを示す。"}
	"F-03": {title: "同時訂正・追記と回収・完了の競合、衝突の写し", impact: "判断の見落とし", recovery: "古い要求を拒否し、最新の show と check を確認。写しは統合してから操作。"}
	"F-04": {title: "書込結果不明、応答の消失、定期更新", impact: "重複と下書き消失", recovery: "自動再送しない。入力を保持し、同じ親を再読して一致を確かめる。"}
	"F-05": {title: "旧版混在、壊れた記録や登録先", impact: "回収漏れ", recovery: "全端末を更新し警告と check を確認。正常な他の行は返す。"}
}
