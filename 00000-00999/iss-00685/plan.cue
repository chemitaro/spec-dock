package spec

goal: "マージできる PR（CI 合格、最終品質ゲートの closure.md、実ブラウザーの前後の写しと数）。マージは統括。"

steps: {
	"S-01": {title: "アイコン（ahead、sliders）、draw.js の帯の部品（RANGES、MODES、rangesHtml、modesHtml、arrangeHtml、viewMenuHtml）、view_menu.js、graph.js の帯と形の処理、graph.css、構造の図の帯のテストと golden（D-01〜D-05、D-06 の帯のテスト）", realizes: ["R-01", "R-02", "R-03", "R-04", "R-05", "R-06", "F-01"], status: "todo", session: "impl"}
	"S-02": {title: "allgraph.js の帯を同じ部品にし、メニューの mount と dispose、allgraph.css、横断の構造の帯のテスト（D-04、D-05、D-06）", realizes: ["R-01", "R-03", "R-04", "R-05", "R-06", "F-01"], status: "todo", after: ["S-01"], session: "impl"}
	"S-03": {title: "実ブラウザーの前後の確かめ（両方の画面、1440 × 900 と 390 × 844、明・暗、メニュー、ホバーの名前、キーボード）と report の数", realizes: ["R-01", "R-04", "R-05"], status: "todo", after: ["S-02"], session: "impl"}
}

tests: {
	"T-01": {title: "帯の属性（構造の図）：整えて収める・形2つ・範囲3つが is-icon で `.lab` と文字がなく、aria-label と title が要件どおり、範囲の title は今のまま。アイコンの path が互いに違い、これからが ahead、整えて収めるが sparkle", verifies: ["R-01", "R-03"]}
	"T-02": {title: "形の2つのボタン：aria-pressed、もう一方を押すと形が変わり保存される、同じ方を押しても変わらない（構造の図）", verifies: ["R-02"]}
	"T-03": {title: "メニュー（構造の図と横断の構造）：「表示」の aria-label・aria-expanded・aria-controls、項目の role・aria-checked・印、構造の図は形と範囲、横断の構造は範囲だけ。項目を選ぶと PC のボタンと同じに変わり保存され閉じる", verifies: ["R-04"]}
	"T-04": {title: "メニューのキーボード：開くとフォーカスが選ばれた項目、↓↑ Home End、Esc で閉じて「表示」へ戻り選択は解除されない、Tab と外の pointerdown で閉じる、選んだ後の描き直しで「表示」へ戻る、開いたままの描き直しで状態とフォーカスを保つ、dispose で listener が残らない", verifies: ["R-05", "F-01"]}
	"T-05": {title: "CSS の規則：PC で `.tool-view` が隠れ、640px 以下の container query で `.tools-pc` が隠れ `.tool-view` が出る", verifies: ["R-04"]}
	"T-06": {title: "横断の構造の帯：整えて収める・範囲3つの属性（T-01 と同じ）、読み込み中の disabled が今のまま", verifies: ["R-01", "R-06"]}
	"T-07": {title: "今のテスト（帯・収める・整えて収める・範囲・形・golden）が、帯の HTML の確かめの直しのほかはそのまま通る。`make lint`、`uv run pytest`", verifies: ["R-06"]}
	"T-08": {title: "実ブラウザー：前後の PC の帯の幅・スマホの帯の高さ、文字なし、title と aria-label、スマホのメニューの写し、キーボード、ブラウザーのエラー 0、横のスクロールなし（明・暗）", verifies: ["R-01", "R-04", "R-05"]}
}

verification: """
	各手順の後：`uv run pytest tests/unit/presentation/ -k "graph or allgraph"`（足したテストのファイルを含む）。
	最後に `make lint`、`uv run pytest`（全体）。worktree の `.venv` は Python 3.12（3.14 では tests/cli_runtime/test_os_support_retirement.py の9件が既存の理由で失敗する）。
	実ブラウザー（S-03）：開始のコミット（0de029617）と終わりのコミットのそれぞれから `uv build --wheel` した wheel を新しい一時の venv（Python 3.12）に入れ、状態の置き場の写し（server.lock・server.json・ログを除く）と別のポートで `spec-dock dashboard serve` を立てる（iss-00683 の S-04 と同じ立て方。道具の環境と常駐のダッシュボード 47800 は変えない。終わったら止める）。Chrome は `--headless=new --disable-features=MacAppCodeSignClone` で起動し、CDP の `Browser.close` で閉じる。スクリプトと写しは worktree の `.workbench/browser/`（Git の外。before/ と after/）。report には個人のリポジトリ名を書かない（数と匿名の記号だけ）。
	"""

rollback: "PR を戻す（ダッシュボードの静的な資産とテストだけの変更）。"

exit: "PR がマージできる状態で、CI が通り、最終品質ゲートの closure.md があり、report.md に実ブラウザーの前後の数と写しの道がある。マージは統括。"

gates: {
	checkpoints: {}
	final_quality_gate: {
		scope:          "この Issue の変更：開始のコミット（0de029617）から S-03 の終わりまで"
		perspectives:   ["requirements-closure", "test-adequacy", "accessibility"]
		test_commands:  ["make lint", "uv run pytest"]
		record_paths:   []
		second_opinion: "none"
		reviewer:       "quality-gate-reviewer opus / medium"
	}
	merge:            "agent"
	merge_permission: "本人の言葉「スペックドック自体、あなたの方でマージしながら進めてください」（2026-11-14、owner-log の SpecDock のスレッド。統括の依頼書 2026-11-29 の引用）。マージは統括が行い、タスク担当はマージしない"
}

execution: {
	sessions: {
		spec: {task: "仕様化（タスク担当）", model: "opus", effort: "medium", rationale: "統括が方針 §2 のタスク担当 × standard の行から選んだ（依頼書。Opus 5.5 / medium）"}
		impl: {task: "実装（S-01〜S-03）", model: "claude-opus-5-5", effort: "medium", rationale: "claude。画面の JS・CSS は方針の表「フロントエンド」× standard で Opus 5.5 / medium（依頼書が `--agent claude --model claude-opus-5-5` と指定）。タスク担当と同じモデルだが、手順が3つで、graph.js・allgraph.js（各1400行超）と実ブラウザーの確かめを別の文脈に分けるため、別のセッションにする（同じセッションの例外は使わない）"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（S-01 を始める前に合格させる。after は型の都合で最初の手順を指す）", after: "S-01", model: "opus", effort: "high"}
		gate: {role: "最終品質ゲート（区切りのレビューはなし：1つのセッションで、部品と画面の帯が小さく、最終品質ゲートで全体を見る）", after: "S-03", model: "opus", effort: "medium"}
	}
}
