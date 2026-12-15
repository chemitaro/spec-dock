---
種別: レポート（Issue）
ID: "iss-00764"
関連GitHub: ["#764"]
最終更新: "2026-12-15"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

## レビュー記録

2026-12-15、Phase A の仕様審査は第2回で合格。基点は `chemitaro/iss-00764` の `687ea9002cc6b61d857fe0b7548c12072b165f8a`。実装・製品更新・Git の変更なし。

- `spec-dock scope check iss-00764 --json` は修正前後とも errors 0、warnings 0。要件5件、失敗条件3件、実装6手順、試験14件。実装と試験実行は Phase B 以降。
- 版の向きと資産分類を分け、逆更新・本体不明を拒否し、保全・復元検証と退役後に版印を公開する。親の最新追記どおり全13件は 0.9.17、generic-mona は凍結継続。旧版と逆方向は隔離した見本で検証する。
- 共通部分は `presentation/envelope.py` の表示を対象2コマンドと版の2コードに限定する設計。並行の iss-00758・00761 の経路と canonical check の同名コードには適用しない。分割提案・未決の問い・範囲の逸脱はない。
- 通常のサンドボックスからは正本への書込み不可のため、許可された正本ファイルだけ昇格して記録した。設定は未変更。`canonical status` の案内は `[sandbox_workspace_write]` の `writable_roots = ["/Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical"]`。

### spec-review

作業ツリーの `.workbench/spec-review/iss-00764/` を基準に示す。主審は anthropic claude-opus-5-5 high、追加は openai gpt-6.3-astra high。両回とも同一資料を並行審査し、review-run の自動切替で subscription を使用。各結果を validate-review.py で再検証した。

| 回 | 結果ファイル | 判定 | P0 / P1 / P2 / P3 |
|---|---|---|---|
| 1 主審 | `round-1.json` | pass | 0 / 0 / 1 / 0 |
| 1 追加 | `secondary/round-1.json` | fail | 0 / 1 / 0 / 0 |
| 2 主審 | `round-2.json` | pass | 0 / 0 / 1 / 0 |
| 2 追加 | `secondary/round-2.json` | pass | 0 / 0 / 0 / 0 |

第1回の追加 P1 は、show の成功を一律 succeeded とした誤り。外部 CLI と _render_result の照合により、--dry-run の planned を維持するよう R-02・D-03・T-05 を訂正した。`review-response.md` と再固定した packet で両審査を再開し、解消を確認。未確認範囲なし。主審の P2 は版印だけ欠損した際の次手が show の再実行を指し得る点で、非阻害につき記録にとどめた。

### 合格した packet と資料の SHA-256

第1回は `packet-round-1.json` に保存。第2回の packet と正本9件は審査後にも全件照合し、作業ツリーは clean、基点からの差分は空。

- `.workbench/spec-review/iss-00764/packet.json`　`f8bb88a2dcd81f36504bfc6b21982c2f4f5b692baa736495ad5ba07f1dd952d2`
- `iss-00764/explanation.html`　`0e5ae246c8e5ce74b94979fdd0d97993ff6a70fc41561dabeea14d52f79fe8a0`
- `epic-00763/requirement.cue`　`0ddffee077502dc535bf8e63be8e145651d2d52abac454daf5eb11845436c96c`
- `epic-00763/design.cue`　`06239304dcfbfde64d10b53ea95e5df5c9f1c17cdc5e3405b96775085f1822fb`
- `epic-00763/plan.cue`　`c971d651002aeafa87930a622ee03096b4ffdae8ac34dd9081657f587055c803`
- `epic-00763/discussions/origin.md`　`337b96cd4b9ab77b176edb1f52979b8c2ed5d41c7a435235e6b11d58f3d8c996`
- `epic-00763/discussions/owner-decision-01.md`　`bd5c4355bb5228c2bee521e102422dfdbb40a3760a02c87acbbe2373559ad5c6`
- `iss-00764/requirement.cue`　`7e5564da1c4e58de7afcafe5ebc88bf8d9143b279dbc2b0873e4c0094c94825a`
- `iss-00764/design.cue`　`b27436b0d0ed9df625a9c0f8693dffc35e86d962a1065817efe8b6f7cb9bc1e0`
- `iss-00764/plan.cue`　`f6cbf91ad766353d0c8e82ca9547836bfc5058deedcb684996d54eb7ee866483`

## Phase B 実装の記録（統括の転記、担当の記録 .workbench/implement/iss-00764/report.md、2026-12-15）

3853a7bef141828a3d608806dd46c74d52c33970 feat(runtime): インストール版とチェックアウト版を比較する

src/spec_dock/runtime/domain/installation_version.py
tests/unit/domain/test_issue764_versions.py
S-01 uv run pytest tests/unit/domain -k issue764 初回6失敗、形式追加23失敗（各exit 1）→29合格 exit 0。make lint exit 0。
ded6a14563d95ff5099e7eadb7e309f926c07795 feat(runtime): 安全にバージョンマーカーを観測する

src/spec_dock/runtime/infra/version_marker.py
tests/unit/infra/test_issue764_marker.py
S-02 uv run pytest tests/unit/infra/test_issue764_marker.py 5失敗→5合格、危険な実体等21失敗→26合格。失敗exit 1、合格exit 0。開く直前の交換を追加し uv run pytest tests/unit/infra 905合格、make lint ともexit 0。
2f045485f5baae58647f4e3f98647a5b655f160c feat(installation): add version mismatch diagnostics for installation show - バージョン比較と安全な更新案内を追加 - show の警告表示を整え、重複する復旧案内を抑制 - インストール状態と案内の統合テストを追加

src/spec_dock/runtime/application/direct_installation.py
src/spec_dock/runtime/application/version_guidance.py
src/spec_dock/runtime/presentation/envelope.py
tests/integration/test_issue764_installation.py
S-03 uv run pytest tests/integration/test_issue764_installation.py -x version_file 不在と引用の変形で順にexit 1→12合格。uv run pytest tests/unit/presentation tests/integration/test_issue413_assets.py tests/integration/test_issue764_installation.py 846合格 exit 0。未対応features案内の追加Red exit 1→結合26件 exit 0。make lint 型・書式修正後exit 0。scope check --offline exit 0。git-autocommit の件名は英語で空行なし。
7656655ab288f4a3a730700c74c476384d433c9e fix(installation): 更新時にバージョンマーカーを安全に検証する

src/spec_dock/runtime/application/direct_static_update.py
src/spec_dock/runtime/infra/file_publication.py
tests/integration/test_issue764_installation.py
S-04 uv run pytest tests/integration/test_issue764_installation.py -k version_refusal 先行走査で失敗→4合格、-k preserves_inputs 交換等8件失敗→16合格（Red exit 1、Green exit 0）。保全6件と公開2件も合格。uv run pytest tests/unit/application tests/unit/presentation tests/integration/test_issue413_assets.py tests/integration/test_issue764_installation.py 1239合格 exit 0、make lint と scope check --offline exit 0。
K1 .workbench/code-review/iss-00764/round-1.json 687ea9002..7656655ab、review-run run --kind code anthropic claude-opus-5-5 high（subscription 自動切替）exit 0、validate-review.py exit 0 pass P0/P1/P2/P3 全0。審査側 Git 実行不可、実装側で開始前後の clean・SHA 確認。
a1bd1fc4b3448860ebff302457f3ebc42af11458 fix(runtime): 静的アセット更新でバージョンマーカーを最後に公開する

src/spec_dock/runtime/application/direct_static_update.py
tests/integration/test_issue764_installation.py
S-05 uv run pytest tests/integration/test_issue764_installation.py -k update_order 旧版・欠損の順序2失敗 exit 1→3合格 exit 0、-k interrupted_order 16合格 exit 0。uv run pytest tests/integration/test_issue413_assets.py tests/integration/test_issue421_claude_skill_retirement.py tests/integration/test_issue756_release_0_9_17.py tests/integration/test_issue764_installation.py 166合格 exit 0、make lint と scope check --offline exit 0。
1edc50a876c51a69468702f337892dc802d575e2 test: 外部wheelのインストールと更新を検証

tests/integration/test_issue764_installation.py
S-06 git archive 687ea9002 の提供元を一時展開し check_distribution を実行、relation 不在 exit 1。uv run pytest tests/integration/test_issue764_installation.py -k external_wheel 1合格 exit 0。uv run pytest tests/integration/test_issue764_installation.py tests/cli_runtime/test_issue431_worktree.py tests/cli_runtime/test_issue440_schema3_stops.py 99合格 exit 0、uv run pytest tests/unit/domain tests/unit/infra tests/unit/application tests/integration/test_issue413_assets.py tests/integration/test_issue421_claude_skill_retirement.py 2345合格 exit 0、make lint と scope check --offline exit 0。
UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest exit 0
================= 6008 passed, 7 skipped in 4630.46s (1:17:10) =================
全件のスキップ7件は tests/cli_runtime/test_help_completion_vnext.py。iss-00764 の追加130件は全件合格。pytest.log に全件ログ。最終 HEAD 1edc50a876c51a69468702f337892dc802d575e2 clean、git diff --check exit 0。仕様3件の SHA-256 は固定値と一致。依頼に従い plan.cue は進捗も未変更。正本は writable_roots 外のため本記録を統括が転記。codebase-memory の索引作成は saved runtime settings 読込エラー、指定ファイルを直接確認。
