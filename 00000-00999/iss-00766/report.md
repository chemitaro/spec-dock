---
種別: レポート（Issue）
ID: "iss-00766"
関連GitHub: ["#766"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

2026-12-16、Phase A の仕様化と仕様審査に合格。直接依存は iss-00765。通常変更41経路と uninstall を入口で判定し、切替3操作の固定 commit、bootstrap と remove の実体を別に照合する。適用前は failed / 3、適用済み・不明なら partial / 6 と効果を残す。単独 sync と登録同期を分け、閲覧と復旧を維持する。凍結は担当者の運用で、CLI は台帳を探索しない。

## Verification

- `chemitaro/iss-00766` の基点と審査対象は `e049501bcd0c6d29adb0d5cbaa1cb37f84ccf133`。直接選択、親、依存を照合。審査前後の digest 一致、Git clean、基点から HEAD の差分なし。
- `spec-dock scope check iss-00766 --json` は errors・warnings とも0。要件6、失敗条件5、設計6、手順6、試験17。正本の全 pin を審査後に再照合。
- sandbox の正本書込制限には対象ファイル限定の権限で対応。設定は変更していない。

## Residual Risks / Follow-ups

分割提案、未決の問い、範囲逸脱なし。実装・試験は未着手。S-04 後に K1。撤去完了後の再撤去は版印欠損で終了3に変わる。付随する他 root のリンク整備は既存の扱いを維持する。並行の iss-00759 が扱う資産と dashboard_http.py、共有 envelope.py の変更予定なし。運用手順の配布と全体演習は iss-00767。

## レビュー記録

2026-12-16、review-run 0.3.3 の spec 第1回で合格。3件とも同一 HEAD で exit 0。validate-review.py でも再検証し、各 check と meta、latest.meta の一致を確認。P0・P1 なし。修正・反論・再審査なし。以下の審査パスはこの worktree の `.workbench/spec-review/iss-00766/` からの相対パス。

| 担当 | 結果 | P0 / P1 / P2 / P3 | 記録 |
|---|---|---|---|
| 主審 anthropic claude-opus-5-5 high | pass | 0 / 0 / 1 / 2 | `round-1.json` |
| 追加 openai gpt-6.3-astra high | pass | 0 / 0 / 2 / 0 | `secondary/round-1.json` |
| 追加 google gemini-web neon（推論指定なし） | pass | 0 / 0 / 0 / 0 | `gemini/spec-1.json` |

Opus と Astra は review-run が同一モデルの subscription に自動で切り替えた。Gemini は送信前に worktree の指定形式を合わせ、自動保存を待って再度 preview した。親子の CUE 計6件を canonical_head `fdab5f83d50babfec63105d0f847566f395be5d6` と git_blob、SHA-256、全コピー、prompt に照合し、承認した入力は `9a556ec57dfabdfa94c7ab6e23f2a294a03de45f839cf6b615f37737f20858f9`。送信1回、6件読了、予約解放済み。canonical の許可形式外の説明 HTML と親 discussions 2件は Gemini に渡さず、他2者が確認した。report.md は審査対象外。

### 非阻害の指摘

主審の P2 は版印が存在しない削除対象での復旧案内の限界。P3 は親子の設計番号の読み分けと、worktree add 後の location・target の明示性。追加 Astra の P2 は replace 設定下で復旧用 Git 表示例が検査対象と異なり得る点、T-03 のうち canonical sync / accept / restore / resume の dry-run は公開構文で拒否され、全経路の比較は dispatch への直接入力で成立する点。記録のみ。

### SHA-256

- `packet.json`　`fa8c8fd961d4281a0b5aded81dff07f4799d2430d3d1d883d944c735c5b635fa`
- `gemini-packet.json`　`5a0394a87f5ddd3711fe9c938fe3223fdaf4da06c81d2af361c1d7fde8a267d5`
- `epic-00763/requirement.cue`　`0ddffee077502dc535bf8e63be8e145651d2d52abac454daf5eb11845436c96c`
- `epic-00763/design.cue`　`06239304dcfbfde64d10b53ea95e5df5c9f1c17cdc5e3405b96775085f1822fb`
- `epic-00763/plan.cue`　`c971d651002aeafa87930a622ee03096b4ffdae8ac34dd9081657f587055c803`
- `iss-00766/explanation.html`　`2895211a23921719c23440f0d867811dad00f5d98860f854c1ae240d7bd2460b`
- `epic-00763/discussions/owner-decision-01.md`　`bd5c4355bb5228c2bee521e102422dfdbb40a3760a02c87acbbe2373559ad5c6`
- `epic-00763/discussions/origin.md`　`337b96cd4b9ab77b176edb1f52979b8c2ed5d41c7a435235e6b11d58f3d8c996`
- `iss-00766/requirement.cue`　`40c937efdb184a6cbf41c7ab2a8c51882a898876464104d1b22ed65ba87266c4`
- `iss-00766/design.cue`　`a4f7370908a17fb66482ec64f1d315aea27a8ff218720b8705b1e1d812836be2`
- `iss-00766/plan.cue`　`af5db9b1ccada47e068386c58551f36489413f71d68e8fc6cf75f72e32a2fac8`

## Phase B 実装の記録（統括の転記、担当の記録 .workbench/implement/iss-00766/report.md、2026-12-16）

Python 3.11.10、UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。開始点は start.md。正本3件の SHA-256 は Phase A 記録と一致。全 pytest は依頼により最後のみ。
S-01 5671d91998257b4eff10754ba312299fd8913141。uv run pytest -q tests/unit/application/test_issue765_guidance.py -x で change_guidance 未定義 exit 1 → 28 passed exit 0。test_issue766_version.py -x は commit 引数未対応、次に秘密パス露出で exit 1。修正後 uv run pytest tests/unit/application tests/unit/presentation tests/unit/domain/test_issue764_versions.py tests/unit/infra/test_issue764_marker.py 1327 passed exit 0。make lint と spec-dock scope check iss-00766 --offline 成功。
S-02 8dc28a8f2fc9d9f85e87b218fa7d50b9c9da8936。test_issue766_admission.py -x で欠損でも業務成功 exit 1 → 8 passed exit 0。uv run pytest tests/unit/commands tests/cli_runtime/test_issue436_every_command.py tests/cli_runtime/test_issue765_reads.py tests/cli_runtime/test_issue440_schema3_stops.py tests/cli_runtime/test_issue715_experiment_guidance.py tests/integration/test_issue413_assets.py tests/integration/test_issue764_installation.py は 338 passed exit 0 (s2.log)。追加 -k resolution 4 passed exit 0。make lint と scope check --offline 成功。
S-03 acdb5a1ab006e29e72c03269a0dbd659706848c1。test_issue766_commit.py -qx は未定義 exit 1 → 20 passed、-k responses 旧Gitと異常mode 2 failed exit 1 → uv run pytest tests/unit/infra tests/unit/application -k 'version or marker or issue766' 222 passed exit 0。scope check --offline と make lint 成功。
S-04 cd4f219893e7c315e9e860cb96a5f26d9989e804。test_issue766_switch.py は計画成功・診断欠落・選択変更とref消失・ロック中の元変更の各Red exit 1 → 9、4、4、3件成功。移動baseの注入はmainに固定。uv run pytest tests/cli_runtime/test_issue440_g1_work_start.py tests/cli_runtime/test_issue440_g1_branch_lock.py tests/cli_runtime/test_issue440_g3_branch.py tests/integration/test_issue440_g3_git_boundary.py tests/integration/test_issue440_g1_start_processes.py tests/cli_runtime/test_issue766_switch.py は初回137件、最終140件成功 exit 0。make lint は重複挿入除去後 exit 0、scope check --offline 成功。
K1 R1 .workbench/code-review/iss-00766-k1/{round-1,secondary/round-1,gemini/code-1}.json は順に pass 0、fail 10、pass 0、全件再検証済み。Gemini は code 制限で正本なし、追跡14件と全差分。P1二件を a95342267ed5ac580002faa2141c4695f54ccf37 で修正。test_issue766_switch.py -k moved 2失敗 → 4成功、test_issue766_version.py -x access_token露出 → 165成功。uv run pytest tests/cli_runtime/test_issue440_g1_work_start.py tests/cli_runtime/test_issue440_g1_branch_lock.py tests/cli_runtime/test_issue440_g3_branch.py tests/integration/test_issue440_g3_git_boundary.py tests/integration/test_issue440_g1_start_processes.py tests/cli_runtime/test_issue766_switch.py tests/cli_runtime/test_issue431_branch.py tests/cli_runtime/test_issue432_branch_followups.py tests/unit/application/test_issue766_version.py は327件成功 exit 0。make lint、scope check --offline 成功。詳細は review-response.md。
K1 R2 a95342267ed5ac580002faa2141c4695f54ccf37。全範囲 --resume、.workbench/code-review/iss-00766-k1/{round-2,secondary/round-2,gemini/code-2}.json 全員 pass exit 0、validate-review.py 有効、P0/P1 なし。Astra の既出 P2 のみ。Gemini は正本なしで追跡14件・全差分・前回からの差分を確認。両回とも予約解放。
S-05 83f5cbed3b71fd7481128523d27580733b5f0fc0 test_issue766_worktrees.py 9 failed exit 1 → 9 passed、-k 'changes or protection' 6 failed exit 1 → 6 passed。uv run pytest tests/cli_runtime/test_issue440_g3_worktree.py tests/cli_runtime/test_issue440_g3_worktree_bootstrap.py tests/cli_runtime/test_issue440_g3_worktree_remove.py tests/cli_runtime/test_issue429_canonical_link.py tests/cli_runtime/test_issue766_worktrees.py 188 passed exit 0。make lint と scope check --offline 成功。
S-06 6493882571103e40b0310527edb9228a6a7e8b62 test_issue765_reads.py -k installation 旧uninstall期待で exit 1 → test_cli_entrypoint_vnext.py と test_issue765_reads.py 16 passed exit 0。finish -k version_repair 成功。uv run pytest tests/unit/commands tests/unit/application tests/cli_runtime tests/integration/test_issue413_shim.py tests/integration/test_issue440_g3_git_boundary.py 初回 2929 passed 1 failed 7 skipped exit 1（test_registered_saves の登録を同版で行い、その後旧版・欠損を作るよう変更し単独同期停止も確認）→ 個別1 passed → 同じ command 2930 passed 7 skipped exit 0。make lint と scope check --offline 成功。
全 uv run pytest 6493882571103e40b0310527edb9228a6a7e8b62、1回のみ exit 0。================= 6581 passed, 7 skipped in 2872.63s (0:47:52) =================

全試験ログは同じディレクトリの full.log。最終 HEAD で make lint、git diff --check 成功、作業ツリー clean。正本は指定どおり不変。実際の利用先・GitHub・常駐には変更なし。K1 第2回は各 latest.meta.json と meta が一致。Opus、Astra とも review-run の自動切替で subscription を使用。Gemini 送信承認 SHA-256 は第1回 f734b6a4bcd577021007021ca8df4dd068e7f87c618c97734ddddf38fa73cfa6、第2回 a986be998b5858f33b8b50907fbc3a0967d989811a0df2d808ede81b7ece7c19。Astra P2「固定 commit の実 Git 試験が利用者の Git 設定を継承する」は記録のみ。Phase C は統括担当。

## コミットと変更パス

### 5671d91998257b4eff10754ba312299fd8913141 fix(version-guidance): バージョン不一致時の停止案内を追加

src/spec_dock/runtime/application/version_guidance.py
tests/unit/application/test_issue765_guidance.py
tests/unit/application/test_issue766_version.py
### 8dc28a8f2fc9d9f85e87b218fa7d50b9c9da8936 fix(runtime): バージョン不一致時の変更操作を拒否

src/spec_dock/runtime/commands/runtime_dispatch.py
tests/cli_runtime/test_issue765_reads.py
tests/integration/test_issue413_assets.py
tests/support/canonical_repo.py
tests/unit/commands/test_issue765_routes.py
tests/unit/commands/test_issue766_admission.py
### acdb5a1ab006e29e72c03269a0dbd659706848c1 feat(runtime): コミット時点のバージョン情報を検証する

src/spec_dock/runtime/application/version_guidance.py
src/spec_dock/runtime/infra/commit_marker.py
tests/unit/infra/test_issue766_commit.py
### cd4f219893e7c315e9e860cb96a5f26d9989e804 fix: checkout時のバージョン不一致を検出する

src/spec_dock/runtime/application/canonical_branches.py
src/spec_dock/runtime/application/canonical_work.py
tests/cli_runtime/test_issue766_switch.py
### a95342267ed5ac580002faa2141c4695f54ccf37 fix(runtime): ブランチ参照と機密情報の判定を修正

src/spec_dock/runtime/application/canonical_branches.py
src/spec_dock/runtime/application/canonical_work.py
src/spec_dock/runtime/application/version_guidance.py
tests/cli_runtime/test_issue766_switch.py
tests/unit/application/test_issue766_version.py
### 83f5cbed3b71fd7481128523d27580733b5f0fc0 fix(worktree): worktree操作時の版数変更と保護対象を検出

src/spec_dock/runtime/application/canonical_worktrees.py
src/spec_dock/runtime/application/direct_bootstrap.py
src/spec_dock/runtime/application/direct_worktrees.py
tests/cli_runtime/test_issue766_worktrees.py
### 6493882571103e40b0310527edb9228a6a7e8b62 test(cli): checkoutバージョン不一致時の操作拒否を検証

tests/cli_runtime/test_issue440_g1_work_finish.py
tests/cli_runtime/test_issue765_resident.py
tests/integration/test_cli_entrypoint_vnext.py
tests/integration/test_issue765_reads.py
