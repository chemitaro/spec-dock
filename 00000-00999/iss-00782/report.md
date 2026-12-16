---
種別: レポート（Issue）
ID: "iss-00782"
関連GitHub: ["#782"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

2026-12-16、iss-00782 の Phase A（仕様）合格。親の history に回答・訂正・回収を追加し、未回収の間だけ answered とする。回収後は open に戻し、追記と再回収後の古い ID による完了・取消を拒否する。共通保存と CLI を5手順・16試験で検証する計画を作成。実装・版更新・公開・実在 todo の操作は行っていない。

公開 leaf の追加と既存の配布一致検査を両立するため、統括回答 msg_105721e4747b と改訂 Epic D-10 を採用。Phase B の S-05 で公開契約3文書、inventory、列挙試験を更新し、隔離確認後に A の実装 worktree だけに静的更新する。利用手順・最終同期は D1。今回は静的更新なし。

## Verification

- 外部 spec-dock 0.9.17 で active と階層を確認。0.9.19 は目標版。scope check iss-00782 は valid=true、errors・warnings 各0、cue v0.17.1。
- node tests/browser/explanation-check.mjs --file 対象資料 --cdn-from-package は VALIDATED。外部通信を遮断し同梱部品を使用、図1/1、例外0、390px で scrollWidth=390。初回の権限昇格指定はホストの never 設定が拒否したため、既定の full access で実行。確認対象は説明資料のみ。製品の DOM は C が検証する。
- chemitaro/iss-00782、HEAD と phase_a_base は 215e5cb7a70f16643d09f99b3d612aa3e6dd44fc。Git clean、基点からの差分なし。仕様は自動保存。テンプレート配下の .workbench 8件は追跡済みの配布物だったため、指定 worktree 直下に use-workbench の作成処理で専用領域を用意し ensure で確認。

## レビュー記録

review-run 0.3.3、kind=spec。審査ディレクトリは `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00782/.workbench/spec-review/iss-00782`。以下はそこからの相対パス。各結果に同名の .meta.json と .check.json があり、全件を validate-review.py で再検証。通常2担当は自動フォールバックで subscription を使用。

| 担当 | 結果 | exit | P0/P1/P2/P3 |
| --- | --- | --- | --- |
| 主審 anthropic claude-opus-5-5 high | round-1.json | 0 | 0/0/1/0 |
| 追加 openai gpt-6.3-astra high | secondary/round-1.json | 0 | 0/0/1/0 |
| 追加 google gemini-web neon | gemini/spec-1b.json | 0 | 0/0/0/0 |

通常 packet の10件をカタログ d63e0a8ae7746f80d712e6c0cb0789d35235f4a1 と照合。Gemini は予約取得、診断成功。送信前の binding_mismatch は worktree を実パス指定して解消。自動保存で stale_preview となり未送信を確認後、再準備し ce35ce6dbf8ac2fb3627484926b0899418de61fa の9件の blob・SHA-256・全コピーと prompt、manifest を照合。承認入力 e1b92458df142eb60b803b2969fba0222663c312de0843d2d953626f5beb3303 で1回送信し、結果確定後に予約解放。report と discussions は審査対象外。

### 固定した SHA-256

| ファイル | SHA-256 |
| --- | --- |
| packet.json | `16313d5d9dcc3de4b81be0ba6357200a2612a4fb0acee2ba760fd7a01de53582` |
| gemini-packet.json | `13833c17faafdff6f0a56d3cbbcc341578cc6e1c5f6a75cb88301358e4d8bf07` |
| round-1.json | `10258224e16daeae5ebe554f32ed3e7f77ada0979f89aeca6d8402fa8b7a2fee` |
| secondary/round-1.json | `03f287d5f58a0c4fef13bc24db216d8a6cb23346e4de9b5f8f3deba4d6dfa395` |
| gemini/spec-1b.json | `5f8fe1bf56f480a110214bf73c920a4b374eeec0561fcbfc42066f73497f84e1` |
| iss-00782/explanation.html | `9abac194b099f8a0fce55448ac5c2b970367c9932976d9dc287052544ecffdcb` |
| init-00780/requirement.cue | `930b678381e84aac90ed0cfcfb96b077cb5fda2f7e626f36bd27379881f334cc` |
| init-00780/design.cue | `65cbdf189ab7208b5c8feae5ba107902924321cc12dab494fb75753107b21128` |
| init-00780/plan.cue | `5f58d71691d03901a4c184565ca5f303dff851075e4cf49d3133004264b32bd1` |
| epic-00781/requirement.cue | `377afe101f4c7b6f1bf72bb81bb8e1763ee9537c40b4b7d7bce222b1d03cc2c5` |
| epic-00781/design.cue | `72b1bd8822e5235bf49892baab494fd9e0c886d2059d38e399c6d078f7139545` |
| epic-00781/plan.cue | `c72dc1cf6d80e4618be339cbabcd7c4280796f58454b9e7e5dd3b802c59088a9` |
| iss-00782/requirement.cue | `7b5dff215657f3b87a2546c5ef2d2718d788d43e2290d00543f85c49a1581ab7` |
| iss-00782/design.cue | `19e68b645e01c1f81dcacbf338f6c6a888176614bdc8746647383570199b84af` |
| iss-00782/plan.cue | `4bc32b2e15ba5a1c9a668b515a145fb1c50503a162cdb7c69f28c3d82aad1743` |

## Residual Risks / Follow-ups

第1回は全員 pass、P0/P1 なし。P2 の2件は記録のみ。

- Opus。元ファイルが未回答で写しだけに回答がある場合は、機械的な完了拒否を保証しない。F-03 と Epic D-05 に従い、写しの統合と検査まで反映・完了を止める。
- GPT。説明資料の完了行の「反映先」は担当が別途照合する。--record が示すのは原文の参照先であり、反映先の保存は保証しない。
- Gemini。指摘なし。規則により説明資料を除外し CUE 9件を審査。

スマホ幅は仮置き・未採用（t-5cwq の答え待ち）。統括が反映し、A の保存・CLI は変更不要。

## Phase B 実装記録

chemitaro/iss-00782。開始時の HEAD・clean・9件の仕様ハッシュ・impl 設定一致。active show と scope show は --offline --json で確認（キャッシュは stale）。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。基点 make lint 成功、S-01 の対象90件成功。依頼どおり全 pytest は S-05 後に限定。各手順の command は plan.cue の同番号、実行結果は以下。仕様の status は固定のため変更しない。

- S-01 90def83044f6a2a9fdf6b9e03279f2c6453dc711。uv run pytest -q tests/unit/cue/test_todo_type_parity.py -k answer で answer_state 欠落、実 CUE の禁止欄エラーが unmatched、tests/cli_runtime/test_issue549_todo.py -k privacy で診断に原文混入（各1件失敗、exit 1）。禁止欄を値を許さない制約で表現し、UTF-8 と診断を修正。uv run pytest tests/unit/domain tests/unit/cue tests/cli_runtime -k todo は92件、make lint はテスト変数の型修正後成功（各 exit 0）。
- S-02 973d785da86ec7a9df5b836a37e34c59bf0c9d0d。uv run pytest -q tests/unit/domain/test_todo_record.py -k handoff は未知の answer で1件失敗（exit 1）。親の検査を子分岐の前に置き、uv run pytest tests/unit/domain -k todo は53件、make lint とも exit 0。
- S-03 8f7f4d77b382a047c88be9e00258c7bed0c1d61f。uv run pytest -q tests/cli_runtime/test_issue549_todo.py -k revision_and は revision 欠落で1件失敗→1件成功。-k 'serialized or misplaced' は2件成功。uv run pytest tests/unit/application tests/unit/infra tests/cli_runtime -k todo は73件成功・履歴語彙の一致1件失敗（exit 1）。Epic D-10 の実行パッケージ専用 views/todos/logic.js に3操作の訳だけ追加。既存検査は維持し74件成功、make lint 成功（各 exit 0）。共通 JS・HTTP・静的コピーは変更なし。
- S-04 328951041224a8a646ce95760444c020c0102c81。uv run pytest -q tests/cli_runtime/test_issue550_todo_aggregate.py -k pending で counts.answered 欠落1件失敗→成功。uv run pytest tests/unit/domain tests/unit/application tests/unit/infra tests/cli_runtime -k todo は128件成功・既存の表示順1件失敗（exit 1）、件数を末尾へ移し129件と make lint 成功（各 exit 0）。
