package spec

current: """
	基点 edf8ac841 の runtime/application/canonical_dependency_write.py は両端と宣言元の前提を再読し、domain/canonical_structure.py の dependency_violations が追加前後の (number, code) 差を見る。canonical_scope_change.move_scope は親の種類・階層・開閉を確認するが、SetParent 後の依存は判定せずに書く。
	infra/github_structure.py の blockedBy（不足時は list_blocked_by）を build_snapshot で検査し、infra/github_snapshot.py の commit_refresh で保存する。workspace sync の不完全判定は worktree の指摘、canonical sync の失敗判定はカタログの結果に限られる。Dashboard は structure に anomalies と汎用警告を渡す。
	"""
design: {
	"D-01": {
		title: "検査と診断が同じ待ち関係を使う"
		satisfies: ["R-01","R-02","R-03","R-04","R-05","F-01"]
		text: """
			src/spec_dock/runtime/domain/canonical_structure.py の _structure_anomalies と _cycle_members の入力構築・強連結成分の計算を純粋関数として共有する。種類が確定し、必須親から根まで正しい Scope だけを頂点とする。親は parent から引く。従来と同じく外部・未観測・親鎖不正を通る辺は作らず、自己・祖先・子孫への直接宣言は (宣言者,対象) ごとの DEPENDENCY_INVALID として除く。他の異常を消さない。
			dependency_vnext.dependency_listing と同じく本人から祖先へ近い順に前提ごとに一つ宣言元を採る。待つ側→前提を dependency、親→直下の子を child とする。工程表の時間順の矢印とは逆向き。両種の和で強連結成分を求め、複数点の成分（一般には自己ループも。禁止宣言は入力外）だけを採る。全閉路の列挙、兄弟への縮約、段や readiness からの推定をしない。成分と到達は訪問済みを持つ反復探索とし、全取得・候補検査で再帰上限に依存する旧 validate_dependency_graph の先行呼出しを残さない。既存の直接呼出し用の検査契約は維持する。
			従来の番号ごとの StructureAnomaly、整列、保存形式は保つ。ドメインは番号・辺・成分だけを返す。application で CLI 用には同一の最終 snapshot の issues と要素異常から上記関数で成分を復元し、文字列の解析や保存項目追加をしない。成分ごとに Diagnostic(code=DEPENDENCY_CYCLE, message=待ちの向きと構成番号, details={repository,fetched_at,stale,members,edges})。repository は既存キー、時刻は snapshot.fetched_at、stale は採用観測の真偽。members は整数番号の昇順、edges は成分内部の全辺 {from,to,kind,declared_by}。from が待つ側、to が待たれる側、kind は dependency または child、declared_by は直接の宣言者番号（継承でも実際の宣言者、child は null）。宣言者→to が調べる blocked-by。辺は (from,to,kind) で重複なく昇順、成分は最小番号順。リポジトリをまたいで混ぜない。
			"""
	}
	"D-02": {
		title: "追加は宣言単位、移動は待ち関係の差で検査する"
		satisfies: ["R-02","R-03","F-01","F-02"]
		text: """
			application/canonical_dependency_write.mutate_dependency の add と canonical_scope_change.move_scope は open_write_session(link=False, refresh=True) で変更検査の応答が不変でも全構造を取り直す。実行と予行共通。remove は従来のまま。既存の実験・offline・期待値・種類・親・選択の制約を保ち、add の両端と元の blocked-by、move の対象・新親と両者の親を従来どおり再読。判定に使う再読の反映が skipped または snapshot なしで欠けたときも変更前に PRECONDITION_FAILED で停止（WriteSession.reflect の再読時に検出し、書込後の反映失敗とは分ける）。全取得失敗は既存取得エラーを維持。追加の通信費は変更判断1回あたり構造の全ページ取得1回分までで、頂点ごとの新たな照会はしない。
			再読後の session.scopes.snapshot を B とする。既存の宣言または同じ親なら新しい検査を省き現行の実行 unchanged・予行 planned を保つ。変更時は apply_changes で AddBlockedBy または SetParent をメモリ上で一度適用して A を作る。候補を store に書かない。add は両端、move は移動先と移動部分木の変更後の親鎖が D-01 の対象であることを要求し、不成立は PRECONDITION_FAILED。旧親の欠落を直す移動は可能。無関係な不正だけでは拒まない。
			両操作とも A で新しく禁止になった直接宣言の対があれば DEPENDENCY_INVALID（add 自身の禁止も含む）。次に A の循環成分の内部に B に無かった (from,to,kind) が一本でもあれば DEPENDENCY_CYCLE。新しい一周には必ず新しい辺が含まれる。移動は旧親の辺と旧継承を除いた最終形を比較し、変わらない循環、宣言元の交代だけ、循環を消すだけでは止めない。親子変更が禁止宣言を有効に戻す場合も全点で比較する。
			add にはさらに B の全循環点から、順方向だけで到達する集合と逆方向だけで到達する集合の和（起点込み）を使う。追加先の前提、宣言者、正しい親鎖でその宣言者に属する全子孫のいずれかが和に入れば拒む。子孫に同じ前提が既にあっても対象。合流点で反転しない。既存循環のどれに触れたかは該当成分からの上記到達で求める。
			判定は planned/can_apply を返す前かつ session.write 前。拒否は既存の ValueError 変換で R-02、message に操作と番号対、該当コード、禁止対または成分番号と少なくとも一つの内部辺（種別と宣言者付き）、既存循環への接触なら接触番号を含める。読取に伴う snapshot 更新は許す。成功時の書き込み、失敗時の効果記録、移動後のリンク更新は従来のまま。GitHub の関係を取り込むだけの import は同期診断に委ねる。
			"""
	}
	"D-03": {
		title: "worktree 観測を残して workspace sync を部分結果にする"
		satisfies: ["R-04","F-03"]
		text: """
			application/canonical_workspace.sync_workspace で resolve_source と load_canonical_scopes を維持する。既定は display、--source github は強制取得、--offline は通信せず保存済みだけ。新規取得は現行の merge_refresh と commit_refresh の結果を使う。観測不能、両オプション併用、期待値不一致など結果を組めない失敗は従来優先。古い観測に退避できたら fresh.stale と警告を残す。
			全行観測後、既存 row_findings の平坦化の末尾に D-01 の診断を一度ずつ加える。個々の worktrees[].findings に複写しない。全体の findings があれば complete と全 counts[].complete は false、partial / 7。行の問題もあれば従来の SYNC_INCOMPLETE を優先し、循環だけなら error.code=DEPENDENCY_CYCLE。data.snapshot、scopes、worktrees、counts、warnings と通常出力の _sync_text（finding と details）、stderr のエラーを維持。findings がなければ succeeded / 0。全件 validate の代行、派生ファイルの保存、選択修復はしない。
			"""
	}
	"D-04": {
		title: "canonical sync の工程7でリポジトリごとの診断を集める"
		satisfies: ["R-05","F-03"]
		text: """
			application/canonical_sync.run_cycle のカタログ処理・終了要求と refresh_structures の重複除去を維持。工程7で ensure_fresh(repository, "cycle", ...) が返す最終 snapshot（変更なし、PR 更新後、probe 失敗時の保存済みを含む）を検査。取得例外で結果が返らない場合も、そのリポジトリを特定済みなら同じ state_root の SnapshotStore から読める保存済みだけを試し、失敗時は既存の probe=failed を維持して次へ進む。退避時 stale=true。観測なしから循環を推定しない。既存の probe、refreshed、dashboards_written、保存済みデータ、PR 観測を変更せず、追加の通信なし。
			RepositoryResult と to_json で循環がある場合だけ data.repositories[] の該当行に findings として D-01 の配列を追加。cycle_operation_result では従来の paused/error があれば error・recovery、効果あり partial / 6、なし failed / 3 を保持。なければ循環ありは effects の有無を問わず診断の partial / 7（OperationResult が許容）、error.code=DEPENDENCY_CYCLE、復旧案内は該当リポジトリで workspace sync --source github と workspace validate。循環なしの出力形・成功/失敗は変えない。presentation/envelope.render_text に CanonicalCycleData の該当行の finding と details を追加し、主エラーだけで他のリポジトリや辺を隠さない。既存のエスケープ・秘匿処理を使う。
			--registered の単発起動（定期起動も同様）は終了値を返す。常駐の run_cycle_once は結果を捨てる前に循環のあるリポジトリごとに append_log で日時、error、DEPENDENCY_CYCLE、リポジトリ、古さ、成分数、先頭成分の辺1本と宣言元を1行で記録。題名・本文は入れない。ログの I/O・ロック失敗は既存同様に隔離し、次回実行・停止要求・runner 起動判定を変えない。カタログの last_cycle や paused は保存の成否だけを表す。work finish 等の保存確認を循環で失敗させない。
			"""
	}
	"D-05": {
		title: "structure の既存の通知欄を両画面で共有する"
		satisfies: ["R-01","R-06","F-04"]
		text: """
			domain/dashboard_model.build_model が保持する snapshot.anomalies を使う。presentation/dashboard_api.notices で model があり DEPENDENCY_CYCLE の番号があれば、既存の STRUCTURE_ANOMALIES の直前に _notice を1件追加。specdock.dashboard/v1 の structure の repository、revision、snapshot と同じ観測。notices[] の code=DEPENDENCY_CYCLE、level=error、text は『依存が循環しています（対象 N 件、#4、#5）。』の形で重複なしの総数と昇順の先頭3番号まで（残れば「ほか」）、next_steps は ["spec-dock workspace sync --source github","spec-dock workspace validate"]。完全な番号集合は同じ structure.anomalies[] の code が DEPENDENCY_CYCLE の number を重複なく昇順にしたもの。メッセージの解析、追加 GET や新しい永続化は不要。
			src/spec_dock/assets/dashboard/app.js → core/topbar.js の renderNotices と app.css の error 表示を共用する。通知は画面共通で、同じ structure を読む他の単一リポジトリのタブにも出る。既存のエスケープを保ち、行選択や範囲には結び付けない。グラフの見かけの交差、child_stages.cyclic や stage=null を全体の異常に数えない。モデルなしは既存の取得状態だけ。最後のモデルを表示中はその通知と古さ・読取失敗の既存通知を共に表示。新しい正常版で古いエラーを除去。別リポジトリの応答を混ぜない。
			iss-00759 は同一 repository・revision の structure の通知を共通欄で一度だけ表示し、gantt の範囲別 nodes から作り直さない。版が違う間は組み合わせず同期待ちとし、整合後に更新する。全循環点が範囲外、空、復旧、別リポジトリの人工例と期待通知を本件の試験と report.md に残して渡す。工程表での実ブラウザ確認は後続の受入。
			"""
	}
	"D-06": {
		title: "利用者に終了値と調べ方を伝える"
		satisfies: ["R-02","R-03","R-04","R-05","R-06","F-03"]
		text: "runtime/cli/catalog.py の該当4コマンドの help と src/spec_dock/assets/spec_dock/docs/reference_cli.md に、拒否条件、観測の更新、終了7と優先順位、保存の成否の読み分け、通知から宣言元を調べて解消後に再取得する手順を反映。配布資料の旧ハッシュを既知として static-inventory.json を更新し、新規・更新の隔離 consumer を検証する。実際の dogfood は差を確認して報告し、導入手順の承認なしに更新しない。"
	}
}
compatibility: "既存 v2 の診断と部分結果を利用。構造 snapshot と選択・カタログの形式は維持。循環時に成功を前提にする利用者は終了7でも data と effects を読む。"
risks: ["全取得後の競合は防げない。同期で検知して人が修復する。", "常駐処理と単発の終了を区別する。単発の定期ジョブでは終了7が監視に現れる。"]
