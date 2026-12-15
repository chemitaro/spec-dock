---
種別: レポート（Issue）
ID: "iss-00766"
関連GitHub: ["#766"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

2026-12-16、Phase A の仕様化と仕様審査に合格。直接依存は iss-00765。通常変更41経路と uninstall を入口で判定し、切替3操作の固定 commit、bootstrap と remove の実体を別に照合する。適用前は failed / 3、適用済み・不明なら partial / 6 と効果を残す。単独 sync と登録同期を分け、閲覧と復旧を維持する。凍結は担当者の運用で、CLI は台帳を探索しない。

## Verification

- `chemitaro/iss-00766` の基点と審査対象は `e049501bcd0c6d29adb0d5cbaa1cb37f84ccf133`。直接選択、親、依存を照合。審査前後の digest 一致、Git clean、基点から HEAD の差分なし。
- `spec-dock scope check iss-00766 --json` は errors・warnings とも0。要件6、失敗条件5、設計6、手順6、試験17。正本の全 pin を審査後に再照合。
- sandbox の正本書込制限には対象ファイル限定の権限で対応。設定は変更していない。

## Residual Risks / Follow-ups

分割提案、未決の問い、範囲逸脱なし。実装・試験は未着手。S-04 後に K1。撤去完了後の再撤去は版印欠損で終了3に変わる。付随する他 root のリンク整備は既存の扱いを維持する。並行の iss-00759 が扱う資産と dashboard_http.py、共有 envelope.py の変更予定なし。運用手順の配布と全体演習は iss-00767。

## レビュー記録

2026-12-16、review-run 0.3.3 の spec 第1回で合格。3件とも同一 HEAD で exit 0。validate-review.py でも再検証し、各 check と meta、latest.meta の一致を確認。P0・P1 なし。修正・反論・再審査なし。以下の審査パスはこの worktree の `.workbench/spec-review/iss-00766/` からの相対パス。

| 担当 | 結果 | P0 / P1 / P2 / P3 | 記録 |
|---|---|---|---|
| 主審 anthropic claude-opus-5-5 high | pass | 0 / 0 / 1 / 2 | `round-1.json` |
| 追加 openai gpt-6.3-astra high | pass | 0 / 0 / 2 / 0 | `secondary/round-1.json` |
| 追加 google gemini-web neon（推論指定なし） | pass | 0 / 0 / 0 / 0 | `gemini/spec-1.json` |

Opus と Astra は review-run が同一モデルの subscription に自動で切り替えた。Gemini は送信前に worktree の指定形式を合わせ、自動保存を待って再度 preview した。親子の CUE 計6件を canonical_head `fdab5f83d50babfec63105d0f847566f395be5d6` と git_blob、SHA-256、全コピー、prompt に照合し、承認した入力は `9a556ec57dfabdfa94c7ab6e23f2a294a03de45f839cf6b615f37737f20858f9`。送信1回、6件読了、予約解放済み。canonical の許可形式外の説明 HTML と親 discussions 2件は Gemini に渡さず、他2者が確認した。report.md は審査対象外。

### 非阻害の指摘

主審の P2 は版印が存在しない削除対象での復旧案内の限界。P3 は親子の設計番号の読み分けと、worktree add 後の location・target の明示性。追加 Astra の P2 は replace 設定下で復旧用 Git 表示例が検査対象と異なり得る点、T-03 のうち canonical sync / accept / restore / resume の dry-run は公開構文で拒否され、全経路の比較は dispatch への直接入力で成立する点。記録のみ。

### SHA-256

- `packet.json`　`fa8c8fd961d4281a0b5aded81dff07f4799d2430d3d1d883d944c735c5b635fa`
- `gemini-packet.json`　`5a0394a87f5ddd3711fe9c938fe3223fdaf4da06c81d2af361c1d7fde8a267d5`
- `epic-00763/requirement.cue`　`0ddffee077502dc535bf8e63be8e145651d2d52abac454daf5eb11845436c96c`
- `epic-00763/design.cue`　`06239304dcfbfde64d10b53ea95e5df5c9f1c17cdc5e3405b96775085f1822fb`
- `epic-00763/plan.cue`　`c971d651002aeafa87930a622ee03096b4ffdae8ac34dd9081657f587055c803`
- `iss-00766/explanation.html`　`2895211a23921719c23440f0d867811dad00f5d98860f854c1ae240d7bd2460b`
- `epic-00763/discussions/owner-decision-01.md`　`bd5c4355bb5228c2bee521e102422dfdbb40a3760a02c87acbbe2373559ad5c6`
- `epic-00763/discussions/origin.md`　`337b96cd4b9ab77b176edb1f52979b8c2ed5d41c7a435235e6b11d58f3d8c996`
- `iss-00766/requirement.cue`　`40c937efdb184a6cbf41c7ab2a8c51882a898876464104d1b22ed65ba87266c4`
- `iss-00766/design.cue`　`a4f7370908a17fb66482ec64f1d315aea27a8ff218720b8705b1e1d812836be2`
- `iss-00766/plan.cue`　`af5db9b1ccada47e068386c58551f36489413f71d68e8fc6cf75f72e32a2fac8`
