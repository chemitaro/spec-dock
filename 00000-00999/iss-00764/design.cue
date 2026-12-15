package spec

goals: ["同じ版印の観測から、版の向きと、更新で置換できるかの二つを判断する。途中経過を版印だけで成功扱いしない。"]
current: """
	687ea9002cc6b61d857fe0b7548c12072b165f8a。src/spec_dock/__init__.py は importlib.metadata.version("spec-dock") を使い、不在時は 0.0.0+unknown。cli.py → runtime/cli/options.py はその値で -V / --version を処理する。この作業ツリーで外部 CLI 0.9.17 の installation show --offline --json は current 98件、対象の版番号なし。
	以下、実装パスは src/spec_dock/runtime/ 起点。infra/static_assets.py は同梱の assets/static-inventory.json とパッケージ内の実バイト・mode・パスの一意性と整列を検査する。版印も init_only=false、0644 の通常資産。application/direct_installation.py は show で各実体を全読みし分類する。application/direct_static_update.py は変更列の後に退役列を処理するため、現在は版印の後に失敗し得る。
	"""
target: "既存の installation の合流点でだけ比較を使う。型と観測は単一 root で完結させ、後続が inventory なしで再利用できるようにする。"
design: {
	"D-01": {
		title: "版の値を検証してから比較する"
		satisfies: ["R-01","R-02","R-04","F-01"]
		text: """
			domain に副作用のない比較を置く。入力は実行中の本体の文字列と、版印のバイト列または D-02 の観測失敗。出力は検証済み本体・版印の文字列（各々不明なら null）、relation と reason。作業場所の pyproject、別の PATH、タグ、共有カタログを調べない。
			各成分は ASCII の 0 または [1-9][0-9]*。ドットで3成分をつないだ全体に完全一致を要求する。本体は改行なし、版印は末尾に LF がちょうど一つ。strip や置換復号を使わない。版印は LF を除いた値だけ返す。先頭 v、符号、空白、CRLF、BOM、空、複数行、非 ASCII、先行ゼロ、開発・候補版、0.0.0+unknown は不正。比較可能な本体も版印に収まる正式版（ASCII 63バイト以内）とする。
			本体が不正なら最優先で undetermined / package_invalid。それ以外で版印が確定しなければ undetermined / D-02 の理由。片方が不正でも他方の検証済み値と版印の分類は残す。両方有効なら完全一致で match、整数3個の組で本体の方が大きければ checkout_older、小さければ package_older。以上3値の reason は null。
			文字列順では 0.9.10 と 0.9.9 を逆にする。known-old の有無だけでは未知の新版を識別できない。版の向きに digest を使わず、置換許可には必ず digest を使う。
			"""
	}
	"D-02": {
		title: "版印を上限付きで一度観測する"
		satisfies: ["R-01","R-02","R-04","F-01","F-03"]
		text: """
			infra で固定相対パス spec-dock/system/spec-dock-version（application/canonical_check.py の CI_VERSION_FILE と同値）を解決済み root から読む。infra/file_publication.py の FileSnapshot を共用する。戻りは完全な snapshot または失敗種別。成功した一回の観測の payload から値と SHA-256 を得る。切詰めた snapshot を作らない。更新時の再検査は初回観測と別の照合であり、初回入力を差し替えない。
			親は open_guarded_directory と同等の各成分をリンク追跡しない記述子操作。最終名を追跡なしで検査し、通常ファイルかつリンク数1だけを O_NOFOLLOW・O_NONBLOCK で開く。開く前の名前、開いた実体の読取前後、同じ親から再確認した名前の device・inode・mode・size・mtime_ns・ctime_ns とリンク数を照合する。親を開き直して同一性を照合し、全終了経路で記述子を閉じる。最大65バイトまで非バッファ読取（短い読みでは EOF まで残量を読む）。巨大な入力を read_regular_file の無制限 read に流さない。更新で版印を再読する verify、publish_file 内の expected・候補・公開後の確認も同じ制限を保つ。必要なら専用の読み取り関数を渡し、既存の他用途の既定動作を保つ。

			| 観測 | 版印の理由 | show の資産分類 |
			|---|---|---|
			| 安全な親から最初に未存在を確認し、最寄りの既存親と欠損を再確認（途中の親欠損含む） | missing | missing |
			| 最初から親や末尾がリンク、親が非ディレクトリ、通常以外、複数リンク | unsafe | unsafe |
			| 権限拒否やその他の読取 I/O 障害 | unreadable | unsafe |
			| 観測中に実体・親・属性の変化、消失、欠損位置の出現を検出 | changed | unsafe |
			| 安定した通常ファイルで65バイト以上 | invalid | unknown（ハッシュなし） |
			| 64バイト以内の安定した全バイト | 形式違反なら invalid、有効ならなし | classify_static_digest の current / known-old / unknown |

			安全性・変化の検査を長さや構文の判定より優先する。初回の ENOENT 以外の失敗や観測済みの実体の消失を missing に落とさない。lexists の偽だけで補充を許可しない。判別に例外文の部分一致を用いない。update 用に原因の例外種別も保持する。版印の生バイト・任意の例外文を版診断へ渡さない。
			"""
	}
	"D-03": {
		title: "対象を決めた後で show の既存結果に追加する"
		satisfies: ["R-02","R-03","R-04","F-01","F-02"]
		text: """
			commands/runtime_dispatch.py の OS・実験保護、installation_context（--target と --project の整合、厳密な Git root）、require_migrated、--expect-current 指定時の canonical_worktrees.install_with_expectation を通したままにする。両経路の install_static_assets で --expect-backend の拒否と package_static_assets による配布元検証を保つ。未導入の Git root は期待値指定なしの show で調べられる。schema 3 や期待値違反など先行拒否時は版通知を足さない。
			show の版印行だけ D-02 に置き換える。workspace は inspect_json_file の従来の観測、assets は inventory 順の {path, classification}、ほかの資産は従来どおり。FamilyData("installation", data) の result に version_file（文字列または null）、relation、reason を常に足す。既存の package_version は従来の __version__（不在時の固定の代替表示を含む）、target、created_paths、changed_paths、retired_paths、backup_path は従来どおり。比較結果に応じて D-04 の warning を付けるだけで exit は変えない。show の内部成功は succeeded。公開時は commands/runtime_dispatch.py の _render_result に任せ、通常は succeeded、--dry-run は text・JSON とも planned とし、後者の result には can_apply=true、blockers=[] が加わる。これは閲覧の計画であり update の許可を示さない。先行失敗を planned に変えない。未知の他資産を版の理由にしない。
			"""
	}
	"D-04": {
		title: "一行の案内と JSON を同じ観測から作る"
		satisfies: ["R-02","R-03","R-04","F-01","F-02"]
		text: """
			application の版専用ヘルパーで Diagnostic を組み立てる。方向既知の差は SPEC_DOCK_VERSION_MISMATCH、判定不能は SPEC_DOCK_VERSION_UNVERIFIED。show は一致以外で warnings に1件、update は D-05 の方向拒否時だけ error とする。details は target（解決した絶対 root）、path（固定相対パス）、expected（有効な本体）、actual（有効な版印）、relation、reason、next_step。使えない値は null。update の版拒否は OperationResult、DiagnosticData、failed、exit_code=3、effects=[]、RecoveryInstructions に next_step 1件、can_resume と can_rollback は false。JSON は render_json_v2 の既存の秘匿処理を通す。独自の print をしない。
			人向けは通常の stdout 要約を残し、stderr に warning または error、角括弧のコード、対象・両版または不明、向きまたは理由、next_step を一行で出す。presentation/envelope.py の render_text において当該2コマンドかつ当該2コードだけ専用整形に通し、同じ次手の recovery 行だけ抑える。シェル用の引用が _text_escape の JSON エスケープで変わらないよう、redact_text と非表示文字の安全化を行う。通常パスは shlex.quote、制御文字・行区切り・非表示文字・秘匿処理で変わるパスは案内では対象を伏せ、確認した root を別途設定する "$ROOT" の形にする。パスをコマンドとして解釈させない。canonical check は同名コードでも形・経路を変えない。並行の iss-00758・00761 と共有する描画全体や診断コード表を作り替えない。

			次手の優先順（/p は通常の例）。案内だけでコマンドは実行しない。
			1. 本体不明または本体が古い場合は、環境担当が対象を照合して検証済みの対応 wheel を選び、設定済みの場合だけ uv tool install --reinstall "$WHEEL"、spec-dock --version で確認。版印由来の URL や引数を生成しない。新版が unknown でも配布物を下げず、現物の手動照合を促す。
			2. show で宣言なし・不正、writer 非対応、版印不明、または更新対象に unknown / unsafe がある場合は配布物の適用を案内しない。未導入なら spec-dock installation init --help で前提を確認。他は退避・手動照合、実体や権限の復旧後に spec-dock installation show --target /p --json で再確認。欠損補充も対象と許可を確認してから。先行する show の失敗は元の診断を残す。
			3. それ以外の checkout_older では「凍結・未確認を除く更新対象なら spec-dock installation update --target /p --dry-run で確認、承認後は --dry-run を --backup-dir "$BACKUP" --yes に変更」。BACKUP は全 worktree・Git 管理領域・パッケージ領域外の物理親に選んだ未使用の絶対パス。show は退役先や更新可能性を保証しない。
			"""
	}
	"D-05": {
		title: "対象資産を走査する前に逆向きを拒否する"
		satisfies: ["R-01","R-03","R-04","R-05","F-01","F-02","F-03"]
		text: """
			update_static_assets の update だけ、resolve_context、require_writer と宣言入力の捕捉後、対象の他資産より先に D-02 を実行する。パッケージの検証は対象の走査に含まない。dry-run、適用、確認・保全先指定の有無で順を変えない。
			- package_invalid または package_older は D-04 の拒否。後者は新版の digest が未知でも同じ。ほかの拒否より優先するのはここから後の検査だけ。
			- 有効な本体で版印が missing なら inputs に None を置き作成対象とする。invalid は未知改変と同じ手動照合、unsafe は不正実体、changed は入力変化として PRECONDITION_FAILED / 3。unreadable は LOCAL_IO_FAILED / 5。版エラーで塗り替えない。他資産や Git の固有の失敗も従来どおり。
			- match / checkout_older は捕捉した FileSnapshot を inputs に保持し、その digest で照合する。current は保持、known-old は置換、unknown は手動照合で停止。版印を通常ループで再取得しない。不整合な配布元からの逆更新を避けるため有効な本体と同梱版印の完全一致、版印1件・更新対象であることも書込み前に確認し、違反はパッケージ不正として PRECONDITION_FAILED / 3。正式配布物での一致は配布試験でも確認する。
			他の非 init_only 資産と package_retired_assets の確認、リンク経由の旧ホストスロット除外、Git の worktree 一覧、保全先、変更時の --yes を維持。変更なしなら従来の planned / unchanged。更新中も verify で既存の writer・root・clone・HEAD・branch・一覧・保全物・入力を照合する。版印は同版のままの場合も含め、安全な欠損または同一 snapshot を再検査する。変更なしで返る場合も版印の変化を成功扱いしない。観測以降の交換を検出したら停止し、新しい値でやり直さない。
			"""
	}
	"D-06": {
		title: "単一の実行順から予定、実績、未試行を記録する"
		satisfies: ["R-04","R-05","F-02","F-03"]
		text: """
			更新用に、版印以外の変更（従来順）→退役（従来順）→変更が必要な版印の一列を確定する。欠損は installation.create、旧版は installation.change、退役は installation.retire。uninstall には方向検査も並べ替えも適用しない。
			変更ありの dry-run は planned / 0。effects は backup の後にこの列を置く。planned_paths は作成・置換だけを抽出し版印を最後に、planned_retired_paths は退役だけを抽出する。別配列間の順序は effects が示す。適用時は従来の create_verified_backup で置換・退役する元の全バイトと mode を保全し復元検証する。欠損の元ファイルは作らない。保全成功後にだけ同じ列で publish_file / retire_file を呼ぶ。必要な親作成の installation.directory は実際の位置に記録。個別の完了ごとに inputs を公開内容と照合した snapshot または退役済みの欠損へ更新し、次の変更前と最後にも verify。changed_paths、created_paths、retired_paths はそれぞれ確認済みの実績。CLAUDE_SKILL_LINK_MISSING の計画時・適用時・部分時の既存条件を保つ。
			外部効果前の失敗は既存の failed。MigrationBackupIncomplete や保全後の中断は INSTALLATION_INCOMPLETE / partial / 6。backup_verified、restore_verified、backup_path と backup の succeeded / unknown を維持。保全未完了なら全操作が not_attempted。公開・退役で FilePublicationIncomplete / FileRetirementIncomplete は confirmed なら succeeded、未確認なら unknown。残存候補は installation.stage の unknown。未実行の各項目は同じ列の順で not_attempted を一度だけ載せる。確認済み効果を消さず、未確認を実績配列に混ぜない。退役後に版印が失敗した場合も退役実績を残す。
			成功は最後の検証まで通ったときだけ。担当が終了値、show の非 init_only 各行、再度の dry-run の退役を含む残差なしを照合する。show 単独では退役残は分からない。中断時は候補・保全先を残し、現物を調べてから別の明示操作として復旧する。
			"""
	}
}
compatibility: "show の追加項目と警告、update の先行拒否と順序が公開差分。CLI の版表示、既存の資産分類語彙、CI のコミット検査、その他のコマンドは変えない。"
risks: ["一ファイル単位の検査と置換にとどまる。最終照合後の第三者の変更は防げず、複数ファイルのトランザクションではない。", "古い本体に新しい拒否を遡及適用できない。旧 CLI での復元を行わない。"]
