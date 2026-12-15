package spec

goal: "A2 が同一の観測から3範囲の工程表を組み立てられるよう、純粋な計算の結果と人工例の期待値を渡す。"
phase_a_base: "c29405809f68513d1943693457939436af51fbd0"
method: "sdd。上位の判定表と既存の関数から期待値を決められる。すべて同じ観測と辺を共有し、一つの入口で検証できるため A1 を分割しない。"
steps: {
	"S-01": {title: "全体の作業と親の完了を共通の段に置く", realizes: ["R-01","R-02"], status: "todo", session: "impl", text: "D-01・02・05。T-01〜02。正常な全体で各点と有効辺、交差・合流と親待ちの段が一致する。", command: "uv run pytest tests/unit/domain -k gantt"}
	"S-02": {title: "異常の影響だけを未確定として残す", realizes: ["R-01","R-02","F-01"], status: "todo", after: ["S-01"], session: "impl", text: "D-01・02・05。T-03〜05。正しい直結、境界点と既知の辺、原因番号、段の確定部分と回復を比較する。", command: "uv run pytest tests/unit/domain -k gantt"}
	"S-03": {title: "今の開始可否と親の閉じ待ちを区別する", realizes: ["R-03","F-01"], status: "todo", after: ["S-02"], session: "impl", text: "D-03・05。T-06〜07。状態遷移ごとに既存の判定と理由、全観測の内訳、子孫の段の集計が一致する。", command: "uv run pytest tests/unit/domain -k 'gantt or canonical_readiness or dashboard_model'"}
	"S-04": {title: "3範囲で対象を選び直し、段を振り直す", realizes: ["R-01","R-02","R-03","R-06","F-01"], status: "todo", after: ["S-03"], session: "impl", text: "D-02・03・06。T-08〜10。範囲別の番号集合、残る辺、段、集計が一致し、範囲外に原因があっても状態・診断が残る。", command: "uv run pytest tests/unit/domain -k gantt"}
	"S-05": {title: "各行の前後と重複のない前提集合を渡す", realizes: ["R-01","R-02","R-03","R-04","R-06","F-01"], status: "todo", after: ["S-04"], session: "impl", text: "D-01〜06。T-11〜13 と既出全例。各範囲の関係、説明の印、順序、入力不変を結果全体で照合し、A2 に人工例を渡す。", command: "uv run pytest tests/unit/domain"}
}
tests: {
	"T-01": {title: "交差は循環にならない", verifies: ["R-01","R-02"], text: "R-02 の甲乙の2本を同一・別 Initiative で検査。別の親に合流点を足す。各点の段、境界、親間の辺なし、完了・取りやめ後の全体の段不変を比較。"}
	"T-02": {title: "宣言の近さと親の完了", verifies: ["R-01","R-02"], text: "X→親 P の完了辺と P→Y の有効辺、Z を P が待つ前後の段を R-02 と照合。別例で同じ相手を本人・Epic・Initiative が宣言し手前から順に外す。兄弟に及ぶ範囲、宣言者と継承、同一 Epic と階層差、空の親の前提あり・なしを検査。正しい木の ScopeView と宣言表から dependency_listing(...).effective の (target_id,declared_by) と照合する。"}
	"T-03": {title: "実循環からの影響と復旧", verifies: ["R-02","F-01"], text: "A↔B と B→C、独立の兄弟 D。A,B,C とその親、親を待つ別の行だけが該当する枝で null、原因は A,B の DEPENDENCY_CYCLE、D は1。別例で X が別の親 Q を待ち、Q の子が X を待つ完了辺込みの循環を作る。Q の独立の子は確定。1宣言を除いた新観測で再計算。"}
	"T-04": {title: "不正な鎖と禁止宣言", verifies: ["R-01","F-01"], text: "親欠落、存在しない番号、異種、親循環、他リポジトリの親・子・依存、自己・祖先・子孫への依存を個別に用意。誤った直結・禁止辺・架空の外部番号なし。所属不明の既知辺は残す。祖先の無効宣言から子孫への伝播、別原因が合流した組と独立枝を検査。"}
	"T-05": {title: "境界の分類", verifies: ["R-01","R-02","F-01"], text: "同一番号を複数行で待つ。external の open/closed は段を増やさず、境界点は1個。未観測と id なしの種類競合は missing となり、原因番号と DEPENDENCY_NOT_IN_SNAPSHOT / KIND_LABEL_MULTIPLE を区別。待ち手・その後続は null、通常 Issue としては扱わない。"}
	"T-06": {title: "既存の状態と理由の保存", verifies: ["R-03","F-01"], text: "本人・祖先・前提を一つずつ open、completed、not-planned、理由不明の closed に変更。外部の開閉、未観測、作業中かつ阻害あり、配下だけ作業中も用意。各点を evaluate_readiness と ScopeModel の全該当項目に照合。Z→X→Y で X が完了後に Z が再開しても、ほかに阻害のない Y は READY。"}
	"T-07": {title: "子孫の片付けと再開", verifies: ["R-02","R-03"], text: "直下と孫を分け、終了2種の混在で親のみ open なら closing。孫の再開・理由不明で偽。親自身の取りやめと完了を待ち手で比較。require_descendants_settled の受理・拒否表と照合。空の親、確定と未確定の混在、全件未確定で counts・empty・最小最大・unplaced を検査。"}
	"T-08": {title: "範囲を切り替える", verifies: ["R-02","R-03","R-06"], text: "R-06 の A→B→C と D を all→now→next→all で検査。全終了の木、開いた未詳細の親、子が全件終了の親を別に置く。now で後者は自身だけ残り段1、empty は偽、子孫の両段は null。空 snapshot と next 全除外も検査。"}
	"T-09": {title: "枠と継承を別々に残す", verifies: ["R-01","R-02","R-03","R-06"], text: "tests/unit/presentation/test_dashboard_graph_range.py の _next 相当の人工例で next の番号集合は {1,2,4,5,20,21,40,41,60,61}。閉じた20への61→20、20→40 は消え、61→21 は継承として残る。21→20 は完了用のみ。3種の候補と keep_visible、候補外の unknown、子が候補だけの親も検査。"}
	"T-10": {title: "左0件でも阻害が残る", verifies: ["R-01","R-03","R-06","F-01"], text: "R-06 の P と Y は next で Y=1 かつ blocked、理由と blocker に P。除外された中継点を飛び越す辺なし。別例で終了点を含む循環と、範囲外に原因のある異常を用意し、残る影響先は null と元の診断。next では closed の通常 Issue は消え、open と missing への参照は待ち手が残れば維持。"}
	"T-11": {title: "直接と間接と説明を区別", verifies: ["R-01","R-04"], text: "R-04 の菱形と親待ちの全組、さらに親の子の下に孫を持つ場合を番号集合で比較。直接と説明が重なる点は説明を失わず1回だけ数える。別々の木の各階層を中継点にし、両方向の相手・宣言元と親本人の本数を照合。"}
	"T-12": {title: "範囲と循環の中の前提", verifies: ["R-04","R-06","F-01"], text: "T-03 の循環から自身が除かれ C から A,B が一度ずつ取れる。T-05 の境界点を直接・間接で検査。T-08〜10 の除外相手が集合に入らず、枠の子は説明に残る。"}
	"T-13": {title: "同じ観測から常に同じ値を得る", verifies: ["R-01","R-02","R-03","R-04","R-06","F-01"], text: "正常・異常の各例で Scope と external の列挙を逆転。build_snapshot を通す例では取得時の宣言順も反転。全範囲で Gantt 全項目を等値比較し、端点解決、配列順、入力の前後一致を検査。多段の菱形の連結で経路数にかかわらず各前提は1回。"}
}
verification: """
	tests/unit/domain/test_gantt*.py で tests/support/dashboard.py の node、closed、snapshot と固定時刻の build_model を使う。通常は正しい根まで作る。人工 snapshot で直接組む場合は既存の整列規則を守り、異常を注入した例と build_snapshot 自身が検出する例を含める。T-09 は対象比較用の既存の人工例で、根のない Epic の段を正常とは仮定しない。実通信と実データは不要。
	各手順は指定 T の意図した Red、最小の実装と Green、整理後の再確認、上記コマンドと make lint の成功、report.md への対象・結果・終了値・コミット記録で完了。未収集・必要例の skip は不可。Phase B は手順ごとに status を更新し scope check。審査時の pin と進捗更新を区別する。A2 はこの判定表と人工例を使い JS の対象例、HTTP の応答と照合する。
	"""
rollback: "利用側があれば画面、専用 GET、最後に計算の順で戻す。永続データの修復は不要。"
exit: "Phase A は scope check と仕様審査合格を report.md に記録して引き渡す。実装後は全 T・最終品質ゲート・PR の CI の合格、統括の確認とマージで A1 を完了。本人の決定06により単独公開せず、757〜759 を1版にまとめ、導入前に本人承認を得る。"

// モデルと推論。本人の指示と統括依頼、~/.agents/libexec/model-effort/policy.md §2
execution: {
	sessions: {
		spec: {task: "Phase A 仕様作成のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_036826a6652c で起動した値の記録"}
		impl: {task: "Phase B S-01〜05", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "親計画どおり、人工例と既存の判定で自動検証できる純粋な計算を一人で扱う"}
		gate: {task: "Phase C 最終品質ゲートと PR 作成", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "実装と同じ検証基準の別担当"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "実装と別会社の最終合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "本人指示で停止中の経路に代わる最終追加審査", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}

// 関門
gates: {
	checkpoints: "なし。全手順とも内部計算で、既存の公開契約を壊す変更や不可逆な移行はない。"
	scope: "phase_a_base から S-05 完了候補までの全差分。仕様と最終審査は各回同じ対象に対して review-run の主・副を並行実行。主審合格、未確認範囲なし、追加の全 P0/P1 の修正又は根拠付き反論、最終は同じ clean SHA で全テストが exit 0。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","performance-capacity","security-baseline"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	records: "正本 report.md は自動保存。Git の記録専用変更はない。"
	second_opinion: "review-run"
	route: "追加は両審査とも openai gpt-6.3-astra high。本人指示により ChatGPT・Oracle・Deep Research は起動しない。最終の campaign v2 に限り schemas/campaign.schema.json が要求する second_opinion の識別値 chatgpt を保持し、本人指示で利用不可と記録して初めから規定の代替レーン final_secondary を使う。追加の代替はない。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_036826a6652c、当リポジトリの AGENTS.md）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。このリポジトリ固有の明示指示を一般の既定に優先。同一候補の最終品質ゲートと PR の CI 合格を確認した統括だけがマージする。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: "agent"
merge_permission: gates.merge_permission
