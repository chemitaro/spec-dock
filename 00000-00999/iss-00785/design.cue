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
 "D-04": {title: "実配布物で外部境界だけを隔離する", satisfies: ["R-03","R-04","R-05","F-01","F-02","F-03","F-04","F-05"], text: """
  tests/integration/test_issue413_wheel.py、test_dashboard_todo_body.py と tests/browser を参考に pytest から新設の試験を起動。候補 wheel を一時 venv に通常インストール。作業場所をソース外にし PYTHONPATH、ユーザー site、Git 設定・認証の継承を切り、console の絶対パスと import 元、版、wheel SHA を検査。子プロセスは許可した環境だけ。HOME、XDG、state、Git、gh stub、2つの架空 repository とローカル bare origin、catalog、登録簿、構造 snapshot、設定を tmp_path 配下に閉じる。テスト用の登録とリンクは既存 fixture の形式で作る。--no-schedule のリンクだけでは横断に載らない。同期を起動せず、サービス操作を拒否する stub と呼出記録、ネットワーク遮断下で実行する。
  同じ console の dashboard serve --port 0 --state-root 専用絶対パス で 127.0.0.1 の今回のプロセス・ポートを照合（47800・既存プロセス不可）。Tailscale・Orca 連携を使わない。ブラウザは使い捨てプロファイル、Chrome 起動時 --disable-features=MacAppCodeSignClone。外向き要求を遮断し試行を記録。資料はローカルの別ポートの人工ページを使う試験だけ URL を置換し、クリック後の別タブ、opener と Referer なしを照合。失敗時も finally で CDP Browser.close、自分のサーバーを停止・終了確認、資材を片付ける。実行不可・skip は合格に算入しない。
  失敗は各々独立の初期状態から実行。壊れた図、異なる Origin、別タブの訂正、保存後にブラウザで応答だけを遮断、読めない第三の登録先をそれぞれ注入。実 API・CLI・保存処理を成功の偽物に置き換えない。画面と送信数、再読結果、変更記録、障害先以外の一覧を観測する。
  """}
 "D-05": {title: "静的資産と wheel 専用資産の検収", satisfies: ["R-01","R-02","R-05","F-05"], text: """
  変更した配布パスごとに assets/static-inventory.json の sha256 を更新し、変更前を known_old_sha256 に残して既知履歴を保持。D1 はまず候補 wheel で使い捨て新規先と変更前資産を持つ更新先を検証。その後のみ D 実装 worktree 一つを --target に、同じ候補 console の installation show、installation update --backup-dir 新規外部絶対パス --dry-run、同条件で --yes、show、再計画。事前に Git 差分、版一致、既知の docs と skill の予定一覧、保全先が全 worktree 外であることを照合。未知編集、版違い、無関係な差分なら適用せず統括へ。手で写さない。想定外の結果なら再送せず effects、実体とバックアップを照合し保全する。
  D3 は候補の installation init による新規先と、v0.9.18（42e65fb6d296ebf47fed87f65513da06cc3c2161）から隔離ビルドした旧 console で init した更新先を別々に用意。旧ソースは固定 commit の git archive から一時展開、ネット取得なし。CI も固定 object を用意し欠落は未検証。候補は版上げ前なら同じ番号なので wheel SHA と変更前 bytes で識別。旧版から正当に変わった兄弟分を含む一覧を両 inventory と生成物の差から先に決める。更新前後・dry-run 不変・バックアップの対象全件・再計画0件を比較し、init_only と利用者ファイルを保護。各導入先で現行の管理対象を provider と照合し D-03 を再現する。
  Dashboard 専用 JS/CSS は wheel と配信応答を比較し静的コピーには足さない。assets/vendor/manifest.json の @plantuml/core 1.2026.6 と assets/spec_dock/design-system/vendor の marked 18.0.14 を確認。MIT の LICENSE と marked.LICENSE.md、JS の SHA・展開 bytes を provider と比較し、wheel 内の重複なし、圧縮前後の容量と旧版との差を記録する。
  """}
}
compatibility: "仕様は追加の記録形式や CLI を要求しない。旧版の混在では警告付き除外がある。回答履歴を削る切戻しを禁止し、書込を止めて互換 reader と保全物を残す。"
risks: ["実運用の ACL・複数端末の同期・外部 skill への反映は隔離試験で証明しない。兄弟の契約不一致は実装を広げず、証拠を統括に戻す。"]
