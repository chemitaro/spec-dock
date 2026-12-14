package spec

current: """
	b8f279b0 の src/spec_dock/runtime/ で確認。domain/lifecycle.py の observe_github_state は closed かつ completed のみを完了とする。domain/canonical_readiness.py の evaluate_readiness は作業中の阻害も保持する。tests/unit/domain/test_canonical_readiness.py に DOING かつ未解消の例がある。
	application/canonical_work.py の finish_work は保存確認と状態再読を伴い、既完了では対象の CUE エラーを警告に落とす。infra/static_assets.py の許可先に .github はない。assets/spec_dock/docs/ci/spec-dock-check.yml は版指定の参考。現行の外部作成 skill は Refs を書く。
	2026-12-13 に利用先の API で個人 private、既定 develop、Rulesets の Pro 要求、保護設定の読取権限拒否、Draft の実例、ID と接尾辞のブランチを確認。Free は依頼書の前提。Draft の可否に依存しない。
	"""
target: "作成補助 → 信頼した workflow が現況を読む → HEAD に検査 → 人または権限のある担当がマージ → GitHub が閉じる → Actions と同期が独立に収束する。"
design: {
	"D-01": {
		title: "成立条件を先に測る"
		satisfies: ["R-01","F-01","F-06"]
		text: """
			iss-00734 の証跡を製品実装の入力とする。実測の範囲を超える製品版の結合確認は iss-00739 が担う。承認された無害な公開 workflow と合成データだけを使い、各条件の成否・実行 URL・観測時刻・権限・画面・分数を記録する。実測不能も停止条件。個人トークンや課金で穴埋めしない。
			2026-12-14 の iss-00734/report.md を採用。既定 develop・自動クローズ有効で #11（本文）と #12（手動）は completed。非既定 main の #16 と自動クローズ無効の #14 は閉じず、設定を戻しても #14 は open。#11 は再開後も MERGED。既定名を決め打ちせず、自動クローズ有効を導入・運用の条件として画面で確認する。関連付けから有効とは推定しない。
			private から公開 workflow の SHA 固定呼出を確認。別の private job で GITHUB_TOKEN による blocked_by・親・状態・canonical の読取、ラベル作成・削除と #19 への投稿を確認。製品版一式の成功や全件走査時間は未検証。
			参照した一次資料（2026-12-13） [関連付け](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue)、[イベント](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)、[再起動の制限](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow)、[Dependabot](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-on-actions)。
			"""
	}
	"D-02": {
		title: "入口と関連付けの判定表"
		satisfies: ["R-02","R-03","F-01","F-02"]
		text: """
			新設 spec-dock pr link --branch NAME [--no-close] --json は副作用なしで推奨本文行・要ラベル・識別 ID を返す。通常は Closes #N、例外は空行相当（識別できれば Refs #N も可）と spec-dock:no-close。通常で ID なし・Issue 以外、またはどのモードでも壊れた候補・複数候補は非0。自動編集や Issue へのブランチ登録はしない。
			両モードとも最後の / 以降が iss-、epic-、init- のいずれかと正の番号（既存 scope_id の正規表記）だけ、またはその後に - と空でない接尾辞。domain/canonical_structure.py の parse_scope_id、branch_names_scope と照合。iss-02476、chemitaro/iss-02476、chemitaro/iss-02630-staging-gcs-stopgap は ID あり。接尾辞だけで例外にしない。ほかの位置の ID、非正規の番号や大文字など Scope を示唆する (iss|epic|init)-数字、複数 ID は曖昧として赤。候補が全くないものだけ ID なし。未取得とも区別する。
			関連付け集合 C は GitHub GraphQL PullRequest.closingIssuesReferences の手動を除外しない全ページから repo ID と Issue 番号で重複排除。Development の手動指定と本文を同じ一件として扱う。Refs、タイトル、本文正規表現では代用しない。下表は以下の共通検査を全て通ったときの条件。非既定宛ては本文キーワードが無視され得るため、必ず C を再読し、宛先変更時にも再検査。
			
			|no-close|宛先|ID|C|合格に必要な追加条件または結果|
			|---|---|---|---|---|
			|なし|既定|一意の iss|同じ一件|開いた同一 repo の iss 型 Issue、競合なし、依存・完了前検査合格|
			|なし|既定|一意の iss|ゼロ・別・複数|赤|
			|なし|既定|epic または init|任意|赤。通常完了は iss に限定|
			|なし|任意|なし|任意|赤。通常なら改名して作り直す|
			|なし|非既定|あり|任意|赤。途中なら例外に変更|
			|あり|既定・非既定|一意|ゼロ|同じ開いた Scope（iss・epic・init）の依存検査合格。完了前検査なし|
			|あり|既定・非既定|なし|ゼロ|対象なしとして許可。Dependabot 等|
			|あり|任意|任意|一件以上|赤。手動リンクも外す|
			|任意|任意|曖昧・観測不能、または必要な入力不明|任意|赤または検査不能|
			
			共通検査（iss-00735 D-01 に入力と反例を定義）
			1. 対象は同一 repo の PR。fork 等の未対応経路は合格させない。#15 は C が空でもコミットの Fixes #5 で閉じた。両モード・全宛先で PR 題名と全導入候補コミットのメッセージ中の閉鎖指示を別に拒否。スカッシュの題名・本文を含む生成文面も検査する。通常の本文そのものにある対象一件の指示だけは本文由来として扱う。例外なら本文にも指示ゼロ。マージ画面での追加・改変は禁止し最終文面はマージ担当が照合する。
			2. 本文から抽出した集合 B と手動のみの集合 M の和集合が C と一致すること。#11 で本文変更後4〜5秒後に反映を観測したが上限は不明。初回だけでは通さず、iss-00735 D-01 の再読でも不一致なら不明。例外で本文の指示が残る場合や非既定宛てで C が空でも、指示そのものの違反は赤。
			3. 開いた他 PR（Draft・例外・非既定・fork を含む）も全件読み、C・M・B・コミット・マージ文面のいずれかで同じ対象を閉じ得る PR は双方赤。競合の範囲を特定できなければ全対象を不明とし、確定した赤は維持。途中の全 PR に例外を付け、最後の一つだけ通常にする。途中の無印 PR が完了条件を満たすと途中とは見抜けない。
			"""
	}
	"D-03": {
		title: "読み取り専用 CLI と既存規則の共用"
		satisfies: ["R-02","R-03","R-04","F-01","F-03"]
		text: """
			新設 spec-dock pr gate --repo OWNER/REPO --pr N --json は checkout・active 不要の読取経路。cli/commands で引数を検証し application で infra の GitHub 読取と domain の規則を構成、presentation の既存 envelope で PR 番号、HEAD、base、モード、対象、canonical SHA、観測時刻、判定、阻害 ID・理由と直し方を返す。合格のみ exit 0。規則違反と取得不能は非0かつ別コード、機密や生の入力は出さない。
			イベント payload は探索の手がかり。GitHub から現在の PR、ラベル、既定ブランチ、C、必要な構造を再取得。infra/github_structure.py の blockedBy と収まらない場合の list_blocked_by を含む全件取得を共用。期限内キャッシュでも使い回さない。GraphQL errors、欠落、403、429、部分ページ、消えた参照、種別不整合は不明。関係するデータが完全と示せることが前提。
			通常の完了対象は開いた spec-dock:issue のみ。例外で ID ありなら全三種を対象に、ブランチの種別と番号が一致する開いた Scope を解決する（例 epic-00123、team/init-00010-part）。存在・種別の不明や不一致は ID なしへ落とさず赤。両モードで解決した Scope は、evaluate_readiness(snapshot, scope_id).ready が真のときだけ通す。表示 state が DOING でも blockers や unknown があれば赤。祖先自身と継承辺、Scope の not_planned は阻害、同一 repo の非 Scope 前提は閉じていれば可。独自の依存判定は禁止。
			通常は _finish_rules の種別、require_known_descendants と require_descendants_settled 相当を読取専用で共有する。子孫は全件既知かつ completed または not_planned が必要。Issue で不正な子がある場合も不明で止める。対象の仕様を spec-dock/canonical の確定 SHA のカタログ直下 <区切り>/<ID>/ から取得。CUE なら固定 cue と配布型、信頼した既定ブランチ SHA の spec-dock/cue/*.cue を使い check_scope_documents で説明資料も検査。警告は表示、エラーは赤。明確な旧 Markdown は現行同様 CUE 対象外。欠落・混在・衝突・取得失敗は CI では赤（未同期を見逃さないため手動より厳しい）。ローカル未送信分は見えないので保存確認を作成前の手順に残す。
			"""
	}
	"D-04": {
		title: "信頼した一つの巡回処理で HEAD の結果を更新する"
		satisfies: ["R-05","R-08","F-01","F-04","F-06"]
		text: """
			公開側 .github/workflows/spec-dock-pr-gate-reusable.yml の workflow_call を呼ぶ。caller は pull_request_target（opened, reopened, synchronize, edited, labeled, unlabeled, ready_for_review, converted_to_draft, closed）、issues（closed, reopened, labeled, unlabeled）、workflow_dispatch、UTC 03:17 の日次一回。手動リンクや UI の依存変更、仕様だけの更新はイベントを仮定せず、手動と日次で補う。マージ前に変更を知ったら手動で最新結果を待つ。
			再利用側だけにリポジトリ単位の固定 concurrency group を置き、cancel-in-progress は false。途中取消で投稿やラベル処理を失わない。保留イベントが置き換わっても最後の実行は常に最新の開いた全 PR を一括再評価する。祖先と競合相手を取りこぼさず一回の起動にまとめるため。iss-00736 D-01 の時間上限と対象ゼロ時の短縮を適用し、単一の GitHub hosted Linux job 内で一覧と構造を共用し、各 PR は D-03 と同じ関数。観測した全対象の現 HEAD に Commit Status（context spec-dock/pr-gate、target_url は実行 URL）を pending → success/failure/error と投稿。issues や target イベントの GITHUB_SHA を使わない。複数の開いた PR が SHA を共有したら一つの結果に集約し、全件合格時だけ success。規則の赤は対象別 status で示し、巡回自体の成否と分ける。
			各 SHA への最終投稿直前に PR 集合・HEAD・宛先と base SHA・既定名と SHA・ラベル・題名・本文・C/M/B・全コミットとマージ候補・競合・構造・仕様 SHA を再取得して一致を確認。差異は旧観測から緑を書かず最新で再評価（再試行一回、再変動は不明）。部分失敗は影響範囲が絞れない時は全対象を不明とし、他の確定した赤を消さない。API 上限や書込拒否なら巡回 job も失敗、判明した SHA に可能な限り error を残す。書けなければ以前の緑が残り得る。利用者は最新巡回の成功・対象 HEAD・マージ欄の spec-dock/pr-gate の緑・当該 status の実行リンクを照合し、不一致ならマージ保留。実測で赤でもマージボタンは有効、赤・緑とも Checks 0。ボタンやタブの件数では判断しない。投稿上限を監視し上限到達時は新 HEAD で再検査。
			各巡回で作業中ラベル付き Scope を検索し、closed/completed と種別を直前に再確認し該当する spec-dock:in-progress だけ削除。既に無ければ成功。例外、未マージ close、再開、not_planned だけでは外さない。Issue 自体を閉じ直さず、再開後にラベルを勝手に復元しない。削除後の競合も再読して異常通知。GITHUB_TOKEN 起因のイベント連鎖には依存せず同一実行で再評価、順序逆転は次の巡回で修復する。
			"""
	}
	"D-05": {
		title: "依存更新をコミットした後で一度だけ通知する"
		satisfies: ["R-06","F-04"]
		text: """
			application/canonical_dependency_write.py の mutate_dependency で、辺が実際に変わった成功経路のみ。対象 repo のリモート既定ブランチ上の管理 caller を確認し、同じ repo の workflow_dispatch を既定 ref に送る（CLI 利用者の Actions 書込権限）。PR・SHA は渡さず D-04 で解決する。workflow_dispatch は GITHUB_TOKEN の起動抑制の例外だが、受付と実行完了を区別する。
			既存 changed=true と dependency-edge 成功を保持し、別 effect に受付、未導入で省略、失敗、不明を記録。未導入が確定なら従来どおり成功。権限による 404 を未導入と推測しない。無効化・照会失敗・応答喪失は partial/6 と通知のみの手動復旧を返す。辺を戻さず自動再送しない。dry-run、変更なし、変更失敗・不明なら通知しない。
			"""
	}
	"D-06": {
		title: "保存と独立したローカルの監査"
		satisfies: ["R-07","F-03","F-05"]
		text: """
			application/canonical_sync.py の run_cycle の保存・構造更新の後に、導入済みと確認した登録先の監査を分離。既存の保存結果を上書きせず、失敗は別に記録し次回再試行。停止中・実験 checkout・鮮度不足では書かない。各 clone の worktree を列挙し直し、同じ repo で捕捉した選択の ID と token を Start と共通の排他下で再照合。対象の未保存・未送信・競合なし、最新 completed を再確認した時だけ既存の条件付き解除とリンク追従を行う。branch、作業ファイル、他の選択、GitHub は変更しない。work finish の自動起動は再開した Issue を閉じ得るので避ける。
			導入時点以降の既定宛てマージをページ単位で遡り、通常の対象がなお open なら再読して todo。観測開始は既定ブランチに初めて caller が入ったコミット時刻を含む。初回・再開時は取りこぼしがないよう履歴を再走査し、以後は解消した対象を含む既知の対応先の状態変化も追い、未解決対象と更新 PR を重ねて取得（iss-00738 D-02）。例外ラベル、マージの有無、base、ID、関連付けの履歴を照合し、マージ時の意図を復元できない場合は誤って通常扱いせず要確認に分ける。開いた作業中 Scope は同じ evaluate_readiness の blockers を見て登録、unknown は確認不能と区別する。
			既存 todo の作成経路を使い by=agent、role=worker、kind=check、本文に機械照合キー（repo ID・Scope・種別・該当時 PR 番号）、観測理由・リンク、回答先と所要時間を入れる。カタログ排他中に未解決を再照会し一件化。人が閉じた同一事象は再登録せず、解消後の再発を新しい事象として記録。保存前に観測済みにしない。独立端末での同時発生は同期後に印で照合し重複を示す。人の回答や項目を削除しない。
			"""
	}
	"D-07": {
		title: "配布と権限の境界"
		satisfies: ["R-08","F-06","F-01"]
		text: """
			新規の provider 資産を assets/install_root/.github/workflows/spec-dock-pr-gate.yml に置き、static-inventory.json と infra/static_assets.py でその一名だけ追加。installation init/update/show/uninstall の既存の保全、既知ハッシュ、リンク拒否、手動統合の規則に従う。任意の .github を許可しない。既定ブランチに caller が入って初めて稼働する。静的導入で GitHub を書き換えないため、初回の手動起動または最初の巡回で LABEL_DEFINITIONS に加えた no-close を ensure_labels と同じ存在確認・不足時作成で用意。競合時は再読。既存ラベルを変更せず、廃止時も削除しない。作成と確認ができなければ未稼働と明示。Dependabot 設定例を配り、利用者の設定は上書きしない。
			公開済み CLI の不変コミットを再利用 workflow に固定し、それを含む公開済みコミットを caller に固定する順で公開。同一コミットへの自己参照を避ける。依存ツール・Action も SHA または検証済み digest で固定し、変更は更新時だけ。呼出先で権限を増やさず contents: read、pull-requests: read、issues: write（ラベル）、statuses: write に限定。他はなし。秘密の継承なし。対象は呼出元 repo に固定し、workflow_dispatch は既定 ref のみ。Dependabot 等で権限が狭まれば失敗として手動再走査する。
			PR の checkout、PR 由来のスクリプト・Action・キャッシュ・成果物を使わず、イベント文字列をシェルに展開しない。信頼する既定ブランチの定義と固定された配布物だけ実行。API 取得した仕様は通常ファイルかつ所定範囲内だけをデータとして隔離し、リンク・外部 import・任意設定を拒否。CUE の子プロセスはトークンなし、外部通信なし、時間・容量制限下。外部入力や秘密をログに出さない。
			"""
	}
}
compatibility: "既存手動 finish と未導入先を維持。利用先で自動クローズ設定、Actions、既定ブランチの信頼と必要権限を導入時に確認する。設定は無断で変えない。"
risks: ["最新観測とマージは不可分にできない。保護・常駐 App を前提にせず、手動再実行と事後検知で補う。", "日次起動の遅延や停止、通信不能、画面からの付け替え、設定変更で一時的に結果が古くなる。24時間以内という保証はしない。"]
