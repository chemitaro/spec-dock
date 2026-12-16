---
種別: レポート（Issue）
ID: "iss-00795"
関連GitHub: ["#795"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# 仕様化の結果

2026-12-16、統括回答 msg_4a816d5da397 により work pause を採用。S-01 は1人。版更新・実装・配布は今回行っていない。未決の問いなし。

統括は provider の開発可と判断した。epic-00763/discussions/origin.md と owner-decision-01.md Q3 の凍結決定は generic-mona が対象。chemitaro/spec-dock には 2026-12-14 の本人の開発・マージ権限付与がある（iss-00757 plan.cue）。freeze-ledger.json は未作成で、配布時の所管 GM・PM の担当。解凍の台帳を確認したという意味ではない。

## 検証

0.9.17 の help、reference_cli.md C15〜17、canonical_work と dashboard_model を照合。tests/cli_runtime/test_issue432_work_start.py の先頭の開始テスト1件が通過。同じ一時 WriteWorld で pytest の実行時フックから active clear --from iss-00003 --expect-current iss-00003 を追加観測し、終了0、empty、in_progress=true、fake GitHub に spec-dock:in-progress 残存を再現。Dashboard はコード照合のみ。scope check iss-795 は終了0、指摘なし。

## レビュー記録

基点 6b8c9b46be4fe8dc368d1b5c300b8dfced3d6440、clean、基点差分なし。review-run 0.4.1、spec 第1回合格。各結果は validate-review.py で再確認した。記録の基準ディレクトリは /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00795/.workbench/spec-review/iss-00795。

- 主審 claude-opus-5-5 high は round-1.json、round-1.check.json。pass、全優先度0件。
- 追加 gpt-6.3-astra high は secondary/round-1.json、secondary/round-1.check.json。pass、P2 のみ1件。branch switch 後や選択解除後は現在の branch と元の作業 branch が異なり得る。再開時には元の作業 branch を確認する。審査済みの説明資料は変更していない。
- 両者とも review-run の自動切替で subscription。Gemini 4 Neon は CUE 3件のみ（HTML は対象外）。queue register と並行起動後、preview が worktree_changed（20）で停止。主作業ツリーと SHA-256 は不変、canonical status は同期 problem、未保存8件（全体）。canonical_head と blob の一致を確認できず未承認・未送信。queue cancel と gate は cancelled。実同期や設定の変更なし。正本への記入と自動保存・共有の完了は別で、後者は未確認。

### SHA-256

- packet.json eb12027697ea0f21443a28837ab548ff3ea16c9c1962ece9c547f7cf56d1fcc7
- packet-gemini.json 9007fa0bdc5b3bb6a1be4bf0b8b7baba0f8612353de2078a9177b0f0284fbf6b
- explanation.html 2a1e19072340c99d2ae1c636c05d5a76dd5d2ffb714d725997c73b352b428fa7
- requirement.cue f53174053c21c599c2f3d68301ca2d127cd384448c9b46206d235d5c897e967a
- design.cue 59e651cdb5afdb497964591e3c59284120cf37f485741f88a50e3b7947b23f9f
- plan.cue f6bcd570c8175a33d598202aa9cbddda5781454d876205c0fc45de7d9cda7a22
