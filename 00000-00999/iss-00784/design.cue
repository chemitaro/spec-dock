package spec

current: """
  d33e3df9a の runtime/infra/dashboard_server.py は POST 本文を読んでヘッダーを辞書化し application/dashboard_http.py の Request に渡す。重複や生の query 区切りが失われ得る。DashboardHttp.handle は seen 以外の POST を拒否。dashboard_site.py の通常閲覧では登録・非表示印の前回値に退避できる。
  782 555f80f4f の application/dashboard_todos.py の one は todo_list.show_from_store に委譲し同じ FileSnapshot.payload から revision を返す。横断・個別とも list_item の todo は記録全体、derived は answer_info を含む。783 9b9e8c1e3 は親の .td-decision に <!-- todo-answer --> を残し、本文だけを隔離。789 が次の未回答、推奨札と <!-- todo-answer-dock --> を渡す。
  """
target: "親の単独詳細だけに入力を置き、読んだ版に対して782の保存処理を1度呼ぶ。別形式の履歴・ロック・副ファイルは作らない。"
design: {
 "D-01": {title: "回答 POST を保存前に検査する", satisfies: ["R-03","R-06","F-02"], text: """
   POST /api/v1/r/{host}/{owner}/{name}/todos/{id}/answer だけを追加。infra の _Handler._dispatch と DashboardHttp で同じ経路判定を共有し、_segments の不正パス拒否を維持。回答経路は生の origin-form に限定し、空 query 区切りも含め query・fragment・余分な区切り・子 ID・REF は400。正規の親 ID のみ。既存 seen は別処理、他の POST は405、GET/HEAD から呼ばない。
   辞書化・本文読取の前に大文字小文字を区別せず全値を調べる。単一の許可 Host（ポート込み、欠落・重複・不一致421）、許可集合内で http:// と要求 Host をつないだ文字列に完全一致する単一 Origin、単一 X-SpecDock-Dashboard: 1、単一 Content-Type: application/json（パラメータなし又は charset=utf-8 のみ、大文字小文字不問）を必須とする。後三者の欠落・重複・null・別ポート等は403。API の CORS を開けず既存 shell CSP・静的 CORS を維持。
   Transfer-Encoding 禁止。Content-Length は ASCII 十進数1個、欠落・符号・重複・カンマ列は400、65536 bytes 超は413。上限までの指定長だけを時間制限付きで読み、短読・読取タイムアウトは保存せず400または切断。拒否時は未読 bytes を再利用せず接続を閉じる。厳密な UTF-8 と JSON、重複キーなしの object で text と revision の2文字列だけ。空白のみ・空・NUL・不正 Unicode、版が小文字16進64桁以外、余分な欄（by、時刻、操作、パス等）は400。前後の空白と改行を保存時に変えない。
   """}
 "D-02": {title: "登録と版を同じ親に結び付ける", satisfies: ["R-03","R-06","F-02","F-03"], text: """
   application で DashboardSite.lookup の visible を要求。登録簿と非表示印を保存用に毎回読み直す。通常閲覧の退避・重複集約前の全登録からキー一致が唯一であること、main checkout の実体・現在の repository・同一 clone の実カタログと initiatives リンク・登録先が全て一致し実験対象外であることを確かめる。外部入力をパスとして連結しない。最初と排他内の2回、同じ検査を行い、登録変更、非表示、重複、不明、読取不能を拒否する。ローカル OS 利用者と登録簿の管理者は信頼する。
   application/todo_commands.save_answer(catalog, repository, todo_id, text, revision, recheck=再検査関数) を使う。再検査の理由はリクエスト内に保持して、recheck=false による TODO_ANSWER_STALE と版不一致を判別する。再検査は捕捉済みの対応と可視性を照合し、不一致時は書かず原因を HTTP へ返す。782 の catalog_changes 内の load_version が唯一の通常ファイル、月・内部 ID、リンク、形式、同じ親の衝突コピー、版を検査。版は repository.key、実カタログ絶対パス、store.relative(path)、入力 bytes の順に NUL 区切りで SHA-256。転送した版を保存直前の最新版で代用しない。
   782 の transition・validate、write_replace(expected=snapshot)、changes.add に任せる。status、操作、主体、UTC 秒はサーバーが決める。回答と訂正は note に全文、by=human、target/role=null、fields=[]。answered にして snooze_until と resolution を null とする。回収は CLI のみ。履歴の配列位置を使い、同秒や同文をまとめない。
   """}
 "D-03": {title: "保存確定と結果不明を分ける", satisfies: ["R-03","R-05","R-06","R-07","F-02","F-03","F-04"], text: """
   succeeded のみ OperationResult の FamilyData にある保存版の view（GET 詳細と同形、revision 込み）を200で返す。再読した別の版にすり替えない。取得・保存とも no-store。非表示・未知・親なし404、対応変更・重複・実験対象・版違い・状態不一致・同じ親の衝突・曖昧な保存先409、読取不能・記録不正・排他失敗・公開失敗・partial（TODO_WRITE_INCOMPLETE、公開済みを含む）503。入力不正400。再検査で見えなくなった先には詳細を漏らさない。既存 error.code と next_steps 形式で固定の案内を返す。HTTP 層の拒否はステータスだけでもよい。ログに原文・本文・例外値を出さない。公開前の拒否は無変更、置換途中以降は成功と断定せず再確認する。
   保存後は対象の一覧・詳細・Scope の読取キャッシュを無効にし再取得、既存5秒監視でも CLI の変更を追う。一覧は789の status=all と分類を使う。GET の status=answered 受付と不正値の案内を合わせ、省略時の open は維持する。dashboard_todos.py の Scope 向け要約には必要な answer_state を足し、表示側は閉状態優先で pending と collected を区別。pending の過去の期限は絶対日時で示し「あと」と誤表示せず、overdue 集計には入れない。回答文は要約に足さず未完了・blocking の既存意味を保つ。隔離描画、app.css、工程表、envelope、版判定・静的配布先に変更なし。
   """}
 "D-04": {title: "単独詳細の同じ入力欄を両幅で使う", satisfies: ["R-01","R-02","R-06","F-01","F-02"], text: """
   assets/dashboard/views/todos.js と views/todos/ 配下の専用処理、todo 専用 CSS。window.top===window.self かつ embed 指定なし、親詳細で repository・ID・revision と状態が確定した場合のみ回答操作を作る。埋込・子には回答に代えて embed 指定を除いた単独の親を別タブで開くリンク。閉・延期中は状態と履歴を読める。初回の読取失敗や状態矛盾は操作不可。本文は783のまま。回答・札・エラーは textContent 等で表示。iframe に回答・版を渡さず、メッセージで操作しない。
   789 の本文直後の札と todo-answer 位置に作る入力を一つの領域にまとめる。見本の app コンテナ幅900px超は左本文と右 sticky、上端に余白を取り高さを可視範囲以内に制限して長い右欄だけ内部スクロール可能にする。900px 以下は1列で通常フロー、todo-answer-dock に下端固定の「答える」と移動先の説明を表示。安全領域と帯の実高分を確保し、移動で入力をフォーカスして画面内へ。入力中は帯を退避し送信ボタンを覆わない。帯は回答可能なときだけ。ラベル、入力、注意、送信、履歴の順で配置し、本文なし・図失敗時も同じ。
   """}
 "D-05": {title: "押した案を1行の自由文にする", satisfies: ["R-02","R-03","R-04","F-02"], text: """
   札は type=button。key＋全角左括弧＋text＋全角右括弧を使い、改行を含む選択肢は挿入時だけ改行を空白へ変換。空欄はこの1行を入れる。既にある自由文への初回は書いた文を失わないようその上に1行挿入。前に入れた案の行がある間、押し直しでは最初の LF 自体とそれ以降をそのまま保持して先頭行だけ置換（LF なしなら先頭行のみ）。訂正開始時に先頭行が札の文字列と一致すれば置換対象にする。先頭行を手編集して一致しなくなったら印を消し、再び自由文として保護する。選択状態は押した札に aria-pressed と文字で示し、推奨を変えない。送る前に全文を編集可。選択を強制せず、choice へ変換しない。
   core/api.js は回答関数だけ追加。ラベルに対応する送信ボタンの明示操作だけで同一オリジンへ JSON.stringify({text,revision})、専用ヘッダー、redirect:error。ブラウザの textarea 値（LF）を trim せず送る。空白だけや不正入力は通信前に止める。IME 確定、Enter による改行、移動、札、外部リンク、描画で送信しない。送信中は同期的に多重実行を防いで札・入力・送信を止める。
   """}
 "D-06": {title: "回収ごとに履歴を区切る", satisfies: ["R-03","R-04","R-05","R-07","F-03"], text: """
   閉・有効延期を先に除く。effective_status=open かつ answer_state=none は空から回答、answered/pending は history[derived.answer_index].note を訂正、open/collected は空から追記。期限を過ぎた延期は有効 open。追記は新たな answered、訂正は answer_edited。履歴中の answered から次の answer_collected までを1組とし、組内の最後以外の回答文だけに del と旧版の印。回収ごとに時刻・agent と区切り線。時刻順で並べ替えず、配列順に全版を表示。未回収の最後だけを回収対象とする。旧来の経緯は残し、通常の note を回答扱いしない。CLI 回収は by=agent、固有の collection_id を残し open に戻す。履歴を持つ親の完了・取消には最新の回収 ID が必要。
   """}
 "D-07": {title: "下書きと応答の宛先を固定", satisfies: ["R-02","R-03","R-07","F-02","F-03","F-04"], text: """
   メモリだけに (repository,親ID,画面世代) と読取版、編集世代、本文、選択範囲、送信状態を保持。URL・永続ストレージに書かない。同じ親の再描画で編集中の要素を交換せず、フォーカスと選択を保つ。5秒監視、復帰、一覧の再読と送信に要求番号を付け、送信開始前の GET や離脱した親の応答を捨てる。離脱・次・戻るでは未保存または送信中なら破棄確認、拒否なら入力を維持。タブ終了は beforeunload で可能な範囲の警告。画面破棄後の復元は保証しない。
   未編集なら最新に追従。編集中の版変更・読取失敗、409、503、通信断、タイムアウト、不正な成功応答は草稿を残して送信停止。送信中の定期 GET は反映を保留し、応答後に再取得。該当する送信の200で同じ親・保存版・期待した操作と本文を確認したときだけ自動で草稿を解放し時刻・状態を通知。400・413 は入力修正へ、403・404・421 は開き直しへ。いずれも失敗で消さない。
   自動再送なし。結果不明は同じ親を再 GET して全履歴と草稿を並べ、保存済みなら明示的に破棄。未保存なら利用者が照合し編集再開を選んで最新の版と操作を取り直す。回収で訂正から追記に変わるときは空欄から開始し旧草稿は別にコピー可能に保つ。閉・衝突や読取不能が続く間は再開不可。衝突は check・統合後に再確認。サーバーは常に版を再検査。
   """}
}
compatibility: "初回答前に全端末の読み手・書き手を対応版に更新し Dashboard を再起動する運用。旧 v1 記録は移行不要。実導入と配布説明は別工程。"
risks: ["同じローカル排他に参加しない別 PC の同時操作には既存の同期衝突処理が必要。到達者の認証と他端末への同期完了は保証しない。"]
