---
種別: レポート（Issue）
ID: "iss-00794"
関連GitHub: ["#794"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Phase A 仕様化（0.9.19 向け）

種類変更だけなら保持する。--clear-options は参照先がなくなる推奨も外し、--clear-recommendation は推奨だけを外す。decide・解決記録・回答状態の検査を維持する。

2026-12-17、chemitaro/iss-00792 の 66b22984d8db2db85a841d8227c30865e5843c80（clean）で仕様審査に初回合格。work start、実装、実データの操作、コミットは行っていない。

## 検証と審査対象

外部 spec-dock 0.9.18、cue v0.17.1。作業ツリーには canonical リンクがないため、指定の spec-dock scope show / scope check iss-00794 --project /Volumes/990p2t/workspace/company-os/tools/spec-dock --json で確認。checked・valid とも true、エラー・警告・指摘なし。explanation.html は共有 DS の雛形を使い構造を検査した。ブラウザでの表示検証は未実施。

review-run 0.5.0 の spec 審査。下表の審査ファイルは /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00792/.workbench/spec-review/iss-00794 を基準とする。正本は /Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical/00000-00999/iss-00794。審査対象は CUE 3点で、説明資料、報告、discussions は送信対象外。

| ファイル | SHA-256 |
|---|---|
| packet.json | `463c730cf452e62ec4948e4baea7cb6f461ec99ce6bc9bb05b39d773f9fc80e9` |
| gemini-packet.json | `08cc22615e29a0f66ad48e75714758aa5d4fe03a4580675012af6e5648a81330` |
| requirement.cue | `db25e1ee6f98495e187510afaf6aca9839d8ff1d3d12dde519910cb9c9a72828` |
| design.cue | `e563df90ff326d9210bdfb9435e8b4c703005b2be8e65dba5dac624c5aca5231` |
| plan.cue | `3ea94d733e047eaa8e90fd129ebf8d5948e2c42eeee2bd61b8df042e057888d1` |
| explanation.html | `8a13641350beb44cc4437ad7f5c4fee4d0e808e888fb8299a8621110187030b1` |

## 結果

- anthropic claude-opus-5-5 high は pass（P0 0件、P1 0件、P2 0件、P3 1件）。結果 `round-1.json`、検証 `round-1.check.json`、実行記録 `round-1.meta.json`。
- openai gpt-6.3-astra high は pass（P0 0件、P1 0件、P2 0件、P3 0件）。結果 `secondary/round-1.json`、検証 `secondary/round-1.check.json`、実行記録 `secondary/round-1.meta.json`。
- 主審と GPT の結果を validate-review.py で再検証し、同一 SHA、各 latest.meta.json、文書ハッシュの一致を確認。両者とも review-run が自動で subscription を選択。
- Gemini 4 Neon は review-execution §1 の共通キューで並行予約。各 preview の canonical_head・git_blob・全コピー・SHA-256 とプロンプトを確認。初回は待機中にカタログ HEAD が進み stale_preview（送信なし）。同一内容を再固定し残り時間で再度準備。gemini: queue_timeout（exit 20、未送信・結果なし）。記録は gemini/state.json と次の manifest。
  - gemini/previews/2dad96825f701df75dae4d734a41aefa/manifest.json、canonical_head fda2d327121af111bb8691f80436429740679bd4
  - gemini/previews/9f040b7f5b054e7fa510787903b13000/manifest.json、canonical_head 720975bec25c9227dbfa97130b982e06ba80bee5

## 引き継ぎ

未決の問い・P0/P1 なし。次は統括による開始と実装。以下は審査時の参考指摘で、仕様への修正は行っていない。

- `[P3] F-01とF-02は同じerror.codeと終了値で、受入条件の「区別」と食い違う`

# Phase B 実装（2026-12-18）

開始時は chemitaro/iss-00794、e68ec9c0d84b80b3d4eeeadc0b1d03cb1b1f83e6、clean。Phase A の3点の SHA-256 が上表と一致。66b22984d からの Dashboard 回答 UI・installation update などの差分は親更新と回答回収の契約に影響なし。active show、scope show で iss-00794、epic-00080、init-00079 を確認。試験環境は UV_PYTHON=3.11、UV_PROJECT_ENVIRONMENT=.venv-py311。依頼に従い全件は最後の1回に限定。開始時の uv run pytest tests/cli_runtime -k todo -q は58件合格（exit 0）。

## S-01 — 500583df4974380a1efed1996da7bd87603c1dbb

親の明示解除を既存の変更集合に渡し、子・競合は変換前に拒否。F-01 と F-02 は仕様の個別定義どおり TODO_INVALID / 2、problems の field を検査。以下の絞り込みは uv run pytest tests/cli_runtime/test_issue549_todo.py -k 式 -q。

- clear_decision_fields は未認識 USAGE_ERROR（exit 1）から1件合格（exit 0）。
- 'clear_history or clear_conflicts' は履歴合格、子が unchanged となり失敗（exit 1）。制限追加後 clear_ は T-01〜04 の4件合格（exit 0）。通常と dry-run で拒否時の保存 bytes・changeset 不変も確認。
- uv run ruff check は対象3ファイルで exit 0。uv run mypy は試験のタプル型推論2件で exit 1、型注釈後に対象試験で exit 0。

## S-02 — f4072631429011fd757a69ccd704b906f2a681ee

uv run pytest tests/cli_runtime/test_issue549_todo.py -k clear_answer_guards -q は2件合格（exit 0）。人工回答の訂正・再回収、pending の同値拒否、collected の実差分拒否と同値・note 許可、旧・最新 ID での done/cancel、閉鎖・再開後の保護を確認。既存の transition が S-01 の変更集合を正しく処理し、追加の不整合や Red はなく試験のみ追加。対象の uv run ruff check、ruff format --check、mypy は exit 0。

## S-03 — 2f16e67b1ac0a544645af24aee2b8c7cbf74a985

- uv run pytest tests/unit/infra/test_provider_distribution.py -k wheel_decision -q は help・資産更新前に1件失敗（exit 1）、更新後1件合格（exit 0）。試験内で uv build --wheel、uv venv、uv pip install --no-index --no-deps で隔離した非 editable 環境を作成し、空の一時 Git リポジトリへ installation init。add と update の help の差、配布3資産と正本・dogfood の一致、inventory のハッシュと旧値を確認。文書例の実行は T-01 の人工 ID で確認。
- uv run pytest tests/cli_runtime -k todo は64件合格、2317件選択外（exit 0）。uv run pytest tests/unit/infra は951件合格（exit 0）。make lint は ruff check、ruff format --check、mypy とも合格（exit 0）。
- spec-dock scope check iss-00794 --json は checked、valid とも true（exit 0）。外部 CLI 確認時は launchctl・systemctl・loginctl の代替を PATH 先頭に置いた。コード移動・改名なし。実データの変更、既存 consumer の installation update、サービス操作なし。

## Phase B 再開後の全件試験（2026-12-18）

統括指定の 2f16e67b1ac0a544645af24aee2b8c7cbf74a985 で再開。仕様3点の SHA-256 は Phase A と一致。S-01〜03 と make lint は完了済みで再実施なし。再起動前の全件試験はそれぞれ 3% と 17% でログが途切れ、終了値不明。プロセスの消失を確認して復旧した。

- UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest tests/ は 6,821 件中 6,814 件合格、7 件スキップ、失敗なし（exit 0、5401.06 秒）。サービス管理コマンド3種の代替を PATH 先頭に配置。完走ログと終了値は .workbench/implement/iss-00794/pytest-recovery.log、pytest-recovery.exit。
- git diff --check e68ec9c0d..HEAD は exit 0。作業ツリーは clean。仕様との差は確認されず、レビュー・最終品質ゲート・PR・マージは統括に引き継ぐ。

## Phase C 最終品質ゲート（2026-12-18）

e68ec9c0d84b80b3d4eeeadc0b1d03cb1b1f83e6 から合格コミット 1fc04951d8dbd46ff17ecf6f2449362307be7917 までの全差分を確認。Phase B の 2f16e67b1 に origin/main 3a3e748d7（#831 の工程表と iframe 試験）を競合なく取り込んだ。仕様3点のハッシュは不変。仕様差・記録専用コミットなし。

.workbench/final-quality-gate/iss-00794/attempts/01/ に証跡を保存。
- 主審 Anthropic claude-opus-5-5 high subscription は review.json と review.check.json、追加 OpenAI gpt-6.3-astra high subscription は review-secondary.json と review-secondary.check.json。ともに exit 0、全8観点を確認、P0〜P3 なし。
- Gemini 4 Neon は preview.json の unsafe_input（exit 20）で未送信。予約取消済み、snapshot gc の残件なし。
- UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 で make lint は exit 0、uv run pytest tests/ は 6814 passed、7 skipped、exit 0。tests/manifest.json と tests/manifest.check.json で同一 SHA の合格を確認。
