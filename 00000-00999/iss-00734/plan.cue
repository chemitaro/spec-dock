package spec

goal: "外部操作を限定し、実機で採否を決める。epic-00733 の D-01 を適用する。"
steps: {
	"S-01": {title: "条件を合意して検証環境を用意する", realizes: ["R-01","F-01"], status: "done", after: [], session: "impl", text: "T-01 で R-01 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "承認記録と gh api repos/{owner}/{repo} の visibility・default_branch を照合", command: "gh api repos/{owner}/{repo}"}
	"S-02": {title: "完了とリンクを実測する", realizes: ["R-02","F-01"], status: "done", after: ["S-01"], session: "impl", text: "T-02 で R-02 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "gh api graphql と gh api repos/{owner}/{repo}/issues/{number} の state・state_reason、PR 画面", command: "gh api repos/{owner}/{repo}/issues/{number}"}
	"S-03": {title: "トークンと費用から進行可否を決める", realizes: ["R-03","F-01"], status: "doing", after: ["S-02"], session: "impl", text: "T-03 で R-03 の全条件と F-01 の安全な停止を確認して完了。途中レビューなし。", observation: "gh run view <run-id> --json jobs、gh api repos/{owner}/{repo}/commits/{sha}/statuses と PR 画面、使用量の記録", command: "gh api repos/{owner}/{repo}/commits/{sha}/statuses"}
}
tests: {
	"T-01": {title: "条件を合意して検証環境を用意する際の正常系と失敗時の観測", verifies: ["R-01","F-01"], text: "承認記録と gh api repos/{owner}/{repo} の visibility・default_branch を照合。Phase A は計画のみ。実装段階に、使い捨ての個人 Free private（既定 develop）と無害な公開再利用定義の所有者・名前・SHA、PR/Issue/設定の各操作、予算上限、削除対象・時点を統括に示し確認を得る。未確認なら外部変更ゼロ。"}
	"T-02": {title: "完了とリンクを実測する際の正常系と失敗時の観測", verifies: ["R-02","F-01"], text: "gh api graphql と gh api repos/{owner}/{repo}/issues/{number} の state・state_reason、PR 画面。本文と Development の手動指定それぞれで closingIssuesReferences の同じ一件と、既定へのマージ後の closed/completed を確認。例外ゼロ、非既定、コミットのみ、競合、再開も記録する。"}
	"T-03": {title: "トークンと費用から進行可否を決める際の正常系と失敗時の観測", verifies: ["R-03","F-01"], text: "gh run view <run-id> --json jobs、gh api repos/{owner}/{repo}/commits/{sha}/statuses と PR 画面、使用量の記録。private から固定公開 workflow が起動。GITHUB_TOKEN で実在する blocked_by と祖先、C、canonical を読め、ラベルを作成・除去できる。issues: closed から別 PR の現 HEAD に投稿して画面で赤→緑を確認。各実行分数と月換算が確認済み予算内。"}
}
verification: "承認後のみ、各手順に示す観測を実行する。{owner}/{repo}、番号、SHA、run-id は承認した検証対象の実値で置換する。証跡から秘密を除く。"
rollback: "検証を中断して読取証拠と残置対象を統括に返す。削除も対象と許可を照合する。"
exit: "証跡と後始末を report.md に記録し統括が採否を判断する。不成立・未確認は未完了のまま後続を止め再仕様化する。"
execution: sessions: {
	spec: {provider: "codex", task: "仕様化の記録", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が起動。2026-12-13 policy §2 と dispatch ctx_07d63ca0a261 の effective を照合"}
	impl: {provider: "codex", task: "承認後の実機調査", model: "gpt-6.3-astra", effort: "xhigh", rationale: "policy §2 の調査担当。仕様作成とは別セッション"}
}
gates: {checkpoints: "なし", scope: "全実測の報告、外部操作の承認と後始末。製品差分・提出 PR なし", test_commands: ["spec-dock scope check iss-00734"], record_paths: [], second_opinion: "chatgpt", merge: "agent", basis: "AGENTS.md と統括回答。製品 PR がないためマージとコード最終ゲートは非該当。検証用マージは別途統括の事前確認が必要"}
reviewers: {
	specification: {primary: "anthropic claude-opus-5-5 high", additional: "openai gpt-6.3-astra high", substitute: "なし"}
	checkpoint: "なし"
	final: {primary: "anthropic claude-opus-5-5 high", additional: "ChatGPT Latest Extra High", substitute: "openai gpt-6.3-astra high"}
}
