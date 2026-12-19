---
種別: レポート（Issue）
ID: "iss-00844"
関連GitHub: ["#844"]
最終更新: "2026-12-19"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Phase A 仕様化

0.9.21 向け。通常の端末入力は human を維持し、6操作で非端末・非対話・JSON・yes 時は主体の明示を求める。本人の回答と担当の回収は現状維持。未決の問いなし。

chemitaro/iss-00844 の 91b502579bc46d8213fe377e48eb16b85c1fee23。iss-00847 のため work start なし。指定 project の scope check --offline は valid、CUE 指摘なし、構造 snapshot は stale。実装・配布・版変更・Git 操作による保存なし。製品の試験と DOM 確認は後続工程。

## レビュー記録

記録先 /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00844/.workbench/spec-review/iss-00844

- packet.json SHA-256 02376714cacefed3a11c9ea580b4332363c28f97648ce4aff6810d01453657dd
- requirement.cue SHA-256 d64ed931a5137305f814f4b4bfd041c382db433bbeb437923655fc6822124807
- design.cue SHA-256 f533a719bbcb695cf76a3a70e56d21883c36514ac595979a21ced4bfae035aa2
- plan.cue SHA-256 0af3370725c43ede96bfcbe19df482f1e9e2989507196884fbe11e9346d34105
- discussions/origin.md SHA-256 9c3260b02382e42261df353a26096d90b857f08e19fab24f3bcbb7a13df255f2
- explanation.html SHA-256 1437fdbbd0077ba133e670790d10c89c26f054e693cc298293ab585a20023ee0
- gemini-packet.json SHA-256 6b32f200eae1db6ab60011fad7d673501a1925d40990f614619bb7bec0d082d0

- claude-opus-5-5 high 合格。round-1.json、round-1.check.json。P0・P1・P3 各0、P2 1件。
  - [P2] S-01単独の段階では既存試験が赤くなり、保持契約の確認と両立しない

- gpt-6.3-astra high 合格。secondary/round-1.json、secondary/round-1.check.json。P0・P1・P3 各0、P2 2件。
  - [P2] 旧配布元による再同期では更新済みの静的資産を復元できない
  - [P2] --record の用途が既存の回答原文の参照契約と食い違う

両者とも review-run の circuit_open による同一モデルの subscription 経路。P2 は規定に従い記録のみ。実装時は S-01 の段階で旧試験への影響を切り分け、資産の逆更新を避け、--record は回答原文の参照先として扱う。

Gemini 4 Neon は説明 HTML と発端を除く CUE 3点を canonical_head 873b112be476e43d60e1b3dc9234fad46c8b6f2f で照合。自動保存後に予約し、preview 確認と承認後に混雑で期限終了。送信・回答なし。

gemini: queue_timeout wait_id=d47b2f94-1df9-4a31-a303-469580514698 cancelled=yes

## Phase B S-01

- 91b502579 から 10d1bd1ad。仕様3件の SHA-256 は Phase A 記録と一致。iss-00847 のため work start は未実行。
- UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 で `uv run pytest tests/cli_runtime/test_issue549_todo.py -k missing_actor -q --tb=short` は変更前 exit 1（6操作と stdin 4件が失敗）、変更後 exit 0（10件）、閉鎖と判定例外を分離後 exit 0（11件）。一時 todos/ のファイル名と bytes、終了2、診断を照合。make lint は exit 0。
- S-01 の仕様差なし。mac-resources が caution で全件の開始時ベースラインは未取得。統括レビュー後の S-02 で既存の省略呼出しを移行し、最後に全件検証予定。配布資産は未変更。

## Phase B S-02・S-03

12月19日の本人決定で S-01 を審査なしで受理し、同じ実装担当が S-03 まで実施。レビュー・最終ゲートは実行せず、全件は PR #851 の CI に委ねる。指定の Python 3.11 環境を使用。

- S-02 139d789917041f6249bb32872514f597469d999b。既存 test_a_task_lives_in_the_catalog_and_is_seen_from_another_worktree が省略で終了2となることを再現。uv run pytest tests/cli_runtime/test_issue{549_todo,550_todo_aggregate,436_every_command,440_schema3_stops}.py は95件、追加の -k 'actor_terminal or explicit_actor' は2件、tests/integration/test_todo_answer_http.py -k 'not browser and not handoff' は8件、各 exit 0。Chrome の require_escalated は approval policy Never で起動前に拒否され、DOM は未検証。
- S-03 b5fdc8a9b258d60f4816a0026f1cbc94e5d479cb。配布例と wheel help の2件が変更前 exit 1。隔離した 0.9.18 consumer の installation update 出力から3ファイルを同期。実環境更新なし。uv run pytest tests/unit/infra/test_{issue551_todo_rules,provider_distribution,issue785_todo_answer_docs}.py tests/cli_runtime/test_issue785_todo_example.py tests/integration/test_issue838_release_0_9_19.py は34件、例の追加後に test_issue785_todo_example.py は4件、各 exit 0。変更 Python の Ruff・mypy 合格。静的資産を戻す場合は3ファイルの配布元・写し・inventory を同時に戻す。--record は回答原文の参照を維持。
