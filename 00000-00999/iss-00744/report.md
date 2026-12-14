---
種別: レポート（Issue）
ID: "iss-00744"
関連GitHub: ["#744"]
最終更新: "2026-12-14"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

## レビュー記録

2026-12-14、Phase A（standard）の spec-review は第2回で合格。P0 0件、P1 0件、P2 1件、P3 0件。実装・試験は未実施。

- phase_a_base と審査対象 HEAD は `442f9dfba4769d97d8cbbdc4f1e2e07e0b147853`。直接選択は空。統括指定の iss-00744 と親 epic-00080、init-00079 を scope show で確認した。
- `spec-dock scope check iss-744 --offline` は exit 0、valid=true、エラー0件。範囲外の explanation.html に既存の EXPLANATION_SKELETON 警告あり。階層は保存済み snapshot を参照。
- `review-run run --kind spec` は policy.md §2 に従い anthropic / claude-opus-5-5 / high。両回とも CLI が circuit_open で subscription を自動選択した。第1回は exit 10（P1 1件、P2 2件）。予行の効果を planned のみにするよう D-03 と T-01 を訂正し、空のフォルダも存在で判定することが明確になった。第2回は --resume で exit 0、validate-review.py でも valid=true、pass。審査前後で作業ツリーは clean、digest と各 pin が一致。
- 残る P2 は公開コマンド数の固定値。実装時はルート README、配布 docs/README.md、reference_cli.md、tests/unit/infra/test_issue436_docs.py と tests/integration/test_cli_docs_vnext.py の 73 件表記・検査に注意する。
- PR 作成後は統括がマージ前に CTO（Orca msg_c803c55643f7 の送り手）に通知する。

合格 packet は `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00744/.workbench/spec-review/iss-00744/packet.json`。同じ場所に round-1.json、review-response.md、round-2.json、各回の .check.json と .meta.json を保存。

| 審査対象 | SHA-256 |
|---|---|
| packet.json | `5320d8e95509a92ce1e4d33ce4b0f961c998d8caf48bc6847691d20508afb5d9` |
| requirement.cue | `d768cb202a4bc54cfc698d6404a3d85b85d7bcd9100812c618a420e373a40fdc` |
| design.cue | `c18da878a20e22755de4942fd822f3cb8cd7f47be6ec552ab7614bf7034c11fa` |
| plan.cue | `99f104e7ad34ff7eea4ef1efbafdf24a51445b66d7c5dd231e64186be329f054` |

## Phase B 実装記録

2026-12-14、chemitaro/iss-00744。モデル gpt-6.3-astra、effort medium。上記の3件の SHA-256、直接選択のローカル記録、親の文書、依頼原文を確認した。隔離 HOME で active show / scope show --offline は構造 snapshot 不足のため終了値3。統括が指定した正本を使用した。

- 基点 442f9dfba4769d97d8cbbdc4f1e2e07e0b147853 で make lint 成功、uv run pytest は 5348 passed、7 skipped。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311（3.11.10）。HOME と XDG_STATE_HOME は一時領域。試験の Git はローカルで、gh と scheduler を代替した。基点の試験中は .workbench/implement/iss-00744/draft に作業用コピーを置き、各 Red → Green の後に手順別の差分を保存した。基点終了後、順に反映し各 command を本作業ツリーで実行。
- S-01 done、afd31a88b73e8452f76316207aef7cd3a31616ce。新 leaf 未登録で予行が2、不正なパスが3、現役・重複した状態所有者が予行成功する Red を再現し、引数、厳密な読取、lstat、実験保護と予行を実装した。適用はこの時点では閉じた。uv run pytest tests/cli_runtime/test_issue744_unregister.py tests/cli_runtime/test_cli_vnext_contract.py tests/cli_runtime/test_issue436_every_command.py && make lint は127件合格、lint 全項目合格。作業用コピーで補完・schema 3 を含め113件合格、7件スキップ、実験の全 leaf 拒否1件合格。git-autocommit が既定の日本語指定に反して英語でコミットした。履歴変更の許可は統括に照会した。
- S-02 done、6bb3183a17df44f07e807699118754294e301b10。適用が3、ロック競合が UNSAFE、書込失敗が3になる Red から、登録簿→cycle の順で排他し、各時点で再検査してから公開と状態除去を行うようにした。事前と公開後の障害・再読不能・部分削除を区別。uv run pytest tests/cli_runtime/test_issue744_unregister.py tests/cli_runtime/test_issue430_canonical_remove.py tests/cli_runtime/test_issue430_canonical_sync.py && make lint は175件合格、lint 全項目合格。旧一覧の同期は既存のロック内再読で skipped / unregistered になり、state.json は再生されなかった。
- S-03 done、35352e8b25f9f8996d63b72bc7777a3913f2b7d7。sync の案内欠落、引用符のあるパスの text が shlex.split で元に戻らない例、todo の案内欠落、コマンド表と許可境界の不足を Red で確認した。各診断の予行を実行して選択行を照合し、解除後に同期・todo が健全な登録だけで成功すること、単体・複数失敗、専用 root、dashboard 非波及を確認した。uv run pytest tests/cli_runtime/test_issue744_unregister.py tests/cli_runtime/test_issue430_canonical_sync.py tests/cli_runtime/test_issue550_todo_aggregate.py tests/unit/infra/test_issue436_agent_rules.py tests/integration/test_cli_docs_vnext.py tests/integration/test_issue413_wheel.py && make lint は写し反映前に reference_cli.md の一致だけ失敗（188件合格）、同期後は189件合格、lint 全項目合格。新規 wheel を一時環境に非 editable で導入し、隔離 consumer の help、資料、skill と全静的資産の一致を検査した。
- 写しの別コミット 3e06bd7760793ab46ca411a932922bf54d3df8e5。uv run pytest tests/unit/infra/test_issue436_docs.py tests/unit/infra/test_issue477_authoring_docs.py tests/unit/infra/test_issue494_ci_sample_docs.py tests/unit/infra/test_issue551_todo_rules.py tests/unit/infra/test_issue613_repository_nesting_docs.py tests/unit/infra/test_issue715_experiment_docs.py は反映前の一致検査5件失敗から全47件合格。統括の依頼追記と追加承認 msg_05e3a1278484 に従い、spec-dock/docs/README.md、spec-dock/docs/reference_cli.md、spec-dock/docs/cli-redesign-guide.html、spec-dock/docs/canonical.md、spec-dock/docs/todo.md、.agents/skills/spec-dock/SKILL.md のみを配布元と同じにし、ルート README.md のコマンド数を74にした。6件とも変更前後のバイト一致と static-inventory.json の旧 digest 保持を照合。利用者環境のインストールはしていない。

## 逸脱と判断

- 仕様 CUE は3件とも合格時の SHA-256 のまま。各 status は統括指定に従い本記録に記載した。機能の仕様差はない。S-01 の英文コミットについては統括への照会 msg_dc759652fc2e が利用枠のため配信待ちと表示された。履歴の変更はしていない。
- 試験ログは .workbench/implement/iss-00744/ の baseline.log、s1.log、s2.log、s3.log、extra.log。実データ、実ジョブ、GitHub には接続していない。変更後の全件試験、最終品質ゲート、push、PR、CTO 通知とマージは統括の後続工程。
