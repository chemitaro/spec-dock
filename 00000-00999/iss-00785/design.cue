package spec

current: "8fa924ce4。782 が reference_cli.md の C86 と回答契約を追加した。todo.md は C62〜71 と従来の完了例、skill は答えを受けて閉じる案内、C55 は見るだけのまま。既存の test_dashboard_todo_body.py は checkout の DashboardServer を使うため wheel 欠落は検出できない。"
target: "配布した手順の例と、実際の画面・外部 CLI・保存ファイルを一つの試験で照合する。実装の単体境界と全反例は兄弟の既存試験を保持する。"
design: {
 "D-01": {title: "登録者と本人が同じ判断材料を読む", satisfies: ["R-01","R-03","F-01","F-02","F-05"], text: """
  正本は src/spec_dock/assets/。spec_dock/docs/todo.md と install_root/.agents/skills/spec-dock/SKILL.md の人のタスクに共通の短い実例を置く。例は架空の通知先を選ぶ decide。①決めること ②背景・事実・出典 ③各案の費用・危険・可逆性・仕事への影響の表 ④分析と推奨理由 ⑤止まる仕事・続ける仕事 ⑥期限と回答後の担当・行動を見出しにする。plantuml のシーケンス図と component 図、絶対 HTTPS の資料リンクを含める。リンクは明示操作で開き、図の失敗は原文を読む。
  todo add --by agent --role coordinator --kind decide に --title、--body-file、異なる --option KEY=TEXT 2件、--recommend、--reason、--due、--effort、--blocks、--reply-to を具体化。変数は用意するファイル・存在する架空 Scope・期限等を明示し、登録後は返された親 ID を使う。reply-to は当該 repository の Dashboard のこの親詳細を指示。登録しない会話内の問い・PR 待ち、統括への連絡、束と子の規則を残す。
  本人だけが届く loopback または ACL 等を確認。human は経路で本人の認証はない。初回答前に全端末の CLI と Dashboard を対応版にそろえサービスを再起動、各作業先の静的文書は別に照合。保存成功はローカル。直接 GitHub に投稿せず、既存 canonical 同期で訂正前も同じ repository の公開範囲に残り得る。秘密を書かずマスクを尊重。単独詳細で自由文、札は入力補助、回収前だけ訂正、回収後は追記、埋込は閲覧のみ。
  docs/reference_cli.md の C55 の書込先と C63・C86、cli-redesign-guide.html の C55、migration.md の過去の #529 に現行との差を添え、配布 docs 全体の同趣旨の断定を照合。既読は別経路。現在の公開 leaf 数・引数や凍結規則を変更しない。
  """}
 "D-02": {title: "CTO に渡す共通の回収手順", satisfies: ["R-02","R-04","F-03","F-04","F-05"], text: """
  D-01 と以下を todo.md・skill の両方に置き、report.md に CTO 宛てとして転記する。coordinate references/questions.md と core-members §3 の6 が引継ぎ先。担当は着手・再開時に spec-dock todo list --status answered --all-repositories --json と --status open の同じ横断検索（derived.answer_state=collected を確認）を行う。既定は open。counts.answered は絞込前。警告・重複・読めない先を見て、空だけで判断しない。登録外の作業先は個別にも確認する。
  items の repository・ref、todo show REF と対象 checkout の todo show ID --json を突合。未回収なら data.result.revision で todo collect ID --expect-revision HEX --json。REF・子への回収不可。成功した data.result の todo.history[derived.answer_index].note と derived.collection_id を組で保持。省略時は処理時の最新版、予定の ID や一覧は使わない。回収済みなら show の全回収区間と実際の反映先から再開。追記時は前の ID が残っても pending 優先。別担当が再回収した場合も ID だけ差し替えず、未反映分を照合する。
  反映後、子を処理して todo done ID --by agent --expect-collection UUID --record PATH。原文への参照は運用上必須。反映の事実は別に確かめ、choice を自由文から推測しない。子の直接完了と画面回答歴なしの外部回答には回収 ID を付けない。pending では親子を閉じず、回収後の取消にも最新 ID と理由が必要。初回答後の延期・問いの差替え不可。
  古い版や状態違い、partial・応答不明では再送せず show、todo check、canonical status、実体・effects を確認。写しにしか回答がないと完了できる場合もある。両原文を保全・統合し再検査するまで反映・完了を止める。
  """}
 "D-03": {title: "一つの親を保存順で追う", satisfies: ["R-03","R-04","F-03","F-04"], text: """
  各導入経路で docs の例から本文と argv を取り出し、許可した変数だけ置換して shell を介さず実行。skill も同じ例と照合。登録時の body 原文、推奨、期限、blocks と詳細を比較する。別 repo に同じ親 ID の固定記録を置く。旧形式の題だけの親は別に開き、表示で bytes 不変、回答可能を確認。
  複数行の人工文を使う。各操作後に再 GET、横断・個別 DOM、両 status の list、show ID/REF の JSON と todos/YYYY-MM/ID.json を読む。open/none（あなたの番）→甲 answered/pending→乙 answered/pending→回収1 open/collected→丙 answered/pending→回収2 open/collected→done/collected。pending と collected はエージェントの番の別群、閉じたら既定から消え closed=1 は完了優先。answered 一覧は pending のみ。未完了数と blocking は完了で対象分だけ減る。
  history の回答関連だけを抽出し各時点で answered(甲), answer_edited(乙), answer_collected(U1), answered(丙), answer_collected(U2) の該当する先頭部分と一致。UTC 秒、human の note 原文、agent の null note と異なる UUIDv4、全履歴での index を比較。resolution は完了まで null。乙と丙を受取 ID 別に試験用の反映先に記録し、甲を採用していないことを照合。原文参照には別の保存した回答記録を指定し完了後の resolution と照合。親以外の todo、Scope、未知欄、子を維持。拒否時は親 bytes と変更記録も不変。
  """}
