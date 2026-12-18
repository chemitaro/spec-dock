package spec

goal: "0.9.20 向けに本文の横幅と依頼例を改善する。版は別 Issue で変更する。"
phase_a_base: "d8daa01bbba4452d8d0199a149ae56ff9d1a521c"
steps: {
 "S-01": {title: "T-01、02 の変更前測定と失敗確認後、外枠と本文の CSS を調整して再測定", realizes: ["R-01","R-02","F-01"], status: "todo", session: "impl"}
 "S-02": {title: "T-03、04 の不足を確認し、todo.md の部品一覧と両配布元の同一の判断例を整えて実証", realizes: ["R-03","R-04"], status: "todo", after: ["S-01"], session: "impl"}
 "S-03": {title: "T-05 の不一致を確認し、2件の inventory と両方の写しを更新して配布を検証", realizes: ["R-05"], status: "todo", after: ["S-02"], session: "impl"}
}
tests: {
 "T-01": {title: "一時リポジトリの実 Dashboard と headless Chromium で長い段落・cards・compare・通常表・描画済み図を持つ親を表示。1440、1024、390px 各高さ900px、倍率100%で親の .td-reading、.td-body、.td-panel と frame locator 経由の main、p、.ds-cards、.ds-compare、.ds-table、figure の矩形を記録。R-01、02 の幅と位置、内幅との差1px以内、段落は計算した measure 以下、390は変更前との差1px以内を検査", verifies: ["R-01","R-02"]}
 "T-02": {title: "各幅で長い表・コード・拡大図の局所スクロールと親・frame の scrollWidth が clientWidth 以下であることを確認。390で下部導線、入力、原文を操作。frame 読込失敗を模擬し原文が自動で開くことを確認", verifies: ["R-01","R-02","F-01"]}
 "T-03": {title: "配布 Markdown から全最小例を抽出し実描画。ds-callout の全 tone、ds-details、ds-decision、ds-cards、ds-pair、ds-compare、ds-summary、ds-steps、ds-flow-chain、ds-sources の内容を照合。未知名は pre。add/update --help に書式解説がないことを再確認", verifies: ["R-03"]}
 "T-04": {title: "一時 HOME と独立した schema 4 のテスト用カタログで例の本文ファイルと引数を使用。外部連携は stub。add --json の data.result.todo.id で show ID --json、保存本文の全行（末尾改行は既存仕様）、選択肢と推奨を突合。詳細で summary、compare、図2つ、原文を確認", verifies: ["R-04"]}
 "T-05": {title: "todo.md と配布 SKILL.md の各旧 sha256 を known_old_sha256 に保持し新しい sha256 を登録。uv build --wheel の候補を使い捨て環境へ非 editable で入れ、新規の隔離先で導入を検証。iss-00832 と同様に候補の installation update はこの Issue の worktree だけを --target に指定し事前 dry-run と適用後の差分を確認。想定外の変更なら停止。CSS 収録、各資産の配布元・新規導入先・写しの一致を検査。tests/unit/infra/test_issue785_todo_answer_docs.py、test_issue785_todo_static_update.py、tests/integration/test_todo_consumer.py で例の全文一致・inventory・dogfood・消費先の既存契約を確認", verifies: ["R-05"]}
}
verification: "各手順で失敗→成功を記録し、既存回帰は成功を維持。実 todo、実 Orca、常駐 Dashboard と共有環境は使わない。一時サーバーとブラウザーを終了し一時環境を片付ける。"
rollback: "当該変更を配布元・inventory・写し・テストの単位で一緒に戻す。保存データの変更はない。"
execution: {
 sessions: {
  spec: {task: "仕様化", model: "gpt-6.3-astra", effort: "medium", rationale: "統括指定、standard の仕様作成"}
  impl: {task: "画面と配布文書、試験", model: "claude-opus-5-5", effort: "medium", rationale: "policy §2 のフロントエンドと文書を同じ担当で実装"}
 }
}
gates: {
 checkpoints: "standard のため中間コードレビューなし"
 scope: "phase_a_base から S-03 まで。同一 clean SHA で全検査と最終審査。"
 second_opinion: "review-run"
 route: "仕様の主審 anthropic claude-opus-5-5 high。最終品質ゲート担当は実装と同じ Opus 5.5 medium、最終主審は実装と逆の openai gpt-6.3-astra medium。統括指定により両関門の追加は openai gpt-6.3-astra high の独立セッションと google gemini-web neon（effort・billing なし）。Gemini 不成立は理由を記録。主審合格、追加の P0/P1 は修正または証拠で反論。"
 test_commands: ["make lint","uv run pytest"]
 record_paths: []
 merge: "agent"
 merge_permission: "2026-12-14 本人「このスペックドックはサブツールであるため、あなたの方で、あなたにマージ権限を付与します。進めてください」。同一候補の最終品質ゲートと PR CI 合格後に統括がマージする。"
}
second_opinion: gates.second_opinion
merge: gates.merge
merge_permission: gates.merge_permission
