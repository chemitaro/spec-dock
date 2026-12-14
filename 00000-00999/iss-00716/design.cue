package spec

current: """
	基点 cab7e8e1b00c8a22725ec648a43dccecc97f5b07（0.9.16）。以下のパスは src/spec_dock/runtime/ 起点。
	infra/experiment_marker.py は spec-dock/.agent/experiment.json の存在で保護する。JSON object は3値がなくても valid、読取不能や判定不能も保護する。
	commands/runtime_dispatch.py の _entry_experiment が cwd の Git 根と明示対象（根取得失敗なら祖先）を見て、確定した根も application/canonical_experiment.py の ExperimentAdmission.check_root が宣言より先に検査する。
	許可は canonical status・workspace doctor・worktree list/show の4つだけで、入口と根の両方で印を認識する必要がある。help等は対象外。
	application/canonical_link.py は main と対象の印を拒み、link_after_command は印を見れば警告して skipped。open_write_session と require_linked にも拒否がある。
	canonical_status.status_of は実験でも診断し、link に印と警告、tools/access は skipped。render は実験内の案内を EXPERIMENT_RECOVERY にし、
	通常側の worktree remove/bootstrap の保護拒否では iss-00729 の redirect_link_guidance により印由来のリンク案内を除き EXPERIMENT_PROTECTED_RECOVERY を残す。
	"""
target: "通常checkoutの統括だけが5操作を行う。実験の作成記録と現物を照合して編集先を返し、実験内の既存の許可一覧は変えない。"

design: {
	"D-01": {
		title: "公開CLIと権限の境界"
		satisfies: ["R-01","R-03","R-04","R-05","R-06","F-01","F-02"]
		text: """
			spec-dock experiment の下に次の5つを設ける。
			- create ID ISSUE --path W --base BASE [--yes]。W は新設する製品worktreeの絶対パス。ID は exp- に続く英小文字または数字1字と英小文字・数字・ハイフン0〜58字。ISSUE は既存パーサで正規化した iss のみ。
			- list、show ID、diff ID。ID は完全一致。選択中のScopeやbranchから補わない。
			- remove ID --path W [--save | --discard] [--yes]。W は登録した絶対パスとの一致が必須。保存先はD-06で固定。
			cli/catalog.py・options.py に語彙、引数、help、例、確認、効果、completion を反映し、変更系は create/remove のみ。
			--dry-run または変更系の --yes なしは検査のみ。実施可能なら planned（exit 0）、実施は succeeded（0）。--yes でも保護は外れない。重複する固有オプション、併用不可、構文不正、--expect-current/--expect-backend は引数エラー（2）。--offline の有無によらずローカルのみ。ほかの共通指定は既存どおり。
			commands/canonical_dispatch.py の CANONICAL_HANDLERS に登録し、通常の schema 4 の解決後に application が処理する。実験内では正しい構文なら入口の拒否を優先。独立コマンドや既存の worktree 保護の例外にはしない。
			通常の specdock.cli/v2 と文字出力を使用。data.kind=experiment、data.result は list で items、他は単一レコード（D-02、diff は patch、remove は処置と保全先を追加）。作成計画では未作成の initial と物理識別は null、予定パスと確定した入力を表示する。文字でもID、状態、対象、両パス、両SHA、変更の有無、処置を識別でき、diff はパッチ全体も返す。
			effects は新設・保全・削除する実体と記録に対し種類・対象・予定か実績かを示し、読取と変更前拒否では空。失敗時も適用済みの効果を succeeded、適用の有無を確定できない効果を unknown として effects に載せる。creating の予約、保全先の新設、removing への更新、Wの削除もそれぞれ効果に含む。
			通常解決の既存エラーを維持する。実験処理の失敗時は、effects に succeeded または unknown が一つでもあれば status=partial、exit_code=6。どちらもなければ status=failed とし、未知IDは EXPERIMENT_NOT_FOUND（exit_code=4）、不正な入力・重複・不整合・保全必須・競合は EXPERIMENT_BLOCKED（exit_code=3）、I/O・Gitの実行障害は EXPERIMENT_IO_FAILED（exit_code=5）。partial でも同じ原因に対する error.code を保つ。presentation/envelope.py の共通判定に例外を設けない。
			どちらの失敗でも理由・ID・段階・分かる残存先と統括による確認手順を返す。実験のリンク修復・権限拡大を勧めない。
			"""
	}
	"D-02": {
		title: "clone単位の台帳と二つの印"
		satisfies: ["R-01","R-02","R-03","R-05","R-06","F-01","F-02"]
		text: """
			infra が製品の実 Git common dir 直下の spec-dock-experiments/v1/records/<ID>.json を管理する。正本用の登録簿とは独立。親から実ディレクトリ、所有者専用、ファイルは単一リンクの通常ファイル、同ディレクトリで排他作成または一時ファイルを同期して原子的に更新する。読取時は何も作らない。
			記録は version=1、experiment_id、issue、ancestors（近い順）、構造の fetched_at、worktree=W、sidecar=S（W/spec-dock/.agent/experiment-spec）、base（正本）、initial（sidecar）、code（製品）の完全SHA、phase、物理的な識別情報（clone、W、worktree管理ディレクトリ、S とその .git の実パス・device/inode）、省いたリンク一覧、保全先と処置。作成途中・計画の未確定値だけ null 可、保全なしの保全先も null。
			W と S の各 spec-dock/.agent/experiment.json に UTF-8、64 KiB以下、単一リンクの通常ファイルで {version:1, experiment_id, base, sidecar} を同じ値で書く（後3つは文字列）。S は別のGit根なので自身にも印が必要。S の印は .git/info/exclude で無視させ（同じファイルで正本標準の **/.workbench/* も README.md を除いて無視）、仕様の木・パッチから外す。
			既存の印の読取・拒否はそのまま。実験の操作では印だけを権限の根拠にせず、台帳の形、IDとファイル名、絶対パス、物理識別、Gitの登録と双方向の参照、S の独立性・初期commit、両方の印の完全一致、W/spec-dock/initiatives のリンク文字列（.agent/experiment-spec）と実体を再検査する。破損値を操作先にしない。
			全5操作を同じcloneで直列化する。例は common dir 自体の開いたfdへの非待機 flock（競合なら3）。通常の同期はこの排他に依存しない。実験の外部編集は観測・削除の前に止め、作成・削除中のWには他の利用者やツールを入れない。管理者とcloneを信頼し、悪意ある同時差替え・生のGit・OS操作の強制阻止は保証しない。
			"""
	}
	"D-03": {
		title: "読み取り専用のBase確定と分離した展開"
		satisfies: ["R-01","R-02","R-06","F-01","F-02"]
		text: """
			create のみ require_linked で正しい正本を必要とする。BASE は開始時に観測した spec-dock/canonical の HEAD と一致する完全なcommit ID。呼出元の製品 HEAD も固定する。どちらもローカルで読めること。開始後に同期が進んでも木は固定した値から読む。
			infra/github_snapshot.py の SnapshotStore.load で同じリポジトリの保存済み構造を1回取得する。StructureSnapshot の Issue と parent の列を検証（Issue→Epic→Initiative、親なしで終了可）。欠落・異常・循環・種類不一致なら停止。時刻と採用した列を返す。これはGitHubの最新性や過去の親の証明ではない。必要なら統括が通常側で別途更新してから開始する。
			domain/canonical_layout.py の千番帯と正規IDで対象を引く。BASE の tree を部品ごとに検査し、対象と祖先の各ディレクトリに requirement.cue または requirement.md の通常ファイルが必要。ls-tree -z と cat-file 相当で通常blobの内容と実行ビットだけを新規に複写する。実在する artifacts/rules.md 等も含め symlink はすべて列挙して省き、たどらない。gitlink、境界の非tree、.git 相当の名前、不正な相対名、非UTF-8、実FS上の衝突は拒否。作業ツリー・export置換・hardlinkを使わない。
			W は既存の物理親直下の未使用名。絶対パスの各部品を検査し、別名・symlink・..・既存物（切れたリンク含む）・登録済みパス・他のGit作業域やGit管理領域、正本、同期用state rootと重なる配置を拒否。製品の木は schema 4 で spec-dock が実ディレクトリ、.agent と initiatives 以下に追跡物がないことを先に検査する。
			infra のGit実行は対象と環境を固定（Git転送用環境変数を除去、hooks・外部フィルタ・遅延fetch・置換ref・自動保守・submodule再帰・任意のindex更新を無効化、必要時は非対応構成を拒否）。製品の信頼済み通常cloneを対象にし、部分clone・sparse checkout・外部処理を要する構成では作成しない。S は空のtemplateで git init、remote・alternates・共有objectなし、初期commitは固定のローカル著者で署名不要。全対象blobを無視規則に関係なく原値でindexに入れ、木の一致を確認する。
			"""
	}
	"D-04": {
		title: "作成・観測・中断からの回収"
		satisfies: ["R-01","R-02","R-03","R-05","F-01","F-02"]
		text: """
			検査後にIDとWを creating で予約し、git worktree add --detach --no-checkout で新設する。Wの印を宣言の展開前に置き、制御パスを上書きせず製品を展開。追跡ファイルの内容・種類・modeを生の木と照合し、変換が必要なら停止する。S を作り印と仕様を置いて初期commitし、最後に相対リンクを新設。製品Gitの check-ignore（印・S・リンク）が各対象で成功し status が空であること、D-02の照合と初期木・index・実体の一致（空差分）を確かめて ready にする。work start、通常worktreeの後追いリンクやbootstrapは使わない。
			list は台帳だけを起点にID昇順、台帳未作成なら空。show は一件。削除完了後の記録は返さず未知扱い。未登録の手製の印は既存の保護だけが効く。ready は現物を再検査し、state=ready とD-05の編集状態を付す。欠損・不一致なら state=missing/invalid、編集不可、理由と登録先を返す。creating/removing はそのまま未完了として残存先を報告。これらも読取自体が成功すれば0。台帳自体の破損や読取不能は成功の空一覧にしない。diff/remove は照合できた ready だけを対象にする。
			作成・削除の途中で障害が起きたら自動的に消したり続行したりしない。強制終了後も予約が残る。統括が台帳・Gitの登録・印・保全先を突き合わせ、残ったWとSを別媒体にコピーし、保全を確認する。未確定の登録を手で ready にしない。回収後の再作成は別ID・新しい場所で行い、孤立した管理情報の修復は個別判断とする。
			"""
	}
	"D-05": {
		title: "作成直後の仕様と現在のファイルを比較する"
		satisfies: ["R-03","R-04","R-05","F-01"]
		text: """
			対象は S の固定したScopeディレクトリ内の通常ファイル。初期木・HEADの木・stage 0・実ファイルをパス、バイト列、実行ビットで比較する。初期・HEAD・index のいずれかで追跡したパスと、Gitで無視されない新規を合併し、最終値はディスク（消えたら削除）。追跡履歴のない無視対象は除く。rootの .git と管理用の印は除外。symlink、hardlink、特殊ファイル、入れ子Git、競合index、範囲外の仕様追加、初期commitがHEADの祖先でない場合は不整合。読取はリンクをたどらず、Gitのindex、object、実ファイルを更新しない。
			list/show と remove の変更判定には、committed（HEAD≠initial）、staged（index≠HEADの木）、unstaged（追跡済の実体≠index）、untracked、ignored（管理用以外の無視対象あり）を別々に返す。いずれか真なら保全対象。diff は相殺された履歴を示すものではない。
			patch は版1のJSONの操作列。初期と最終で異なる相対パスごとに、削除は {op:delete,path}、新設・置換は {op:put,path,mode,content_base64}（modeは100644/100755の文字列）。削除群の後にput群、各群はUTF-8バイト順。空なら []。復元は初期木の新しい複製で削除後に不要な空ディレクトリを除き、親を作って原値で置く。rename、バイナリ、改行のある名前、ファイルとディレクトリの交替にも同じ規則を用いる。
			"""
	}
	"D-06": {
		title: "保全を確かめてから一つの実験だけを削除する"
		satisfies: ["R-02","R-04","R-05","F-01","F-02"]
		text: """
			製品側は登録された同一cloneの別のdetached worktree、作成時のcode、非ロック、選択記録なしが必要。HEAD・index・実ファイル・未追跡・無視対象を照合し、変化や不明点があれば --discard でも拒否。製品の既知の管理物（.gitファイル、印、リンク、S）だけを検査済みとして除外。無視・skip-worktree・assume-unchanged・時刻キャッシュで変更を隠させない。別の登録やマウント、Sに別worktree、追加のref・stash、操作途中やロックがある場合も拒否する。
			変更ありで処置なしなら拒否。--discard はSの案・履歴・無視ファイルも捨てる明示指定で、製品変更は捨てない。処置なしを認めるのはD-05の全フラグが偽で、追加データがない場合だけ。判別のため作成時のS全体の相対名・種類・モード・内容のダイジェストも登録する。Git内部だけの差異でも一致を確認できなければ --save か --discard を要求する。dry-runと実行の両方で消える範囲と処置を返す。
			--save は台帳と同じ v1/saved/<ID>/ を排他で新設（実験外、非公開、既存物やリンクは拒否）。記録の写し、patch、S全体の独立コピー（無視ファイル・.git・indexも含む）を保存する。S全体でリンク・特殊ファイル・外部参照を拒み、各相対パス・種類・モード・SHA256の一覧を再読比較し、コピーのGitの完全性と初期木＋patchの復元一致を確認して同期する。保全物は自動削除もpushもしない。無視ファイルを含むので公開しない。
			--save の場合、処置を記録して removing にする前に保全を完了し、保全失敗は ready のまま残存先を報告。途中の保存物は上書きせず統括が退避する。削除直前に対象・製品・S全体と処置の根拠を再照合し、変化があれば停止。removing に遷移後、照合したWだけを通常の統括側からネイティブの git worktree remove --force で外す。登録と実体の消失を確認して removed を記録する。IDは再利用しない。既存の worktree remove/bootstrap の保護、他の登録、ブランチは触らない。途中失敗はD-04。
			"""
	}
	"D-07": {
		title: "配布案内と実行者の手順"
		satisfies: ["R-01","R-02","R-04","R-05","R-06","F-02"]
		text: """
			配布元 assets/spec_dock/docs/canonical.md とCLI helpに入口・制約・例・回収方法を示し、配布目録を合わせる。
			統括は目的・仮説・変更範囲・保つ条件・評価方法・予算・停止条件を固定し、通常側でBaseと構造を確認、create、show、実パス・リンク・両印を照合する。実験仕様を独立レビューする場合はS内の実パスとsha256を明示する。
			本稼働は実験WをcwdとするCodex workspace-writeに限定する。実際のprofile・書込可能範囲・承認経路・ネットワークと資格情報を検査し、同等の使い捨て環境でSの編集とcommitが可能で、正本・他実験の直接変更、GitHub更新ができないことを確かめる。自動承認を含め昇格できる、または実効権限が不明なら使い捨て環境か統括の手運用に限定する。iss-00719 で昇格要求がなかったことは強制の証明にならない。Claude Codeと未実測のAntigravityは本稼働不可。
			実験担当は昇格、正本への書込、gh・push・remote追加、印やリンクの変更、SpecDock書込や一般の復旧手順、強制掃除を行わない。統括は終了後に正本HEAD・状態・remote、登録簿、リンク、印、製品、他実験、選択とGitHubの状態・ラベル・担当者・依存、Sのremoteなしを事前値と照合し、予期しない差異は停止・調査する。これは統括の別途の観測で5操作は通信しない。
			統括はdiffを確認し、採用は iss-00717 に渡す。製品変更を別途回収し、remove の計画を確認して --save --yes で保全する。git clean -ffdx や直接のworktree強制削除では印と仕様を失いうる。保全なしの掃除をしない。保全物もcloneごと消せば失われる。
			"""
	}
}
compatibility: "既存の通常checkout・手製の印・診断と復旧の契約は維持。手製の印からの台帳作成、共有カタログの移行、workerの起動や設定変更はしない。"
