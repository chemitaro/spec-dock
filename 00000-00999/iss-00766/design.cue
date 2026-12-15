package spec

goals: ["元の受付を一か所に集める。実際に切り替える commit や操作先が確定する地点で二度目の判定を行い、操作済みの事実を失わない。"]
current: """
	基点 e049501bcd0c6d29adb0d5cbaa1cb37f84ccf133。src/spec_dock/__init__.py が importlib.metadata.version から得る __version__ を cli.py と runtime/cli/options.py が --version に使用する。配布元 assets/spec_dock/system/spec-dock-version は 0.9.17 と LF、assets/static-inventory.json に現行と過去の digest がある。
	runtime/infra/static_assets.py は SHA-256 で current / known-old / unknown / missing を判定する。application/direct_installation.py の show は読取りの安全性も含む資産分類と版比較を別々に返す。direct_static_update.py の update は逆更新を防ぐ。uninstall は update と同じ関数へ入るが方向検査を通らない。
	commands/runtime_dispatch.py は commands/canonical_dispatch.py の VERSION_POLICY を閲覧通知に使用。変更にはまだ適用しない。切替後に Git と選択を確認する処理も版は見ていない。
	"""
target: "既存の観測・経路表・公開形式を共有する。業務ハンドラ内だけで止めると GitHub 照会等に間に合わず、resolve_context 全体で止めると復旧や他の作業ツリーの参照まで巻き込む。"
design: {
	"D-01": {
		title: "通常受付と uninstall の分岐"
		satisfies: ["R-01","R-05","R-06","F-01","F-03"]
		text: """
			cli の構文・utility、dispatch の OS、_entry_experiment、先行ハンドラ、installation、raw doctor、通常の解決の順を維持する。先行が結果を返した場合や例外では再分岐しない。未登録または None の場合だけ後続へ進む。
			通常は resolve_context 成功後、dispatch_canonical の直前に VERSION_POLICY[("canonical", command)] が change のとき検査する。read の observe と render は従来どおり。解決した context.root（--project は厳密な Git root、無指定なら cwd の属する root）だけを見る。実験・不正宣言・schema 3・catalog 内の既存の解決エラーを優先。writer、期待値、業務固有の offline 制約、確認などハンドラ内の検査は一致時にそのまま通す。
			installation は installation_context で PATH / --target と --project の整合、実体と実験保護を確認し、require_migrated の直後、--expect-current の分岐前に policy の uninstall だけ検査する。require_migrated は明確な schema 3 だけを拒否する。従来ここで解釈しない宣言の詳細は一致後に既存経路で検査。install_with_expectation、install_static_assets、資産列挙、バックアップの前に拒否できる。
			application で元と別 root に共通の判定を用意。spec_dock.__version__（None は空相当）、infra/version_marker.observe_marker と version_guidance.compare_observation、domain/installation_version.compare_versions を再利用。親を含むリンク拒否、単一リンク通常ファイル、読取り前後の同一性、最大64バイト、ASCII 数値3成分と末尾 LF 一つを維持。match だけ通過。全資産列挙や別環境の版取得、通信、キャッシュ書込みは追加しない。判定は診断または通過を返し、入口は拒否結果を共通 render に渡して即時終了する。
			"""
	}
	"D-02": {
		title: "対象と例外を経路単位で固定する"
		satisfies: ["R-01","R-03","R-06","F-02","F-03","F-05"]
		text: """
			全84 leaf に対する iss-00765 の表を使う。判定は処理した経路に付く。計画・確認の段階や CI 変数では変えない。
			| 経路 | 動作 |
			|---|---|
			| 通常 change 41件 | scope create・import github 各3種、edit / move / close / reopen / delete、active set / clear、work start / finish、branch create / switch、dependency add / remove、artifact create / import file、experiment create / adopt / remove / request / record、worktree create / bootstrap / remove、canonical link / sync / accept / restore / resume / remove、todo add / update / done / snooze / cancel / reopen を停止対象にする |
			| 通常 read 27件 | 元の結果に警告を一度だけ付ける従来の処理。名前を省いた dashboard summary / hide / show、単一対象の todo list / show、workspace sync、scope render も維持 |
			| 先行16件 | canonical sync --registered（loop・detach を含む）、unregister、pr link / gate、名前付き dashboard と list / serve / service 群、横断 todo list / show は独立。単独 sync だけは先行が辞退し change に進む。todo settings は解決時のみ警告。canonical check は指定 commit の既存検査だけ |
			| その他 | help・版・補完、宣言が解釈できない既存の doctor --raw、実験用の許可済み診断は従来どおり。実験に版の補修を案内しない |
			| installation | uninstall は D-01。init は導入前比較なし、show は既存の分類・通知、update は既存の方向・保全検査。--expect-current ありでも復旧経路を二重検査しない |
			update では本体不明と逆方向を既存の版エラーで拒否し、既知旧版・欠損・同版は既存手順に従う。未知改変や危険な入力、確認・保全の不足を通さない。判定と資産の同一性を混同しない。
			二つ目の版を求める範囲は親 D-02 の切替3操作と明示した bootstrap / remove。共有カタログ、実験専用の領域や他 worktree の予約を一般の作業 root として走査しない。canonical link の main へのリンク整備や canonical remove の他 checkout のリンク除去は既存の clone 単位の付随処理。元の受付が止まればいずれも実行せず、元が通れば従来の個別保護・対象選択を保つ。全リンク先の版一致までは保証しない。
			"""
	}
	"D-03": {
		title: "固定した commit の版印だけをローカルに読む"
		satisfies: ["R-02","R-05","F-01","F-02","F-03"]
		text: """
			infra に commit 用の読取りを置く。引数は元の root、既存処理が parse_commit_oid で固定した完全な tip（40 または64桁）、timeout。VERSION_FILE を定数で使い、Git の tree の各成分を順に限定照会する。中間は tree、末端は通常 blob（100644 / 100755）のみ。リンク・gitlink・異種は unsafe、不在は missing、応答不正・読取失敗・時間切れは unreadable。曖昧な結果を採用しない。
			例として ls-tree -z の完全な名前・mode・type・OID を検証し、blob OID で cat-file の種別とサイズを検査してから同じ OID の生バイトを読む。64バイト超は本文を取得せず invalid、長さ不整合は changed。filters、textconv、パス展開、シェルは使用しない。sanitized_git_environment で外部の Git 上書きを除いた後、検査専用に lazy fetch と replace を無効にする（GIT_NO_LAZY_FETCH=1、GIT_NO_REPLACE_OBJECTS=1。lazy fetch 抑止を保証できない旧 Git の promisor 構成では取得を試さず unreadable）。他の Git 操作の環境は変えない。
			比較は同じ compare_versions に bytes または失敗理由を渡す。版の読取り固有の障害は D-06。先行する tip 解決・既存の Git 検査自体の失敗は元の診断を残す。新規の照会に Git の生出力や不正な版印を診断へ流す経路を作らない。
			"""
	}
	"D-04": {
		title: "切替の計画、実行、実体の確認"
		satisfies: ["R-02","R-04","F-03","F-04"]
		text: """
			次の全経路で D-03 を dry-run 成功と最初の変更の両方より前に置く。一致しない場合はリンクの追処理にも入らない。後続の実行は同じ tip を使う。可変の branch は直前に照合し、消失・移動を検出したら従来の変更検出と同様に停止し、別の tip を承認し直さない。照合と Git 操作の間にも競合はあり得るため、操作後の HEAD・branch・実体検査を残す。
			1. canonical_work.start_work は readiness、期待値、既存 --branch または新規 --base の解決、refuse_specs_at を経て検査。計画が unchanged でも対象。StartLock 内で既存の現物、予約、選択、tip の再照合を維持し、実行前に元の版も再確認。作成済み branch の照合後に checkout。checkout 後は固定 HEAD と branch を確認して現物の版を再検査する。選択を消す直前、公開直前（消去後の再確認を含む）にも照合。unchanged の場合を含めて追処理前に現物を確認し、検出したら _follow_up_links と _mark_in_progress を行わない。
			2. canonical_branches.branch_operation は switch の既存 tip を refuse_specs_at 後に検査。_switch の StartLock 内で占有・選択に加え _branch_tip と元の版を再照合し、同一 branch の unchanged も確認して返す。checkout 後は固定 HEAD・branch と現物の版を確認してから成功にする。branch create の base には版検査を足さない。
			3. direct_worktrees.create_native_worktree は --base の固定後、親ディレクトリの作成より前に検査。verify_source で元の版も再確認し、生成 branch の actual_tip は add 前に照合。add 後の登録・HEAD・branch 照合時に新 root の版を確認。canonical_worktrees.create_worktree_and_link は不適合なら link_after_command を実行しない。既存の同版で宣言が旧式・欠損の起点は従来どおりリンクを省いて警告する。
			切替後は通常の dirty 検査だけで終えず、対象が同定できた段階でそれより先に版を再検査。Git 自体が失敗した場合や対象同定に失敗した場合は既存の失敗観測を優先する。変更前の読取りには既存の構造 snapshot の取得・更新があり得る。入口での拒否と区別する。
			"""
	}
	"D-05": {
		title: "hook と削除に使う対象を検査する"
		satisfies: ["R-03","R-04","F-01","F-03","F-04"]
		text: """
			canonical_worktrees の _refuse_catalog、writer、確認、offline 制限、期待値等の既存順を保つ。最初の参照解決だけを信用せず、最終的に resolve_native_target で選び DirectoryIdentity で保持した entry.path に対してカタログ・実験保護を再確認し、現物を D-01 と同じ方法で検査する。元と同じ実体でも実行直前の確認は省略しない。削除対象や hook 先に新たな workspace 宣言は要求しない。
			bootstrap は direct_bootstrap._bootstrap_captured_target の Makefile 捕捉前に対象を検査。再捕捉、元の選択と実体の確認を維持し、dry-run 成功または run_make_init の直前にも保持した対象と元の版を照合する。hook 開始後の成否不明は既存どおり。
			remove は direct_worktrees._remove_captured_worktree の main / bare / 自分自身などの拒否を保ち、対象の dirty 検査前に版を判定。verify_source と verify_target に再照合を組み込み、計画前・unlock 前・remove 前（解除後も）に検査する。対象保護、保持した実体、登録、HEAD、flags、ignored の再検査を弱めない。--discard-ignored や --unlock は免除にならない。
			"""
	}
	"D-06": {
		title: "停止結果と手動での復旧"
		satisfies: ["R-01","R-02","R-03","R-04","R-05","R-06","F-01","F-02","F-03","F-04","F-05"]
		text: """
			application/version_guidance.py の診断を共有する。差は SPEC_DOCK_VERSION_MISMATCH、判定不能は SPEC_DOCK_VERSION_UNVERIFIED。error.details に target（検査した root、commit なら元）、path（VERSION_FILE）、expected（本体）、actual（版印）、relation、reason、next_step と今回の停止箇所 location（source / commit / bootstrap / remove / after_checkout）を置く。commit 検査と切替後の実体には commit（固定 SHA）も付ける。取得不能値と方向既知時の reason は null。判定不能では package_invalid を優先し、他は missing / invalid / unsafe / unreadable / changed。
			変更前の版拒否は OperationResult(command, failed, DiagnosticData(), 3) と effects 空。計画可能と表示せず、既に得た警告は維持し、同じ版警告は加えない。適用済み・不明が一つでもあれば partial / 6。start_work の mutation_started だけで決めず、_incomplete や worktree の例外処理で汎用エラーに潰さないよう、診断を明示的に渡す。既存の型付き data、観測結果、warnings と実施済み succeeded、成否不明 unknown を保持し、未着手の予定効果を not_attempted とする。実施していない選択変更を failed にしない。未開始の付随処理は効果を足さない。既に選択公開済みなら token と成立の事実を失わない。
			両方とも RecoveryInstructions に next_step と同文一件、can_resume / can_rollback は false。部分結果ではその一件に既存の現物照合（HEAD、選択、作成先、ロック等の該当項目）と再送禁止も含める。render_json_v2 と render_text の既存の秘匿・重複抑止を再利用。text の版エラー一行に箇所、対象、該当時の SHA、両版または不明、向きまたは理由、次手を含める。非表示文字・秘密を含むパスはコマンドに展開せず、確認済み ROOT の設定を案内し、安全な引数はシェル引用する。版印の生入力を表示しない。
			元・別 root の旧版は show --target で照合してから凍結・未確認・改変を除く許可済み対象だけ update --dry-run、承認・外部保全後に適用する既存の案内。削除対象は保存状態を確認し、作業ツリーを汚さない検証済み同版本体と同版の元を選ぶ方法も示す。本体が古いか不明なら環境担当が対応する検証済み wheel を選び spec-dock --version で確認。版印不明なら実体・権限と installation show で確認。commit は向きにかかわらず、例「git -C /p show <固定SHA>:spec-dock/system/spec-dock-version で確認し同版の起点を選択」。不明時は git -C /p ls-tree <固定SHA> -- spec-dock/system/spec-dock-version で確認。切替後は操作済みの現物を先に調べ、無条件の更新・再実行を促さない。
			"""
	}
}
compatibility: """
	通常の計画や work finish も止まり得る。uninstall 成功後は版印もなくなるため、再び uninstall すると従来の unchanged / 0 から missing による failed / 3 に変わる。撤去済みなら show で確認して終了し、再実行のための再導入を求めない。
	変更は provider の runtime と試験内に閉じる。既存の版コード・描画を使い回し、並行の iss-00759 の dashboard_http.py、Dashboard 資産、共有 envelope.py の変更を予定しない。
	"""
risks: [
	"既存の正常系の一部は宣言しか持たない。対象の版を fixture 作成時に用意し、切替先なら commit にも含める。異常例を成功例に変えない。",
	"確認直後の並行変更をすべて防ぐ仕組みはない。既存のロックと実体照合を保ち、差を検出した時点までの効果を返す。版一致は他資産や運用上の許可を保証しない。",
]
