package spec

current: "tests/conftest.py の session fixture は対象外のファイルや収集には間に合わない。LaunchdScheduler.ensure は print より先に plist を書き、print 不明でも bootout し得る。HOME を変えても gui/UID は共通。"
design: {
	"D-01": {title: "試験ではコマンドと書込みの両方を止める", satisfies: ["R-01"], text: """
		リポジトリ直下の conftest.py で読込時に環境へ試験印を立て、3コマンドの PATH 保護を tests/conftest.py から移す。呼出記録、終了時の失敗、環境復元を保つ。tests/ の工場差替えと個別 fixture は残す。
		infra に共通判定を置く。pytest が sys.modules にある、試験印、PYTEST_CURRENT_TEST、PYTEST_VERSION のいずれかで試験とする。root conftest がなくても同一プロセスで有効。子は継承した印で止める。収集時に起動する子にも印を渡すため本リポジトリの pytest は root conftest を読み、外部では pytest が全期間 PYTEST_VERSION を渡す版を用いる。
		本番 runner を使う LaunchdScheduler と SystemdScheduler の ensure/remove/kick は書込前に SchedulerError、照会は未確認にする。Dashboard の override、_launchctl、_systemctl、runtime_environment.detect_service_manager の両 probe も実行前に遮断。PATH 再設定でも有効。試験用には一時の保存先と明示注入の記録 runner を使い、本番の既定 runner（継承先から転送する場合も含む）を注入扱いしない。環境による解除は作らない。
		"""}
	"D-02": {title: "固定 label の使用条件を共通化する", satisfies: ["R-02","R-03","F-01"], text: """
		統括判断（2026-12-16 Orca msg_f25948c8cc8a Q1）。pytest だけでは手動再現が漏れ、root 別 label は既存の単一ジョブ、削除、ログイン時の再起動の扱いを変える。両者を避け、launchd の既存2 label を次の条件で守る。
		実 UID と対象 UID を一致させ、pwd.getpwuid(os.getuid()).pw_dir を基準 H とする。実行時 HOME と spec.home は H と実体一致、plist は H/Library/LaunchAgents/<当該 label>.plist。H より下で LaunchAgents の外へ逸れるリンク、plist 自体のリンク・非通常ファイルは拒否。比較は絶対パスで既存の親まで実体を解決し、未作成の末尾のみ許す。循環、切れたリンク、権限エラー、UID 不明では許可しない。
		spec.state_root は H/.local/state/spec-dock と実体一致なら許可。別なら上記の既存 plist の Label とジョブ種別が合い、ProgramArguments に一意な --state-root と絶対パスがあり実体一致する場合だけ許可。読めない、壊れた、重複した指定や他方の plist では独自 root を許可しない。既定 root でも従来の foreign_state_root による保護を弱めない。新規の独自 XDG は登録不可。既存利用者は同じ XDG で継続する。
		"""}
	"D-03": {title: "計画時に拒否し、実行直前にも守る", satisfies: ["R-01","R-02","R-03","F-01"], text: """
		canonical_scheduling と dashboard_service の工場から得た実 adapter に事前検査を持たせる。canonical_schedule.plan_schedule の wanted 時のみ、旧ジョブ撤去を含め needs_change より前に検査。canonical_remove は撤去予定の組立時、Dashboard は install の mkdir、uninstall のログ削除・サービス操作より前。既存の別登録拒否は維持。専用の SchedulerError 派生を application で CanonicalCommandError（R-02）に変換する。link_after_command は既存の警告変換を使う。
		LaunchdScheduler 自身も ensure の write_atomic 前、remove の照会・unlink 前、kick 前に D-01/02 を検査し、直接呼出しも守る。needs_change と observe で拒否時は実照会せず、status の読取りは従来の未確認表現を使う。request_sync_now は拒否なら False。事前検査後の状態変化で拒否したら、それ以降のジョブ操作を止め、既に行った効果は既存の partial 契約で報告する。実行時エラーの扱いは維持。配布元の help と関連ガイドに制限、診断、再現時の注意を反映する。
		"""}
}
