---
種別: レポート（Issue）
ID: "iss-00747"
関連GitHub: ["#747"]
最終更新: "2026-12-15"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

2026-12-15 JST、Phase A。基点 `3a730c5b0099c1a87b8b7158bee7d566bb42222d`、ブランチ `chemitaro/iss-00747`。外部 CLI 0.9.16 の `spec-dock scope check iss-00747 --json` は exit 0、valid、エラー・警告・参照漏れなし。実装・製品試験・導入・リリースは行っていない。

`review-run run --kind spec` 第1回 **合格**。審査記録の基点はこの worktree の `.workbench/spec-review/iss-00747/`。packet は `packet.json`（version 2）。以下は SHA-256。

| 対象 | SHA-256 |
|---|---|
| `packet.json` | `beb2cc049518a0ec7f326c698f448c9c83e9e9c2cabef7f23296874d21e8b811` |
| `discussions/origin.md` | `fd38707f6102f28cb3c09c0d72a06196a7f15f87608947633e90d214e18f605a` |
| `requirement.cue` | `f9ad0740689590d07807890ce7a0be5d3e160819318edc5513010ff6314ce05a` |
| `design.cue` | `3777ad2afad38a358d3753b4304d728f695860138f5220becc2fae4558b59096` |
| `plan.cue` | `a834294d999d072649e2c1a416c56d4ccdda21c48ce99956984b797c53b2bb8c` |
| `explanation.html`（説明用、審査対象外） | `ffbc02dc4a8b8a009563951619824623a61aee9b2170a118573d01d094f20572` |

- 合否担当 anthropic claude-opus-5-5 high は `round-1.json`・`round-1.check.json`、exit 0。P0・P1・P3 各0、P2 3件。
- 追加担当 openai gpt-6.3-astra high は `secondary/round-1.json`・`secondary/round-1.check.json`、exit 0。P0・P1・P3 各0、P2 1件。初回は実行制限で起動失敗（exit 20、審査回数外）、同じ値で再試行。
- 両結果を validate-review.py で再検証し、いずれも valid・pass。合否担当自身は一時ディレクトリ作成制限で文書ハッシュを再計算できなかった。review-run の固定と別に、仕様担当が前後の packet・全4文書の SHA-256 一致、HEAD・ブランチ・clean・worktree digest と Workbench の変更範囲を確認。追加担当も照合。応答記録は `review-response.md`。
- 起点の7件は全て修正対象。保全先は同一 clone の Git common dir 基準の saved_ref で示し、変形する絶対パスは null。観測と保全コピーと復元結果の一致を削除条件とする。未決の問いなし。#717 の三方向比較・還元は含まない。マージまで実験機能を含む版のリリース・この環境への導入は禁止。

### 今回の審査の P2（情報のみ、合格後の仕様変更なし）

1. S-06 の個別コマンドでは test_issue716_experiment_docs.py が選択されず、配布文書の回帰の一部は全 pytest での検出になる。
2. clone の移動・改名で removed の保存先原値が現在の基点と一致しなくなると、台帳を読む全操作が3で止まり得る。移行は対象外。
3. コピー中の元の変更とコピー破損の区別について、元の再照合の判定時点に余地がある。
4. test_issue716_observe.py の test_observe_damage は removing/removed の phase だけを変えるため、D-02 の処置との整合条件が既存 fixture に影響する。
