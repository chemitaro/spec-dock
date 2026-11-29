package spec

// 要件（Issue）。型 specdock/v1。

schema: "specdock/v1"

assurance: {
	level:  "standard"
	reason: "常駐サービスの版の確認と再起動の不具合の調査と修正。サーバーの起動の仕組みに触れるが、データには触れず、PR を戻し手で再起動すれば回復できる"
}

purpose: "パッケージを置き換えたあと、常駐のダッシュボード（`dashboard serve --service`）が決まった時間のうちに終了コード75で終わり、launchd・systemd が新しい版で起動し直すようにする。置き換えの方法（同じ Python での入れ直し、別の Python での venv の作り直し）に依らない。"

background: """
	観測（統括役、2026-11-29）：01:21Z 頃 `uv tool install --force` で 0.9.10 → 0.9.11 にした後、常駐のサーバー（pid 6959、2026-11-20T08:26:40Z 起動、版 0.9.10）は約2分たっても終わらず、その間 http://127.0.0.1:47800/ が 500 を返した。`launchctl kickstart -k` で 0.9.11 になった。

	原因（タスク担当が確かめた。詳しくは report.md）：
	- uv 0.13.7 の `uv tool install --force` は、tool の venv（`~/.local/share/uv/tools/spec-dock`）を Python 3.14 で作り直した（いまの `pyvenv.cfg` は `version_info = 3.14.10`、`lib/` には `python3.14` だけ）。古いプロセスは Python 3.12 で、その `sys.path` の `.../lib/python3.12/site-packages` は消えた。
	- 版の確認 `installed_version()` は `importlib.metadata.version("spec-dock")` で、古いプロセスの `sys.path` だけを探すので `PackageNotFoundError` → `None` を返す。`serve` の版の確認の輪は `current is None` のとき何もせずに続ける（`src/spec_dock/runtime/application/dashboard_commands.py` の `if current is None or started_version is None: continue`）。そのため終わらず、消えたパッケージのファイルを読む要求が 500 になり続けた。
	- 同じ Python での入れ直し（venv の中だけ入れ替わる）では、版は読めて変わる。service.log には、それまで 8 回の `exiting 75 to restart` と起動し直しが残る。
	- 隔離した再現（一時の UV_TOOL_DIR、偽のパッケージ、0.5秒ごとに `importlib.metadata.version` を読むプロセス）で、3.12 → 3.12 の入れ直しでは 1.0.0 → 2.0.0、3.12 → 3.14 の作り直しでは 1.0.0 → None（その後ずっと None）を観測した。
	"""

includes: [
	"`serve` の版の確認で、始めに読めた版が読めなくなったこと（パッケージが見つからない）を、確かめの読み直しの後に、版の変化と同じに扱う",
	"版の確認の間隔を短くし、置き換えから終了までの時間の上限を決める",
	"前面の `serve` での同じ場合の知らせ",
	"版が見えなくなった後の終わり方が、消えたパッケージのファイルに頼らないこと",
	"reference_cli.md の『版の更新』の説明（提供側と dogfood の写し）と static-inventory.json の該当の行",
]
excludes: [
	"src/spec_dock/assets/dashboard/**（画面。iss-00690 が並行して触る）",
	"版上げ、リリース、導入、利用者の常駐サービスと道具の環境の変更",
	"Tailscale の端末からの BrokenPipeError の traceback の多さ（版の確認には影響しない。report.md に残すだけ）",
	"launchd の plist・systemd の単位の内容の変更（KeepAlive true と Restart=always は、どの終了でも起動し直すので足りる）",
]

requirements: {
	"R-01": {
		title: "パッケージが見つからなくなった常駐のサーバーは、終了コード75で終わる"
		text:  "`--service` のサーバーで、始めに版が読めていて（`started_version` があり）、版の確認で版が読めない（`None`）とき、確かめの間隔（`VERSION_CONFIRM_SECONDS`）の後にもう一度読み、なお読めなければ、版が変わったときと同じに、在りかの記録を消して終了コード75で終わる。"
		acceptance: [
			"版を読む関数が \"0.9.10\"、None、None… と返すと、`serve(--service)` が SystemExit(75) で終わり、在りかの記録が消える（ランタイムのテスト）",
			"実際の `importlib.metadata` で、版の情報（dist-info）とパッケージを置いた `sys.path` の入口のディレクトリを丸ごと消すと（venv の作り直しの再現）、別のプロセスで動く `serve --service` が決まった時間のうちに終了コード 75 で終わり、在りかの記録が消える（統合テスト）",
		]
	}
	"R-02": {
		title: "一時的に読めないだけでは終わらない"
		text:  "版の確認で1回だけ読めず、確かめの読み直しで始めと同じ版が読めたときは、終わらずに動き続ける（同じ Python での入れ直しの途中を想定）。読み直しで別の版が読めたときは、R-03 のとおり終わる。"
		acceptance: [
			"版を読む関数が \"1\"、None、\"1\"、\"1\"… と返すと、`serve(--service)` は止めの合図まで動き、終了コード0で終わる（ランタイムのテスト）",
		]
	}
	"R-03": {
		title: "版が変わったときは、今までどおり終了コード75で終わる"
		text:  "読めた版が始めの版と違えば、`--service` のサーバーは確かめを待たずに終了コード75で終わる（今の振る舞いを保つ）。"
		acceptance: [
			"既存のテスト `test_the_service_exits_75_after_an_upgrade_and_removes_its_record` が通る",
			"実際の `importlib.metadata` で、dist-info の版を書き換えると、別のプロセスの `serve --service` が終了コード 75 で終わる（統合テスト）",
		]
	}
	"R-04": {
		title: "置き換えから終了までの時間の上限が決まっていて、文書にある"
		text:  "版の確認の間隔 `VERSION_CHECK_SECONDS` を 60 から 15 にし、確かめの間隔 `VERSION_CONFIRM_SECONDS` を 5 とする。置き換えから終了まで、版の変化はおよそ15秒、見つからないときはおよそ20秒のうち（launchd・systemd はさらに10秒のうちに起動し直す）。reference_cli.md の『版の更新』の説明に、間隔と、パッケージが見つからないときも終わることを書く。"
		acceptance: [
			"`VERSION_CHECK_SECONDS == 15.0` と `VERSION_CONFIRM_SECONDS == 5.0` をテストが確かめ、`ServeTiming` の既定がこれらを使う",
			"提供側 `src/spec_dock/assets/spec_dock/docs/reference_cli.md` と dogfood `spec-dock/docs/reference_cli.md` がバイトで一致し、『版の更新』の項に 15秒と、パッケージが見つからない場合の終わり方がある",
			"`static-inventory.json` の reference_cli.md の行が今のバイトのハッシュを持ち、直前（0.9.11）のバイトを既知の古い版に持つ（`installation update` のテストが通る）",
		]
	}
	"R-05": {
		title: "前面の serve は、パッケージが見つからないことを1回知らせて動き続ける"
		text:  "前面の `serve`（`--service` なし）では、確かめの後も版が読めなければ終わらず、標準エラーに1回知らせ、`/api/v1/repositories` の `server` で `installed_version` を null、`restart_required` を true にする。後で始めの版が読めれば、今までどおり `installed_version` をその版に戻す。"
		acceptance: [
			"版を読む関数が \"0.5.0\"、None、None… と返すと、前面の `serve` は止めの合図まで動き、標準エラーに知らせが1回だけあり、API の `server.installed_version` が null、`restart_required` が true になる（ランタイムのテスト）",
		]
	}
}

failures: {
	"F-01": {
		title: "版が見えなくなった後の終わり方で、消えたパッケージのファイルを読まない"
		text:  "終わり方（版の確認、サーバーの停止、在りかの記録の削除、終了コード75）の途中で、まだ読み込んでいないモジュールを import しない。import が失敗すると終了コードが 75 でなくなる（launchd・systemd はそれでも起動し直すが、記録が残り、契約から外れる）。"
		impact:   "終了コードが1になり、在りかの記録が残る"
		recovery: "launchd・systemd が起動し直す。新しいサーバーは古い記録の pid が死んでいるので取り直す"
	}
	"F-02": {
		title: "始めに版が読めなかったサーバーは、版の確認をしない（今のまま）"
		text:  "`started_version` が None のときは、比べる基準がないので、終わらない。"
	}
}

constraints: [
	"書いてよいのは、src/spec_dock/runtime/ の dashboard の serve・service に関わる部分（dashboard_commands.py、domain/dashboard_service.py、必要なら infra/dashboard_service.py・infra/dashboard_server.py・application/dashboard_http.py）、src/spec_dock/assets/spec_dock/docs/reference_cli.md と spec-dock/docs/reference_cli.md、src/spec_dock/assets/static-inventory.json の reference_cli.md の行、tests/、この Issue の Scope だけ",
	"src/spec_dock/assets/dashboard/** は変えない（iss-00690 が並行して触る）。版は上げない",
	"利用者の常駐サービス、道具の環境（uv tool）、~/.local/state/spec-dock は変えない。再現は一時のディレクトリと別のポート（0）で行う",
	"テストは閉じた環境で動く（ネットワークなし、uv の Python の取得なし）",
]

decisions: [
	"版が読めないことを、確かめの読み直しの後に、版の変化と同じに扱う。読むたびに `sys.executable` のパッケージを別のプロセスで問い合わせる案は、15秒ごとに Python を起動する重さがあり、採らない（タスク担当、2026-11-29、統括の依頼書の『調べること』の範囲）",
	"版の確認の間隔を 15秒、確かめを 5秒にする。版を読むのは sys.path の入口の一覧と METADATA の読み出しだけで軽い（タスク担当、2026-11-29）",
	"plist と systemd の単位は変えない（KeepAlive true、Restart=always はどの終了でも起動し直す。log の 8 回の起動し直しが根拠）（タスク担当、2026-11-29）",
	"マージは統括役（本人の言葉『スペックドック自体、あなたの方でマージしながら進めてください』2026-11-14、owner-log の SpecDock のスレッド。依頼書）",
]
