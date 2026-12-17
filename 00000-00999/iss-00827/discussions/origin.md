# 起こり

- PM-taikyohiyou から CTO 経由（2026-12-17、msg_ff5d2bece778）。急がない。0.9.19 の後に予定する。

## 起きたこと

- 開始した Issue を「計画しない（not planned）」として落とす方法がない。`work finish` は完了（completed）で閉じる。閉じた後の `work pause` は拒まれる。
- 利用先の回避策：`scope reopen` → `work pause` → not planned で close。

## 求められていること

- 作業を終えて not planned で閉じることを1回の操作でできるようにする。`work finish` に閉じる理由の選択を足すか、`work abandon` のような別のコマンドにするかは仕様で決める。
- finish と同じように worktree とライフサイクルの状態を片付ける。
- push していないコミットがあるときは拒む。強制する指定があるときだけ進める。
