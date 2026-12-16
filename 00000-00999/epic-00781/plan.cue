package spec

goal: "0.9.19 で親1件の判断を読み、保存し、回収して反映できる。統括が作成・依存設定した4件（2026-12-16 msg_e8cac8cb71b1）に割り当てる。"
slices: {
	"iss-00782": {
		covers: ["R-03", "R-04", "R-05", "R-06", "R-07", "F-03", "F-04", "F-05"]
		session: "a"
		text: """
			A。前提なし。D-01〜05 の記録・共通保存・CLI。A1 旧 fixture と回答→訂正→回収→追記を Python/CUE で突合。空文・誤主体・順序違反・未回収の閉鎖を拒否。A2 固定時計と一時カタログで版違い・同時変更・再回収後に旧 ID の done/cancel（一括含む）を拒否し最新 ID だけで閉じること・衝突・書込途中失敗、dry-run の bytes と changeset を確認。A3 CLI の help、show・collect・list の text/JSON、他 repo の同 ID、壊れた登録先・重複、件数、子・完了・再開を確認。HTTP なしで保存処理を呼び、C にその入口と版と状態を渡す。
			uv run pytest tests/unit/domain tests/unit/application tests/unit/infra tests/cli_runtime -k todo が通り、不正操作で旧版を壊さず一覧と保存が合うこと。
			"""
	}
	"iss-00783": {
		covers: ["R-01", "R-02", "R-08", "R-10", "R-11", "F-01"]
		session: "b"
		text: """
			B。前提なし。D-08・09。B1 D-11 の六つの見出しと番号付きの両方（入れ子の選択肢あり）、題だけの旧記録、既存平文と全対象タグ、資料リンクを試す。実際の隔離 CSP 下でシーケンス図と Graphviz 使用の component 図を同時に描き、SVG の可視な文字・線・矢印・寸法と違反の有無、壊れた図だけの代替を実ブラウザで確認。B2 配布資産を抜いた場合と HTML・属性・URL・SVG・外部参照・偽メッセージの反例で、実行・外部通信・回答 POST が0、残りの DOM と原文が読めること。仮置きの幅でも表・図を確認。回答を書けない段階で本文境界を単独検証し、C に差込口を渡す。
			uv run pytest tests/unit/infra tests/unit/application -k dashboard と、新設して pytest から実行する uv run pytest tests/integration -k todo が通ること。新設試験のブラウザ起動・後片付けは verification に従う。
			"""
	}
	"iss-00784": {
		covers: ["R-03", "R-04", "R-05", "R-08", "R-10", "R-11", "F-01", "F-02", "F-03", "F-04"]
		after: ["iss-00782", "iss-00783"]
		session: "c"
		text: """
			C。D-04〜07・11。C1 A の処理に回答専用 POST を接続。直接 HTTP で正常、Host/Origin/ヘッダー/JSON/サイズ、hidden・重複・登録変更・リンク・衝突・別 repo・失敗を検査。C2 B の詳細に単独画面だけの回答欄と3群を統合し、六項目と選択肢・目立つ推奨と理由・回答欄の DOM 順序、同じ画面での回答、題だけの旧記録の一覧・詳細・回答、埋込、子、図失敗、仮置きの幅を検査。C3 5秒更新、2タブ、同秒訂正、collect/追記/done の両順序と2担当による再回収後の古い完了、応答喪失と二重押しを検査。誤保存なし、下書き保持、保存後の再読と CLI 更新が一致すること。
			uv run pytest tests/unit/application tests/unit/infra tests/integration -k 'todo or dashboard' で GET と履歴と DOM を照合し D に渡す。
			"""
	}
	"iss-00785": {
		covers: ["R-01", "R-02", "R-03", "R-04", "R-05", "R-06", "R-07", "R-08", "R-09", "R-10", "R-11", "F-01", "F-02", "F-03", "F-04", "F-05"]
		after: ["iss-00784"]
		session: "d"
		text: """
			D が全体の統合検証を担当。D1 は docs が D-10・11 の六項目の例、文書・skill・inventory と CTO 向け手順を整え、候補 wheel の隔離先での配布確認と D-10 の指定 worktree の静的更新を経て、uv run pytest tests/unit/infra tests/cli_runtime -k 'todo or distribution' で照合。D2・D3 は d が連続担当。D2 新規の非 editable wheel を隔離環境に入れ、2カタログで題だけの互換性と判断シート登録→図・資料→訂正→横断回収→追記→再回収→反映→done を実行。仮置き幅と失敗5種も再試験。D3 新規 installation と直前版からの update を使い捨て consumer で検証し、文書、一覧、バックアップ、同梱部品の版・容量・ライセンスを照合。
			uv run pytest tests/integration -k todo と全関門が通り、実際の配布物だけで通し操作が再現できること。CTO の外部変更は待たない。
			"""
	}
}
verification: """
	sdd。既存の保存・同梱部品・HTTP 保護に基づく。単体で観測できる記録と未信頼本文を別々に確定し、双方が揃うまで回答経路を開かない。iss-00786 への依存は不要で、その登録検査と警告を追加しない。最後に配布状態でしか分からない欠落を D が検出する。手順ごとに該当する反例を先に失敗させ、最小変更で通して差分を記録する。上記の手順・試験を子の steps/tests に展開する。
	テストは一時 checkout・専用 state・偽の外部境界・隔離したランダムポートを使い、実在 todo・常駐 47800・launchd に触れない。ブラウザは tests/browser の既存方式に倣い専用プロファイル、外向き通信遮断と試行の記録、--disable-features=MacAppCodeSignClone、CDP Browser.close。ブラウザ検証を実行できない環境では自動試験だけで DOM 合格とせず、同じ SHA の実行可能な環境で証拠を取る。
	"""
mobile:   "採用（本人が t-5cwq で iphone を選択、2026-12-16）。統括が採用を記録した。以下は記録として残す戻し方：mac なら親 R-06 と Epic R-10、その acceptance、D-07・08 の幅指定、B1・C2・D2 の390px専用手順と試験・covers・説明を外す。通常幅の全試験と既存 DS の互換性は残す。両 Scope と影響する子を check・再審査。"
rollback: "回答 POST を先に止め、履歴を読める CLI を残す。同期状態と未回収を確認し回収・保全。表示変更を戻せても旧版は新履歴を拒否するため、記録を削る変換や旧版だけへの切戻しはしない。D1 の静的変更は保全した元 bytes と照合し provider と同じ単位で戻す。互換 reader を維持して修正版へ進む。"
exit:     "Phase A は scope check 2件と仕様審査の合格を記録し統括に引き渡す。製品の完了は全子の受入、同一候補での関門・CI 合格、統括のマージと CTO 向け手順引渡し。0.9.18 の公開対象から隔離し 0.9.19 にまとめる。"

// モデルと推論。統括依頼、model-effort/policy.md §2
execution: {
	sessions: {
		spec: {task: "この Initiative・Epic の Phase A のみ", provider: "codex", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が ctx_49696f13345a で起動した事実"}
		coord: {task: "子の割当、統合、版の分離とマージ判断", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "方針の統括枠"}
		child: {task: "子 Issue ごとの仕様作成", provider: "codex", model: "gpt-6.3-astra", effort: "high", rationale: "方針の仕様枠。実装しない"}
		a: {task: "A の記録・CLI", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "記録と入出力を自動比較できる"}
		b: {task: "B の描画", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "既存 DS を使い DOM と通信を自動検査。実装と主審の会社を分ける"}
		c: {task: "C の回答経路と画面", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "状態と HTTP・DOM の結合を自動検査。指定の主審と別会社"}
		d: {task: "D の通し試験と配布検証", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "隔離環境の自動検査が中心"}
		docs: {task: "D の配布文書と skill", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "方針の文書担当"}
		gate: {task: "各 Issue の Phase C と PR", provider: "codex", model: "gpt-6.3-astra", effort: "medium", rationale: "各実装と別セッションで同一候補を再現し検査"}
	}
	reviews: {
		spec_primary: {role: "仕様の合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		spec_secondary: {role: "仕様の追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		final_primary: {role: "最終品質ゲートの合否", provider: "anthropic", model: "claude-opus-5-5", effort: "high"}
		final_secondary: {role: "最終品質ゲートの追加", provider: "openai", model: "gpt-6.3-astra", effort: "high"}
		gemini: {role: "仕様・コード・最終の全回に並行追加", provider: "google", backend: "gemini-web", model: "neon", effort: "指定なし"}
	}
}
// 関門
gates: {
	checkpoints: "途中のコードレビューはなし。各 Issue の全差分を最終品質ゲートで審査。D は文書1手順、通し試験と配布検証の2手順なので実装多数は Codex。"
	scope:       "親の Phase A は base 215e5cb7a70f16643d09f99b3d612aa3e6dd44fc で両 Scope の CUE 一式と決定を固定。各子は開始時の base から clean な最終候補まで。0.9.18 の取り込み後も共通部の差分を照合。最終統合は D で A〜D の組合せを通す。"
	perspectives: ["functional-correctness", "requirements-closure", "test-adequacy", "compatibility-regression", "reliability-recovery", "integration-boundaries", "performance-capacity", "security-baseline"]
	test_commands: ["make lint", "uv run pytest"]
	record_paths: []
	records:          "各 Scope の canonical report.md に証跡を残す。Git の報告専用変更なし。"
	second_opinion:   "review-run"
	route:            "統括指定で仕様・最終とも Opus 5.5 high 主審、GPT-6.3 Astra high 追加。別途 Gemini 4 Neon 並行（effort・billing 引数なし）。review-execution §1 の予約・preview 全件照合・承認・recover を守り、未取得は理由を記録。ChatGPT・Oracle・Deep Research は使わない。"
	pass:             "review-run の同じ対象で主審の検証済み合格、追加の全 P0/P1 を修正または証拠で反論、未確認範囲なし。2回で残れば統括へ。最終は同じ SHA で全試験 exit 0 と PR CI 合格を確認する。"
	merge:            "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_49696f13345a に引用）「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。このリポジトリで最終品質ゲートと PR CI 合格を確認した統括がマージする。Phase A では行わない。"
}
test_commands:    gates.test_commands
record_paths:     gates.record_paths
second_opinion:   gates.second_opinion
merge:            "agent"
merge_permission: gates.merge_permission
