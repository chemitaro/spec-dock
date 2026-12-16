---
種別: レポート（Issue）
ID: "iss-00795"
関連GitHub: ["#795"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# 仕様化の結果

2026-12-16、統括回答 msg_4a816d5da397 により work pause を採用。S-01 は1人。版更新・実装・配布は今回行っていない。未決の問いなし。

統括は provider の開発可と判断した。epic-00763/discussions/origin.md と owner-decision-01.md Q3 の凍結決定は generic-mona が対象。chemitaro/spec-dock には 2026-12-14 の本人の開発・マージ権限付与がある（iss-00757 plan.cue）。freeze-ledger.json は未作成で、配布時の所管 GM・PM の担当。解凍の台帳を確認したという意味ではない。

## 検証

0.9.17 の help、reference_cli.md C15〜17、canonical_work と dashboard_model を照合。tests/cli_runtime/test_issue432_work_start.py の先頭の開始テスト1件が通過。同じ一時 WriteWorld で pytest の実行時フックから active clear --from iss-00003 --expect-current iss-00003 を追加観測し、終了0、empty、in_progress=true、fake GitHub に spec-dock:in-progress 残存を再現。Dashboard はコード照合のみ。scope check iss-795 は終了0、指摘なし。

## レビュー記録

基点 6b8c9b46be4fe8dc368d1b5c300b8dfced3d6440、clean、基点差分なし。review-run 0.4.1、spec 第1回合格。各結果は validate-review.py で再確認した。記録の基準ディレクトリは /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00795/.workbench/spec-review/iss-00795。

- 主審 claude-opus-5-5 high は round-1.json、round-1.check.json。pass、全優先度0件。
- 追加 gpt-6.3-astra high は secondary/round-1.json、secondary/round-1.check.json。pass、P2 のみ1件。branch switch 後や選択解除後は現在の branch と元の作業 branch が異なり得る。再開時には元の作業 branch を確認する。審査済みの説明資料は変更していない。
- 両者とも review-run の自動切替で subscription。Gemini 4 Neon は CUE 3件のみ（HTML は対象外）。queue register と並行起動後、preview が worktree_changed（20）で停止。主作業ツリーと SHA-256 は不変、canonical status は同期 problem、未保存8件（全体）。canonical_head と blob の一致を確認できず未承認・未送信。queue cancel と gate は cancelled。実同期や設定の変更なし。正本への記入と自動保存・共有の完了は別で、後者は未確認。

### SHA-256

- packet.json eb12027697ea0f21443a28837ab548ff3ea16c9c1962ece9c547f7cf56d1fcc7
- packet-gemini.json 9007fa0bdc5b3bb6a1be4bf0b8b7baba0f8612353de2078a9177b0f0284fbf6b
- explanation.html 2a1e19072340c99d2ae1c636c05d5a76dd5d2ffb714d725997c73b352b428fa7
- requirement.cue f53174053c21c599c2f3d68301ca2d127cd384448c9b46206d235d5c897e967a
- design.cue 59e651cdb5afdb497964591e3c59284120cf37f485741f88a50e3b7947b23f9f
- plan.cue f6bcd570c8175a33d598202aa9cbddda5781454d876205c0fc45de7d9cda7a22

## Phase B 実装記録（2026-12-17）

S-01 を chemitaro/iss-00795 の dfc2b1d300d356952aa45f6cfefe10c9e431143d にコミット。親は 6b8c9b46be4fe8dc368d1b5c300b8dfced3d6440。作者 chemitaro、作業ツリー clean。開始前と実装後に上記 CUE 3件の SHA-256 が一致した。仕様変更なし。

- T-01。明示 ID で open の3種に対応。直接選択とラベルの有無、dry-run と再実行、未保存の仕様・担当者・他の Scope・HEAD・branch・同期要求なしを確認。未登録で CLI 終了2、empty の計画で unchanged が拒否され終了3を再現。Pause の計画に限り unchanged を許し12件合格。
- T-02。短縮 ID が拒否される失敗を既存の selector 解析で解消。Start → Clear → Pause → 既存 branch で再開を fake GitHub、直接記録、リンク、scope show、snapshot からの Dashboard 集計で照合した。
- T-03。拒否、応答不明、反映欠落、解除失敗、新記録の保護とリンク警告を確認。live GET 中の別 worktree の予約を見逃す失敗、解除後の再選択にリンクが追随しない失敗を再現し、削除直前の再照合とリンク更新の排他内の再観測で解消。
- T-04。テキストで scope_id が欠落し、一覧に C85 がない失敗から修正。配布 README（pyproject.toml の readme）、CLI 表、help、版分類、スキル、inventory と旧ハッシュを揃えた。統括承認 msg_38b088c4596c により隔離 installation init で照合後、src/spec_dock/assets/install_root/.agents/skills/spec-dock/SKILL.md → .agents/skills/spec-dock/SKILL.md、src/spec_dock/assets/spec_dock/docs/ の README.md、reference_cli.md、cli-redesign-guide.html → spec-dock/docs/ の同名3件をコピー。4件とも cmp 一致。実環境への導入・installation update・実同期は行っていない。

### 検証結果

環境は UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。pytest は tests/ 配下だけ。ログは .workbench/implement/iss-00795/ の start.md、extra.log、step.log、lint.log、full.log。

- 基点で `make lint` 終了0、`uv run pytest tests/` 終了0（6644 passed、7 skipped）。
- `uv run pytest tests/cli_runtime/test_issue795_work_pause.py` の -xq または -k による個別検証で上記の失敗を確認し、修正後に指定コマンドで全31件合格。
- `uv run pytest tests/cli_runtime/test_cli_vnext_contract.py tests/cli_runtime/test_help_completion_vnext.py tests/cli_runtime/test_issue436_every_command.py tests/cli_runtime/test_issue440_g1_contract.py tests/integration/test_cli_docs_vnext.py tests/integration/test_issue748_distribution.py tests/unit/commands/test_issue765_routes.py tests/unit/infra/test_issue436_docs.py tests/unit/infra/test_issue767_docs.py tests/unit/infra/test_issue748_experiment_docs.py` 終了0（158 passed、7 skipped）。
- `uv run pytest tests/cli_runtime/test_issue795_work_pause.py tests/cli_runtime/test_issue431_dependency_active.py tests/cli_runtime/test_issue432_work_start.py tests/cli_runtime/test_issue432_work_finish.py tests/unit/infra/test_provider_distribution.py` 終了0（65 passed）。`make lint` 終了0。
- 実装後の全件 `uv run pytest tests/` は指定の1回を実行し終了1（6673 passed、7 skipped、3 failed）。schema 3 入口一覧に Pause を追加して対象を81件にし、配布 README の全件数を85に更新。AGENTS.md との共通節を維持するため休止手順をスキル内の独立節へ移し、inventory と写しを更新。隔離導入の test_provider_matches_fresh_consumer_managed_assets 合格後に再コピー。
- `uv run pytest tests/cli_runtime/test_issue440_schema3_stops.py tests/unit/infra/test_issue436_agent_rules.py tests/unit/infra/test_issue511_docs_and_templates.py tests/unit/infra/test_issue767_docs.py tests/unit/infra/test_provider_distribution.py tests/integration/test_cli_docs_vnext.py --tb=short` は初回44 passed、1 failed（一覧の件数が80のまま、終了1）、件数修正後45 passed（終了0）。最終 `make lint` と `git diff HEAD^ HEAD --check` は終了0。修正後の全件合格は未確認。Phase C で同一 SHA の全件とレビューを統括が確認する。

他 clone や別 PC の作業は自動検出できない。開始・終了処理が終わり、他で作業していないことの確認は実行者が行う。正本への記入と自動保存・共有の完了は別で、後者は未確認。
