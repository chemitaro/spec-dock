package spec

current: "版は 0.9.10。migration.md の最後の版の節は「## 0.9.10 への更新」。static-inventory.json の migration.md と版のファイルの行の sha256 は 0.9.10 のバイト。`tests/integration/test_issue675_release_0_9_10.py` が版 0.9.10 を固定する。"
target:  "版は 0.9.11。「## 0.9.11 への更新」が 0.9.10 の節の直後にある。0.9.10 のバイトが migration.md と版のファイルの known_old_sha256 に入る。"

design: {
	"D-01": {
		title:     "版を書く場所"
		text:      "`pyproject.toml` の `version`、`uv.lock` の `name = \"spec-dock\"` の `version`、提供側と dogfood の `system/spec-dock-version`（`0.9.11\\n`）を変える。`uv.lock` は手で1行を変え、`uv lock --check` で整合を確かめる。`test_issue675_release_0_9_10.py` の `test_the_version_is_0_9_10_in_every_place` を消す（0.9.10 のときに 0.9.9 のテストから同じものを消した形）。ほかのテストは残す。機能のコードは変えない。"
		satisfies: ["R-01"]
	}
	"D-02": {
		title: "migration.md の 0.9.11 の節"
		text: """
			「## 0.9.10 への更新」の節の後、「## 新規導入」の前に「## 0.9.11 への更新」を足す。内容は iss-00682・iss-00683・iss-00685 の要件と report.md、`git diff v0.9.10 origin/main` で確かめる。

			- 冒頭：#684・#686・#687 を届ける版。コマンドの数、カタログの形式（format 1）、`workspace.json` の版（4）、コマンドの引数、CLI の JSON、ダッシュボードの JSON の版（`specdock.dashboard/v1`）、画面の道、ブラウザーの保存のキー（`specdock.graph.v3`、`specdock.allgraph.v1`）は変わらない（契約の変更なし）。変わる配布資産は migration.md と版のファイル（0.9.11）の2つ。
			- `installation update` は必須ではない。画面の変更はパッケージが配る。0.9.10 以前（0.9.0 から）の配布資産のままでも動く。版をそろえたいときの手順。
			- 整えて収める（#684、#686）：道具の帯の常設のボタン（sparkle）は「整えて収める」：構造の図は画面の縦横比に合う折返し幅を選び直し、横断の構造は各リポジトリの幅を選び、兄弟のリポジトリを横に並べて、全体を1画面に大きく収める。並べ直しは 0.2 秒ほど動く（reduced motion では即時）。今までの「収める」は「配置を変えずに収める」（`fit`）で、`0` キーはこちら。拡大・縮小・100%・配置を変えずに収めるは配置を変えない。選んだ配置はデータの更新で保たれ、表示の領域の大きさが変わったときと押し直したときに選び直す。範囲・形・絞り込みを変えたり読み込み直したりすると、既定の配置に戻る（保存しない）。木（tree）では配置を変えずに収める。配置が悪くなるときは今の配置に戻す。範囲『全体』でリポジトリや Scope が多いと、押した後に数秒、画面が止まることがある。
			- 道具の帯のアイコン（#687）：整えて収める、形、範囲（全体・いま・これから）のボタンは文字のないアイコンになり、名前はホバー（title）と aria-label で示す。PC の形は1つのトグルから、入れ子・木の2つの選択になる。『これから』は新しいアイコン（sparkle は整えて収める）。スマホ（画面の幅 640px 以下）では、形と範囲は1つの『表示』ボタンのメニュー（アイコンと名前、選んでいるものに印、キーボードで操作できる）にまとまる。保存の形は変わらない。
			- 常駐のダッシュボードの自動の起動し直し、前面の serve は自分で起動し直す。開いているページは読み込み直す。
			- 戻し方：パッケージを 0.9.10 に戻す。配布資産を上げた後なら、その PR を `git revert` する。

			0.9.10 の節とそれより前の部分は変えない。提供側を書き、dogfood に同じバイトを写す。
			"""
		satisfies: ["R-02"]
	}
	"D-03": {
		title:     "static-inventory.json、fixture、統合テスト"
		text:      "`migration.md` と版のファイルの行の `sha256` を今のハッシュにし、それぞれの前の `sha256`（v0.9.10 のバイトのハッシュ）を `known_old_sha256` の末尾に足す（0.9.9 以前のハッシュは残す）。ほかの行は変えない。fixture は `git show v0.9.10:src/spec_dock/assets/spec_dock/<道>` で docs/migration.md と system/spec-dock-version を取り、`tests/fixtures/issue688/` に `<名前>.0.9.10.txt` で置く。統合テスト `tests/integration/test_issue688_release_0_9_11.py` を `test_issue675_release_0_9_10.py` と同じ形で書き、版、節（見出しの順と R-02 の主な語）、今の migration.md の「## 0.9.11 への更新」より前の部分が fixture の同じ部分とバイトで一致すること（0.9.10 以前の節が変わらない）、写しの一致、inventory（2つの行が今のバイトを持ち、0.9.10 のバイトを1回だけ known_old_sha256 に持つ）、0.9.10 の資産を持つ consumer の `installation update`（2つのファイルだけ変わり、バックアップに 0.9.10 のバイト）を確かめる。"
		satisfies: ["R-03", "R-01", "R-02"]
	}
	"D-04": {
		title:     "wheel の確かめ（タスク担当）とマージの後の手順の記録"
		text:      "S-04 で、`git archive <S-03 のコミット>` を /private/tmp の新しい道に展開して `uv build --wheel` し、新しい /private/tmp の venv（Python 3.12）に入れて、`spec-dock --version` と `canonical check --dry-run --offline`（この worktree、spec-dock の main のチェックアウト、版のファイルが 0.9.10 より古いほかのリポジトリ）を確かめる。道具の環境（uv tool）には入れない。R-04 のマージ、タグ、導入、ダッシュボードの再起動、実画面の確かめは統括が行う。手順は 0.9.10 の実際の手順（iss-00675 の report.md、`.github/workflows/release-tag.yml`）から report.md に書く。"
		satisfies: ["R-04", "R-01", "R-03"]
	}
}

compatibility: "コマンドの引数、CLI の JSON、ダッシュボードの JSON の版、画面の道、ブラウザーの保存のキーの変更はない。0.9.10 以前の配布資産は known_old_sha256 で受け入れ、installation update で上がる。"
risks: ["inventory の sha256 を migration.md の最終のバイトより前に計算すると、canonical check と統合テストが落ちる。migration.md を先に確定する（S-01）。"]
