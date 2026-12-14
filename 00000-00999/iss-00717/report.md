---
種別: レポート（Issue）
ID: "iss-00717"
関連GitHub: ["#717"]
最終更新: "2026-12-15"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

Phase A 完了。統括回答 msg_7b6486a0bc2d に従い、読取専用の `experiment compare` と通常側の明示採用 `experiment adopt` を仕様化した。対象 Issue の既存 CUE 3文書だけを選択置換する。両側の別変更は停止し、全候補の独立審査に加え、受け入れ条件の変更には元の結果と変更理由の全件照合を求める。再照合、`catalog_changes`、同期と保存版の確認を順に行い、成否不明を含む部分失敗は exit 6 とする。

分割提案・未決の問いなし。保全先の表現は iss-00747、依頼書・試行の管理は iss-00748 に残す。実装、製品のテスト、Git 操作による仕様保存、GitHub の変更、work finish は行っていない。

## Verification

`spec-dock scope check iss-00717 --offline --json` は両回とも exit 0、checked/valid、CUE v0.17.1、エラー・対応漏れなし。オフラインの GITHUB_SNAPSHOT_STALE と EXPLANATION_SKELETON の警告あり。自動承認レビューが説明資料を含む書込を範囲外として拒否したため、説明資料は雛形のまま。正本の設定は変えず、対象3文書と本報告のみ承認付きで更新した。

## レビュー記録

2026-12-15 JST。基点 `3a730c5b0099c1a87b8b7158bee7d566bb42222d`、ブランチ `chemitaro/iss-00717`。証跡はこの worktree の `.workbench/spec-review/iss-00717/`。同一 packet で `review-run run --kind spec` を並行実行し、第2回は両者とも --resume。両回とも validate-review.py の再検証と保存済み check が一致し、作業ツリーは clean、審査中の固定値の変更なし。

- 第1回の主は合格、追加は exit 10。追加 P1 の配布元と dogfood の一致検査との矛盾を既存試験に照合し、D-08・互換性・S-05・T-13 を是正した。詳細は `review-response.md` と両レーンの `round-1.json`。
- 第2回の主 anthropic claude-opus-5-5 high は `round-2.json`、`round-2.check.json`、exit 0、P0/P1 なし、P2 2件、P3 3件。
- 第2回の追加 openai gpt-6.3-astra high は `secondary/round-2.json`、`secondary/round-2.check.json`、exit 0、P0/P1 なし、P2 2件、P3 なし。両者とも既定の経路切替で subscription を利用し、前回の P1 解消を確認した。

合格した packet_version 2 のファイルと documents 全件の SHA-256 は以下のとおり。

| ファイル | SHA-256 |
|---|---|
| packet.json | `1cd233872374d2d8f5383595af9db7a69101f31684fbc841401227d9c7a27e2f` |
| requirement.cue | `7d537a9ea8f75e9315f4be76affa27fc3704a621902ae0867d7331202279a38f` |
| design.cue | `fbe86b7189b8ffc57217de3b7f3e74e04801eab589dc804cfc684533f2b50c36` |
| plan.cue | `80be0bd77702aa3ff22894273bf0b3ec317a311b8260e442edefe50259c65bcb` |

## Residual Risks / Follow-ups

非阻害の指摘は記録のみ。主 P2 は無関係な保存による審査の失効と Base・Current の評価失敗時の扱い。主 P3 は JSON の omitted・review_state、eligible の文言、S-01 と T-03 の順序。追加 P2 は全コマンド一覧・回帰試験の更新範囲と、S-01 に後続の CLI 出力検査が含まれる点。実装は Phase B に引き継ぐ。
