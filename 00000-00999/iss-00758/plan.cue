package spec

goal: "A1 の判定表を実際の Dashboard の HTTP 応答で検証し、B1 に再利用できる人工の観測と読み方を渡す。"
phase_a_base: "687ea9002cc6b61d857fe0b7548c12072b165f8a"
method: "sdd。epic-00750 A2、マージ済み A1、構造の図の範囲試験と既存の HTTP 境界で期待値を確定できる。1つの GET の結合まで同一担当が検証でき、移行や画面変更もないので分割しない。"
steps: {
	"S-01": {title: "一つの観測を工程表の JSON で読めるようにする", realizes: ["R-01","R-02","R-03","R-04","R-05","R-07","F-01"], status: "todo", session: "impl", text: "D-02〜05。T-01〜05 の人工例で presentation の出力を JSON 往復し、各キー・値・順序と通知が一致する。まだ経路を公開しない。", command: "uv run pytest tests/unit/presentation tests/unit/domain -k gantt"}
	"S-02": {title: "既存の受付と失敗条件を保って範囲別 GET を通す", realizes: ["R-05","R-06","R-07","F-01","F-02"], status: "todo", after: ["S-01"], session: "impl", text: "D-01〜04。T-06〜09 を DashboardHttp.handle と実リスナーで検証。失敗時にデータを出さず、既存 API と保存内容が変わらない。", command: "uv run pytest tests/unit/application tests/integration tests/cli_runtime/test_issue529_dashboard_server.py -k dashboard"}
	"S-03": {title: "同版の構造と3範囲の結果を HTTP で照合する", realizes: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","F-01","F-02"], status: "todo", after: ["S-02"], session: "impl", text: "D-01〜05。T-01〜05 を実リスナーにも通し T-10〜12 と結合。範囲・版・リポジトリを切り替え、正常と異常の期待値、入力順の独立性を確認。", command: "uv run pytest tests/unit/application tests/unit/presentation tests/integration -k 'dashboard or gantt'"}
	"S-04": {title: "537件の観測と帯の検算例を画面担当に渡す", realizes: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07"], status: "todo", after: ["S-03"], session: "impl", text: "D-02〜05。T-13〜14 の生成手順と両 API の照合を再現可能にし、全 T と親の指定検査が通り、引き渡し先と読み方が report.md にある。", command: "uv run pytest tests/unit/application tests/unit/presentation tests/integration"}
}
tests: {
	"T-01": {title: "出力の形と交差・合流", verifies: ["R-01","R-02","R-05","R-07"], text: "R-02 の甲乙を同じ根と別の根で作る。D-02・04・05 の全キー集合、型、null と省略、順序、各段、境界、架空の親間の辺なしを確認。全体で完了・取りやめだけでは段は不変。題名の日本語・引用符も復号後に一致。"}
	"T-02": {title: "親の待ちと継承", verifies: ["R-01","R-02","R-04"], text: "R-02 の X,P,Y,Z と子なしの親。別の木の前提を本人・Epic・Initiative が重ねて宣言し、手前から外す。正常な Scope 間の組を dependency_listing(...).effective と ID で照合。本人優先、兄弟への影響、declaredBy の番号、inherited、各階層の入出辺を比較する。"}
	"T-03": {title: "閉じ待ちと開始判定", verifies: ["R-02","R-03","R-06"], text: "本人・祖先・前提を open、completed、not-planned、理由不明の closed に変え、外部の開閉、阻害ありの作業中、子だけ作業中を加える。モデルと evaluate_readiness の全項目、親の直下の4件数と子孫の両端・unplaced を照合。子孫が終了2種の混在、再開、理由不明、親自身の取りやめと完了を R-03 と照合。Z→X→Y で X 完了後に Z だけ再開しても他の阻害のない Y は READY。"}
	"T-04": {title: "前提と完了の説明", verifies: ["R-01","R-04","F-01"], text: "R-04 の菱形と親待ちで direct、indirect、childrenOfPrerequisites と下流を番号で照合。Y が X も直接待つと X は直接に移り説明にも残る。親を選んだときの子の印、孫、循環での本人除外も検査。"}
	"T-05": {title: "原因と独立枝", verifies: ["R-01","R-02","R-03","R-04","F-01"], text: "A↔B、B→C、独立の兄弟 D。A,B,C と完了辺で到達する全祖先と後続は段 null で原因 A,B、D は1。別例で完了辺込みの循環、親欠落・異種・自己依存・祖先子孫間・他リポジトリの不正関係。禁止辺なし、既知の辺と unknown 境界を確認。A1 test_boundary_classification の通常70、種類競合71（external に同番号あり）、未観測72を複数行が参照し、71,72 の異なるコードと原因の伝播、70 の開閉と段への非加算を比較。"}
	"T-06": {title: "URL と受付", verifies: ["R-05","R-06"], text: "実際の query で3値、省略、空、未知、大小違い、空白、重複、空と有効値の両順、無関係のキー、末尾 / を試す。採用 range と選んだ内容、GET のヘッダー、HEAD の空本文、余分な階層404を比較。Host 名・ポート違い421、通常の POST 405 と Allow、未知・非表示404 のコードと手順を確認。拒否時は view と計算を呼ばない。"}
	"T-07": {title: "取得不能と復旧", verifies: ["R-05","F-02"], text: "欠落、未対応版、壊れたファイル（最後の正常モデルあり・なし）、単体で ok かつモデルなしを渡す。503 の本文全体を同条件の summary と比較し、計算0回。unreadable で structure が以前のモデルを表示する例も含める。正常ファイルに替えて200、空 snapshot と全除外なら空3配列。別に view の例外で既存500、他リポジトリは正常。"}
	"T-08": {title: "古さと通知の出所", verifies: ["R-05","R-07","F-01","F-02"], text: "時刻固定で確認から1800秒と1801秒、古い取得に直近の成功 probe と失敗 probe を組み合わせる。200、snapshot と notices が structure と一致し、古い場合に SNAPSHOT_STALE。循環点が全て終了し next が空でも共通通知と一致。761 導入後は同じ全体通知1件、正常新版で0件。導入前も汎用異常通知を保ち独自の全体通知を足さない。"}
	"T-09": {title: "互換性と読み取り専用", verifies: ["R-05","R-07","F-02"], text: "対象 GET 前後で時刻と観測を固定し、structure、summary、revision、Scope 詳細の既存期待値・応答全体を比較。既存の seen 試験も維持。正常・空・失敗でサーバー起動後から終了前までリクエスト単位に state_root（seen 含む）・カタログ・作業場所のファイル一覧と内容を比較。書込入口、外部通信・gh 起動、Orca 読取を検出して失敗させる。成功ごとに view と計算は各1回。"}
	"T-10": {title: "構造の図の実例を突合", verifies: ["R-01","R-03","R-05","R-06"], text: "tests/unit/presentation/test_dashboard_graph_range.py の _next と _parents 相当を使用。既存 JS 試験と同様 Node で同じ structure の layout（nest、focus=null）から nodes と groups[].ids の和を取り、3範囲で GET の Scope ID 集合と照合。next は順に番号 {1,2,4,5,20,21,40,41,60,61}、{90,91,95,98}。前者の有効辺は 2→5 と 61→21（20から継承）だけ。21 の parent は20。根なし・異種の例は対象比較に使い正常な段を仮定しない。"}
	"T-11": {title: "範囲で消えるものと残るもの", verifies: ["R-01","R-02","R-03","R-04","R-06","F-01"], text: "R-06 の鎖と独立枝、入辺0でも blocked の例を all→now→next→all で照合。未詳細と全子が除外された親を empty で区別。unknown の葉も確認。next で終了端・closed の通常 Issue は依存から消え、open の通常 Issue と missing は対象の非 done 待ち手への辺だけ残る。枠の完了辺、範囲外の循環原因と段 null は維持。飛び越しなし。新版で原因を除き段が戻る。"}
	"T-12": {title: "同番号の隔離と順序の独立性", verifies: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","F-01"], text: "2つの登録に同番号で題名、状態、辺、異常の異なる観測を置き、両 API を交互に読む。各応答を同版の structure と D-02 の組、ID、番号、題名、状態、理由で照合。片方を書き替え旧版と区別する。Orca 設定だけ変えても同一条件の本文は不変。正常・異常とも Scope・external と取得時の宣言順を反転し build_snapshot で正規化、各範囲の gantt 全項目と入力不変を照合。ファイル置換で変わり得る revision は各観測内で比較。"}
	"T-13": {title: "数百件の観測での結合", verifies: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07"], text: "下の生成規則を独立に集計し、all で537 Scope・537 focus、本人宣言626本と継承分を別々に検算。全範囲の structure との対応、A1 の各段・状態・診断・関係・全前提との一致、端点解決、順序と重複なし、next の終了端なしを確認。"}
	"T-14": {title: "作業の帯と集計の差", verifies: ["R-02","R-03","R-05","R-07"], text: "D-05 の3点例で API の番号順は1,2,3。1 の集計1〜2、Issue だけで1〜1、◇は3を structure と共に渡す。兄弟で番号と完了順が逆の例と、子なしで作業の帯がなく◇だけの例も渡す。"}
}
verification: """
	tests/support/dashboard.py の node・closed・snapshot、dashboard_site.py の register・write_snapshot、固定時計と仮の state_root を使う。tests/unit/domain/test_gantt.py の入力と手計算の期待を使い、変換関数自身を期待値にしない。tests/unit/presentation と tests/unit/application では JSON の復号後と DashboardHttp.handle を検査する。tests/integration/test_dashboard_gantt.py では tests/cli_runtime/test_issue529_dashboard_server.py に倣い DashboardServer（port=0、外部探索は偽物）を起動し、loopback の実 HTTP で検査し必ず停止。例外注入・呼出回数・厳密な時計の検査は単体でも行う。実データ、個人のカタログ、外部通信は使わない。
	人工例は tests/support/dashboard_gantt.py に置く。例えば3 Initiative × 各18 Epic、各根の16 Epic に9 Issue、残り2 Epic に8 Issue で計537。各根の前半 Epic 群から後半群へ、根をまたぐ場合は前の根から後の根へ、同じ親の Issue 同士は小番号から大番号へ依存の矢印を向ければ循環を避けられる。固定順で重複なく、待つ側の blocked_by で同親 Issue 417、同親 Epic 40、同一 Initiative 別 Epic の Issue 同士156、Issue が Epic を待つ3、逆1、別 Initiative の Issue 同士9を選ぶ。状態を混在させる。全体で親宣言を各子に展開して本人宣言との重なりを除いた分が継承。元の番号や題名は使わない。B1 が同じ観測をサーバーで再現できるよう、生成入口、照合用 structure と3範囲の取得方法、件数・集計差・期待値を report.md に残す。
	実装前に上記判定表を固定。各手順で新しい振る舞いは TDD で Red→最小実装→Green、既存挙動の照合は回帰試験として扱う。指定 T を収集・実行し、必須例の skip なし、手順の command と make lint が exit 0 で完了。手順ごとに status と scope check、対象・結果・終了値・コミットを report.md に記録。進捗更新と仕様変更を区別し、契約に矛盾があれば統括に返す。
	"""
rollback: "B1 が利用中なら画面の入口を先に戻し、次に専用 GET と変換を戻す。A1 と既存の保存データに移行・修復は不要。"
exit: "Phase A は scope check、仕様審査合格と report.md への記録まで。Phase B で全 T と B1 向けの引き渡し、Phase C で最終品質ゲートと PR。CI 合格を統括が確認してマージする。単独では公開しない。757〜759 の結合と B1 の実ブラウザ計測後に統括が1版で公開し、導入には本人の事前承認が要る。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A の仕様作成のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "2026-12-15 に統括が ctx_c36b80e8b84f で指定して起動した値"}
		impl: {task: "Phase B S-01〜04 と結合確認", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "親計画と model-effort/policy.md §2。既存の計算と HTTP の契約を人工例で自動検証できる"}
		gate: {task: "Phase C の最終品質ゲートと PR 作成", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "同方針の実装担当と同じ選択基準で別担当"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "実装と別会社の最終合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終の追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}

// 関門
gates: {
	checkpoints: "全手順なし。専用 GET の追加だけで既存契約の破壊や不可逆な移行がない。"
	scope: "phase_a_base から S-04 完了候補までの全差分。仕様・最終とも review-run で主審と追加を同一対象で並行実行。主審の合格、未審査範囲なし、追加の全 P0/P1 の修正又は証拠付き反論が必要。最終は同じ clean SHA で全テスト exit 0。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	records: "正本 report.md に自動保存。Git の記録専用変更なし。"
	second_opinion: "review-run"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_c36b80e8b84f）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。当リポジトリの AGENTS.md と今回の明示指定を一般の owner 規則に優先。同一候補の最終品質ゲートと PR の CI の合格を確認した統括だけがマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
