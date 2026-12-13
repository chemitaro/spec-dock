package spec

steps: {
 "S-01": {title: "事例と判定経路を調べる", realizes: ["R-01"], status: "done"}
 "S-02": {title: "反例と導入案を比較し報告する", realizes: ["R-02"], status: "doing", after: ["S-01"]}
}
tests: {
 "T-01": {title: "各 PR と Issue の時刻、前提の状態を実装に照らす", verifies: ["R-01"]}
 "T-02": {title: "未了作業、複数・無 PR、別環境でも安全かを各案で確認する", verifies: ["R-02"]}
}
execution: sessions: spec: {task: "調査と分析", model: "GPT-6.3 Astra", effort: "high", rationale: "統括の依頼書指定。運用の例外を洗い出すため policy.md §2 の standard 相当を使用。"}
