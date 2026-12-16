---
種別: レポート（Issue）
ID: "iss-00796"
関連GitHub: ["#796"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

2026-12-16 Phase A 完了。統括回答 msg_4d05690f45e7 に従い、依存の予行は planned を保ち、would_change と変更不要時の案内を追加する。欠落を許す削除の予行も対象。S-01 は1人、未着手。版更新なし。

## Verification

- 人工の WriteWorld で配布版 0.9.17 と phase_a_base 6b8c9b46be4fe8dc368d1b5c300b8dfced3d6440 を比較。初回 add は両方 succeeded/0、変更1件。登録後の add 予行2回は配布版で PRECONDITION_FAILED/3、main で planned/0・effects=[]。辺は常に1本。0.9.17 の後の iss-00761（d48ac639a）で重複 add の終了3は修正済み。逆向きの未登録 remove --missing-ok の予行は両版とも同じ効果検査で終了3。記録は .workbench/specify/iss-00796/out.log。
- scope check iss-00796 は修正前後とも終了0、エラー・警告・指摘なし。作業ツリー clean、基点から HEAD まで差分なし。実装・pytest・commit は行っていない。

## レビュー記録

review-run 0.4.1、spec、上記基点。以下の審査ファイルは .workbench/spec-review/iss-00796/ 相対。各回の主審は Claude Opus 5.5 high、追加は GPT-6.3 Astra high。各結果の .check.json と独立した再検証で valid を確認。

- 第1回 packet.json。round-1.json は fail（P1 1、P3 1）、secondary/round-1.json は pass（指摘なし）。配布元と利用側の文書一致を求める既存テストとの矛盾を D-02、S-01、T-03 で修正。対応は review-response.md。
- 第2回 packet-2.json。round-2.json は pass（P0/P1/P2 各0、P3 1）、secondary/round-2.json は pass（全0）。P3 は案内の行位置・書式を実装者に委ねる点。未決の問いなし。
- Gemini 4 Neon は両回未取得。共通 FIFO で並行予約し、gemini-packet.json、gemini-packet-2.json とも preview が worktree_changed（20）。canonical HEAD af8639b095f9e915e7664b87eb5478da4839b0ab の3文書の blob が入力と異なり未送信。両予約は取消後 gate で終了確認。説明 HTML・報告・discussions は審査対象外。実際の同期には介入していない。

### SHA-256

- packet.json `0a559dff052c227ded3ac6e567fc3d372d5b7e11cc4eaeebd0b6a183a32aac9c`
- gemini-packet.json `099a4e5186db797c71b28dce9c4bd55f63987206bb9f5a5f75b4a50af923e999`
- packet-2.json `1bc1e8b613ac96790808fdfcba5693ff93a7809d2278833b6fa89eea53061915`
- gemini-packet-2.json `c44b9ca8e4bf728547b4fe0c7444d13ab66a0323f7b12c7694271a771c77efb0`
- requirement.cue `24e6922e068809542bc37c16450c14f7fe2576e2dedf95030068beb3eb764c56`
- design.cue `893083d65f8375a80cd2e2c3024a4c491ad0c64aed6f9a92e6086e9500402034`
- plan.cue `5bd8b4acb20293985c77dd7d7786a515315927e209d930b71faafaf45b4d064c`
- explanation.html `afa3315530d172c3aac87d380bc18f202d33f709ea8a17fe6a614833c34b16bc`

## Residual Risks / Follow-ups

初回実行が failed でも一部登録されたという報告は再現せず、原因未確定の別件。予行の効果検査は実行時には通らない。正本の自動保存・共有は未確認。後続では上記ハッシュと照合する。

## Phase B 実装記録（2026-12-16）

S-01 を chemitaro/iss-00796 の 39b4f5fd356a8246a78db3b16d610e70187ce19d にコミット。親は Phase A 基点、作者 chemitaro、作業ツリー clean。開始前と完了時に上記 CUE 3件の SHA-256 一致を確認。依頼に従い status を含め CUE は未変更。仕様との差なし。

- 直接の辺の再読結果を成功した予行だけに would_change として返す。変更不要なら planned、効果なしでデータの後に案内を表示。実行・拒否・共通の効果検査は維持。初回 failed の報告は原因未確定の別件として残す。
- C23/C24 と help を更新し、隔離した wheel の新規導入を検証後、旧値を照合して作業ツリーの同名文書を更新。配布元とバイト一致。iss-00782 と統合する場合は両方の内容を保ちハッシュを再計算する。
- UV_PYTHON=3.11、UV_PROJECT_ENVIRONMENT=.venv-py311。ログは .workbench/implement/iss-00796/。全件は依頼どおり最後の1回のみとし、開始時は対象テストに限定した。

| コマンド | 終了値と結果 |
|---|---|
| `uv run pytest tests/cli_runtime/test_issue440_g2_dependency.py` | 基点 0、15件合格 |
| `uv run pytest tests/cli_runtime/test_issue440_g2_dependency.py -k preview_direct --tb=short` | 1、項目欠落3件と未登録 remove の終了3を再現。修正後 0、4件合格 |
| `uv run pytest tests/unit/infra/test_provider_distribution.py -k wheel --tb=short` | 1、help の項目欠落。修正後 0、1件合格 |
| `uv run pytest tests/cli_runtime/test_issue440_g2_dependency.py tests/cli_runtime/test_issue761_dependency.py tests/unit/infra/test_provider_distribution.py tests/integration/test_issue440_release_0_5_0.py::test_the_migration_notes_describe_0_5_0_and_the_dogfood_copy_matches` | 0、62件合格 |
| `spec-dock scope check iss-00796` | 0、エラー・警告0。サービス管理コマンド3種を PATH 先頭で拒否 |
| `make lint` | 0、ruff check・format・mypy 合格 |
| `uv run pytest tests/` | 1、6,662件中6,654件合格、7件スキップ、1件失敗。full.log、full.exit |
| `uv run pytest tests/unit/infra/test_issue767_docs.py tests/unit/infra/test_provider_distribution.py tests/integration/test_issue440_release_0_5_0.py::test_the_migration_notes_describe_0_5_0_and_the_dogfood_copy_matches` | 履歴順修正後 0、18件合格。recheck.log |

全件の唯一の失敗は test_inventory_records_each_change_once。旧 SHA-256 を履歴の先頭に挿入したため既存順が崩れた。全件実行後は inventory の追加位置だけを末尾に修正し、既存検査を含む上記18件で確認した。候補 SHA の全件合格は未確認。レビュー・最終品質ゲート・PR・マージは統括担当。
