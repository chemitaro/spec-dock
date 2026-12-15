package spec

goal: "対象の観測→通常操作での通知→変更停止→更新と再開の順に、各段階を独立して検証できるようにする。2026-12-15 の本人決定 Q1〜Q5 を反映した。"
planning: """
	未起票。specdock/v1 の slices が数字のキーしか受け付けないため、下の20桁のキーは採番前の参照専用（末尾1〜4が A〜D）。Scope ID、採番予想、予約、依存登録ではない。CLI への入力や GitHub リンクに使わない。
	仕様審査の合格後、統括が A〜D を起票する。GitHub が割り当てた実 ID へ slices のキーと after を一緒に置換し、親・依存・各保証理由を実物と照合する。scope check と変更後の仕様審査を経てから実装へ進む。
	proposal は起票用の確定値。depends_on は先に完了する子を A〜D で表し、acceptance は slices の詳細を参照する。起票後の題名の正本は GitHub、保証レベルの正本は各子の requirement.cue とし、起票用の重複は置換時に取り除く。
	"""
proposal: {
	A: {
		title: "本体と配布物の版を表示し、逆向きの更新を防ぐ"
		assurance: "strict"
		reason: "公開する診断と保全済み資産の更新順序を変えるため。"
		depends_on: []
		acceptance: slices["iss-99999999999999999991"].acceptance
	}
	B: {
		title: "閲覧時に版ずれを知らせ、常駐・定期保存・CI の動作を保つ"
		assurance: "strict"
		reason: "公開出力と複数の登録先の保存・検査に影響するため。"
		depends_on: ["A"]
		acceptance: slices["iss-99999999999999999992"].acceptance
	}
	C: {
		title: "版の合わない作業ツリーと切替先への変更を実行前に止める"
		assurance: "strict"
		reason: "作業の開始・完了を含む変更の可否を横断して変えるため。"
		depends_on: ["B"]
		acceptance: slices["iss-99999999999999999993"].acceptance
	}
	D: {
		title: "凍結先を維持して本体と配布物を切り替える手順を配布し、結合を検証する"
		assurance: "strict"
		reason: "共有本体の切替と利用中の作業ツリーの互換性、凍結方針を同時に守るため。"
		depends_on: ["C"]
		acceptance: slices["iss-99999999999999999994"].acceptance
	}
}
method: "sdd。要件前に13登録の版と分類、方式選択前に CLI の分岐とコミット検査、計画前に更新の順序と常駐の再起動条件を確認した。本人の運用判断は discussions/owner-decision-01.md による。性能の優劣や全リポジトリでの更新成功を仮定しない。"
slices: {
	"iss-99999999999999999991": {
		covers: ["R-01", "R-03", "R-04", "F-01", "F-02", "F-04"]
		after: []
		session: "coord"
		text: "A｜本体と配布物の版を表示し、正しい向きに更新できるようにする。D-01・04・05。単一の show と update に限定し、通常操作の可否は変えない。"
		acceptance: "0.9.9 と 0.9.10 の両方向、版印だけ違う例、同版で他資産が unknown、未導入、欠損、不正入力、読取り中の交換を比較。show の既存分類・追加値と一行診断を照合。逆更新・未知改変・保全失敗は置換ゼロ。退役前後の障害で版印の公開順、残ったファイルと effects を照合。正常更新後は再実行で変更なし。"
		check: "uv run pytest tests/unit/domain tests/unit/infra tests/unit/application tests/integration/test_issue413_assets.py tests/integration/test_issue421_claude_skill_retirement.py"
	}
	"iss-99999999999999999992": {
		covers: ["R-01", "R-03", "R-04", "R-05", "R-06", "F-01", "F-03", "F-05"]
		after: ["iss-99999999999999999991"]
		session: "coord"
		text: "B｜対象を読むたびに版ずれを知らせ、常駐・同期・CI の既存動作を保つ。D-02〜04・06。全経路の分類と閲覧での通知を担う。変更の停止は C。"
		acceptance: "全 leaf と引数による先行・通常の両経路を表に照合。閲覧の成功・既存失敗・HTML・JSON、実験と schema 3、補完、Git 外を確認。登録先混在のサーバー・登録同期と本体交換時の exit 75 を fake 時計で分ける。作業ツリーと指定コミットを逆にした2例、既知旧版・未知・欠損で 0 / 7、利用側見本と提供側 wheel の起動経路を確認。"
		check: "uv run pytest tests/unit/commands tests/unit/presentation tests/unit/application/test_canonical_check.py tests/cli_runtime tests/integration/test_issue434_ci_check.py tests/integration/test_issue434_workflow_sample.py tests/integration/test_issue691_service_version_missing.py"
	}
	"iss-99999999999999999993": {
		covers: ["R-02", "R-03", "R-04", "R-05", "F-01", "F-02", "F-03", "F-04", "F-06"]
		after: ["iss-99999999999999999992"]
		session: "coord"
		text: "C｜版の合わない作業ツリーと切替先への変更を実行前に拒否する。D-01〜05。B の分類を共有し、この段階で停止条件と復旧例外を確定する。"
		acceptance: "本体が古い場合も含め、入口で失敗なら GitHub 呼出し・書き込み・hook がゼロ。CLI と shim の両方で終了3と一行、--json、--offline、--yes、dry-run、--project と cwd の逆転、--target 競合を確認。切替先だけ不一致、bootstrap 実行先・remove 対象だけ不一致、単独の canonical sync と登録同期の区別、実行途中の交換、進行中の finish、更新後の再試行を照合。例外で既存の実験・保全・確認条件を迂回できない。"
		check: "uv run pytest tests/unit/commands tests/unit/application tests/cli_runtime tests/integration/test_issue413_shim.py tests/integration/test_issue440_g3_git_boundary.py"
	}
	"iss-99999999999999999994": {
		covers: ["R-01", "R-02", "R-03", "R-04", "R-05", "R-06", "R-07", "F-01", "F-02", "F-03", "F-04", "F-05", "F-06"]
		after: ["iss-99999999999999999993"]
		session: "coord"
		text: "D｜凍結先を残して本体と利用中の作業ツリーを更新する手順を配布し、結合を確認する。D-01〜07。全体の受け入れ担当。実際の製品リポジトリや共有本体の更新は別作業。"
		acceptance: "help、配布元の reference_cli.md・migration.md・関連スキル、変更資産の inventory と過去ハッシュを照合。新規 wheel と隔離した既存利用先で更新表を作成し、通常・旧版・逆方向・不正・凍結・未確認・別 clone・別 worktree を含む一巡を再現。同版でも凍結または台帳未確認なら変更割当と更新発行がゼロ、本人の解除決定後に台帳を更新し再検査して再開できる。更新前後と戻した後の版・分類、PR 検査、他の root の不変、未完了の worker の扱いを証跡化。"
		check: "make lint && uv run pytest"
	}
}

rollout: """
	1. 統括は候補版・タグの入手性、配布元と wheel の版印、過去のハッシュを検証。共有本体を変える前に、隔離して導入した候補 CLI の絶対パスで対象別の show を取る。現行と一致の5件も次版では停止し得る。現在の8件だけを更新計画の分母にしない。
	2. dashboard list と各担当の worktree 一覧を併用。GM / PM が登録名、clone と root、担当、稼働 worker、版、分類別件数、凍結根拠、未確認理由、復旧先、再開可否を照合。D-07 の台帳照合を必須とし、未確認・凍結には変更を割り当てず、update の計画・適用も発行しない。未登録先は担当から補う。全登録、旧版、凍結、要対応、未確認を別集計する。
	3. 統括は切替日時を担当と合わせる。新規開始を一時控え、進行中の操作の完了、保存と選択を確認。finish まで済ませられない場合は検証済みの同版 CLI を独立環境で維持してから切替。準備できない稼働先があれば切替を延期。稼働中のプロセスは殺さず、次の起動から新しい判定が働くことを伝える。
	4. 各担当は台帳と根拠を再確認し、許可された更新用 checkout を一つずつ選択し、候補 CLI で D-05 を実施。配布物の差分を通常の PR で反映し、タグ固定の CI 結果を確認。切替準備中に版が先行した対象では同版の候補 CLI を使う。古い checkout の work start 自体が止まる場合は、事前に用意した更新用 checkout と installation の経路を使う。
	5. 予定時刻に環境担当が検証済み本体へ切替。PATH・shim の --version、Dashboard の稼働版、同期状態を確認。更新対象の各担当が更新コミットを利用中の branch に反映し、対象 root ごとに show、update --dry-run、閲覧と通常変更の計画を再検査。版一致・更新対象資産（init_only を除く）current・退役残なし・既存の拒否なしを確認できた先から再開。凍結先は版と内容を変えず閲覧を確認。
	"""
verification: """
	実装時は各子で対象を絞った Red → Green の後、同一候補で make lint と uv run pytest。外部 wheel を非 editable で導入し、使い捨ての Git、偽の GitHub、専用の登録簿・保全先、常駐の代替で確認。実製品、個人の常駐、実 GitHub を試験台にしない。
	比較の基準は D-03 の全経路、R の各 acceptance、F の回復手順。tests/cli_runtime/test_issue436_every_command.py の経路網羅、test_issue440_schema3_stops.py、test_issue715_experiment_guidance.py、tests/integration/test_issue756_release_0_9_17.py の既存保証を弱めない。切替に関する判断を D に先送りしない。
	"""
rollback: "共有本体の展開を止め、既に切り替えた先を特定する。対象ごとに保存済みの差分と保全物を照合し、更新 PR 全体の取り消しと対応する検証済み本体を組み合わせる。旧 CLI の update で新資産を上書きしない。部分結果と未知の効果は手動確認し、凍結先・無関係な clone に波及させない。提供側の変更は依存の逆順で戻す。"
exit: "Epic の完了は本人の回答反映・仕様審査・実 ID への対応付け、各子の審査と試験、D の統合証跡を統括が照合した時点。実環境への一斉適用を意味しない。"

execution: {
	sessions: {
		spec: {task: "本人決定の反映と仕様審査の実施", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "2026-12-15 の Orca 統括による起動指定。実装を兼ねない。"}
		coord: {task: "子の仕様化、実装割当、結合と切替判断の統括", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "model-effort/policy.md §2 の Epic 統括。実装の担当と手順は子で確定する。"}
	}
	reviews: {
		primary: {role: "review-run による仕様レビューの合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		secondary: {role: "review-run による同じ版の追加仕様レビュー", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
	}
}
gates: {
	scope: "各子の変更と結合。Epic 自身の実装手順・中間コードレビューはなし。子の計画で区切りを固定し、全試験とレビューを同一 SHA で確認する。"
	implementation: "A〜C の自動試験可能な実装は codex gpt-6.3-astra medium、D の手順・スキルは claude claude-opus-5-5 medium、配布試験は codex gpt-6.3-astra medium を想定。各子で割当と主担当を確定する。"
	final_review: "review-run。Codex 主担当なら合否 anthropic claude-opus-5-5 high、追加 openai gpt-6.3-astra high。Claude 主担当なら二者を逆にする。"
	second_opinion: "review-run"
	test_commands: ["make lint", "uv run pytest"]
	record_paths: ["report.md"]
	merge: "agent"
	basis: "担当案は model-effort/policy.md §2。実装 PR のマージはリポジトリ AGENTS.md の 2026-12-12 本人指示に従い検証合格後。今回の担当は仕様審査まで。子の起票と実装は行わない。"
}
