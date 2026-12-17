---
種別: レポート（Issue）
ID: "iss-00785"
関連GitHub: ["#785"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

iss-00785 の Phase A は仕様審査初回合格。0.9.19 向け。782 の保存・回収 CLI、783 の本文、789 の表示、784 の回答経路を受けて、D1 で配布手順と CTO 引継ぎ、D2・D3 で使い捨ての新規・更新先での統合試験を担当する。実装・配布の合格は未判定。

## Verification

- chemitaro/iss-00785、8fa924ce41fea3faaa64f200ae96da312c14591a。clean、起点から差分なし。作業先は CANONICAL_NOT_LINKED。指定された main checkout を --project にして scope show と scope check を実施。外部 CLI・静的版とも0.9.18。CUE v0.17.1、valid=true、errors・warnings・findings なし。
- 記録基点は `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00785/.workbench/spec-review/iss-00785`。主審 `round-1.json`、追加 `secondary/round-1.json`、各同名の .meta.json・.check.json、対応記録 `review-response.md`。
- SHA-256（packet は記録基点、仕様は本 Scope 直下）

- `packet.json`  `54f84a141b1692e60470f0df7a73408a42e524fcb508d80598336b1dde3df8c4`
- `packet-gemini.json`  `3de3305a4a1b17879f032f92cee70b4f47c043ad336f55d81d292cf4cb4c7e68`
- `requirement.cue`  `c6884a36749263cf4f315a92f323f8148dadb508c63d672372ea965a1ff04dd1`
- `design.cue`  `fde022bad066f0365af748b569ec89754f9d5852056f387d2f381823a182418e`
- `plan.cue`  `425ef95186c083f42be307379ecdca5856bed4a5057243810fbab7373e368dcf`
- `explanation.html`  `6907714878c3f6c7d575d470c70cfb095d3464e792fafcad6f62d4f092edc4d1`

## レビュー記録

2026-12-17 第1回。対象は requirement.cue・design.cue・plan.cue。explanation.html は scope check の対象で、審査には送っていない。report.md と discussions も送信対象外。主審・追加とも同一 HEAD、各結果の再検証に成功。P0・P1 は各0件。指摘は記録のみで審査済みの仕様を保持した。

- Opus 5.5 high 主審は pass、P2 1件（後段で例を直す場合の D1 への差し戻し）、P3 1件（衝突コピーの注入は兄弟試験に残る）。
- GPT-6.3 Astra high 追加は pass、P2 1件（todo check の終了0だけでは CUE 実行を証明できない。実装時は cue.status=checked も確認）、P3 0件。両者とも review-run の設定による subscription への自動切替。
- Gemini 4 Neon は未取得。現行 review-execution §1 と review-run 0.5.0 の共有 FIFO を使用。専用 Chrome Beta と doctor 成功。gemini/previews/f22be192aac23881cc11cada76531165/ で canonical_head c999a4aeea47071e373d57b25647205d78f87a23、3件の git_blob、SHA、写し、manifest と prompt を照合し承認した。混雑通知後も送信前の waiting。両審査合格後すぐ終了する依頼と §1 の early exit に従い未送信の予約を解除した。queue gate は done / cancelled、承認コマンドは exit 20。時間切れではない。送信・再送・回答なし。

## Residual Risks / Follow-ups

未決の問いなし。784 完了と取込を待つ。work start・finish、実装、実環境操作、Git の変更操作は行っていない。CTO への引継ぎ内容は D-01・02 に定義し、実際の引渡しは D1。
