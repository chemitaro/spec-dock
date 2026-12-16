package spec

schema: "specdock/v1"
assurance: {
	level: "standard"
	reason: "未信頼の本文をブラウザに表示する。通信と実行の境界を実ブラウザで検査でき、表示の変更は記録を変えずに戻せる。"
}
purpose: "本人が Dashboard で一つの問いを開き、判断に要る事実、図、案ごとの影響と担当の推奨をその場で読み比べられる。"
background: "今の詳細は限定 Markdown で、図はコードのまま。init-00780/discussions/origin.md の本人依頼と CTO 案 R1・2・8、同 Initiative R-01・04・06・07 と F-01 を受ける。"
includes: ["epic-00781 plan の B。以下は Epic と同じ番号で、R-08・10・11 と F-01 は閲覧部分。全 kind・登録者の親（checklist は束）を単独・既存の埋込で表示。対象版は 0.9.19。"]
excludes: [
	"回答欄・送信・回答の状態と履歴・選択補助は iss-00784。保存と CLI の変更は iss-00782、配布手順・通し試験は iss-00785、decide 登録の検査は iss-00786。",
	"別画面への展開を必須にする構成、文書全体の目次・拡張 JS・対話ウィジェット、画像の取込、版更新、静的 installation、常用環境への導入。",
]
constraints: ["本人限定の到達範囲と信頼できる配布物が前提。個人認証はない。本文も既存の canonical 同期で GitHub に残り得る。秘密を書かない。"]
decisions: [
	"2026-12-16 統括依頼 ctx_320fc4701b20 と Epic D-08〜11。読む部分を独立して検証し、同梱部品でローカルに描く。",
	"2026-12-16 本人の追加決定（統括伝言 msg_b867c8ede117、coordinate references/questions.md §4）。書き手が判断材料を一枚にそろえる。見出しと番号付きの双方を扱う。",
]
questions: ["本人の t-5cwq（iphone / mac）。R-10 は仮置き・未採用。統括が回答を反映する。"]
requirements: {
	"R-01": {
		title: "保存した本文と図をその場で読む"
		acceptance: [
			"人工カタログの todo add と update の --body、--body-file の各成功後、todo show ID --json の data.result.todo.body、親 JSON の body、詳細 GET の todo.body が同じ受理済み原文。前付け不要。日本語平文の改行・空行・記号が読め、構文に当たる部分も原文を確認できる。",
			"詳細内で段落、強調、見出し、引用、入れ子リスト、表、コード、リンクと、:::summary、note、tip、warning、danger、success、details、compare、proscons、decision、steps、flow、cards、sources の全14種を html-explain と共通の書式と DS の装飾で読める。",
			"同じ本文の plantuml と puml の囲み（id の有無両方）からシーケンス図と Graphviz 使用の構成図を同時表示。各図の SVG は1枚で寸法が正、文字・線と矢印が見え、図ごとの原文、前後の文、選択肢と推奨理由も読める。一覧と図なしの詳細は図の部品を取得しない。",
		]
	}
	"R-02": {
		title: "資料を選んで開く"
		acceptance: ["本文と既存のリンク欄の絶対 http/https 資料（Tailscale 配信を含む）を明示操作で別タブに開ける。先読みなし。遷移先の opener は null、Referer なし。相対・資格情報付き・制御文字入り・不許可の方式は操作できない文字にする。"]
	}
	"R-08": {
		title: "閲覧でコードを実行させず、記録を変えない"
		acceptance: [
			"単独・埋込・再描画・直接表示で、未信頼の HTML・属性・図・リンク・偽メッセージによる実行、外部への自動通信、本文からの API 要求、回答 POST が各0件。本文や図の原文を資産要求に含めない。",
			"表示の前後で todos/ のファイル集合と bytes が一致。親の既存の保護を維持し、隔離ページだけが同梱 Graphviz 用の WebAssembly を許す。回答 UI と書込経路を追加しない。",
		]
	}
	"R-10": {title: "スマホ幅の詳細（仮置き・未採用）", acceptance: ["t-5cwq の答え待ち。390 CSS px でページと本文文書の scrollWidth が clientWidth 以下。長い URL・選択肢を折り返し、図は縮小と拡大、表・コードは領域内のスクロールで端まで読める。"]}
	"R-11": {
		title: "六項目と推奨を同じ親の詳細で読む"
		acceptance: [
			"①何を決めるか、②背景と事実・根拠、③各案の費用・危険・可逆性・仕事への影響、④分析と推奨・理由、⑤止まる仕事と待つ間に進める仕事、⑥期限と回答後の担当・行動が順に見える。六つの見出し版と空行を挟む番号版の双方で、入れ子の案が項目数や順序を崩さない。別ページや折り畳みを開かずに読める。",
			"本文直後に保存順の選択肢、対応する案に文字と装飾で『推奨』、続いて理由。途中に経緯や一般情報を挟まない。題だけの従来の親（body=null、options=[]、recommendation=null）でも横断・個別一覧と詳細に題と状態の文字があり、空の本文・選択肢・推奨欄や例外はない。",
		]
	}
}
failures: {
	"F-01": {title: "構文誤り、禁止記法、描画部品や隔離ページの欠落", impact: "根拠が読めず判断できない", recovery: "図単位で理由と原文を表示し他の図・文・選択肢を維持。囲みが未知・不完全なら該当原文を表示。本文全体が失敗しても親に理由と安全な原文、選択肢、推奨理由を残す。外部に再試行しない。"}
}
