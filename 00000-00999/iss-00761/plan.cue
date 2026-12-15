package spec

goal: "コマンド・同期・構造の図で同じ循環を特定し、工程表の表示側に範囲に依存しない診断を渡す。"
phase_a_base: "edf8ac8412d3e30bfc2c23a924c29ee4331d843c"
method: "sdd。手順内は TDD。辺の向きと循環の判定を先に固定し、書き込み前の拒否、同期の部分結果、画面の順に同じ人工例で検証する。"
steps: {
	"S-01": {title: "待ち関係と成分を検査・診断で共有する", realizes: ["R-01","F-01"], status: "todo", session: "impl", text: "D-01。T-01〜02 で既存の異常と新しい成分・辺を照合。", command: "uv run pytest tests/unit/domain -k 'canonical_structure or dependency'"}
	"S-02": {title: "追加と移動を GitHub 変更前に検査する", realizes: ["R-02","R-03","F-01","F-02"], status: "todo", after: ["S-01"], session: "impl", text: "D-02。T-03〜06 で拒否と許可の両方、予行と実行を通す。", command: "uv run pytest tests/unit/domain tests/cli_runtime -k 'canonical_structure or dependency or scope_change or every_command'"}
	"S-03": {title: "workspace sync の観測に全体診断を加える", realizes: ["R-01","R-04","F-03"], status: "todo", after: ["S-02"], session: "impl", text: "D-03。T-07〜08 で取得・保存・表示と開始の整合を確認。", command: "uv run pytest tests/cli_runtime tests/unit/infra -k 'sync or validate or start or github_snapshot'"}
	"S-04": {title: "canonical sync で保存と循環の結果を分ける", realizes: ["R-05","F-03"], status: "todo", after: ["S-03"], session: "impl", text: "D-04。T-09〜11 で単発、登録全件、常駐と失敗の組み合わせを照合。", command: "uv run pytest tests/cli_runtime tests/unit -k 'sync or scheduler or github_snapshot'"}
	"S-05": {title: "構造の図に全体のエラーを表示する", realizes: ["R-06","F-04"], status: "todo", after: ["S-04"], session: "impl", text: "D-05。T-12〜13。既存の通知欄を使い、HTTP と DOM で照合。759 に同じ入力と期待値を渡す。", command: "uv run pytest tests/unit/presentation tests/unit/application tests/integration -k dashboard"}
	"S-06": {title: "help・配布資料と一連の復旧を検証する", realizes: ["R-02","R-03","R-04","R-05","R-06","F-03","F-04"], status: "todo", after: ["S-05"], session: "impl", text: "D-06。T-14。静的資産と配布物での通し確認。", command: "uv run pytest tests/unit/infra tests/cli_runtime tests/integration"}
}
tests: {
	"T-01": {title: "循環の内部辺と宣言元", verifies: ["R-01","F-01"], text: "test_canonical_structure.py に追加。根の下の Epic P,Q と各子 X,Y。P→Q、Y→X なら成分は Q,X,Y、全辺は Q→Y(child,null)、Y→X(dependency,Y)、X→Q(dependency,P)。独立した相互待ち、閉じた点、同じ前提の本人優先、合流、入力逆順で番号集合・順序・不変性を検証。再帰上限を超える鎖と末端の相互待ちを build_snapshot と候補検査に通す。"}
	"T-02": {title: "見かけの循環と禁止辺を分離", verifies: ["R-01","R-06"], text: "P の子 X,U、Q の子 Y,V で X→Y、V→U は成分なし。自己・祖先子孫、必須親の欠落、種類競合、通常 Issue、他リポジトリの同番号は該当する既存診断だけ。別枝の実循環は消えない。"}
	"T-03": {title: "直接・推移・継承・完了待ちを閉じる追加", verifies: ["R-01","R-02","F-01"], text: "WriteWorld で相互、3点の最後の辺、T-01 の2宣言の両順、別 Initiative をまたぐ親からの継承を試す。最後の一手を拒否。自己と祖先⇄子孫は同じ宣言者に既に別の禁止辺があっても拒否。"}
	"T-04": {title: "番号が増えない追加と周辺の境界", verifies: ["R-02","F-01"], text: "人工の同じ親の子で 4⇄5⇄6 に 6→4、別例で二つの循環同士を結ぶ辺、外から中・中から外、既存の前後各2段先を片端とする追加を拒否。既存循環の子を持つ親からの宣言、継承済み前提の直接化も判定。単に親を共有する独立した兄弟間は成功。重複再指定、予行、部分的に解く remove、最後の remove、--missing-ok の結果・書込数を照合。"}
	"T-05": {title: "付け替えを全点で判定", verifies: ["R-03","F-01"], text: "T-01 で X は最初 P,Q と別の Epic に置く。X を P に移すと X→Q→Y→X になり拒否。別例で Q の外の X,Z が X→Z→Q のとき X を Q に移すと Q→X の完了待ちで循環し拒否。Epic ごと別 Initiative の下へ移して孫が継承する例、既存成分内で新たな内部辺が生じる例、移動で依存先が祖先になる例も拒否。同じ親、正常な別枝、欠けた旧親の修復、T-01 の X を独立親へ逃がす逆移動は許可。"}
	"T-06": {title: "全入口で変更の直前と拒否後を検査", verifies: ["R-02","R-03","F-02"], text: "T-03〜05 の変更例は実行と --dry-run で照合。ID の短縮・正規形、gh 参照、@current と祖先の選択も入口別に試す。304 の裏で第三点の前提だけが変わる例で全取得を確認。取得失敗、再読中の種類変更、反映欠落、親鎖不正、期待値不一致、offline でも変更なし。拒否コード・理由、変更 API 0件、effects 空、catalog・選択・リンク不変。許可時は予行0件、実変更時のみ1件と反映・リンクを確認。"}
	"T-07": {title: "Web で発生した循環を取り込み再利用する", verifies: ["R-01","R-04","F-03"], text: "fake GitHub の blockedBy とページ不足時の補完から T-01、直接循環、独立行の題名変更を同時取得。workspace sync --source github の partial/7、全辺、テキストと JSON、保存済み構造を照合。既定、--offline（通信0）、予行、--allow-invalid、取得失敗からの古い観測でも検出。解消後の再取得は0で通知なし。"}
	"T-08": {title: "同時に起きる観測失敗と既存の安全装置", verifies: ["R-04","F-03"], text: "test_issue440_g4_sync.py で worktree 読取不能・重複と循環を併発。主コード SYNC_INCOMPLETE、全指摘、集計、行、snapshot、警告を照合。保存なしの offline、強制取得失敗は従来の失敗。循環だけで validate は7、本人・祖先に循環のある開いた Scope は開始不可、無関係な開始可能 Scope は維持。禁止宣言だけでは sync の新エラーなし。"}
	"T-09": {title: "保存成功と循環を同時に返す", verifies: ["R-05","F-03"], text: "test_issue430_canonical_sync.py の隔離 clone と fake API で単発・--registered、効果あり・なしを交差。循環時も保存、push、snapshot の他行、別の登録先の更新を確認。重複登録の集約、複数成分、304 の再利用、解消後の従来出力、JSON と通常出力を照合。"}
	"T-10": {title: "保存失敗を隠さない", verifies: ["R-05","F-03"], text: "paused/error と循環併発で効果なし3・あり6と元の主エラー、復旧、effects、repositories の辺。probe 失敗時は旧循環あり・なし・保存なし、PR 更新失敗、保存後の例外を分け、古さと継続を確認。循環だけで paused を記録しない。"}
	"T-11": {title: "常駐は次回も動く", verifies: ["R-05","F-03"], text: "隔離状態と制御時計で常駐の循環回と正常回を連続実行。ログの該当行・正常回の非出力、ログ失敗、終了要求、二重起動、detach の応答を照合。実際の定期ジョブは動かさない。"}
	"T-12": {title: "範囲から独立した全体通知", verifies: ["R-01","R-06","F-04"], text: "Dashboard の実際の structure GET で T-01・02、二成分4点以上、終了済みだけの循環、古いモデル、取得不能と最後のモデルの有無を比較。level、件数、先頭3番号と残りの表示、全番号、next_steps、汎用警告との共存、同番号の別リポジトリへの非混入、追加通信なし。"}
	"T-13": {title: "画面上での表示と解除", verifies: ["R-06","F-04"], text: "pytest から tests/js の画面試験を起動し実際の renderNotices と構造の図の DOM を検査。未選択、3範囲、空、折り畳み、埋め込み、独立行選択で上部のエラーは1件。危険な文字列は文字のまま。版更新・別リポジトリで残留なし。759 用に同版・版違い・全点範囲外の期待も記録。"}
	"T-14": {title: "配布物で診断から復旧へ", verifies: ["R-02","R-03","R-04","R-05","R-06","F-03","F-04"], text: "新しい wheel を隔離環境に通常インストール。4 leaf の help と配布資料、初期導入・既知の旧版からの更新・変更済み文書の保護を照合。人工のリポジトリと gh stub で追加・移動拒否、両同期、structure の通知、不要な辺の削除、再同期と表示解除を順に確認。"}
}
verification: """
	実データ・実 GitHub・個人の登録簿は使わない。各手順は指定 T の失敗理由を確認し、最小の修正後に成功、整理後に再確認。command は既存の関連回帰を含む。新規試験は選択に含め、漏れる場合はファイルも明示して実行する。必須試験の未収集・skip は成功にしない。手順別に plan の status と scope check、対象、Red→Green、終了値、コミット、残課題を report.md に記録。Phase A の文書 pin と後の進捗変更を区別する。
	"""
rollback: "不具合時は統括が後続の診断利用箇所との整合を確認し、該当コードと配布資料・inventory を一緒に戻す。保存済みの仕様・構造と GitHub の辺を巻き戻さない。旧版では validate を併用し循環のある部分への追加・移動を保留する。"
exit: "Phase A は scope check と仕様レビュー合格の記録まで。Phase B は全 T と引き渡し例。Phase C は最終品質ゲート、PR の CI と統括の確認・マージ。工程表側の受入は iss-00759 が本件の後に行う。"

// モデルと推論（統括依頼、~/.agents/libexec/model-effort/policy.md §2）
execution: {
	sessions: {
		spec: {task: "Phase A 仕様化のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_2efa5639d9ed で起動した値の記録"}
		impl: {task: "Phase B S-01〜06", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "強連結成分と変更前後の論理、保存失敗との組合せが中心。既存通知を使うため画面の新規意匠はなく、同じ人工例を全層で検証する"}
		gate: {task: "Phase C 最終品質ゲートと PR 作成", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "同じグラフの判定と複数の失敗の組合せを独立して検証する"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		code: {role: "書込拒否と同期の公開契約の合否", after: "S-04", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_primary: {role: "実装の最終合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}
gates: {
	checkpoints: "S-04 の直後に phase_a_base から同手順までの clean な差分で code-review。書込前の拒否条件・同期の終了値・保存済み効果の保全を確認し、合格してから S-05 に進む。"
	scope: "仕様と最終は review-run の主・追加を同じ対象で並行実行。主審の合格、未確認範囲なし、追加の全 P0/P1 を修正または根拠付きで反論。仕様は2回までで未解決なら統括に返す。最終は phase_a_base から S-06 後の候補までの全差分を対象に、同一 clean SHA の全テストが exit 0。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","api-contract","e2e-user-flow","performance-capacity","security-baseline","repository-conformance","release-rollback"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	records: "report.md は正本で自動保存。Git の記録専用変更はなし。"
	second_opinion: "review-run"
	route: "仕様・最終の追加とも openai gpt-6.3-astra high。ChatGPT・Oracle・Deep Research は使わない。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_2efa5639d9ed）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。当リポジトリについて、同一候補の最終品質ゲートと PR の CI 合格を確認した統括がマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
