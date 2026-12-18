package spec

current: "dashboard_http が admission と answer_input を通し dashboard_answer.publish が対象を再検査する。todo_commands.save_answer が catalog_changes 内で版を照合し、成功時は todo_view を返す。"
design: {
	"D-01": {title: "保存した要求だけが通知を所有する", satisfies: ["R-01", "R-03", "F-01"], text: """
		既存の POST /api/v1/r/{host}/{owner}/{repo}/todos/{id}/answer と入力 text,revision、認可、キャッシュ無効化、エラー変換を維持。publish の succeeded かつ FamilyData の分岐末尾だけで result のコピーに notification を足す。失敗や TODO_WRITE_INCOMPLETE では試みない。save_answer や共通 _publish に送信を置かない。
		排他の外で、保存結果の repository、todo.id、todo.reply_to、保存後 revision を固定し同期で1度だけ通知する。再読して他版の宛先を使わない。重複防止の根拠は排他内の旧版比較と履歴追加による revision 更新。新しい版での明示保存は同文でも別の判断。並行する別版の通知順は保証せず最新詳細を参照させる。単一 catalog の成功要求単位で、複数 clone 間の配達一意性は保証しない。
		送信前の停止なら未送信、直後の停止なら不明。起動時や GET から再実行しない。通知は回収・完了を変更しない。agents#60 の巡回は通知結果に関係なく answered を拾う。
		"""}
	"D-02": {title: "固定引数でローカルの Orca に渡す", satisfies: ["R-02", "R-03", "F-01"], text: """
		D-04 の送信元検査を先に通してから、domain で宛先の未設定（欠落、null、空文字）を no_target とする。その他は文字列の ASCII fullmatch、空白除去なし。orca_session_id: に続く大小16進の8-4-4-4-12桁（ハイフン区切り）、または bot:[A-Za-z0-9][A-Za-z0-9_.-]{0,63} のみ原形で許可。存在確認は CLI に任せる。空白、改行、群、run、dispatch、term、他の名前は unsupported。登録時の自由な reply_to は変更しない。
		2026-12-19 orca orchestration send --help で status は起こさず bot には明示 type が必要と確認。infra は次の argv を1回だけ実行する。山括弧は各値を1引数内に展開する位置。
		["orca","orchestration","send","--environment","local","--from","<sender>","--to","<reply_to>","--type","handoff","--subject","SpecDock に回答があります","--body","<repository> <id> の最新の回答を確認してください。 <url>"]
		URL は dashboard_http の admission 済み Origin（origins() の完全一致）と core/route.js の /r/<host>/<owner>/<repo>/todos/<id> を連結。各要素は保存結果の正規キーと親 ID から URL 符号化。要求の自由なパスや転送ヘッダーを使わない。設定した送信元の期限切れや拒否でも --from を省いて再試行しない。
		macOS/Linux 共通。サービスの信頼された絶対 PATH 要素だけで実行ファイルを解決し、checkout を作業ディレクトリにせず、shell 無効、入出力と標準エラーは DEVNULL。新規セッションで起動し、起動後2秒で timeout、子プロセス群を停止し直接の子を回収。CLI の終了0は accepted、非0は rejected、未発見 missing、権限等は launch_error。例外、出力、環境、回答をログや結果に転記しない。起動・ファイルシステム自体の遅延はタイマー外。
		"""}
	"D-03": {title: "版ごとのローカル記録と表示", satisfies: ["R-03", "R-04", "F-02"], text: """
		DashboardSite.state_root/answer-notifications/<revision>.json を infra が所有。todo_revision は repository・catalog・相対パス・全内容を含む SHA-256。小文字16進64桁のみをパスに使用。ユーザー専用ディレクトリと通常ファイル（0700/0600）、リンクを辿らず同じディレクトリ内で一時作成し原子的に置換。内容は revision、status、at（UTC 秒 Z）のみ。旧版もローカルに残し、自動削除・共有はしない。
		application は通知処理の通常例外を unknown に変換し、対象外も含め記録を試す。記録例外は独立に捕捉。POST のトップレベル notification は {status, recorded: bool}。詳細 GET では既存の可視性検査後に同じ版の記録を読む。正しい版・列挙値・時刻の記録なら true、欠落・不正・読取不能なら unknown,false。詳細キャッシュの外で付ける。CLI、既存の一覧、todo JSON、履歴、revision 計算は不変。
		views/todos/answer.js の confirmed と通信不明時の照合を維持。親詳細の derived.answer_state が pending の場合だけ（回収後は通知欄と回収待ち案内を消す）に role=status の通知欄を設け、POST 成功時は保存表示と併記。sender_not_configured は「未送信（送信元未設定）」、sender_invalid は「未送信（送信元設定を確認）」、accepted は「Orca が通知を受け付けました」、no_target は「宛先なし」、unsupported は「宛先が対象外」、missing は「Orca なし」、launch_error は「起動失敗」、rejected は「送信失敗」、timeout は「時間切れ・送達不明」、unknown やフィールド欠落は「通知結果不明」。recorded=false の保存直後は「記録できませんでした」も表示。GET ではその版だけを表示。回収状態は従来の derived だけで描く。未受理時は「担当は回収待ち一覧から確認できます」と添える。
		"""}
	"D-04": {title: "利用者ごとに専用送信元を管理する", satisfies: ["R-05", "R-02", "R-04"], text: """
		新規 spec-dock dashboard sender --set HANDLE または --clear を排他で1つ指定する。dashboard の既存共通オプションと JSON envelope に従う。設定は全登録先に共通。runtime/cli と commands から application を介して infra の resolve_state_root() 配下 dashboard/orca-sender.json を操作する。絶対 XDG_STATE_HOME があればその下の spec-dock、通常は ~/.local/state/spec-dock。常駐と同じ利用者・state_root で操作する。
		本人が送信を許可した専用の orca_session_id: と D-02 と同じ UUID 形式の組、または term_[A-Za-z0-9_-]{1,128} の ASCII 完全一致のみ。前後空白も拒否。所有・稼働確認は設定者の責任。--set は単一キー {"sender":"HANDLE"} の UTF-8 JSON を D-03 と同じ保護で置換。--clear はそのファイルだけ削除し、欠落も成功。成功は終了0で configured=true/false と絶対パスを表示（--json では data.result に configured と path）。--dry-run は予定値だけを示す。引数不正は2、I/O 障害は非0で成功扱いしない。設定値は出力しない。
		保存成功ごとに DashboardSite.state_root の同じ相対パスを一度読み直す。欠落は sender_not_configured。リンク・所有者違い・過剰な権限・読み取り失敗・重複キー・形式不正は sender_invalid。どちらも宛先に優先し、Orca を探さず D-03 で記録・表示する。設定変更は次の読取から有効。要求、todo、現在の端末や環境変数から送信元を補わない。--from なしの経路を設けない。実機での設定と疎通確認は統括の後続運用。
		"""}
}
compatibility: "0.9.19 の保存と回収の形式を保つ。Orca と通知記録に依存せず利用できる。"
