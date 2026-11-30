package spec

current: "版は 0.9.11。migration.md の最後の版の節は「## 0.9.11 への更新」。static-inventory.json の migration.md と版のファイルの行の sha256 は 0.9.11 のバイト。reference_cli.md の行は #694 で今のバイトと v0.9.11 のバイト（known_old_sha256）を持つ。`tests/integration/test_issue688_release_0_9_11.py` が版 0.9.11 を固定する。"
target:  "版は 0.9.12。「## 0.9.12 への更新」が 0.9.11 の節の直後にある。0.9.11 のバイトが migration.md と版のファイルの known_old_sha256 に入る。"

design: {
	"D-01": {
		title:     "版を書く場所"
		text:      "`pyproject.toml` の `version`、`uv.lock` の `name = \"spec-dock\"` の `version`、提供側と dogfood の `system/spec-dock-version`（`0.9.12\\n`）を変える。`uv.lock` は手で1行を変え、`uv lock --check` で整合を確かめる。`test_issue688_release_0_9_11.py` の `test_the_version_is_0_9_11_in_every_place` を消す（0.9.11 のときに 0.9.10 のテストから同じものを消した形）。ほかのテストは残す。機能のコードは変えない。"
		satisfies: ["R-01"]
	}
	"D-02": {
		title: "migration.md の 0.9.12 の節"
		text: """
			「## 0.9.11 への更新」の節の後、「## 新規導入」の前に「## 0.9.12 への更新」を足す（S-01、タスク担当。コミット ca9bbcf58）。内容は iss-00690・iss-00691・iss-00692・iss-00693・iss-00696 の要件と report.md、`git diff v0.9.11 origin/main` で確かめる。

			- 冒頭：#694・#695・#697・#698・#699 を届ける版。コマンドの数（71）、カタログの形式、`workspace.json` の版、引数、CLI の JSON、ダッシュボードの JSON の版、画面の道、保存のキーは変わらない。前面の `serve` で確かめてもパッケージが見つからないときだけ `server.installed_version` が `null`。変わる配布資産は migration.md、版のファイル、reference_cli.md の3つ。
			- `installation update` は必須ではない。版をそろえたいときの手順。
			- #694：15秒ごとの版の確認、読めなくなったら5秒後に読み直して終了コード75、およそ15秒・20秒、前面は知らせるだけ。0.9.12 を動かしているサーバーから効き、0.9.11 → 0.9.12 で別の Python の作り直しが起きると古いサーバーは終わらず 500 を返しうる。2分ほどで `server.version` が 0.9.12 でなければ `launchctl kickstart -k gui/$(id -u)/io.github.chemitaro.spec-dock.dashboard` か `systemctl --user restart spec-dock-dashboard`。
			- #695：動きの終わりの transition、高さだけの 25% 以下の変化では選び直さない（PC も）。
			- #697：収めるの組の2番目のアイコンのボタン「今の幅と倍率に合わせて並べ直す」、今の倍率で見える幅 ÷ 倍率、横は収め縦は位置を保つ、保たれる・捨てられる条件、キーなし、スマホも同じ組。
			- #698：枠の組み合わせ、空きと倍率、routing の使い回しと Web Worker、先回りの準備、押下を捨てない、まれに数秒止まる。
			- #699：触れて操作する端末だけ、見えている範囲の部品だけ・簡略な形、Worker 1つ・止める・準備なし、最初の押下はおよそ6秒、PC は変わらない。
			- 戻し方：パッケージを 0.9.11 に戻す（0.9.12 のサーバーは自動で起動し直す）。配布資産を上げた後ならその PR を `git revert`。

			0.9.11 の節とそれより前の部分は変えない。提供側を書き、dogfood に同じバイトを写す。
			"""
		satisfies: ["R-02"]
	}
	"D-03": {
		title:     "static-inventory.json、fixture、統合テスト"
		text:      "`migration.md` と版のファイルの行の `sha256` を今のハッシュにし、それぞれの前の `sha256`（v0.9.11 のバイトのハッシュ）を `known_old_sha256` の末尾に足す（0.9.10 以前のハッシュは残す）。reference_cli.md とほかの行は変えない。fixture は `git show v0.9.11:src/spec_dock/assets/spec_dock/<道>` で docs/migration.md、system/spec-dock-version、docs/reference_cli.md を取り、`tests/fixtures/issue700/` に `<名前>.0.9.11.txt` で置く。統合テスト `tests/integration/test_issue700_release_0_9_12.py` を `test_issue688_release_0_9_11.py` と同じ形で書き、版、節（見出しの順と R-02 の主な語）、今の migration.md の「## 0.9.12 への更新」より前の部分が fixture の同じ部分とバイトで一致すること、写しの一致、inventory（3つの行が今のバイトを持ち、0.9.11 のバイトを1回だけ known_old_sha256 に持つ）、0.9.11 の資産（3つ）を持つ consumer の `installation update`（3つのファイルだけ変わり、バックアップに 0.9.11 のバイト）を確かめる。"
		satisfies: ["R-03", "R-01", "R-02"]
	}
	"D-04": {
		title:     "wheel の確かめ（タスク担当）とマージの後の手順の記録"
		text:      "S-04 で、`git archive <S-03 のコミット>` を /private/tmp の新しい道に展開して `uv build --wheel` し、新しい /private/tmp の venv（Python 3.12）に入れて、`spec-dock --version` と `canonical check --dry-run --offline`（この worktree、spec-dock の main のチェックアウト、版のファイルが 0.9.11 より古いほかのリポジトリ）を確かめる。道具の環境（uv tool）と常駐のサービスには触れない。R-04 のマージ、タグ、導入、ダッシュボードの再起動、実画面の確かめは統括が行う。手順は 0.9.11 の実際の手順（iss-00688 の report.md、`.github/workflows/release-tag.yml`）と iss-00691 の report から report.md に書く。"
		satisfies: ["R-04", "R-01", "R-03"]
	}
}

compatibility: "コマンドの引数、CLI の JSON、ダッシュボードの JSON の版、画面の道、ブラウザーの保存のキーの変更はない。0.9.11 以前の配布資産は known_old_sha256 で受け入れ、installation update で上がる。"
risks: ["inventory の sha256 を migration.md の最終のバイトより前に計算すると、canonical check と統合テストが落ちる。migration.md を先に確定する（S-01）。", "前の版の統合テスト（test_issue688 など）が migration.md の全体のバイトや inventory の固定のハッシュに依存していれば落ちる。そのときは版固定と同じく、その版の今を固定する検査だけを外し、旧資産の受け入れの検査は残す。"]
