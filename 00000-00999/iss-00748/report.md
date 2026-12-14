---
種別: レポート（Issue）
ID: "iss-00748"
関連GitHub: ["#748"]
最終更新: "2026-12-15"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

Phase A 完了。統括が通常側から experiment request で依頼の版を固定し、record で判断を1行ずつ追記し、history で当時の版まで参照する設計とした。正本は clone の既存台帳の隣に置く ID 別 JSONL。統括の日誌は参照だけ。実験の削除後も履歴は残る。七欄の充足は許可を与えず、現時点は提案で止める。

## Verification

2026-12-15 JST、chemitaro/iss-00748、phase_a_base と HEAD は 4055eb6de198587bb3ee8c3e95e5c8225c091d6d。直接選択 iss-00748、親 epic-00714、上位 init-00713。spec-dock 0.9.16、CUE v0.17.1。両回のレビュー前に spec-dock scope check iss-00748 --json が exit 0、checked・valid、エラー・警告・対応漏れなし。method-selection.md は chemitaro/agents の merge 878ecf3e25932188838adb2b890652185bab1734 を gh api で取得し、固定したローカル資料と同一の SHA-256 を確認。

## レビュー記録

strict の spec-review に第2回で合格。証跡はこの worktree の `.workbench/spec-review/iss-00748/`。review-run run --kind spec を両レーンで同じ packet に対して並行実行。各回とも validate-review.py の再検証と保存された check は一致し、全 pin と clean な worktree の digest は審査中不変。

- 第1回、主は exit 10（P0 0、P1 1、P2 1、P3 1）、追加は exit 0（P3 1のみ）。主の P1 を採用。成果のない時間切れや隔離異常でも、固定版と停止根拠を必須とした stop を未照合・判定不能で記録できるよう修正。measurement の登録・実体照合は維持。詳細は review-response.md。
- 第2回、主 anthropic claude-opus-5-5 high は round-2.json、exit 0（P0/P1 0、P2 1、P3 0）。追加 openai gpt-6.3-astra high は secondary/round-2.json、exit 0（P0/P1 0、P2 0、P3 1）。両者が P1 解消を確認。
- 課金経路は設定に委任。追加の初回は起動失敗後に同じ値で再実行。第2回は両者に --resume を指定し、追加は継続、主は前セッションが見つからず review-run が同じモデル・推論の新規実行に切替。主の第1回はシェル照合に制限があり、担当側で別途全ハッシュと作業ツリーを照合した。

合格 packet と documents 全6件、関連証跡の SHA-256。説明資料は審査対象外の補足。

| ファイル | SHA-256 |
|---|---|
| `packet.json` | `88c7cecc242206ded99074a0cb126554f8edd06b28ecbd646496b1f2a7465866` |
| `discussions/origin.md` | `9ae22bbdbfa423ef2c03554dccc5929bd08f19acb6e0fa9dd8fb943fe37b1382` |
| `/Users/iwasawayuuta/.agents/skills/coordinate/references/method-selection.md` | `794ae3b0482581d5568f0cfb898d918cf2be1073bfd636d909be556f8613b862` |
| `/Volumes/990p2t/workspace/company-os/content/governance/decisions/20261212-adaptive-sdd-pstack-initial-decisions.md` | `b6f1caee456bfcf86b784524f73f91b7181bdbe169addf86bf98f8aef69a6783` |
| `requirement.cue` | `1aaabc98c37e327a371bc20cc36d7de8014cbecdada9f828cb2608853da9661d` |
| `design.cue` | `bf446f4c9eec4b90d408c7c729d6fb1cc8d22f6fc20fdb49240b06ed8cc745bf` |
| `plan.cue` | `5b668f77a3d1e68678e46d89da1ada7ec51fbebb4ac43081943591ea03a9533f` |
| `packet-round-1.json` | `80548865e20c7bad9977a9d7028cf989f3ffbb4e94fcc24a063f5216b7d8ec67` |
| `review-response.md` | `71fd5a76447c7fa1c9623ac483540b8fb057946da9ad2dcbd66e27b94b011bff` |
| `round-1.json` | `ae3a6f65980b909d059ce363f4aba92df433931abbc4d4b5ef053c8a64ae6e30` |
| `round-1.check.json` | `be3a7e342aec113de9dd445cefc5e4230993e7a2ea44316845b2eb0ab5dd9055` |
| `round-1.meta.json` | `2f38a9eb35a8cd98faf7bb4ccd85747f4423f6521b06ed2280a5e98055a42c86` |
| `secondary/round-1.json` | `7163ce44ffde6763fc6b6d60e21eb4dc25b09dc1bb5c5a62280a8e6288c3bf28` |
| `secondary/round-1.check.json` | `23540ba572f6425bc58538004286c6fdce0a418b12d1a4df6b2a34f0d1ec6b20` |
| `secondary/round-1.meta.json` | `bec98239dd4d57f294a7402a636328ccb20a0f094aece8c13e614a0972ff8171` |
| `round-2.json` | `67a5186ad1399e6b7234478c9b930c73c01e166ec56e6ea9d65dc60915a9e5e3` |
| `round-2.check.json` | `165a9720451b36793b3c3b954b963021d768715717f45c39e2c1b96e3156f6f8` |
| `round-2.meta.json` | `0701de6af81dd54a5f5e85556629cc910f114a81be4ba1d674655f614d39c28e` |
| `secondary/round-2.json` | `b0af5352cc50d793e36ef206d74445899d6972e1ff065acad50f601b9bb890a8` |
| `secondary/round-2.check.json` | `23540ba572f6425bc58538004286c6fdce0a418b12d1a4df6b2a34f0d1ec6b20` |
| `secondary/round-2.meta.json` | `e0d7fe1720fad1f796eca7d451d3bdb76de0f7c9f57c47e6c22de52966a84869` |
| `explanation.html` | `b8d3906cfec5f8f53223a785e74723247ee49bb7adf6ee058a6eeda199acd2e1` |

## Residual Risks / Follow-ups

非阻害の指摘は記録のみ。主 P2 は日誌での clone 識別の形式と照合方法、追加 P3 は仕様の Git 操作に関する説明と基点読取の区別。初回主 P3 の比較値に含む digest は実際には対象 ID の台帳一件分。履歴は clone ローカルで、証拠本体は統括が別に保全する。

分割提案・未決の問いなし。Phase B 以降は統括に引き渡す。対象 Scope の正本は通常 sandbox の書込対象外のため、設定を変えず対象だけ承認付きで保存した。製品実装・テスト変更・Git による仕様保存・push・マージ・GitHub 更新・work finish は行っていない。

## Phase B（S-01〜04、session impl）

統括の転記（担当の記録 `.workbench/implement/iss-00748/start.md`。正本の追記は担当の自動承認の範囲外だったため）。worktree `chemitaro/iss-00748`、基点 `4055eb6de198587bb3ee8c3e95e5c8225c091d6d`。Python 3.11。

| Step | Commit | Red | Green |
|---|---|---|---|
| S-01 | `e81bd5153` | モジュール・検証なし | `pytest -k 'issue748 and terms'` 3 passed、make lint 0 |
| S-02 | `1f117ec2c` | History なし、不正な判断・予算を受理、load なし | `pytest -k 'issue748 and rows'` 4 passed、make lint 0 |
| S-03 | `ea93e820c` | execute なし、リンク数の誤り | `pytest -k 'issue748 and store'` 15 passed、make lint 0 |
| S-04 | `da2dc1315` | 未登録の依頼、help 例、件数、store_true の fixture | plan.cue S-04 の指定 359 passed 7 skipped、make lint 0 |

- 開始時の全件：5675 passed、7 skipped。
- S-04 後の全件：5714 passed、7 skipped、3 failed（S-05 の文書照合 `test_cli_docs_vnext`・`test_issue436_docs`・`test_issue511_docs_and_templates`。S-05 で更新する前提）。`git diff --check` 合格。

### 区切りのコードレビュー（S-04 後）

- `review-run --kind code`、anthropic claude-opus-5-5 high、対象 `da2dc13157aad6bd88b76fef0b96948d67da9516`、結果 pass（P0・P1 なし）。`.workbench/code-review/iss-00748/round-1.json`。
- P2 1件：`experiment_history.py` の正本照合で `GitProcessError` が捕まらず `GIT_FAILED/5` と生の出力になり、recheck 時は作成済みの親の効果を失う（D-06 違反）。統括判断：S-05 の前に impl 担当が直す（dispatch `ctx_9b717756822e`）。

### P2 修正（区切りレビュー後）

- `08b7329c9`：`GitProcessError` を実験履歴の I/O 障害として捕捉。修正前に初回 `GIT_FAILED` と再照合時の終了値5を再現。修正後は生の出力なしで初回 failed/5、再照合 partial/6 と mkdir の効果を保持。`pytest -k issue748` 44 passed、make lint 0。

## Phase B（S-05、session docs）

統括の転記（担当の記録 `.workbench/implement/iss-00748/docs.md`、`s05-full.log`）。

- `77dcaaeba`：配布元の docs 4件（canonical.md に「提案と判断の記録」節、「始める前」を提案止まりに。reference_cli.md に C82〜C84 とエラー。README と HTML を84件に）、ルート README の件数、static-inventory.json（旧値を known_old_sha256 に保持）、dogfood の写し4件（バイト一致）、`test_issue436_docs`・`test_cli_docs_vnext` の84件化（「全81コマンド」の不在を追加）、新規 `test_issue748_experiment_docs.py`、T-13 の `test_issue748_distribution.py`（新しい wheel を非 editable 導入し、consumer で提案、stop、create 後の新版、三結果、別 checkout、remove 後の参照まで）。
- 指定の -k 85 passed、make lint 0、`git diff --check` 0、全 pytest 5725 passed 7 skipped exit 0。S-04 後の3件の失敗は解消。仕様との差・逸脱なし。
- Phase C：main（#747、`78eafa130`）の取り込みと最終品質ゲートを dispatch `ctx_c741f26198c5` に依頼。
