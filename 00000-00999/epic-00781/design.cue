package spec

current: """
	215e5cb7a の runtime/domain/todo_record.py と cue/todo/v1/todo.cue は親4状態、子3状態、history.action は列挙。todo_model.py は有効な延期と期限、一覧と集計を分ける。application/todo_commands.py の _write は catalog_changes 中で再読し infra/todo_store.py の write_replace に FileSnapshot を渡す。保存先を切り替える GitHub 用 todo backend はない。
	assets/dashboard/views/todos.js は safeMarkdown、既定 open、5秒ごとの更新と DOM 再構築。application/dashboard_http.py で許される POST は既読の seen だけ。既読ファイルの writer はカタログ向けでない。今回、閲覧専用の原則に親への回答1経路だけを追加する。
	"""
target: "記録の遷移は一か所で決める。ブラウザの本文描画、回答操作、エージェントの回収でそれぞれ使える操作を分ける。"
design: {
	"D-01": {
		title: "履歴を唯一の回答原本にする"
		satisfies: ["R-03", "R-04", "R-05", "R-07", "F-05"]
		text: """
			specdock.todo/v1 の親だけに status=answered を追加。history に既存の形 {action,at,by,role,target,note,fields} を使う。新しい3操作は target=null、role=null、fields=[]、at は保存側の UTC 秒（YYYY-MM-DDTHH:MM:SSZ）。answered と answer_edited は by=human、note に入力全文。answer_collected は by=agent、note=null、この操作にだけ新しい collection_id（回収処理で生成する UUIDv4 の小文字標準表記）を必須とし、同じ親内の重複を拒否。追記は次の answered。時刻比較で並べず配列の位置（0始まり）で版を区別する。旧版の note を回答と解釈しない。上書き欄や別ファイルは設けない。
			Python validate と配布 CUE #Records の両方で、新3操作だけを取り出した列が（answered、0回以上の answer_edited、answer_collected）の反復と任意の最後の未回収組（answered、0回以上の answer_edited）であることを検査。未回収組ありと status=answered は同値。このとき resolution と snooze_until は null。主体・型・文・時刻、回収 ID の形と一意性も検査。CUE は操作を1文字に写して結合し正規表現で順序を検査できる。子は従来どおり。既存欄・未知欄は保持し、読取時の補完書込はしない。
			todo_model.derived に answer_state（none / pending / collected）と answer_index（直近の回答か訂正の位置、無ければ null）、collection_id（直近の回収 ID、回収歴なしは null）を追加。新操作が無ければ none、未回収なら pending、残りは collected。閉じた後も値は保持し、表示は閉状態を優先。history[answer_index].note が最新本文。履歴以外に回答の複製を永続化しない。
			"""
	}
	"D-02": {
		title: "親の遷移と従来操作"
		satisfies: ["R-03", "R-04", "R-05", "R-06", "F-03"]
		text: """
			todo_record.transition に親限定の操作を追加。初回答は effective_status=open かつ none、追記は同じく open かつ collected。期限を過ぎた snoozed も含め、保存で snooze_until を消し answered にする。訂正は answered のまま別イベントを加える。collect は answered の最後の本文までを受け取り open に戻す。いずれも updated_at を設定、resolution=null、子を暗黙に閉じない。
			answered の親には訂正と collect 以外の変更を認めない。親経由の子の変更、--include-subtasks、update、cancel、snooze も拒否。collect 後は従来の子の処理・done・cancel が可能。回収済みで未完了の親は追記を妨げる snooze を拒否。初回答以降は問いを別件に流用しないよう update による title/body/kind/options/recommendation の変更を拒否し、別の問いは新規登録。done/cancelled は回答不可。reopen 後は履歴を保持し、回収歴があれば追記。親の done は回答歴のある場合 --by agent と --expect-collection UUID を必須とし、--record は既存どおり手順で求める。choice は担当が明示し自由文から推定しない。回答歴のない親、子の直接完了、親の TODO_SUBTASKS_OPEN と一括指定の従来規則は上記の制限外で維持。
			"""
	}
	"D-03": {
		title: "回収の CLI 契約"
		satisfies: ["R-04", "R-05", "R-06", "R-07", "F-03", "F-04", "F-05"]
		text: """
			cli/catalog.py、コマンド登録・dispatch、help・補完・公開契約の列挙を更新。todo collect ID [--expect-revision HEX] [共通引数] は linked checkout の親 ID 限定。agent 固定。横断書込、REF、子、--by、汎用の回答 CLI は受け付けない。--dry-run は予定の出力のみ。成功・予定とも specdock.cli/v2 の data.kind=todo、data.result は show と同形で遷移後の todo 全体、derived、ref、repository、path、warnings_detail を返す。成功なら exit 0。通常テキストでも受け取った版の全文と回収時刻を示す。状態不一致・再回収は TODO_ANSWER_STATE、版違いは TODO_ANSWER_STALE（各 exit 3、show へ）、不正な引数は exit 2。既存の未発見・曖昧・不正記録・未対応 schema の診断を維持。
			版は repository のキー（不明なら空）、実カタログ絶対パス、カタログ相対ファイル名、元ファイル bytes の順を NUL 区切りで SHA-256（文字列は UTF-8、小文字64桁）。同じ読取 snapshot から show ID/REF と Dashboard 詳細の直下に revision を付ける（CLI は data.result.revision）。collect の指定時はロック内で一致を必須とする。省略時はその時点の最新版を回収し、担当は必ず返された本文を読み直す。list の古い表示を処理根拠にしない。collect 後の追記が先に成立すれば done は拒否、done が先なら追記は拒否。応答消失時は show で確認し再実行しない。
			collect 成功時は derived.collection_id をテキストにも出す。予定表示の ID は完了に使えない。回答歴のある親への done および cancel に --expect-collection UUID を追加し、当該親の状態が open、未回収なし、最新の回収 ID と一致の全条件を D-05 のロック内で子の一括処理より先に検査。不足・不一致は TODO_ANSWER_STALE（exit 3）、未回収は TODO_ANSWER_STATE を優先。無関係な子の処理では ID は変わらない。回答歴のない親と子は既存構文を保ち、不要な明示指定は拒否。next_step には回収済みの親を裸の done で閉じる案内を出さない。回収後の追記を別担当が再回収しても古い ID での完了・取消は成立しない。担当は反映対象と一緒に ID を保持し、不一致や作業再開時には show で全回収分と実際の反映を照合してから正しい ID を使う。単に最新 ID を取り直して閉じない。
			todo show の JSON と list の data.result.items[] は todo.history と derived を返す。presentation/todo_document.py で show に原文全版・時刻・主体・回収区切りを出し、next_step と parent_closable は未回収なら done を案内しない。テキストは既存の制御文字エスケープ、JSON を含め既存の機密マスクが優先。presentation/envelope.py の todo 共通経路を再利用し変更しない。
			"""
	}
	"D-04": {
		title: "一覧と集計の読み分け"
		satisfies: ["R-05", "R-06", "R-07", "F-05"]
		text: """
			CLI の省略時と --status open は従来の有効 open（回収済みを含む）。--status answered は pending のみ、all は全件。既存のスコープ・タグ・kind・blocking・overdue と積集合。todo_list と todo_aggregate が同じ matches/order を使い、all では answered を先頭群、群内は従来の期限・作成・ID 順。横断は --repository / --all-repositories の既存登録簿・ref・duplicate・unreadable・hidden 表示規則を維持。各正常行の counts にフィルタ前の answered 件数を追加、テキストでも件数と取得コマンド、該当行に回収待ち／回収済みの印。specdock.todo-list/v1 の既存欄を維持。open 集計・上限・Scope の印・blocking は閉じるまで含む。overdue/due_soon は有効 open の既存式を維持し、answered は対象外。summary の既存キーは維持。
			Dashboard の GET 一覧は status=answered も受付。省略の API 意味を変えず、画面は status=all を取得し、既定では有効な延期中と閉状態を除く。closed=1 は全件。横断と個別で repo・tag・kind フィルタ後に「回答済み・回収待ち」「回収済み・対応中」を独立群にし、未回答は従来の期限等で分類。閉じた群を優先。未完了件数、カード、詳細、履歴、Scope の表示にも新状態を反映。回答文は一覧カードに展開しない。
			"""
	}
	"D-05": {
		title: "既存ストアへの保存と失敗の判定"
		satisfies: ["R-03", "R-04", "R-06", "R-07", "R-08", "F-02", "F-03", "F-04"]
		text: """
			A が CLI と HTTP で使える application の保存処理を用意。CLI は open_repository、HTTP は D-06 の確定済みカタログを渡す。catalog_changes（origin=command、操作名だけ）内で形式、対象、親ファイルを再検査。todos/ と月ディレクトリのリンクを辿らず、通常ファイルを1つだけ許可。月・ID と created_at・内部 id の一致、未知 schema、同じ親の .conflict-*、入力版、不正状態を検査。回答・回収と、回答歴のある親への既存書込も衝突時は止める（TODO_CONFLICT_COPY、exit 3）。既存同期と同じローカル排他が前提。端末間の同時書込は排他できず、既存の写しを両方確認し原文を統合して check するまで反映・完了を止める。
			読取・遷移・validate・TodoStore.write_replace(expected=snapshot)・changes.add を同じ排他内で実施。親1ファイルだけを置換し既存の同期用 changeset を残す。公開前の失敗は無変更。置換途中・置換後の changeset 失敗等は確定/不明を区別して CLI partial exit 6（TODO_WRITE_INCOMPLETE）、HTTP では 503 と保存結果の再確認を返す。自動再送しない。成功はローカル保存まで。同期の秘密・サイズ保留や競合は別に canonical status で確認。ログ、URL、エラーに回答を含めない。
			"""
	}
	"D-06": {
		title: "回答専用の入口"
		satisfies: ["R-03", "R-04", "R-08", "F-02", "F-03", "F-04"]
		text: """
			POST /api/v1/r/{host}/{owner}/{name}/todos/{id}/answer のみ追加。既存 _segments と Host 検査（不一致421）に加え、Origin が許可集合内かつ要求の http://Host と完全一致、X-SpecDock-Dashboard: 1、application/json（UTF-8）の全条件を必須にし、欠落・null Origin・重複・別ポートは拒否（保護違反403）。API の CORS を開けない。infra/dashboard_server.py の 64 KiB 上限を保ち、当該経路で曖昧な長さ、Transfer-Encoding、短い読取を拒否。上限超は413。入力は重複キーなしの {text,revision} のみ。text は改行を含む Unicode 文字列で前後を保持し、空白だけ、NUL、不正な Unicode を拒否。revision は D-03。構文・型・余分な欄・クエリ・子 ID は400。本人・時刻・操作種別・パスをクライアントから受けない。
			DashboardSite.lookup の visible を要求（非表示・未知は404）。書込は前回読めた一覧への退避を使わず、登録簿と非表示印を新しく読み、同一キーの唯一の登録、main checkout とその実カタログ・リンク・現在の repository の対応、実験対象外を確かめる。ロック内でも対応と可視性を再確認し変更・重複・不明は拒否。外部入力をパスに結合しない。ローカルの登録簿と OS アカウントを信頼し、同一ユーザーの悪意あるファイル操作には対抗しない。
			200 は GET 詳細と同形の保存版＋revision、no-store。未発見404、版・状態・衝突・曖昧409、読取不能・排他失敗・結果不明503。エラーは既存形式の code と next_steps（HTTP 層の拒否はステータスだけでも画面が復旧案内）。GET/HEAD に書込なし。seen、他の POST の405、静的資産の CORS と shell の CSP を緩めない。
			"""
	}
	"D-07": {
		title: "本人が編集している間の画面"
		satisfies: ["R-03", "R-04", "R-05", "R-08", "R-10", "F-02", "F-03", "F-04"]
		text: """
			views/todos.js と専用 CSS・JS、core/api.js に集約。親の単独詳細（window.top===window.self かつ embed 指定なし）でだけ回答可。埋込・子詳細では親を新しいタブで開く導線、閉・延期中は状態だけ。選択肢・理由の近くに履歴、公開範囲の注意、現在の操作名、textarea と「回答」を置く。pending は最新版を初期値にして訂正、none と collected は空から回答／追記。保存はボタン操作だけ。回答・選択肢・エラーはテキスト。送信中は操作を止め、成功時だけ下書きを消し、状態と時刻を読み上げ可能に表示。
			下書きと読み始めた revision は画面のメモリ内で repository・親 ID・表示世代に結び、永続化しない。5秒の再読込や失敗で入力・フォーカス・選択を失わない。編集中に版が変わったら自動で新しい版へ差し替えず、下書きをコピーできる状態で送信を止める。再取得した履歴と照合し明示的に編集を再開。結果不明でも同じ扱い。遷移で破棄する前に警告し、古い GET/POST の応答を別の画面・次の編集に適用しない。保存後は一覧キャッシュを無効化し再取得、CLI 更新も既存 revision の監視で反映。
			仮置きの幅では詳細を1列にし、長い URL は折返し、図は縮小と拡大、表・コードだけ内部スクロール。入力とボタンが画面内に収まり、キーボードを閉じずにスクロールで到達できる。
			"""
	}
	"D-08": {
		title: "既存の配布資産で本文だけを描く"
		satisfies: ["R-01", "R-02", "R-08", "R-10", "F-01"]
		text: """
			html-explain の contract 3（DS 1.0.0）と共通の SpecDock 派生 DS 1.0.0+specdock.1 の /ds/ds.css、/ds/vendor/marked.umd.js（MIT）、/vendor/plantuml/1.2026.6/（@plantuml/core、MIT、展開約10 MiB）を同じ wheel から再利用。assets/vendor/manifest.json の版・ハッシュ・LICENSE を維持し二重同梱しない。図のある詳細だけで遅延読込。wheel の増分とライセンスを記録。手元の skill への依存、外部 renderer、CDN、Google Fonts は不要。ds.js 丸ごとの実行は全画面の置換・外部フォント・CDN fallback があるため避ける。
			dashboard 専用の本文レンダラーで marked のトークンと DS の囲み構文を読み、同じ CSS クラスの部品を組む。Markdown の段落、改行、強調、見出し、引用、リスト、表、コード、リンク、plantuml/puml（任意の id 付き）と、:::summary、note/tip/warning/danger/success、details、compare、proscons、decision、steps、flow、cards、sources を対象にする。題名・リスト・表・節の書き方と装飾は同梱 DS に合わせる。判断シートは D-11 を参照。文書全体の目次・拡張 JS・対話ウィジェットは持ち込まず、未対応・壊れた囲みは原文を残す。前付けは必須にしない。既存の通常テキスト・改行を保ち、構文に該当する記号は Markdown として扱う。原文もテキストで確認できる。本文なしでも回答可。幅の仮置きは図・表の領域に適用。
			"""
	}
	"D-09": {
		title: "本文と図を未信頼データとして隔離する"
		satisfies: ["R-01", "R-02", "R-08", "F-01", "F-02"]
		text: """
			本文は固定の専用 HTML を返す同一サーバーの iframe（sandbox は allow-scripts allow-popups allow-popups-to-escape-sandbox のみ、allow-same-origin なし）で描く。直接 GET でも CSP sandbox を課し、frame-ancestors は self と既存の許可済み埋込先だけ。opaque origin から読めるのは固定の公開部品のみ。専用スクリプトは固定の classic script を /assets/ から読み込む。親はこの frame の load で一回限りの MessageChannel を渡し本文だけを渡す。親は描画結果の HTML も操作要求も受け取らない。frame 内に回答データや API 呼出しを置かない。
			専用 CSP は default-src、connect-src、object-src、base-uri、form-action、frame-src、img-src を none。script-src の読込先と style-src は検査済み Host から作る固定の自サーバー資産 URL だけ。加えてこの隔離ページの script-src にだけ 'wasm-unsafe-eval' を明記し、viz-global.js が Graphviz の WebAssembly をインスタンス化できるようにする。JavaScript の 'unsafe-eval'、inline script、inline style は許可しない。/ds/ と /vendor/ の既存 CORS で必要な部品を読み、失敗時は外へ取りに行かない。親の API へのアクセスを許可しない。
			raw HTML と未信頼属性は文字扱い。許可したトークンから createElement と textContent で組み立て、クラス・属性を固定し、HTML 文字列やユーザー指定の id/style を挿入しない。リンクは URL として解析して絶対 http(s) かつ資格情報・制御文字なしだけ許可。target=_blank、rel=noopener noreferrer、referrerpolicy=no-referrer。画像・埋込・危険な URL は文字に戻す。既存 links も同じ制約。外部遷移は本人のリンク操作に限る。
			図は @plantuml/core の renderToString。外部参照や前処理命令（include/import 等）を許さず、出力を XML で検査。診断画面・非 SVG・構文失敗を除外し、svg/g/基本図形/path/text/tspan 等と数値・幾何・色・文字の安全な属性だけを SVG 名前空間で再構築。script、イベント、foreignObject、リンク、image、外部参照、CSS の url 等を通さない。元ノードを直接挿入しない。SVG の style はそのまま渡さず、stroke・fill（単色・none）、stroke-width・stroke-dasharray・opacity（範囲検査した数値と数列）等を個別に許可・解析し、安全な SVG presentation 属性に変換する。線・矢印・文字を落とさず、url や未知宣言・CSS 変数・外部参照を捨てる。失敗は図ごとに理由と原文。フレーム自体が失敗しても親側に原文を残す。
			"""
	}
	"D-10": {
		title: "配布と CTO への引継ぎ"
		satisfies: ["R-06", "R-07", "R-09", "F-03", "F-04", "F-05"]
		text: """
			provider の assets/spec_dock/docs/{todo,reference_cli}.md、関連する Dashboard の閲覧専用記載、assets/install_root/.agents/skills/spec-dock/SKILL.md と assets/static-inventory.json を一致させる。実行パッケージ専用の dashboard は静的コピーにしない。変更した配布資産ごとに既存検査と新規・更新 consumer を照合。公開 leaf を足す A（iss-00782）の実装の工程と、後続 D1 の明示した静的更新工程でだけ（A は reference_cli.md・README.md・cli-redesign-guide.html の公開契約・inventory・列挙試験の更新に限る。統括の判断 2026-12-16、iss-00782 の問い）、隔離 consumer 検証後に、同じ候補 wheel の外部 console でその実装 worktree（A または D）を唯一の --target とする installation update を行う。新しい外部 --backup-dir で --dry-run、対象 docs・skill のみの差分と既存変更なしを確認して --yes、バックアップと更新 bytes を照合する。無関係な変更・版ずれ・未知の編集があれば適用前に統括へ戻す。tests/unit/infra/test_issue551_todo_rules.py と tests/cli_runtime/test_issue550_todo_aggregate.py の一致検査を維持する。Phase A や他 checkout・常用環境は更新しない。iss-00767・776・779 後の共通 CSS・JS、HTTP、inventory と競合を再確認。app.css、工程表、版判定、envelope は変更せず、core/api.js は C の回答関数追加だけ。B の静的な隔離ページの配信と C の POST を別ハンドラにする。
			CTO 宛て（coordinate references/questions.md、core-members §3 の6 共通）。登録基準・束の規則を保ち、D-11 の六項目を --body-file、図は plantuml、長い資料はリンク、--reply-to に Dashboard の親詳細を案内。本人限定の到達範囲と公開範囲を確認し秘密禁止。着手時と再開時に todo list --status answered --all-repositories --json、警告と回収済み未完了も確認。対象 checkout と ref を照合して show → collect ID --expect-revision HEX → 実際の受取版を反映 → 子の処理 → done ID --by agent --expect-collection 回収ID --record 原文への参照。回収後に中断したら show から再開し、追記は再回収して ID ごとに反映を確認。結果不明・衝突時は反映を止める。外部 skill は CTO が変更し、本 Epic の合否は引継ぎ内容まで。
			"""
	}
	"D-11": {
		title: "判断シートの著者と読み手の約束"
		satisfies: ["R-11", "R-01", "R-03", "R-09"]
		text: """
			--body-file の例を配布文書と skill に示す。①決めることを一文で、②背景・事実と出典、③各案の費用・危険・可逆性・仕事への影響、④分析と推奨・理由、⑤止まる仕事と進める仕事、⑥期限と回答後の担当・行動。各項目を Markdown 見出しまたは空行を挟んだ番号付きリストで書き、根拠を外部資料だけに置かない。--option、--recommend、--reason、該当する --blocks、--due、--reply-to とそろえる。
			本文と同じ詳細ページに、直後の選択肢、文字と装飾で区別した推奨と理由、回答操作を連続配置する。長い履歴や一般メタデータを間に挟まない。独立タブや開閉必須の隠し領域には分けない。本文や選択肢・推奨が空ならその領域を省き、題と状態を保つ。識別用の新規フィールドや内容の自動判定は不要。iss-00786 の登録検査・警告に依存せず、そちらと共通の todo_record・CUE・配布記述は取込時に照合する。
			"""
	}
}
compatibility: "追加の状態と操作を読めない旧 CLI は回答歴がある記録を検査で拒否し、一覧では警告して除外する。初回答前に全台の CLI・Dashboard を更新し再起動、配布文書の更新は別途確認。既存 v1 の一括移行は行わない。"
risks: ["本人限定の通信環境と信頼できる Dashboard 配布物・Orca 連携設定が前提。認証機能や複数端末の分散ロックはない。", "回答の訂正前の文も同期され得る。誤記を訂正しても過去の版は消えない。"]
