package spec

// 計画（Issue）。型 specdock/v1。

goal: "マージできる PR（CI 合格、最終品質ゲートの closure.md、WebKit の iPhone 13 の模擬での前後の測定、PC の前後のスクリーンショット）。マージは統括。"

steps: {
	"S-01": {title: "描く範囲と段階の純粋な計算と簡略な形の HTML（`views/allgraph/virtual.js`、D-02・D-03 の HTML の部分）、まとめた線（`graph/router.js` の `svgMerged`）、node のテスト", realizes: ["R-02", "R-03"], status: "done", session: "impl-calc"}
	"S-02": {title: "画面への組み込み：触れる端末の判定（D-01）、本体の中身を描く範囲どおりにする（D-04）、更新の時機（D-05）、paint と edgeAudit（D-06）、`arrangeAudit().drawn`（D-07）、CSS（D-03）、fake DOM の足しとページのテスト", realizes: ["R-01", "R-02", "R-03", "R-05", "R-06", "R-07", "F-01", "F-02", "F-03"], status: "done", after: ["S-01"], session: "impl-screen"}
	"S-03": {title: "実ブラウザーの測定（WebKit の iPhone 13 の模擬で前後、範囲「次」「今」「全体」各 3 回、D-07）と PC の前後（DOM の数とスクリーンショット）、report の記録", realizes: ["R-04", "R-01"], status: "done", after: ["S-02"], session: "impl-screen"}
	"S-04": {title: "触れる端末の Worker（D-08：pool の idleMs と alive、mount の size 1、前もっての準備をしない、ROUTES_MAX を 2、audit の workersAlive）、route_pool とページのテスト、実ブラウザーの測定のやり直し（メモリーと、押してから描くまで・Worker の作り直しの時間）、report の記録（2026-11-30 の仕様の変更）", realizes: ["R-08", "R-04"], status: "todo", after: ["S-03"], session: "impl-screen"}
}

tests: {
	"T-01": {title: "node（tests/js の新しい道具と py の包み）：`levelOf` の閾値と幅（0.3 / 0.34、前の段階を保つ）、`windowOf` の広げ方、`covers` の端、`nodeRect` と `meets`（端だけの接触は掛からない）、`pick` の順（枠、箱、片付けの印、各々 layout の順）と、詳しい段階では範囲に掛かる部品だけ・簡略な段階では全部が lite・残す部品はいつも lite でないこと", verifies: ["R-02", "R-03"]}
	"T-02": {title: "node：`liteBoxHtml`・`liteFrameHtml`・`liteChipHtml` の属性（data-id、data-st、is-frame、gx-ini/gx-epic、pos、文字の esc）と中身のないこと。`svgMerged` の d が、同じ G・routes・classes の `svg()` の同じ class の各線の d と矢じりの d を同じ順につないだもので、`<g class=\"e …\">` の数が class の数と同じこと", verifies: ["R-03"]}
	"T-03": {title: "ページ（fake DOM、`matchMedia` が合わない・例外）：world の HTML が全部の部品を今の HTML で描き、`drawn.light` が false、`window` が null、`nodes` が `total` と同じ。今の横断の構造のページのテストが変わらず通る。触れる端末で、最初の描画の時に表示領域が 0（ビューが隠れている）なら全部の部品を描き、その後の applyT でも描く範囲を作り直さず、表示領域が見えるようになってから描く範囲になる", verifies: ["R-01", "R-07", "F-01"]}
	"T-04": {title: "ページ（fake DOM、触れる端末、styled）：範囲「全体」の最初の表示で描いた部品が全部より少なく、描く範囲に掛かる部品と残す部品の和と同じ。パンで範囲からはみ出すと新しい部品が描かれ、遠い部品が外れ、残った部品の要素が同じで、本体の子の順が今の HTML の順", verifies: ["R-02", "R-07"]}
	"T-05": {title: "ページ（触れる端末）：「収める」の後（倍率 0.1 未満）に部品が簡略な形で全部描かれ（残す部品は今の HTML）、線の SVG の子孫の要素がリポジトリごとに class の数の 3 倍 + 1 以下。ズームで閾値の前後を行き来すると段階が切り替わり、幅の中では切り替わらない", verifies: ["R-03"]}
	"T-06": {title: "ページ（触れる端末と PC を同じデータ・同じ手順で）：開く、Orca の印の付け替え、ズーム、パン、「収める」、「整えて収める」、「幅に合わせて並べ直す」、表示領域の変化の各段で、`arrangeAudit()` の frames・wraps・rows・plan・world と、`specdockCmdAudit()` の線と帯が同じ。ズームとパンだけでは routes・measures・composes が増えない", verifies: ["R-05"]}
	"T-07": {title: "ページ（触れる端末）：詳しい段階と簡略な段階で箱・枠の見出しを押すと選ばれパネルが開き、強調・道筋の class が付く。遠い部品をパネルの一覧から選ぶと、その部品が DOM にあり、カメラが寄る。選んだ部品と focus のある部品（箱、枠の見出し、片付けの印）が、遠くへのパンの後も残る。描く範囲の外の部品に後から Orca の印が付く知らせで、その部品が描かれ marks と配置が PC と同じ。突き合わせの途中で layout が変わった・本体がない場面（F-02）で、例外がなく本体が描く範囲どおりに描き直される。`specdockEdgeAudit()` が PC と同じ結果（missing 0）で、呼んだ後の `drawn.nodes` が呼ぶ前と同じ。測定の中の例外の後も軽い描き方に戻る。「整えて収める」で詳しい段階から簡略な段階へ動くとき、`moveItems` の最初の同期の一歩の後にも、終わりの見えている範囲に掛かる部品が描かれていて、動きの終わりに描く範囲が終わりのカメラに合う", verifies: ["R-06", "R-03", "R-05", "F-02", "F-03"]}
	"T-08": {title: "今のテストの全体：`make lint`、`uv run pytest`（横断の構造の arrange・rewrap・command・screen・notices、構造の図のテストを含む）", verifies: ["R-06"]}
	"T-10": {title: "node（route_pool と偽の Worker、偽の時計）：idleMs の後の terminate、次の依頼での作り直しと結果、仕事の途中では止めない、止めたことが続けての失敗に数えられない、idleMs なしでは止めない、alive の数", verifies: ["R-08"]}
	"T-11": {title: "ページ（fake DOM、偽の Worker）：触れる端末で pool の大きさ 1、落ち着いた後の前もっての準備の依頼がない（prepared null）、「整えて収める」で Worker への依頼、新しい配置、ボタンが戻る。触れる端末で覚える routing の結果がリポジトリごとに 2 を超えず、arrange → rewrap → arrange で2回目の arrange の routes が増えない。PC では pool の大きさ・前もっての準備・押下・覚える数 4 が今と同じ（今の iss-00693 のテストが通る）", verifies: ["R-08"]}
	"T-12": {title: "実ブラウザー（S-04、D-08）：WebKit の iPhone 13 の模擬で、直す前・S-03 の HEAD・S-04 の HEAD の範囲「次」「今」「全体」各 3 回のメモリー（R-04 の判定）、範囲ごとの押してから描き終わるまで（Worker が止まった後・止まる前、各 5 回）と Worker の作り直しの時間の中央値", verifies: ["R-04", "R-08"]}
	"T-09": {title: "実ブラウザー（S-03、D-07）：WebKit の iPhone 13 の模擬で、直す前と後、範囲「次」「今」「全体」各 3 回の各段の値と最大の中央値、3 回目の繰り返しの後 ÷ 1 回目の後、crash と pageerror 0。PC の Chromium 1440 × 900 で、範囲「次」「今」「全体」ごとに開く・ズーム・パン・「収める」・「整えて収める」・「幅に合わせて並べ直す」の各段の後の前後の DOM の数とスクリーンショット", verifies: ["R-04", "R-01"]}
}

verification: """
	各手順の後：`uv run pytest tests/unit/presentation/ -k "allgraph or graph_router or graph_js or move"`（足したテストのファイルを含む）。
	最後に `make lint`、`uv run pytest`（全体）。worktree の `.venv` は Python 3.12。
	開始のコミットのベースライン：最初のセッション（S-01）が開始のコミットで `make lint` と `uv run pytest` を流して記録する（全体が長いので `git clone --shared` した別の場所で、worktree の `.venv` と `PYTHONPATH` をその写しの `src` にして流してよい）。
	実ブラウザー（S-03）：D-07 のとおり。直す前の wheel はタスク担当が作った worktree の `.workbench/coding-task/iss-00696/dist-base`・`venv-base`（開始のコミット 1e66fd7ab）を使い、後は HEAD から `uv build --wheel` した wheel を別の venv に入れる。写した状態は前と後で別の置き場（同じ元の写し）、別のポート（47862 以降）。終わったら立てたサーバーを止める（47860・47861 はタスク担当のもの）。report にはリポジトリ名を書かない。
	"""

rollback: "PR を戻す（ダッシュボードの静的な資産とテストだけの変更）。"

exit: "PR がマージできる状態で、CI が通り、最終品質ゲートの closure.md があり、report.md に、範囲ごとの前後のメモリーの中央値と、触れる端末の押してから描くまで・Worker の作り直しの時間（範囲「全体」の最大 520MB 以下（目標 450MB）かつ直す前の範囲「今」以下、繰り返しで増え続けない）と PC の前後の比べがある。マージは統括。"

gates: {
	checkpoints: {
		"CP-1": {
			last_step: "S-02"
			range:     "開始のコミット（1e66fd7ab）から S-02 の終わりまで"
			reviewer:  "code-reviewer opus / medium"
			reason:    "実ブラウザーの測定（S-03）の前に、配置不変（残す部品と測る対象）、PC の道が今と同じであること、keyed の突き合わせ、更新の時機と動きの扱いの正しさを確かめる"
		}
	}
	final_quality_gate: {
		scope:          "この Issue の変更：開始のコミット（1e66fd7ab）から S-04 の終わりまで（仕様の変更の後の新しいキャンペーン）"
		perspectives:   ["functional-correctness", "requirements-closure", "test-adequacy", "compatibility-regression（PC の道、配置不変、iss-00693 の押下と Worker の失敗の扱い）", "performance（描く要素の数とメモリー）", "concurrency（Worker の止め方と作り直し）"]
		test_commands:  ["make lint", "uv run pytest"]
		record_paths:   ["spec-dock/initiatives/00000-00999/iss-00696/report.md"]
		second_opinion: "none"
		reviewer:       "quality-gate-reviewer opus / medium"
	}
	merge:            "agent"
	merge_permission: "本人の言葉「スペックドック自体、あなたの方でマージしながら進めてください」（2026-11-14、owner-log の SpecDock のスレッド。統括の依頼書 2026-11-30 の引用）。マージは統括が行い、タスク担当はマージしない"
}

execution: {
	sessions: {
		spec: {task: "仕様化（タスク担当）", model: "opus", effort: "medium", rationale: "統括が方針 §2 のタスク担当 × standard の行から選んだ（依頼書。Opus 5.5 / medium）"}
		"impl-calc": {task: "実装 S-01（描く範囲と段階の純粋な計算、簡略な形の HTML、まとめた線）", provider: "codex", model: "gpt-6.2-sol", effort: "medium", rationale: "codex。DOM に触れない、node のテストで確かめられる純粋な計算で、方針 §2 の「実装担当（テストで確かめられる実装）」× standard と、依頼書の指定（純粋な計算は Codex gpt-6.2-sol medium も可）"}
		"impl-screen": {task: "実装 S-02〜S-04（画面への組み込み、ページのテスト、実ブラウザーの測定、触れる端末の Worker）", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "claude。画面の JS の組み込みと実ブラウザーの確かめで、方針 §2 の「実装担当（フロントエンド）」× standard と、依頼書の指定（画面の JS は Opus 5.5 medium）"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（S-01 を始める前に合格させる。after は型の都合で最初の手順を指す）", after: "S-01", model: "opus", effort: "high"}
		code: {role: "区切りのレビュー CP-1", after: "S-02", model: "opus", effort: "medium"}
		gate: {role: "最終品質ゲート", after: "S-04", model: "opus", effort: "medium"}
	}
}
