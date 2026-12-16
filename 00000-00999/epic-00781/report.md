---
種別: レポート（Epic）
ID: "epic-00781"
関連GitHub: ["#781"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

2026-12-16、init-00780・epic-00781 の Phase A（仕様）合格。対象は 0.9.19。実装、公開、導入、Scope の完了は未実施。

- 統括決定 msg_e8cac8cb71b1 に従い、親で回答。回収時に open（回収済み・対応中）へ戻し、追記で再び answered。回収 ID で古い完了を拒否する。Dashboard は個人認証なしで本人限定の到達範囲が前提。図は同梱部品でローカル描画し、回答履歴は既存の canonical 同期で GitHub に残り得る。
- iss-00782（保存と CLI）・iss-00783（本文）→ iss-00784（回答）→ iss-00785（配布と通し検証）。追加決定 msg_b867c8ede117 の判断シートは Initiative R-07、Epic R-11。六項目と題だけの旧記録を描画し、選択肢・推奨理由と回答欄を同じ画面に置く。iss-00786 の登録検査には依存しない。

## Verification

- 両 Scope の spec-dock scope check は checked=true、valid=true、errors=0、warnings=0。
- 両説明資料の node tests/browser/explanation-check.mjs --file 各ファイル --cdn-from-package は VALIDATED。各1図成功、例外0、390px で scrollWidth=390。外向き通信を遮断し同梱資産で代替した説明資料の検査であり、将来の回答画面の検証は各 Issue で行う。
- chemitaro/epic-00781、HEAD と phase_a_base は 215e5cb7a70f16643d09f99b3d612aa3e6dd44fc。Git clean、base..HEAD の差分なし。仕様は自動保存。実在 todo は例の読取だけ。

## レビュー記録

review-run 0.3.3、kind=spec。審査ディレクトリは `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/epic-00781/.workbench/spec-review/epic-00781`。下記は同ディレクトリからの相対パス。修正記録は review-response.md。通常2担当は review-run の自動フォールバックで subscription を使用した。

| 回 | 合否担当 anthropic claude-opus-5-5 high | 追加 openai gpt-6.3-astra high | 追加 Google Gemini 4 Neon |
| --- | --- | --- | --- |
| 1 | round-1.json、exit 10、P1 1件 | secondary/round-1.json、exit 10、P1 3件 | review-slot 予約300秒で期限切れ、未送信 |
| 2 | round-2.json、exit 0、P2 1件 | secondary/round-2.json、exit 0、指摘なし | review-slot 予約300秒で期限切れ、未送信 |

各回とも検証済み。1回目は隔離 CSP での Graphviz と SVG 線の扱い、再回収後の古い完了、配布資産の一致検査の3原因を修正。2回目は同じセッションで追加決定も含めて再審査し、両担当 P0/P1/P3 各0。Gemini は両回とも予約を取得できず、診断・preview・送信には進んでいない。Gemini 用 packet は CUE 6件のみで、説明資料と origin.md は規則上除外。report.md は全審査の対象外。

### 固定したファイル（SHA-256）

通常 packet の正本パスは各 documents.path を参照。再審査前のカタログ HEAD 563671759c77c4c30ed8e24162b18db843b8b9d6 と9ファイルの一致を確認。

| ファイル | SHA-256 |
| --- | --- |
| packet-1.json | `4615895350d28f10590a91b7c311547bddf15f0e8d68e17ecd0920092f936f4c` |
| gemini-packet-1.json | `f7c95026bb3b87dfdc14aa9c4922c4125d3ac9f84e236efc0c6f3e97f6c05956` |
| packet.json | `bd05c0bfc66283cd701394344bc09f065566fa2f4fca1a57cd393af34538abe3` |
| gemini-packet.json | `5feac053358735199363160cd3c9a3e1fdec87e12ee4b8f58622b7f762e2ffb3` |
| round-2.json | `f54eb90aebd2ea39940987c58312806e154caaea457e460ce558e6b2184d114c` |
| secondary/round-2.json | `c9742dfa78be65f384b281d68ee080a21d8697825aad17f81eb74a4fd97a4ee3` |
| init-00780/discussions/origin.md | `0a99dd0708cc51427b5efe8660255812cc3f6be3ce94f02947c3c431c25fed1d` |
| init-00780/explanation.html | `611cac7606f9473233a60cf62f3c25c0ac3a474d93d59701fc113801b9e3c782` |
| epic-00781/explanation.html | `c6a1a9acb4b0326b5e587ecc9b1959989d0cc43cac298b174d111217a9e9a0d9` |
| init-00780/requirement.cue | `930b678381e84aac90ed0cfcfb96b077cb5fda2f7e626f36bd27379881f334cc` |
| init-00780/design.cue | `65cbdf189ab7208b5c8feae5ba107902924321cc12dab494fb75753107b21128` |
| init-00780/plan.cue | `5f58d71691d03901a4c184565ca5f303dff851075e4cf49d3133004264b32bd1` |
| epic-00781/requirement.cue | `377afe101f4c7b6f1bf72bb81bb8e1763ee9537c40b4b7d7bce222b1d03cc2c5` |
| epic-00781/design.cue | `b4e8496a0b81b127ec78269b3af85e68ff6c7f20bbc3c4a850d3b2447c155f7e` |
| epic-00781/plan.cue | `c72dc1cf6d80e4618be339cbabcd7c4280796f58454b9e7e5dd3b802c59088a9` |

## Residual Risks / Follow-ups

- 仮置き・未採用（t-5cwq の答え待ち）。Mac だけの場合の除外項目は Epic plan.mobile。承認済みの幅として扱わない。
- P2 は D-07 と D-11 の配置の読み違い。C2 で推奨理由の直後に回答操作を置き、長い履歴を挟まない順序を確認する。
- CTO に渡す共通 skill の要点は D-10・11。配布側の静的更新は後続 D1 が専用 worktree に限定して扱う。

## 統括による変更（2026-12-16、仕様の合格の後）

- design.cue の D-10：iss-00782（A）の仕様化で、`collect` の追加により公開 leaf が 84→85 になり、既存の試験（test_issue436_docs.py、test_cli_docs_vnext.py、test_issue748_distribution.py）が provider の reference_cli.md・README.md・cli-redesign-guide.html と dogfood・wheel の一致を求めるため、「後続 D1 の明示した静的更新工程でだけ」と A の単独の全試験合格が両立しないと分かった（iss-00782 の担当の問い）。統括の判断で、A の実装の工程でも、その3文書の公開契約・inventory・列挙試験の更新に限り、D-10 と同じ手順（隔離確認、外部 backup、dry-run、差分の限定）で A の実装 worktree だけを対象に installation update を許すよう、D-10 の文を直した。D1 は利用手順と最終の同期を受け持つ。spec-review はやり直していない（範囲を A と D に分ける手順の追加で、受け入れの意味は変えない）。

## 統括による変更（2026-12-16、本人の t-5cwq の答え）

本人が t-5cwq で iphone（出先で iPhone でも見えるようにする）を選んだ（CTO の status msg_221a78dec1fd）。スマホの幅の要件の「仮置き・未採用」を「採用」に直し、未決の問い（questions）から外した。要件・受け入れの中身は変えていないので、仕様の審査はやり直していない。plan.cue の mobile の戻し方は記録として残した。
