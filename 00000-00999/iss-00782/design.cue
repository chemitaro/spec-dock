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
