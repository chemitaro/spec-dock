package spec

goal: "再現と通常運用を同じ試験で区別し、2つの常駐ジョブを保護する。"
phase_a_base: "6b8c9b46be4fe8dc368d1b5c300b8dfced3d6440"
method: "sdd。事故の記録と統括の許可条件で期待値が決まる。実機で事故を再現する必要はない。"
steps: {
	"S-01": {title: "試験と一時環境からの実ジョブ操作を遮断する", realizes: ["R-01","R-02","R-03","F-01"], status: "todo", session: "impl", text: "D-01〜03 と関連 help・配布ガイドを一人で実装。T-01〜05 の Red、Green、整理後の再検証を記録し、拒否と正規の再登録の双方を満たし lint も成功したら完了。途中審査なし。", command: "uv run pytest tests -k 'scheduler or service_manager or launchd or issue791 or canonical_link or dashboard_service'"}
}
tests: {
	"T-01": {title: "tests/conftest.py に依存しない", verifies: ["R-01"], text: "tests/ 内の試験から隔離した子 pytest を呼ぶ。対象ファイルも tests/ 配下に置き、一時の模擬 repo に直下 conftest のみ写し、tests/ と並ぶ再現用ディレクトリを作る。cwd を変え絶対パス指定。収集・テスト・終了処理の各々で3コマンドを直接呼ぶ負例は内側の拒否記録と子の非0を確認。外側の記録は0。通常例は子終了0。"}
	"T-02": {title: "PATH と工場を頼らない", verifies: ["R-01"], text: "子 pytest の --noconftest でも、収集・実行・終了処理で本番 adapter と継承した子 CLI を動かす。外側の記録用 PATH だけに戻し、両 label と systemd の両 unit、Linux の systemd 有無と user ありの probe を通す。変更系の拒否、観測未確認、3コマンド0件と既存ファイル不変・未作成を確認。別に明示注入の偽 runner の既存試験も通す。"}
	"T-03": {title: "手動事故と停止操作", verifies: ["R-02","F-01"], text: "試験印なしの隔離した wheel の子 CLI で一時 HOME と一時 XDG を用い、macOS で link と service install を R-02 と照合。全 OS の人工 Darwin 環境でも HOME だけ違う例、独自 root だけ違う例、UID 解決失敗、plist のリンク、親の逸脱、独自 root の記録なし・不正・別 label を検査。link と予行、最後の登録の remove --yes、service install/uninstall、work start の後続を R-02 と照合。両 adapter の直接 ensure/remove/kick/observe、即時依頼も呼出履歴と前後のバイト列を比較。"}
	"T-04": {title: "正規の更新を許す", verifies: ["R-03","F-01"], text: "人工の本人 HOME で両 label を別々に検査。既定の初回、既定と記録済み独自 root の更新、実体が同じ別名、同一内容で loaded、別 root に登録が残る link（終了3、CANONICAL_STATE_ROOT_MISMATCH、上書きなし）。R-03 と比較し、同一内容なら bootout/bootstrap なし。"}
	"T-05": {title: "定期実行なし", verifies: ["R-02","R-03"], text: "一時 HOME で新規 --no-schedule、続く後続リンク、変更のない直接同期を終了0で確認。基準の schedule=none、登録簿に追加なし、管理コマンド0件。既存の許可後の bootstrap 失敗は partial の回帰試験を維持。"}
}
verification: """
	人工の Git・gh・UID・HOME・XDG・ログだけを使う。最初に外側の PATH 先頭に launchctl/systemctl/loginctl の記録用代替（表示し exit 1）を置き、子ごとにも command -v launchctl 等で照合。不一致なら実行しない。実サービス、実カタログ、実通信は禁止。pytest の対象は tests/ 内のみ。新規ファイル名は test_issue791_* とする。
	試験印で手動拒否が隠れないよう、T-03〜05 は隔離した子で pytest を import せず試験印を除き、外側の代替を維持。T-03 の wheel は非 editable、偽 HOME のまま。全 OS 共通の検証では子内のテスト用ハーネスで OS・本人情報とコマンド実行だけを人工値に差し替え、本番の判定と CLI の JSON・終了値・保存内容を確認。正例の実行記録も偽物に限定する。配布資産は inventory への影響と新規の隔離導入先を検証し、実利用先は更新しない。
	"""
rollback: "変更を戻す場合も外側の代替を保ち、修正版まで定期登録を伴う再現を止める。移行はない。"
exit: "Phase A は scope check と仕様審査の記録まで。Phase B は S-01 の結果と SHA を報告。Phase C は最終品質ゲートと PR の CI を確認し統括へ渡す。"

// モデルと推論
execution: {
	sessions: {
		spec: {task: "Phase A 仕様", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "統括の起動値 ctx_b27ff8842a77"}
		impl: {task: "Phase B S-01", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "policy.md §2 の自動試験で検証できる実装"}
		gate: {task: "Phase C 最終品質ゲートと PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "実装と同じ選定基準の別担当"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "仕様・最終とも並行追加。gemini-web", provider: "google", model: "neon", effort: "指定なし"}
	}
}
gates: {
	checkpoints: "なし。試験と手動再現の両方を守って初めて完了する1手順。"
	scope: "phase_a_base から S-01 完了候補までの全差分。同一 clean SHA で全テスト終了0、主審合格、未確認範囲なし、追加の P0/P1 は修正又は証拠で反論。"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","compatibility-regression","reliability-recovery","integration-boundaries","security-baseline"]
	test_commands: ["make lint","uv run pytest tests"]
	record_paths: []
	second_opinion: "review-run"
	route: "統括指定で仕様・最終とも Opus high に Astra high と Gemini 4 Neon を並行追加。review-run の共通キューと preview 確認を使い、Gemini には effort と billing を渡さない。未取得理由を残す。"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_b27ff8842a77、iss-00757 plan.cue）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。関門と PR の CI 合格後に統括がマージ。"
}
test_commands: gates.test_commands
record_paths: gates.record_paths
second_opinion: gates.second_opinion
merge: gates.merge
merge_permission: gates.merge_permission
