---
種別: レポート（Initiative）
ID: "init-00749"
関連GitHub: ["#749"]
最終更新: "2026-12-15"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

工程表の仕様審査に合格。実装は後続の Issue で扱う。

## Verification

検査と合格時の固定値は下のレビュー記録を参照。

## Residual Risks / Follow-ups

種類ラベルが重複した依存先の分類について、両審査に共通する指摘が1点残る。

## レビュー記録

2026-12-15、main の `c29405809f68513d1943693457939436af51fbd0` で init-00749 と epic-00750・00751 の CUE 9文書、本人の決定04・05（追記を含む）、両 Epic の組み替え記録を一括審査。3件の `spec-dock scope check` は誤り・警告とも0。本人の2問は追記で解決済み。

- 主審 anthropic / claude-opus-5-5 high は第1回 pass。P0・P1・P2 各0、P3 1件。`.workbench/spec-review/gantt-749-20261215/round-1.json`
- 追加 openai / gpt-6.3-astra high は第1回 pass。P0・P1・P3 各0、P2 1件。`.workbench/spec-review/gantt-749-20261215/secondary/round-1.json`
- 両方とも review-run の自動切り替えで subscription を使用。追加の実行環境エラーによる再試行は審査回数に含めない。両結果は validate-review.py で再検証し、13件の固定値も再照合した。
- 2件の指摘は同一論点。種類ラベルが重複し snapshot.issues にあるのに id がない依存先（KIND_LABEL_MULTIPLE）は、epic-00750 D-01・05 の external と missing のどちらにも明記されず、番号札の分類に解釈の余地がある。既存の診断と未確定段は保持できる。合格を止めない情報として記録する。

### 合格した仕様の SHA-256

| ファイル | SHA-256 |
|---|---|
| `init-00749/requirement.cue` | `8b1356fefaf673bf2a724cb5fa2408f0f6ffdf43d52821b30a18830e5aacf2a2` |
| `init-00749/design.cue` | `afd84f0229487682ce26d7b054448d376955e5d8dfcbc2f11c66d7eec71e0816` |
| `init-00749/plan.cue` | `e7602ac4b033318b816a47f1ed6c9c9e9bc54844ab93d7c04db8fda1bf689dbc` |
| `epic-00750/requirement.cue` | `84c0bd11953f8b752113d6722b5aafd87719db1eefde36cef5be0d97c7208333` |
| `epic-00750/design.cue` | `e77258ffe68e71ff92122c934667fd73c5b0dc71100e6a2fcd23ffd8d99eb758` |
| `epic-00750/plan.cue` | `35b1da5ecdf9ed7e5a366f18a06429018cafe493d7923231c4ad68a0ed430f84` |
| `epic-00751/requirement.cue` | `d296fbdc60e592bbb295af9470d10579b1a668b0d3f3b72e81dcf400edd6edd8` |
| `epic-00751/design.cue` | `bf47365b9590bf831ce5953495e0705a60eb84cf001da7e6a3d2fbf378d92b24` |
| `epic-00751/plan.cue` | `8b367b788530932f051ccf631dd4bb5fd8a036180935213072f1d5076f6a911b` |

### 統括への引き継ぎ

| Epic | Issue 案 | 受け入れの要点 | 先行 |
|---|---|---|---|
| 750 | A1 有効な依存と親の完了から全体の段・前提集合を求める | 3範囲での再計算、継承、交差と実循環、状態と前提集合を既存判定と照合 | なし |
| 750 | A2 工程表の範囲別データを Dashboard の読み取り API で渡す | 同じ版の JSON、範囲と既存画面の一致、可視性・異常・537 Scope と宣言626本の人工例 | A1 |
| 751 | B1 工程表の3範囲を切り替え、選択行の両方向と前提の帯を描く | 全階層の入出辺、束と実端点、番号、遅着、配布後の画面結合 | A2 |

採番前の各 Epic の `iss-00000` は検査用の集約で、実在の子ではない。作成後は各 plan.cue の allocation に従う。仕様作成時点では子の作成・実装・GitHub 変更・コミットは行っていない。
