package spec

phase_a_base: "3a730c5b0099c1a87b8b7158bee7d566bb42222d"
goal: "削除を決める前から回収まで、返された場所と保全内容の両方を実物で検証する。#716 の再現記録と基点の実装で設計を選べるため sdd で進める。"

// 実装step。各手順の完了条件は、指定した T の全例と対応する AC・失敗条件の確認、結果の記録。途中の独立レビューは置かない。
steps: {
	"S-01": {title: "計画から中断後の再観測まで保全先を一意に返す", realizes: ["R-01","F-01","F-02"], status: "todo", after: [], session: "impl", text: "D-01・02。T-01〜03、AC1〜3。例外の安全な表示もここで確保し、S-02 で理由を区別する。", observation: "CLI 両出力、実在する別ディレクトリ、記録と効果、書込呼出の監視", command: "uv run pytest -k 'issue747 and locator or issue716 and (gate or remove)'"}
	"S-02": {title: "どの実験のどの処理がなぜ止まったかを示す", realizes: ["R-02","R-05","R-01","F-01","F-02"], status: "todo", after: ["S-01"], session: "impl", text: "D-03。T-04、AC4・7。秘匿と理由、位置、段階の両立を確認。", observation: "障害注入、JSON と stdout・stderr の対照", command: "uv run pytest -k 'issue747 and (diagnostic or locator) or issue716 and gate'"}
	"S-03": {title: "接頭辞を共有する実験も ID 順に列挙する", realizes: ["R-04"], status: "todo", after: ["S-02"], session: "impl", text: "D-04。T-05、AC6。", observation: "list の items と台帳の前後値", command: "uv run pytest -k 'issue747 and ordering or issue716 and observe'"}
	"S-04": {title: "リンク種類の取り違えと読取障害を区別する", realizes: ["R-06","F-02"], status: "todo", after: ["S-03"], session: "impl", text: "D-04。T-06、AC8。", observation: "実ファイルの置換、lstat/readlink の障害、削除前の再検査", command: "uv run pytest -k 'issue747 and link or issue716 and (observe or remove)'"}
	"S-05": {title: "観測とコピーと復元結果が一致したときだけ削除する", realizes: ["R-07","F-02"], status: "todo", after: ["S-04"], session: "impl", text: "D-05。T-07・08、AC9・10。", observation: "観測・コピー・台帳更新境界での変更注入、独立した復元器、実 Git", command: "uv run pytest -k 'issue747 or issue716'"}
	"S-06": {title: "利用者が配布案内をたどって編集済みの案を回収する", realizes: ["R-03","R-01","F-01","F-02"], status: "todo", after: ["S-05"], session: "docs", text: "D-06。T-09、AC5。配布元と目録を先に変更し、隔離 consumer の確認と承認済み範囲の同期を完了。", observation: "目録のハッシュ、外部 CLI の help と同じ新規 consumer での計画・実行・復元", command: "uv run pytest -k 'issue747 or issue436 or issue551 or provider_distribution'"}
}
tests: {
	"T-01": {title: "locator　probe016 を合格条件に反転する", verifies: ["R-01"], text: """
		#716 attempts/03/probe016.py を基に tests.support.canonical_scopes の CanonicalWorld で AC1 を再構成する。合成名 ghp_one の外に exp-a、対になる [redacted] 側に同名 ID の無関係なディレクトリと目印を作る。実行ごとに使い捨て環境を分ける。旧版での「誤った実在先を返す」成功を Red とし、同じ clone から取得した C と返却 L の結合が物理的な A に一致することを検査する。
		JSON と文字それぞれで計画2種と実行の status・実終了値、saved=null、saved_ref の全値、両保全効果の target 抑止と状態、記録効果、identity を確認。全出力に秘匿対象原名も偽の絶対パスもない。計画時は書込ゼロ、実行後の台帳は removed と原値 A、W 消失、A の記録・パッチ・コピーと偽の先の不変を確認。別の通常 linked worktree からも同じ C を使う例と通常名で従来の絶対値を保つ例を加える。
		"""}
	"T-02": {title: "locator　部分適用と誤った参照を分ける", verifies: ["R-01","F-01","F-02"], text: """
		C のみ秘匿、W/S のみ秘匿、両方秘匿、通常の4種で AC2。占有は3・効果なし。保存ディレクトリ作成、コピー、removing 公開後、W 削除後の removed 更新に I/O 障害を入れ、6・IO_FAILED、各効果の succeeded/unknown と位置、残存 W、台帳、list/show の removing と参照を照合する。ID と参照は失敗詳細でも一致する。計画・実行で相対参照の変形を注入し、保全親作成・台帳更新・削除の呼出ゼロを確認。別 ID の保存先、親参照、別 clone、phase と処置の矛盾を既存記録に作り、F-01 の拒否と非表示を検査する。
		"""}
	"T-03": {title: "locator　過去の秘匿判断の回帰", verifies: ["R-01","F-01"], text: "AC3。test_issue716_gate.py の hidden_destination、hidden_legacy、redaction の例を保持し、C の変形も重ねる。正常な編集先と変形する編集先を区別し、create 予定・実績、list/show、diff、remove の可否と位置を照合。原名の衝突する2件も非公開パッチに残り、別の実験を変えない。"}
	"T-04": {title: "diagnostic　実際の停止理由と段階を照合する", verifies: ["R-02","R-05","R-01","F-01","F-02"], text: "未知 ID の show（4）、list の台帳不正（3）、create 予約後の障害（6）、diff の拒否（3）と、旧 W の --save で D-03 の各理由を別々に発生させる。Git 非0・timeout、保全先占有、製品変更、S の不整合、書込中・検証中のエラーを含む。実終了値、JSON の status・exit_code・error.code・詳細と文字の ID・段階・理由・回復案内・効果を照合。例外や stderr に原名と改行を混ぜ、別パス、秘密、生の例外が現れないこと、他コマンドの表示不変も確認。"}
	"T-05": {title: "ordering　拡張子の影響を除く", verifies: ["R-04"], text: "AC6 の4件を逆順に作成。ready、未完了、欠損を混ぜる。削除済みの除外、空一覧、台帳の非変更も両出力で確認する。"}
	"T-06": {title: "link　種類、欠損、障害", verifies: ["R-06","F-02"], text: "正常、通常ファイル、実ディレクトリ、別・切れたリンク、欠損、readlink の EINVAL と権限エラーを区別する。AC8 の全操作、remove の処置なし・--save・--discard の計画と実行で終了値、原因、W と外部の目印の不変を確認。removing 後の種類変更も6・BLOCKED で削除なし。"}
	"T-07": {title: "snapshot　観測直後から削除直前までの変更", verifies: ["R-07","F-02"], text: "observe が返った直後かつ最初の preflight の前に同じ長さの別内容、実行ビット、追加削除、無視メモ、index の変更を個別に注入。計画も実行も3、効果なし、ready、保存先なし。コピー開始時の元の変更、コピー破損、保存後の元・保存物の差替え、removing 後の変更は D-05 の原因と6、ready または removing、効果と残存先、削除呼出ゼロを確認。"}
	"T-08": {title: "snapshot　コピー由来の最終木と照合する", verifies: ["R-07","F-02"], text: "観測値の final だけを意図的に古くし、元とコピーの digest が一致しても復元検査で停止することを確認。通常はバイナリ、削除、実行モード、無視されない新規、無視メモ、commit と index だけの案を混ぜ、保存した初期木とパッチを独立に復元して AC10 を検査。コピーと元で除外設定の適用場所が違う例も含める。"}
	"T-09": {title: "配布した保全手順の一巡", verifies: ["R-03","R-01","F-01","F-02"], text: """
		tests/integration/ に pytest として追加。新しい wheel を隔離した一時環境に非 editable で入れ、HOME・state・Git と gh の代役を隔離。外部 CLI の installation init で作った同じ consumer を製品 Git として commit し、テスト用正本と構造を用意。配布した両文書の内容、目録、help、実行するコマンドと案内の一致を検査。編集後の処置なし拒否、--save の予定、--save --yes、復元を順に通し、旧表示だけのケースも D-06 で回収。途中の退避案内、実験外の不変を確認。
		"""}
}
verification: """
	Phase B は各手順の試験を先に書く。新規 pytest の名前に issue747 と対応する絞込み語を含め、Red の理由、Green の実行件数・終了値・証跡を report.md に残す。既存の検査を弱めない。外部通信を遮断し、使い捨ての Git と代役だけを使う。操作前後の正本・別実験・既存ブランチ・選択・同期登録の不変と gh 呼出ゼロを確認する。
	S-06 は直前の配布ハッシュを known_old_sha256 に保持。test_issue436_docs.py と test_issue551_todo_rules.py の一致検査があるため、統括が承認した同期手順で spec-dock/docs/ の canonical.md・reference_cli.md だけを配布元に合わせる。未承認や他作業と競合する場合は統括に返す。この環境の CLI 更新・installation update・リリースは行わない。
	"""
rollback: "異常時は保全削除と出荷を止める。台帳・W・S・保全物を維持し、統括が D-06 で確認・退避する。旧表示を回収の根拠にしない。"
exit: "全 T と最終品質ゲート、PR の CI に合格し、統括が証跡を確認してマージする。リリースとこの環境への導入は別途判断。"

// モデルと推論。~/.agents/libexec/model-effort/policy.md §2。実装6手順中5手順が OpenAI のため、実装と逆の合否担当は Anthropic。
execution: sessions: {
	spec: {provider: "codex", task: "Phase A 仕様化のみ", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_76c636cf4f28 で起動した値の記録"}
	impl: {provider: "codex", task: "Phase B S-01〜05", model: "gpt-6.3-astra", effort: "medium", rationale: "CLI と実 Git の境界を試験で検証できる"}
	docs: {provider: "claude", task: "Phase B S-06", model: "claude-opus-5-5", effort: "medium", rationale: "配布文書とその利用手順の試験を担当"}
	gate: {provider: "codex", task: "Phase C 最終品質ゲートと PR 作成", model: "gpt-6.3-astra", effort: "medium", rationale: "試験可能な実装と同じ基準。A・B とは別セッション"}
}
reviewers: {
	specification: {primary: "anthropic claude-opus-5-5 high", additional: "openai gpt-6.3-astra high", substitute: "なし"}
	checkpoint: "なし"
	final: {primary: "anthropic claude-opus-5-5 high", additional: "ChatGPT Latest Extra High", substitute: "openai gpt-6.3-astra high"}
}

// 関門
gates: {
	checkpoints: "なし。計画、保全、障害時の回収と配布手順を最終候補で通して審査する。"
	scope: "phase_a_base から S-06 を含む最終候補までの全差分。同一 SHA で全検査（統合試験を含む）の exit 0 と合否担当の合格が必要。追加担当の P0/P1 は修正または根拠を示して反論する。自動保存の報告は Git の対象外。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","security-baseline","api-contract","compatibility-regression","reliability-recovery","integration-boundaries"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	second_opinion: "chatgpt"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_76c636cf4f28、iss-00735/plan.cue にも記録）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。本人の明示指示を優先し、同一 SHA の最終品質ゲートと PR の CI の合格を確認した統括だけがマージする。仕様・実装担当はマージしない。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
