---
種別: レポート（Issue）
ID: "iss-00757"
関連GitHub: ["#757"]
最終更新: "2026-12-15"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

2026-12-15、iss-00757（A1）Phase A の仕様審査は第1回で合格。基点と HEAD は `c29405809f68513d1943693457939436af51fbd0`。実装は未着手。1リポジトリの観測を入力に、依存と親の完了を区別して範囲ごとに全体を数える。Orca の情報を入力に含めない。5手順・13テストで1 Issue のまま引き継ぐ。

- `spec-dock scope check iss-00757` は errors=0、warnings=0。git status は clean、基点からの差分なし。
- 証跡は当該 worktree の `.workbench/spec-review/iss-00757/`。同じ `packet.json` で `review-run run --kind spec` を並行実行。両審査とも設定による自動切り替えで subscription を使用した。
- 主審 anthropic claude-opus-5-5 high は `round-1.json`、pass、exit 0。P0・P1・P2 各0件、P3 1件。
- 追加 openai gpt-6.3-astra high は `secondary/round-1.json`、pass、exit 0。P0・P1・P3 各0件、P2 1件。
- 両方とも validate-review.py の再検証と各 round-1.check.json が一致。対象外の変更なし。10文書と packet のハッシュ、作業ツリーの digest も審査前後で一致。親 Epic の文書は並行更新に備えて同一内容を packet 横の epic-00750/ に固定した。審査中に上位へ追加された D-07 と割り当てを照合し、A1 の入出力と担当範囲が変わらないことを確認した。

### 実装時に参照する指摘

- P2（追加、T-10）。next に行が残っても done の枠への境界辺は除く。open の通常 Issue と missing の参照が残るのは待ち手が範囲内かつ done 以外のとき（R-06、D-06）。
- P3（主審、T-03）。循環からの影響は直親で止まらず、完了辺で到達する Initiative や後続の親にも及ぶ（D-01・02）。

両方とも情報として記録した。合格した仕様は変更していない。

### SHA-256

| 固定した文書 | SHA-256 |
|---|---|
| `packet.json` | `6a54fa35647d0acb615438641b6fd2a766d272f0087aff5968c3975064b095c0` |
| `iss-00757/explanation.html` | `2fd502778b0a6b82c492cfb6d46f6eca238b6e0dfb3ed0f0ef23ad1d55236bcd` |
| `init-00749/discussions/owner-decision-04.md` | `c1e321d26dcae41948226b241175c00ddabd7ed90f4993147b41a89721f270f5` |
| `init-00749/discussions/owner-decision-05.md` | `edd452507995cf4e50a887e7d2e588416166096cb723777f091a24caa41357eb` |
| `init-00749/discussions/owner-decision-06.md` | `f89801aa17b1aed9ff2ab1c5175ba6c88e0bac4b06dccf7793dbdb2a3e13b49f` |
| `epic-00750/requirement.cue` | `84c0bd11953f8b752113d6722b5aafd87719db1eefde36cef5be0d97c7208333` |
| `epic-00750/design.cue` | `e77258ffe68e71ff92122c934667fd73c5b0dc71100e6a2fcd23ffd8d99eb758` |
| `epic-00750/plan.cue` | `b2091caee37d54f6d7a0a35b9a1d32e1f483b218e687870131d816580c85c9f9` |
| `iss-00757/requirement.cue` | `f4c576fa28ea0f27069b7cc74eccde8603090394623a90bc4f8e6ba906a48fe8` |
| `iss-00757/design.cue` | `dda50919371e2487000762b27fc69f9ca916f4da6ed5198948c89c8d0c8f3c71` |
| `iss-00757/plan.cue` | `f25dedd606d7f233f050703815dd0ee99cdccb0c4ce0984bee2ceb34dcfcca2e` |

## Phase B（統括の転記、担当の記録 .workbench/implement/iss-00757/report.md）

基点 c29405809f68513d1943693457939436af51fbd0。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。基点で make lint と uv run pytest は exit 0（5841 passed, 7 skipped）。審査済み3文書の SHA-256 は一致。計画の status は依頼に従い固定し、ここで進捗を記す。正本は書込対象外。全手順で spec-dock scope check iss-00757 --offline、make lint（ruff check・format・mypy）を実行。対象は src/spec_dock/runtime/domain/gantt.py と tests/unit/domain/test_gantt.py。
S-01 T-01/02。uv run pytest tests/unit/domain/test_gantt.py -q で入口未実装2件、親の前提で KeyError 1件の Red → 全体の段、最寄りの宣言と境界を実装。uv run pytest tests/unit/domain -k gantt は3件成功。ScopeView の型を絞り込み、lint と scope check を含め exit 0。
f845528d73ed6784f7ce62b26b7077ffcc548b41 c29405809f68513d1943693457939436af51fbd0 feat(runtime): ガントチャートの依存関係と段階を構築
S-02 T-03〜05。uv run pytest tests/unit/domain/test_gantt.py -q --tb=short で循環の誤採番、親欠落の診断なし、境界 KeyError（各 exit 1）→ 強連結成分、原因伝播、直結と境界の分類を実装。uv run pytest tests/unit/domain -k gantt 7件、lint・scope check は exit 0。
a5f778fc2733e5b3dd84bcabbbe096ea0551ba3b f845528d73ed6784f7ce62b26b7077ffcc548b41 feat(gantt): 依存関係の診断と境界ノードを追加
S-03 T-06/07。uv run pytest tests/unit/domain/test_gantt.py -q --tb=short で状態と summary 欠落（16件、1件 exit 1）→ 既存判定を保持し、子の状態と子孫の段を分離。uv run pytest tests/unit/domain -k 'gantt or canonical_readiness or dashboard_model' 68件成功、lint・scope check exit 0。
56d26c5a061ab03fbac613f72d45394d58f524b9 a5f778fc2733e5b3dd84bcabbbe096ea0551ba3b feat(runtime): Ganttノードに状態・準備状況・子孫サマリーを追加
S-04 T-08〜10。uv run pytest tests/unit/domain/test_gantt.py -q --tb=short で now 対象過多、done 枠と closed external の辺残存（exit 1）→ 範囲ごとの対象と辺で再採番。keep_visible は dashboard_model.py の定義に照らし閉じた親20,30で真、子23で偽とテストを訂正。uv run pytest tests/unit/domain -k gantt 27件、lint・scope check exit 0。
1bcfbfc026ea6f4f07726052720c43085806539e 56d26c5a061ab03fbac613f72d45394d58f524b9 feat(domain): ガントチャートの表示範囲に応じて段階を再計算
S-05 T-11〜13。uv run pytest tests/unit/domain/test_gantt.py -q --tb=short で focus 不在と循環時の自身の混入（各 exit 1）→ 逆探索で起点を訪問済みにし、説明の印と計数を分離。T-13 の入力順・不変性と多段菱形は追加時点で成功。1040件の鎖を追加。uv run pytest tests/unit/domain 959件（gantt 33件）、lint・scope check exit 0。各回 --offline にキャッシュの古さの警告あり、CUE 検査自体は errors=0 warnings=0。区切りレビューなし。A2 は Edge.source/target を from/to、Summary.counts.not_planned を not-planned に対応させる。
0f2c2aa55b3f173246ddeaea724703db5d834fac 1bcfbfc026ea6f4f07726052720c43085806539e feat(gantt): 集中対象ごとの依存関係を追加
最終 HEAD 0f2c2aa55b3f173246ddeaea724703db5d834fac で uv run pytest exit 0。================= 5874 passed, 7 skipped in 2726.71s (0:45:26) =================
