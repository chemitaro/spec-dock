package spec

steps: {
 "S-01": {title: "工程表の DOM 試験で再現し、左列を修正して配布対象を確認する", realizes: ["R-01"], status: "done", session: "impl"}
}
tests: {
 "T-01": {title: "欠落・外部の診断ありと診断なしの左列を比較する", verifies: ["R-01"]}
}
execution: sessions: {
 spec: {task: "仕様化", model: "gpt-6.3-astra", effort: "medium", rationale: "統括指定の単独担当"}
 impl: {task: "表示修正と検証", model: "gpt-6.3-astra", effort: "medium", rationale: "同じ担当で DOM 試験を実施"}
}
verification: "仕様は自己点検。test_dashboard_gantt_view の Red と Green、最終品質ゲートは anthropic claude-opus-5-5 low が合否を判定し、google gemini-web neon を並行追加する。"
test_commands: ["make lint", "uv run pytest"]
second_opinion: "none"
record_paths: []
merge: "agent"
merge_permission: "2026-12-14 本人「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。マージは統括が担当し、この作業は PR 作成まで。"
