---
種別: レポート（Issue）
ID: "iss-00847"
関連GitHub: ["#847"]
最終更新: "2026-12-19"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Phase A 仕様審査合格

基点 91b502579bc46d8213fe377e48eb16b85c1fee23。origin.md に基づき、保存 UUID と inode の照合、実行中の厳密比較、旧記録の明示解除を採用。実装・実復旧・版変更は未実施。直接選択は CANONICAL_NOT_LINKED のため依頼指定の main から Scope を確認した。work start は実行していない。

## 検証
scope check は valid、参照漏れなし。説明資料の ds-source に判定と復旧手順を確認。ブラウザ描画は未検証。macOS で保持 fd に対する fgetattrlist の UUID 取得成功。Linux は設計のみ。Darwin で UUID が取れない場合は新規開始も止まる。Linux の対応なしは従来照合。元の branch での再開には別途、先端の版一致と clean が必要。

## レビュー記録
review-run 0.8.2。以下の相対パスの基準は `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00847/.workbench/spec-review/iss-00847`。
- 第1回 Opus 5.5 high `round-1.json` P1 1、P2 1、P3 1。GPT-6.3 Astra high `secondary/round-1.json` P1 2。更新の必須引数と先端の版条件を修正。分析は `review-response.md`。
- 第2回 同じ担当で再開。主審 `round-2.json`、追加 `secondary/round-2.json` とも pass。各 round-2.check.json で valid、P0〜P3 各0。作業ツリー digest 不変。
- Gemini は CUE 3点のみ。説明資料・origin・report は送信対象外。初回は packet の置き場所を修正して再準備し、canonical 24d2c2c60 の blob とコピー照合後 BROWSER_UNAVAILABLE、not_sent、回収不可。第2回の並行開始時は改訂が自動保存前で canonical HEAD と一致せず登録なし。gc pending なし。

gemini: rejected wait_id=34e04f74-415d-4804-bc22-c8d1cdeac239 cancelled=yes error=review_dir_not_empty
gemini: unavailable wait_id=7c8bf13b-7c37-489a-ba08-02a069809e2c cancelled=no
gemini: untracked wait_id=none cancelled=no

## SHA-256（文書は合格時）
- packet.json  `5210dc31f6d7feec23179d4124a6dcb62dddbdc82bad8fecdef8465f2fdb1e99`
- discussions/origin.md  `c7abc4f069844ac0a2b2279735e7c082cb231e6f3dfca08bdf2a2d5469c903e8`
- explanation.html  `e38f3bfa1aae1dba51f4845b7587942e7acf699a535b68df3f049ffa1e090f5b`
- requirement.cue  `355cfccf0720b6d407d614735be05be08601b6dfb97c009cca065073ad2e5be0`
- design.cue  `b08023f89ce7b6015e09cef005d447633a765f1b05a38ea13b1f57a9f9ee67cb`
- plan.cue  `6df9a9863c63c95b3f0bdf9d46bc5769ae5ddc6a040a98a5653857aaf3ead776`
- gemini-packet.json  `4f93b9b312fd9d6882b211a1845ebbbafc61fe5524dac45b4d37ca5216d02da5`
- first-packet.json  `1736275e2004a44284385a9df14803a4d17a1187da5d7ac2604da76bd9053ad7`
- first-gemini-packet.json  `d80f945bc814050fafe8fc14507566ae07a86eb20a015b5367448c4ddc086028`

## D-04 改訂後の仕様審査（ctx_a7093d7c7d41）

この節が現行の審査記録。D-01〜03 は前回合格版と同一。旧版の全記録が物理不一致だけの場合に限り、明示した active clear --project ROOT --all の計画と適用で版差を警告にする。静的更新は不要。R-03、D-04、S-02、T-05・06 と説明資料に反映。scope check は valid、エラー・警告なし。説明資料は ds-source を確認。実装・実データ操作・試験実行は対象外。

基準ディレクトリは `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00847/.workbench/spec-review/iss-00847-d04`。指定の2担当で1回実施。両結果を validate-review.py で再検証し、作業ツリー digest 不変。
- Opus 5.5 high  `round-1.json` pass、P0・P1 なし。
  - [P2] R-03 の版の列挙が実在の旧版と試験時のパッケージ版に合っていない
- GPT-6.3 Astra high  `secondary/round-1.json` pass、P0・P1 なし。
  - [P2] 構造取得失敗時に古いスナップショットが返る経路の検証が抜けている
  - [P2] 旧版解除の例外と配布用CLIリファレンスが食い違う

### 改訂版 SHA-256
- packet.json  `9f3df848d8939d1857f1326316ec6d63abba7cc9994ba520d5e3a3d6b5e7e3b7`
- discussions/origin.md  `c7abc4f069844ac0a2b2279735e7c082cb231e6f3dfca08bdf2a2d5469c903e8`
- explanation.html  `f83ea5156132a2fe4e6eab887b1ba01d43dad0de9d55929a3e95341b3451e752`
- requirement.cue  `262aa01df4dbbd683a3c70d24004af7fb7fb61befac2457d94cc8f21b851baaa`
- design.cue  `f95096b19382ad84343c4d13a1a0fba66550b43deab5052b43c5fdb5d0d4ff3c`
- plan.cue  `cff09acba2c7dd049220bf0c6c20ad52efcd722f385a1ca81f5d41e609e3898a`

## Phase B 実装記録（impl）
- 基点 91b502579bc46d8213fe377e48eb16b85c1fee23、chemitaro/iss-00847、clean。統括によるリンク確認後、改訂版3 CUE の SHA-256 一致を確認。作業先を選択せず実施。説明資料 ds-source の再接続・差し替え・旧記録復旧を確認。
- 全コマンドの環境は UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。
- S-01 a214f6d99261e136dc3325f97a3d993aedd87b35。uv run pytest tests/unit/infra/test_work_target_store.py -q は Red 4 failed, 12 passed（exit 1）、Green 16 passed、属性異常と Linux 模擬追加後 18 passed（各 exit 0）。Darwin の一時ディレクトリの実 fd でも確認。
- S-02 uv run pytest tests/cli_runtime/test_issue440_g1_work_start.py -k 'reconnected or old_clear' -q は Red 3 failed（exit 1）、Green 3 passed（exit 0）。同ファイル -k 'reconnected or old_clear or older_recovery' -q は混在・途中失敗・別作業先など 14 passed（exit 0、追加入力と Git 状態照合後も同じ）。旧 checkout 2種には試験内で package 0.9.20 を設定。旧版解除時は構造を refresh=True で取得し、stale も拒否。配布用 reference_cli.md と台帳を更新。
- make lint は exit 0。ruff check・format と mypy に合格。
- uv run pytest tests/ は1回、exit 1、6897 passed, 7 skipped, 17 failed（4064.92秒）。ログ .workbench/impl-pytest.log。15件は配布用 reference_cli.md と dogfood の差。2件は test_issue766_admission の省略 Namespace で all 属性が無い問題。明示 --all がなければ通常拒否に戻すよう修正。
- 全件収集後の追加試験 uv run pytest tests/cli_runtime/test_issue847_recovery.py -q は4件、追加後6件合格（各 exit 0）。古い構造と取得失敗、lock 後、直接と canonical の capture、clear、削除直前競合、解除後別 root 開始、公開時の UUID を照合。
- 修正後 uv run pytest tests/unit/commands/test_issue766_admission.py tests/cli_runtime/test_issue847_recovery.py tests/cli_runtime/test_issue440_g1_work_start.py -k 'test_changes or issue847 or reconnected or old_clear or older_recovery' -q は28 passed（exit 0、一時ディレクトリ自動清掃の Directory not empty 警告）。追加試験と runtime_dispatch.py の ruff check・format --check・mypy は各 exit 0。
- S-02 f74a9c4d2029d90df5014752c9a929e6c0a985c1。統括承認 msg_a687b6fa121c により、この作業ツリーの spec-dock/docs/reference_cli.md だけを配布元からバイトコピー。cmp src/spec_dock/assets/spec_dock/docs/reference_cli.md spec-dock/docs/reference_cli.md はコミット前・再試験後とも exit 0。単独コミット 636c9e622e43bfd0c39915fba49c026beb915209。installation update は未実行。
- uv run pytest $(awk '/^FAILED tests\// && !/test_issue766_admission/ {print $2}' .workbench/impl-pytest.log) -q は 15 passed（exit 0、25.42秒）。初回失敗17件は全件を対象再試験で確認。最終 SHA の全件再試験は統括のゲートに委ねる。版変更なし、実データ復旧・実機再接続は未実施。
