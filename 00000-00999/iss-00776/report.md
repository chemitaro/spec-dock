---
種別: レポート（Issue）
ID: "iss-00776"
関連GitHub: ["#776"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# 工程表の外観と両方向の依存

## レビュー記録

### 2026-12-16 Phase A 仕様審査の入力（審査前）

- chemitaro/iss-00776、基点と HEAD は 94c0b90b3cfea883533daebcb836e7beb2581bbe。直接選択 iss-00776、親 epic-00751、init-00749。spec-dock 0.9.17、cue v0.17.1。scope check は exit 0、errors・warnings・findings なし。Git の作業ツリーは clean、基点からの変更なし。
- 要件7件、失敗条件3件、設計7項、実装4手順、試験9件。第13回を優先し、親の作業範囲と完了段を共通箱に収める。旧写しの #60 は入出あり、#4 は入0・出5。直接の入出と間接の経路、子の完了説明を分ける。構造の図の現行の破線は終了を表すので、次数による点線は工程表にだけ適用する。実装・製品試験・再撮影・版更新なし。分割提案・未決の仕様判断なし。
- 依頼 ctx_07d2457a83a9 末尾の権限指定により review-run の実行は統括。下記は実体の SHA-256 から作成した packet 案。統括側で pin の照合と審査が必要。主審・追加とも未実行。Gemini も予約・送信前で、通常の packet の決定原文05・06・08・09・13は canonical の送信対象外のため除外。決定の要点は要件に記載。説明資料とこの記録は両方の packet の対象外。
- 合格の記録は未了。審査後、各結果パス、P0/P1の扱い、P2/P3件数、Gemini の結果または未取得理由、合格時の pin を追記する。

| 審査入力・説明資料 | SHA-256 |
|---|---|
| requirement.cue | `9238e6cdf723b94890200f931db386894dc74a04403ad5597f99c18edaa16324` |
| design.cue | `f6cdecf1b9fc9d6d17b80c4a588c5d017365c3f6956a2e19a84244b6eec88ca8` |
| plan.cue | `9991886fe7c3bc2bd357c6d994656501c22a7c167cf70e1dcd3e27e5c63afc79` |
| explanation.html | `97f4df9eb0870019b025a83858344533083e354cd1d0538bb5f6d5cdd6692f71` |
| .workbench/spec-review/iss-00776/packet.json | `b79d91f9d3de9a82b8d4a86254cada48a306d38f5030f40c160cc4545dda315c` |
| .workbench/spec-review/iss-00776/gemini-packet.json | `520580347d9cfa4aaf134feabb24d52546ccbdd8d0ef7da4db46c4f765d6be8f` |
