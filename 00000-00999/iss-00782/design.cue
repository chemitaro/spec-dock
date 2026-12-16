package spec

goals: ["訂正を失わず、担当が受け取った内容とその後の追記を識別できる。回答経路を開く前に、記録と CLI だけで全遷移を検証できる。"]
current: """
	215e5cb7a の src/spec_dock/runtime では domain/todo_record.py の状態と操作が列挙で、transition は子を親より先に処理する。application/todo_commands.py の _write が catalog_changes の中で build と書込を行い、終了時に changeset を書く。todo_list.load_record は元 bytes を持つ。todo_aggregate.collect は横断読取専用。表示は presentation/todo_document.py、共通出力は envelope.py。
	"""
target: "回答の原本は親 JSON の history 一つ。全体の版は読んだ記録を守り、回収 ID は反映した回答を守る。単一の本文欄では訂正が消え、時刻だけでは同秒の変更を区別できず、open だけの照合では別担当による再回収を見逃す。"
design: {
	"D-01": {
		title: "履歴から回答状態を復元する"
		satisfies: ["R-03","R-04","R-07","F-05"]
		text: """
			specdock.todo/v1 の親だけに answered を加え、子の状態と CLOSED は維持。history の新操作はすべて role=null、target=null、fields=[]、at は保存側 UTC 秒（実在する YYYY-MM-DDTHH:MM:SSZ）。answered (A) と answer_edited (E) は by=human、note に入力文字列を正規化も trim もせず保存。両者に collection_id は置かない。answer_collected (C) は by=agent、note=null、collection_id に処理側が発行した小文字標準 UUIDv4（8-4-4-4-12 桁、版4、variant 8/9/a/b）。過去の C と同じ ID を許さない。旧操作の note や拡張欄は解釈しない。
			todo_record.validate と src/spec_dock/cue/todo/v1/todo.cue の #Records で同一の規則を検査。新操作だけの列は ^(AE*C)*(AE*)?$、末尾が A/E と status=answered は同値。この場合 resolution=snooze_until=null。回収歴あり・未回収なしは open/done/cancelled のみで延期なし、閉じたときは従来の resolution 規則を守る。履歴なしの旧記録には既存規則を適用。CUE は操作列を strings.Join で連結し、回収 ID 列に list.UniqueItems。各操作の必須欄・型と値を検査し開いた構造を維持する。回答は空または空白だけ（Python str.isspace と同じ集合を CUE に明記。全角空白・NBSP・U+001C〜1F を含む）と NUL を拒否。単独サロゲート等の不正な Unicode は UTF-8 厳格変換で入力・読取時に拒否し、CUE に壊れた文字列を渡さない。
			domain の共通計算を todo_model.derived から利用する。answer_state は新操作なし none、未回収 pending、ほか collected。answer_index は履歴全体で最後の A/E の0始まり位置、collection_id は最後の C の ID。各々存在しなければ null。追記 pending 中も直前の ID が残るので状態を必ず先に見る。閉じても保持し表示は閉状態優先。配列順のみを使い、現在値をファイルに複写しない。
			"""
	}
	"D-02": {
		title: "親と子のすべての変更経路で回収を守る"
		satisfies: ["R-03","R-04","R-05","R-06","F-03"]
		text: """
			todo_record.transition で既存の子分岐・一括処理・変更なし判定より先に親の制約を適用する。回答操作は親限定。ロック下の now で effective_status=open（期限の来た snoozed を含む）なら none から初回答、collected から追記で A、answered なら訂正 E。どれも answered にする。回収は answered だけに C を加え open に戻す。いずれも updated_at=at、resolution=snooze_until=null、他の履歴・子・期限・未知欄は保持。時刻や本文の一致でイベントを間引かない。
			pending は E と C のみ。親の update・done・cancel・snooze・reopen、add --parent、子指定の全変更も拒否する。collected では snooze を拒否し、親の update で title/body/kind/options/recommendation の値を変えない（body-file も同じ）。別件は新規登録。その他の編集・子の処理は従来どおり。閉状態では回答不可。reopen は解決記録を履歴に移す既存処理を保ち、回収済みなら追記から再開する。
			親 done/cancel には --expect-collection UUID を追加。引数形式を検査後、pending は ID の有無・一致より先に TODO_ANSWER_STATE。collected は未完了の open に限り、最新 C の ID が必須。不足・不一致は TODO_ANSWER_STALE。done はさらに --by agent 必須（省略・human は TODO_INVALID、exit 2）。--record は原文への参照を残す運用上の必須であり、構文上は従来どおり。--choice は明示値だけを既存の選択肢と照合する。cancel は従来の主体と --reason 必須を維持。検査後にだけ TODO_SUBTASKS_OPEN または --include-subtasks の処理へ進む。直接の子と回答歴なしの親には回収 ID を指定できない（exit 2）。未回答の従来遷移・閉状態の二重完了拒否を維持。回収後の子の変更では ID を更新しない。
			"""
	}
	"D-03": {
		title: "同じスナップショットを示し、排他中に版と対象を確かめる"
		satisfies: ["R-03","R-04","R-05","R-06","R-07","F-03","F-04"]
		text: """
			application に CLI と後続 C が使う読取版の計算と、親1件の保存処理を置く。revision は repository.key（不明は空）、実カタログ絶対パス、store.relative(path)、FileSnapshot.payload の4要素をこの順に NUL 1 byte で連結（末尾区切りなし、最初の3つは UTF-8）した SHA-256 小文字64桁。show_from_store と C の詳細は表示内容と同じ snapshot を使う。書込成功時はその回に公開した infra.todo_store.encode の bytes と record から版を返し、ロック解除後の再読値と混ぜない。
			CLI は open_repository で linked checkout を確定する。C に渡す回答入口の入力は確定した実カタログ・repository・親 ID・text・必須 revision・排他内で対象を再確認する関数。C が可視性・登録・実験除外等の検査を供給し、失敗なら書かない。主体・時刻・A/E は保存側で決める。戻りは保存した親、相対パス、版と派生値を組み立てられる情報。失敗は入力、未発見、版・状態・競合、読取・排他、公開結果別に識別可能にする。HTTP の受付、個人認証、ブラウザ制御を A に持ち込まない。
			既存 _write の排他・公開を共通化し二重ロックを避ける。catalog_changes(origin=command、command は操作名だけ) 内で形式・対象の対応を再確認し、同じ store を使う。todos と月の symlink は追わない。settings 読取や scan の前にも root を検査し、月をリンク越しに探索せず、探索の完全性が分からなければ書かない。親 ID で全月を調べ一意の通常ファイルだけを read_regular_file で読み、名前と内部 id、月と created_at、schema、validate を照合。回答・回収・回答歴のある親への全変更（子経由含む）では同じ親の t-xxxx.conflict-* があれば TODO_CONFLICT_COPY で停止。別の親の写しは対象外。読取では写しを回答として扱わず警告する。
			渡された revision をその場で比較し、遷移と validate の後だけ TodoStore.write_replace(expected=読取 snapshot) で置換、changes.add に親の相対パス1件を渡す。dry-run でも同じ検査と遷移を行い、置換と add は行わない。一つの PC で同じロックを使う更新が対象。別 PC や悪意ある OS 利用者を排他できるとはしない。
			"""
	}
	"D-04": {
		title: "拒否・結果不明と再開を区別する"
		satisfies: ["R-05","R-06","R-07","F-03","F-04","F-05"]
		text: """
			不正引数は exit 2。未発見・重複・壊れた記録・未知 schema は TODO_NOT_FOUND / TODO_ID_AMBIGUOUS / TODO_RECORD_INVALID / TODO_SCHEMA_UNSUPPORTED を維持。配置不一致は TODO_RECORD_MISPLACED。新遷移違反・再回収は TODO_ANSWER_STATE、版不一致は TODO_ANSWER_STALE（指定版が違えば回収可否より前に判定）。以上の対象・競合エラーは exit 3、再読または check を案内。排他・形式は既存の診断。公開前に他者の置換を検知した場合は上書きせず再読を促す。
			公開前の失敗は効果なし。FilePublicationIncomplete は confirmed なら対象を changes.add に残し effect=succeeded、不明なら unknown。置換確認後に catalog_changes の終了処理で changeset が書けない場合も対象の置換は succeeded として保持し、同期記録の失敗と分ける。いずれも CLI partial、exit 6、TODO_WRITE_INCOMPLETE。成功はローカル処理の完了まで。C は結果不明等を503へ写す。本文をログ、URL、例外、診断に含めず、todo check の CUE エラーに値が引用される場合もファイル・欄と定型の理由だけにする。
			応答を失ったら自動再送しない。show、check、canonical status で先行する操作と衝突・同期保留を確認。写しは双方の文と回収の関係を確認して統合し、検査が通るまで反映・完了を止める。再開時は pending と open の collected を両方読み、各回収までの最終本文・回収 ID と実際の反映先を突合。新しい ID を取得しただけで閉じない。反映の事実を CLI が自動判定する機能はない。
			"""
	}
	"D-05": {
		title: "CLI で受取版を示す"
		satisfies: ["R-04","R-05","R-06","R-07","F-03","F-04"]
		text: """
			cli/catalog.py の leaf・引数・help・補完・MUTATING_LEAF_PATHS と commands/canonical_dispatch.py の CANONICAL_HANDLERS に todo collect ID [--expect-revision HEX] と共通引数を登録。既存の書込経路（VERSION_POLICY の change、実験 checkout の拒否等）を通す。独立読取の todo_aggregate.collect と別の handler。親 ID 限定、agent 固定。REF、子、--by、--role、横断指定、誤形式の版と回収 ID は拒否。回答 CLI は設けない。
			show ID/REF と collect の JSON は specdock.cli/v2、data.kind=todo、data.result に todo 全体・derived・ref・repository・path・warnings_detail・revision。collect は指定版がなければ排他下の最新を回収。成功は succeeded、予定は planned、どちらも exit 0 で遷移後の内容（予定の版と UUID は未保存で完了に使えない）。通常表示も両者を区別し、回答・訂正の全文、位置・UTC 秒・主体、回収の境界と ID、版を出す。受取本文は最後の C 直前の A/E の note。既存 envelope の制御文字エスケープ・機密マスクを通す。マスクされた値を原文と決めつけない。
			pending は parent_closable=false、他は従来の子の残数判定を維持。todo_list・todo_commands の next_step、上限超過・子未完の案内と todo_document の text を揃え、pending は回収へ、collected は反映照合と最新 ID 付き完了へ導く。回答歴のある親を裸の done へ誘導しない。
			"""
	}
	"D-06": {
		title: "一覧の対象と未完了の集計を分ける"
		satisfies: ["R-05","R-06","R-07","F-05"]
		text: """
			単独 todo_list と横断 todo_aggregate の filters・matches・order を共用。省略と open は有効 open（回収済みと延期明けを含む）、answered は pending のみ、all は全件で pending 群を最初に置く。群内は due・created_at・id 昇順。同順位は入力順を維持し他の群の順を変えない。scope・tag・kind・blocking・overdue は積集合。overdue と due_soon は有効 open だけ。未完了の tally.open、blocking、count_limits、scope_marks は answered を閉じるまで含む。summary のキーを変更しない。
			specdock.todo-list/v1 の data.result.repositories の各正常行で絞込前の counts.answered を加え、text にも件数、todo list --status answered（横断条件も示す）と該当項目の回収待ち・回収済みの印を出す。items[] は従来の repository、ref、path、todo、derived を保ち、todo.history[derived.answer_index].note が最新本文。repository 不明は repository/ref=null を保ち、対象 checkout で確認する。
			--repository は反復可で横断を含意。hidden も CLI では印付きで含む。登録の重複は既存順の先頭だけを選び、他は duplicate、読めない先は unreadable（ともに counts=null）。未登録は警告、登録簿全体の破損は TODO_REGISTRY_UNREADABLE。壊れた記録は警告して除外し正常行を残す。show REF は従来の選択規則を保つ。担当は対象 checkout の repository と ref、版を照合してから操作する。
			"""
	}
	"D-07": {
		title: "旧版と公開コマンド一覧を照合する"
		satisfies: ["R-06","R-07","F-05"]
		text: """
			旧 CLI は新状態または新操作を拒否する。回収後や完了後も履歴で拒否し、list は警告して除外。旧版で書き戻さない。新 CLI の todo check は既存の検査に D-01 を加え、不正は TODO_CHECK_FAILED exit 7。cue がなければ TODO_CUE_SKIPPED と Python 判定を維持し、両方の一致は実際の cue vet で確認する。
			統括改訂 Epic D-10 により A3 で src/spec_dock/assets/spec_dock/docs/ の reference_cli.md（新 leaf、状態、引数、出力、診断と復旧）、README.md、cli-redesign-guide.html の一覧・件数を更新する。既存番号を保ち末尾に1件追加。assets/static-inventory.json の該当 sha256 を更新し旧値を known_old_sha256 に残す。対応する検査の固定件数は基点の84から85、変更経路41から42へ。取込で母数が変われば直前の全件に1件加える。列挙・一致検査を緩めない。
			iss-00786 の decide 登録条件・警告を追加しない。先に入れば todo_record・todo_check・CUE と既存 fixture の双方の条件を保つ。iss-00767・776・779 と合流時は inventory と公開契約を再照合し、版判定、envelope、工程表、HTTP、共通 CSS・JS は変更しない。静的更新は計画の対象限定手順に従う。
			"""
	}
}
compatibility: "既存の記録と JSON のキーを保ち、一括変換しない。初回答前に全端末を更新し Dashboard を再起動する。0.9.18 に入れず、A で版を上げない。"
risks: ["別端末の同時書込は既存の衝突対応が必要。訂正しても古い文は同期履歴に残り得る。", "回収 ID は受取版の識別子であり、認証や作業完了の証明には使えない。"]
