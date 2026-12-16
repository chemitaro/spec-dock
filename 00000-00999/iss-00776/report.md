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

### 2026-12-16 第13回に基づく旧版の審査と第15回による停止

**仕様未確定・旧版不合格。** 統括の停止指示 msg_c2b4744cd485 に従い、送信済みの旧版の第1回のみ完了。第14回の訂正と第15回の依頼（init-00749/discussions/owner-decision-14.md、owner-answers-15.md）を確認した時点で、要件・設計・計画・説明は4件とも書き直し前。上表の文書ハッシュのまま。第13回の親の箱内に情報を置く案は本人が撤回済みで、実装には使わない。情報配置の分析を本人が見て選択した後に、左列、状態と印を載せるバー、詳細、軸、密度と同一データでの表示行数・537件全展開高の比較を含む4文書の改訂、新しい packet と全範囲の審査が必要。新版の送信・旧版の再審査は行っていない。

- 担当 ctx_b45b7d1dd844 の Codex turn_context は sandbox_policy.type = danger-full-access。指定ブランチ・HEAD は上記のまま。開始時と結果照合時の worktree digest は一致、clean、基点差分なし。実装・試験・GitHub 操作なし。
- review-run 0.3.3。以下のパスはこの worktree の `.workbench/spec-review/iss-00776/` 起点。通常 packet は上表のまま、8文書の SHA-256 と正本の内容を照合。Gemini 用は worktree 値を実体の絶対パスに訂正し、`gemini-packet.json` の実行時 SHA-256 は `0f806f3a1f054390c82b7cf0d2ba4eb2cf5f7b416b93e04eb736d99dcbebe713`。3文書のみ、決定原文・説明・報告は送信外。正本の自動保存で旧 preview が失効し、未送信を確認して再準備。canonical_head `f555ce471b70e388cacf5b818d10280b7777af53`、各 blob・ハッシュ・写しを照合後に1回送信。回答確定後に予約を解放した。
- 主審 Claude Opus 5.5 high `round-1.json` は exit 10、P1 1件・P3 1件。P1 は未解消。構造の図は終了を破線で示す一方、工程表は次数で線種を変える。本人の決定と統括の適用範囲を区別し、init-00749 の線種一致の受入との優先関係、凡例の比較対象を次の仕様で明確にする必要がある。P3 は D-07 の別依頼の再撮影と要件の対応。
- 追加 GPT-6.3 Astra high `secondary/round-1.json` は exit 0、P2 1件（同一枠で印が折り返す場合の指揮線の端点）。追加 Gemini 4 Neon `gemini/spec-01.json` は exit 0、指摘なし。全結果を同一 HEAD で再検証し、各 check と meta・latest の一致を確認。旧版の結果を新版の合格には用いない。
