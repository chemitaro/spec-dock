package spec

// 計画（Issue）。型 specdock/v1。

goal: "マージできる PR（CI 合格、最終品質ゲートの closure.md、実データの前後の測定）。マージは統括。"

steps: {
	"S-01": {title: "寸法の候補の組み合わせの探索：`planArrangeBase` への今の探索の移動、`frameBox` の切り出し、`planArrange` の組み合わせの探索と選択、node のテスト、node の道具での実データの予測（D-01、D-07）", realizes: ["R-01", "R-02"], status: "done", session: "impl-calc"}
	"S-02": {title: "routing の結果と配線なしの寸法の使い回し（D-02）と、ページのテスト（同期のまま）", realizes: ["R-03", "R-07"], status: "done", after: ["S-01"], session: "impl-screen"}
	"S-03": {title: "Worker の routing（route_worker.js、route_pool.js、D-03）と押した後の待ち（D-04）、偽の Worker のページのテスト", realizes: ["R-04", "R-07", "F-01", "F-02", "F-03"], status: "done", after: ["S-02"], session: "impl-screen"}
	"S-04": {title: "先回りの準備（D-05）と測る項目（D-06）、ページのテスト", realizes: ["R-05", "R-06", "F-02", "F-03"], status: "done", after: ["S-03"], session: "impl-screen"}
	"S-05": {title: "実ブラウザーの測定（4つの場面の前後、準備の後とすぐの押下、audit、ズーム・パン、スクリーンショット）と report の記録（D-07）", realizes: ["R-02", "R-06", "R-07"], status: "done", after: ["S-04"], session: "impl-screen"}
	"S-06": {title: "押した意図とやり直し（D-08、D-04 の 6 の直し）と Worker の失敗の間と上限（D-09）、ページと pool のテスト（統括の確認による仕様の変更、2026-11-30）", realizes: ["R-08", "R-09", "R-04", "F-03", "F-04"], status: "todo", after: ["S-05"], session: "impl-fix"}
	"S-07": {title: "描かれなかった1回の原因の確かめ（開始の HEAD で再現、直した HEAD で描かれる）と、実ブラウザーで押下を繰り返して描かれなかった回数 0 の測定（Chromium と WebKit の iPhone 13 の模擬）、report の記録（D-10）", realizes: ["R-08", "R-06"], status: "todo", after: ["S-06"], session: "impl-fix"}
}

tests: {
	"T-01": {title: "node（tests/js/dashboard_allgraph_arrange.mjs と py の包み）：決まった種の合成の木 200 以上で、planArrange の予測の倍率 ≥ planArrangeBase の予測の倍率 − 1e-9、選んだ plan で compose し直した world の倍率が予測と同じ", verifies: ["R-01"]}
	"T-02": {title: "node：縦長と横長の候補を持つ兄弟の小さな例で、planArrange が planArrangeBase より倍率か占める割合で良く、source が beam", verifies: ["R-01"]}
	"T-03": {title: "node：選んだ plan の breaks が、breaks なしで同じ limits・outer で compose した rows と同じ。frames の親子と order が plan なしの compose と同じ。同じ入力で2回呼ぶと同じ plan。今の dashboard_allgraph_compose のテストが変わらず通り、今の dashboard_allgraph_arrange のテストのうち今の探索の中の値を確かめる所は、相手を planArrangeBase に替えて期待を変えずに通る（D-01）", verifies: ["R-01"]}
	"T-04": {title: "node の道具（.workbench の harness.mjs、押す時点の4つの入力）：新しい探索と開始のコミットの探索の、予測の倍率・占める割合・layout の数・探索の ms（report に書く。リポジトリ名は書かない）", verifies: ["R-02"]}
	"T-05": {title: "ページ（fake DOM、Worker なし）：arrange → rewrap → arrange で2回目の arrange の routes が増えない。幅が違っても折返しが同じ図は routes が増えない。新しいデータの後は routing する。measures は実際に layout した数", verifies: ["R-03"]}
	"T-06": {title: "ページ（偽の Worker）：routing の要る押下の直後に配置が変わらず、arrange のボタンが disabled かつ aria-busy、結果を返すと1回の draw で新しい配置、ボタンが戻る。Worker の失敗（ok false、error）ではその図をその場で routing して描く", verifies: ["R-04", "F-01"]}
	"T-07": {title: "ページ（偽の Worker）：待ちの間に範囲を変える、新しいデータ、もう一度押す（rewrap を含む）、dispose、ビューを隠す の後に遅れて古い結果が来ても、その結果では配置・plan が変わらない（新しいデータでは R-08 のやり直しの結果で描く）。待ちの間の表示領域の変化（plan がない最初の押下を含む）では、その待ちを捨てて新しい大きさで押下をやり直す。後から来た古い待ちの結果は、新しい待ち（pending、ボタンの disabled・aria-busy）を消さない。dispose の後に結果が来ても例外にならない。準備の途中に押すと、同じ図を Worker に2回渡さない", verifies: ["R-04", "F-02", "F-03", "R-08"]}
	"T-08": {title: "ページ（偽の Worker と偽の requestIdleCallback）：落ち着いた後に準備が走り、Worker への依頼があり、plan・frames・カメラが変わらない。準備の後の押下は Worker への新しい依頼がなく、同じ呼び出しの中で新しい配置。準備の後の新しいデータ・範囲の変化・リポジトリの親の変化では古い準備を使わない。高さだけの変化（25% 以下）の後も、覚えた routing を使う。audit の pending・prepared・workers・reuses・last", verifies: ["R-05", "R-06"]}
	"T-09": {title: "今の横断の構造のページのテスト（arrange・rewrap・command・screen・notices）と構造の図のテストが通る（直した所と理由を report に書く）。`make lint`、`uv run pytest`", verifies: ["R-07"]}
	"T-11": {title: "ページ（偽の Worker、偽の時計）：待ちの間に表示領域が変わり落ち着く前に結果がそろう・ドラッグで何度も変わる・新しいデータ・押した時に busy の各場面（新しいデータと照合の不一致は、その前に一度 resize が落ち着いた後にも）で、最後に新しい配置が1回描かれ、plan が fit、ボタンが戻り、intent が null。やり直しの Worker の依頼は最新の入力の分だけ", verifies: ["R-08", "F-03"]}
	"T-12": {title: "ページ（偽の Worker）：やり直すたびに使えなくなる場面で、3回目のやり直しでその場で routing して描き（last.final true、last.tries 3、Worker への依頼は押下と2回のやり直しの分だけ）、それ以上 Worker に依頼しない。新しいデータの道（stepLayout の A.again）でも数えられる。範囲の変化・もう一度の押下・rewrap・dispose では取り消され、古い意図の配置が描かれない", verifies: ["R-08", "F-04"]}
	"T-13": {title: "node（route_pool と偽の Worker）：続けての失敗で作り直しに間（250、500、…ms）があり、3回続けて失敗すると以後の依頼がすぐ reject され Worker が作られない。間の成功で数え直す", verifies: ["R-09"]}
	"T-14": {title: "実ブラウザー（S-07、D-10）：Chromium 1440 × 900・390 × 844、WebKit iPhone 13 で、範囲「全体」「これから」、準備の前・後、待ちの間の高さの変化、新しいデータを組み合わせて場面ごとに 20 回以上押し、描かれなかった回数 0。開始の HEAD で新しいデータの場面の再現（原因）", verifies: ["R-08", "R-06"]}
	"T-10": {title: "実ブラウザー（S-05、D-07）：4つの場面の前後の時間（準備の後、すぐ）、longtask、倍率、占める割合、audit、ズーム・パンの後の配置、エラー 0、スクリーンショット", verifies: ["R-02", "R-06", "R-07"]}
}

verification: """
	各手順の後：`uv run pytest tests/unit/presentation/ -k "allgraph or graph_arrange or toolbar or motion"`（足したテストのファイルを含む）。S-01 の後は加えて T-04 の数。
	最後に `make lint`、`uv run pytest`（全体）。worktree の `.venv` は Python 3.12。
	開始のコミットのベースライン：最初のセッション（S-01）が開始のコミットで `make lint` と `uv run pytest` を流して記録する（全体が長いので `git clone --shared` した別の場所で並べて流してよい）。
	実ブラウザー（S-05）：D-07 のとおり。S-07：D-10 のとおり。終わったら立てたサーバーを止める。report にはリポジトリ名を書かない。
	"""

rollback: "PR を戻す（ダッシュボードの静的な資産とテストだけの変更）。"

exit: "PR がマージできる状態で、CI が通り、最終品質ゲート（新しいキャンペーン）の closure.md があり、report.md に4つの場面の前後の時間・倍率・占める割合と、押下を繰り返して描かれなかった回数 0、描かれなかった1回の原因がある。マージは統括。"

gates: {
	checkpoints: {
		"CP-1": {
			last_step: "S-01"
			range:     "開始のコミット（a018faad1）から S-01 の終わりまで"
			reviewer:  "code-reviewer opus / medium"
			reason:    "探索の計算は別の実装担当（Codex）が書き、S-02 以降はその上に画面を組むので、組み合わせの探索の正しさ（今の探索を下回らない、行の規則、親子と順）を先に確かめる"
		}
	}
	final_quality_gate: {
		scope:          "この Issue の変更：開始のコミット（a018faad1）から S-07 の終わりまで（S-06・S-07 の後は新しいキャンペーン iss-00693-fqg-2）"
		perspectives:   ["requirements-closure", "test-adequacy", "regression", "concurrency（待ち・Worker・先回りの古い結果の扱い）"]
		test_commands:  ["make lint", "uv run pytest"]
		record_paths:   ["spec-dock/initiatives/00000-00999/iss-00693/report.md"]
		second_opinion: "none"
		reviewer:       "quality-gate-reviewer opus / medium"
	}
	merge:            "agent"
	merge_permission: "本人の言葉「スペックドック自体、あなたの方でマージしながら進めてください」（2026-11-14、owner-log の SpecDock のスレッド。統括の依頼書 2026-11-29 の引用）。マージは統括が行い、タスク担当はマージしない"
}

execution: {
	sessions: {
		spec: {task: "仕様化（タスク担当）", model: "opus", effort: "medium", rationale: "統括が方針 §2 のタスク担当 × standard の行から選んだ（依頼書。Opus 5.5 / medium）"}
		"impl-calc": {task: "実装 S-01（探索と組み合わせの純粋な計算）", provider: "codex", model: "gpt-6.2-sol", effort: "medium", rationale: "codex。テストで確かめられる純粋な計算で、方針 §2 の「実装担当（テストで確かめられる実装）」× standard と、依頼書の指定（`--agent codex --model gpt-6.2-sol --effort medium` を優先）"}
		"impl-fix": {task: "実装 S-06〜S-07（押した意図とやり直し、Worker の失敗の扱い、実ブラウザーの確かめ）", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "claude。画面の非同期の扱いと実ブラウザーの確かめで、方針 §2 の「実装担当（フロントエンド）」× standard。S-02〜S-05 の実装担当（ctx_72d44968b325）は worker_done で終わったので、同じ値で新しいセッションを起動する"}
		"impl-screen": {task: "実装 S-02〜S-05（画面の統合、Worker、先回り、実ブラウザーの測定）", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "claude。画面の JS の統合と非同期の扱いで、方針 §2 の「実装担当（フロントエンド）」× standard と、依頼書の指定（画面の統合は Opus 5.5 medium）"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（S-01 を始める前に合格させる。after は型の都合で最初の手順を指す）", after: "S-01", model: "opus", effort: "high"}
		code: {role: "区切りのレビュー CP-1", after: "S-01", model: "opus", effort: "medium"}
		gate: {role: "最終品質ゲート", after: "S-07", model: "opus", effort: "medium"}
	}
}
