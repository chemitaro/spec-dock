package spec

// 計画（Issue）。型 specdock/v1。調査・分析のIssueで、コードを変えない。

goal: "使い捨ての環境で隔離の成立性を実測し、判定と手運用の前提を `report.md` に残して閉じる。"

steps: {
	"S-01": {title: "使い捨ての環境を作り、作り方を記録する", realizes: ["R-01", "F-01", "F-02"], status: "done"}
	"S-02": {title: "普通のworktreeの到達、`canonical link` の張り直し、`link=False` の経路を再現する", realizes: ["R-02"], status: "done", after: ["S-01"]}
	"S-03": {title: "sidecarで2つの実験を手で作り、漏れを確かめる", realizes: ["R-03"], status: "done", after: ["S-01"]}
	"S-04": {title: "実験の中からの操作を試し、分類の表を作る", realizes: ["R-04"], status: "done", after: ["S-03"]}
	"S-05": {title: "ハーネスの書込権限を実測・推定する", realizes: ["R-05", "F-03"], status: "done"}
	"S-06": {title: "review-runの経路を読む", realizes: ["R-06"], status: "done"}
	"S-07": {title: "結論・表・手運用の案・残るリスクを `report.md` と説明資料に書く", realizes: ["R-07", "F-04"], status: "done", after: ["S-02", "S-03", "S-04", "S-05", "S-06"]}
}

tests: {
	"T-01": {title: "一時的な環境で `canonical link --no-schedule` が通り、一時のstate rootに登録簿もジョブもない（logs/01相当・08）", verifies: ["R-01"]}
	"T-02": {title: "本稼働の登録簿のハッシュと本物のカタログの状態が、作業の前後で自分の変更以外に変わっていない", verifies: ["F-01", "R-01"]}
	"T-03": {title: "状態を変えるコマンドの結果が代役のGitHubの記録にだけ現れる（logs/05、gh_state）", verifies: ["F-02", "R-02"]}
	"T-04": {title: "`canonical link` を main・別のworktree・`worktree create`・実験の中で実行した前後の `readlink`（logs/04）", verifies: ["R-02"]}
	"T-05": {title: "exp-aの変更が正本の作業ツリー・remote・exp-bに現れない（logs/03・08）", verifies: ["R-03"]}
	"T-06": {title: "実験の中の `work start`・`work finish`・`scope close/reopen/edit`・`dependency add`・直接の書込の結果（logs/05）", verifies: ["R-04"]}
	"T-07": {title: "Claude Codeの書込の探りと、`codex sandbox` の `touch` の結果（logs/07）。記録に秘密の語がない", verifies: ["R-05", "F-03"]}
	"T-08": {title: "review-run 0.3.0のコードと `active show` の実験の中の結果（logs/06）", verifies: ["R-06"]}
	"T-09": {title: "`report.md` に結論・表・手運用の案・前提・残るリスク・推奨と、成り立たない範囲がある", verifies: ["R-07", "F-04"]}
}

verification: "`spec-dock scope check iss-00718` が誤りなしで通る。証拠は `artifacts/20261211t164250z--evidence-iss-00718.md`。"
rollback:     "本稼働に残る変更は、この Scope の文書と GitHub の `#718` の状態だけ。使い捨ての環境は `$TMPDIR/sd718-env` と `.workbench/iss-00718/` を消せば戻る。"
exit:         "`spec-dock work finish iss-00718 --yes` で閉じる。"

execution: sessions: {
	spec: {task: "調査・分析（起動した側が選んだ値の記録）", model: "claude-opus-5-5", effort: "high", rationale: "Company OSの統括の依頼書（policy.md §2 の strict の行）"}
}
