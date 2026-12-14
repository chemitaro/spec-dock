package spec

goal: "実測で採否を決め、判定を一か所に実装してから、イベント・ローカル・配布をつなぐ。"
slices: {
	"iss-00734": {covers: ["R-01","F-01","F-06"], text: "D-01 の実機検証（実測を統括が採択済み、iss-00734/report.md）。実装段階の統括確認前は外部操作禁止。否定結果も記録し、条件が満たせなければ後続を解放しない。", session: "coord"}
	"iss-00735": {covers: ["R-02","R-03","R-04","F-01","F-02","F-03"], text: "D-02/03 の入口、読取専用の検査、閉鎖指示の全件検査と反映遅延の再読、共用する一括判定と構造読取を CLI と fake で確定。", after: ["iss-00734"], session: "coord"}
	"iss-00736": {covers: ["R-02","R-05","R-08","F-01","F-04","F-06"], text: "D-04/07 の公開 workflow、現 HEAD への投稿とラベル操作、時間を制限した一括再走査。固定して呼べる公開 SHA と dispatch 契約を引き渡す。", after: ["iss-00735"], session: "coord"}
	"iss-00737": {covers: ["R-06","F-04"], text: "D-05 の通知。リモート導入判別を実装。CLI の成功と検査の成功を区別。", after: ["iss-00736"], session: "coord"}
	"iss-00738": {covers: ["R-07","F-03","F-05"], text: "D-06 の同期と todo。判定 CLI の読取部を共用し、書込 workflow なしでも合成データで検証。", after: ["iss-00735"], session: "coord"}
	"iss-00739": {covers: ["R-01","R-02","R-03","R-04","R-05","R-06","R-07","R-08","F-01","F-02","F-03","F-04","F-05","F-06"], text: "D-07 の固定 caller 配布、ラベル自動作成の結合確認と全経路の受入責任。", after: ["iss-00737","iss-00738"], session: "coord"}
}
verification: """
	各 after は GitHub で左の子が待つ直接の前提。全経路が iss-00734 を通る。調査に PR は不要。実測は調査報告で受け入れ、製品変更には以下の関門を適用。子の計画で手順・観測・検査を指定する。
	最後に新規と旧版更新の隔離先で、開始なしの PR、開始後の祖先依存の追加→赤→完了で緑→再開で赤→解除、途中→最終、別 HEAD、通信失敗→手動復旧を追う。完了の時刻・理由、作業中ラベル、選択、todo、製品版の job ごとの実行分数と既存分を含む月換算を照合する。
	"""
rollback: "配布を止め、影響する PR のマージを止める。保全した既知の版に個別復旧し、依存・仕様と閉じた理由を人が再照合。Issue の自動再開や依存の自動巻戻しはしない。手動 finish を維持。"
exit: "全6件の受入証拠が揃い、実測条件・費用・権限・復旧方法を導入者が確認できる。Phase A の終了は仕様レビュー合格記録まで。"
remaining: [
	"外部 github-pr-creator の Refs 固定解除と pr link の利用は iss-00735 後、coordinate・coding-task の最新結果確認と完了例外の案内は iss-00736 後に別担当が行う。",
	"Orca の開始統制は別案件。本検査には不要で、開始抜け自体は残る。",
	"利用先への適用は iss-00739 と上記 PR 作成・マージ手順の整備後。利用先担当が既定ブランチへの反映、Actions と自動クローズの有効性、ラベル作成確認、dependabot.yml の labels、費用と手動再走査を確認する。これらは本 Epic を待つ外部作業で、外部の Issue や依存辺は作らない。",
]
execution: sessions: {
	spec: {provider: "codex", task: "仕様化の記録", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が起動。初版 ctx_07d63ca0a261 と同じ値で2026-12-14 改訂（ctx_3622239ae857、policy §2）。Phase A のみ"}
	coord: {provider: "claude", task: "子の受入と次の着手判断", model: "claude-opus-5-5", effort: "medium", rationale: "policy §2 の統括。実装は各子の別セッション"}
}
// モデルと推論。実装は OpenAI、合否レビューは Anthropic。
reviewers: {
	specification: {primary: "anthropic claude-opus-5-5 high", additional: "openai gpt-6.3-astra high", substitute: "なし"}
	checkpoint: "なし"
	final: {primary: "anthropic claude-opus-5-5 high", additional: "ChatGPT Latest Extra High", substitute: "openai gpt-6.3-astra high"}
}
// 関門
gates: {
	checkpoints: "なし。各手順の観測後、全てを最終品質ゲートで扱う"
	scope: "各製品 Issue の開始コミットから最終手順までの全差分。同じ SHA で全検査とレビューを通す。報告はカタログで自動保存"
	perspectives: ["functional-correctness","requirements-closure","test-adequacy","security-baseline","integration-boundaries"]
	test_commands: ["make lint","uv run pytest"]
	record_paths: []
	second_opinion: "chatgpt"
	merge: "agent"
	merge_permission: "2026-12-14 本人（統括依頼 ctx_3622239ae857）「うん、引き続きあなたの方で統括を引き継ぎ、そしてうん、お願いします。あなたの方で、うんですね、まあワーカーにタスクのですね、実装など割り振りする。そしてマージをしながら進めてください。このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。2026-12-13 本人（Company OS 統括との会話、iss-00740/plan.cue）「スペックドック、そしてエージェント.mdファイルです。エージェンツのリポジトリ、これらは開発ツールでありプロダクトではないため、私の方でレビューせず、あなたの方で管理、ファイナルゲート通ったものについてはレビューしながら進めてください。レビューしてマージしながら進めてください」。2026-12-12 本人指示（本リポジトリ AGENTS.md、統括回答 msg_4b17e4a0f1b2）により検証後は本人確認なしでエージェントがマージする。本件では本人の明示指示を strict の一般規則より優先し、同一 SHA の最終品質ゲートと PR の CI 合格を確認した統括だけがマージする。仕様・実装担当はマージしない。"
}
