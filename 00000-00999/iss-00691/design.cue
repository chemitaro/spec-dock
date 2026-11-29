package spec

goals: [
	"置き換えの方法に依らず、常駐のサーバーが決まった時間のうちに新しい版で起動し直す",
	"今の版の変化の振る舞いと、前面の serve の振る舞いを保つ",
]

current: "`serve` の輪は `VERSION_CHECK_SECONDS`（60）ごとに `version_reader()` を読み、`None` なら何もしない。tool の venv が別の Python で作り直されると、古いプロセスからは版がずっと `None` で、終わらない。"
target:  "`None` が確かめの読み直しでも続けば、`--service` は終了コード75で終わり、前面は1回知らせる。間隔は 15秒、確かめは 5秒。"

design: {
	"D-01": {
		title: "版の確認の判定（serve の輪）"
		text: """
			`src/spec_dock/runtime/application/dashboard_commands.py` の `serve` の版の確認を次のようにする（`started_version` が None なら今までどおり何もしない、F-02）。

			- 輪は `next_version` の時刻に `current = version_reader()` を読む。
			- `current` が始めの版と同じ：見つからない印を消し、`server.app.installed_version = current`、次は `now + timing.version_check`。
			- `current` が別の版：今までどおり。`installed_version` を書き、`--service` なら終わる（R-03）、前面なら1回知らせる。
			- `current` が None：
			  - 1回目（印がない）：印を付け、次の読みを `now + timing.version_confirm` にする（確かめ）。`installed_version` は変えない。
			  - 確かめでも None：`--service` なら `upgraded = True` で輪を抜ける（R-01）。前面なら `server.app.installed_version = None` にし（`restart_required` は `installed_version != version` で true になる）、標準エラーに1回 `dashboard: spec-dock is no longer found where this server started; restart` で始まる1行を書き（R-05）、次は `now + timing.version_check`。印は残し、同じ文は2度書かない。
			  - 確かめで始めの版：印を消して続ける（R-02）。
			- 終わるときの文は今の `dashboard: spec-dock was upgraded; exiting 75 to restart` のまま（見つからないときも同じ文。log で探せる語を保つ）。

			判定は小さな純粋の関数に分けてよい（実装の裁量）。たとえば domain に、始めの版、今の読み、前の印から `same`・`changed`・`missing_first`・`missing_confirmed` を返す関数を置き、輪はその結果で動く。
			"""
		satisfies: ["R-01", "R-02", "R-03", "R-05", "F-02"]
	}
	"D-02": {
		title: "間隔の定数"
		text:  "`src/spec_dock/runtime/domain/dashboard_service.py` の `VERSION_CHECK_SECONDS` を 15.0 にし、`VERSION_CONFIRM_SECONDS: Final = 5.0` を足す。`ServeTiming` に `version_confirm: float = VERSION_CONFIRM_SECONDS` を足す（テストは短くする）。上限：版の変化はおよそ `version_check + tick`、見つからないときはおよそ `version_check + version_confirm + tick`。"
		satisfies: ["R-04"]
	}
	"D-03": {
		title: "消えたパッケージに頼らない終わり方"
		text:  "`serve` の終わり方（`server.stop()`、在りかの記録の削除、`SystemExit(75)`）で使うモジュールが、起動のときにすでに読み込まれていることを、統合テスト（D-04）で確かめる。テストで import の失敗が出たら、そのモジュールを `serve` の始め（またはモジュールの先頭）で読み込むように直す。`_version_reader` の遅い import は1回目の読みで済むので残してよい。"
		satisfies: ["F-01"]
	}
	"D-04": {
		title: "実際の importlib.metadata での統合テスト"
		text: """
			`tests/integration/test_issue691_service_version_missing.py`。閉じた環境で、実際のパッケージの探し方を使う。

			- 一時のディレクトリ `site/` に、テストを動かしている `spec_dock` パッケージ（`spec_dock.__file__` の親）を `shutil.copytree` で写し、`spec_dock-1.0.0.dist-info/METADATA`（`Metadata-Version: 2.1`、`Name: spec-dock`、`Version: 1.0.0`）を手で置く。
			- 別のプロセス `sys.executable -I -S -c <script>` で動かす。`-S` で site-packages を外し、`sys.path.insert(0, site)` で写しだけを見せる（spec-dock の依存は標準ライブラリだけ。Python 3.10 で tomli が要るときの扱いは実装の裁量で、report に書く）。script は `spec_dock.runtime.application.dashboard_commands.serve` を、隔離した state root（一時のディレクトリ）、`port=0`、`service=True`、短い `ServeTiming`（例 version_check 0.2、version_confirm 0.2、tick 0.05）で呼ぶ。`SystemExit` はそのまま終了コードになる。利用者の設定や状態を読まないよう、`HOME`・`XDG_*` を一時のディレクトリにした環境で動かす。
			- ケース A（venv の作り直し）：在りかの記録が出たら、`site/` を丸ごと別の名前に移す。プロセスが 15 秒のうちに終了コード 75 で終わり、在りかの記録が消える（R-01、F-01）。
			- ケース B（同じ場所での入れ直し）：dist-info を `spec_dock-1.0.1.dist-info`（Version 1.0.1）に置き換える。終了コード 75（R-03）。
			- 待ちは上限つき（`subprocess.wait(timeout=...)`）で、失敗したらプロセスを殺して標準エラーを示す。Windows は対象外（CI は ubuntu と macOS）。
			"""
		satisfies: ["R-01", "R-03", "F-01"]
	}
	"D-05": {
		title: "文書と配布資産の一覧"
		text:  "reference_cli.md の『ダッシュボードの常駐の契約』の『版の更新』の項を、「サーバーは15秒ごとに入っているパッケージの版を読み直します。`--service`のサーバーは、版が変わっていれば、または版が読めず5秒後の読み直しでも読めなければ（別のPythonでの作り直しなどでパッケージが見えなくなったとき）、在りかの記録を消して終了コード75で終わり…」の形に直す。前面の `serve` が見つからないときに1回知らせ、`installed_version` を null にすることも書く。画面が60秒ごとに読む文は変えない（画面は範囲外）。提供側を書き、dogfood に同じバイトを写す。`static-inventory.json` の reference_cli.md の行の `sha256` を今のバイトにし、直前のバイト（0.9.11 の配布のバイト）を `known_old_sha256` の末尾に足す。"
		satisfies: ["R-04"]
	}
}

compatibility: "CLI の JSON、終了コード、plist・単位、API の形は変わらない。変わるのは、版の確認の間隔（60 → 15秒）と、版が読めないときの扱いだけ。reference_cli.md のバイトが変わるので、inventory で直前のバイトを既知にする。"

risks: [
	"同じ Python での入れ直しの途中に2回続けて読めないと、早めに終わる。launchd・systemd が10秒後に起動し直し、入れ直しが終わっていなければ起動に失敗してまた起動し直すので、自然に治る",
	"消えたパッケージのファイルを読む要求は、終わるまでの最大およそ20秒、500 を返しうる（以前は終わらずに返し続けた）",
]
