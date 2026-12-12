---
種別: レポート（Issue）
ID: "iss-00726"
関連GitHub: ["#726"]
最終更新: "2026-12-12"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

- S-01（`d983c39dc`）：版を 0.9.15 にした（pyproject.toml、uv.lock は `uv lock` で、`system/spec-dock-version` の提供側と dogfood）。migration.md（提供側と dogfood、バイト一致）の「## 0.9.14 への更新」の直後に「## 0.9.15 への更新」を足した（#722 の実線と最大5分の保持、#725 の作り直しの抑制と重い間の点の停止、公開の契約は変わらない、変わる配布資産は2つ、installation update は必須でない、常駐の自動の起動し直し、0.9.14 への戻し方）。0.9.14 以前の部分は変えていない。
- `static-inventory.json` の migration.md と版のファイルの2行の sha256 を今のハッシュにし、v0.9.14 のバイトのハッシュを known_old_sha256 の末尾に足した。fixture `tests/fixtures/issue726/`（`git show v0.9.14:<path>` のバイト）、統合テスト `tests/integration/test_issue726_release_0_9_15.py`（T-01〜T-03）を足し、`test_issue711_release_0_9_14.py` の版固定の試験を外して見出しの検査を「0.9.13 の直後に 0.9.14」にした。
- S-02（マージの後の配布と確かめ）は未実施（依頼元が行う）。

### S-02 マージの後の配布と確かめ（2026-12-13、対話の進行担当）

- PR #727 を `gh pr merge --merge --match-head-commit d983c39dc…` でマージ（ac3e984f0）。CI（Provider CI、SpecDock check、Commit identity）は成功。
- release-tag.yml が成功し、`git rev-parse v0.9.15^{commit}` = ac3e984f0d68059a86f88b1f54d653c26c43248e（マージのコミット）。
- `git archive --prefix=src/ v0.9.15` を一時の場所に展開して `uv build --wheel`、`uv tool install --force spec_dock-0.9.15-py3-none-any.whl`。`spec-dock --version` = `spec-dock 0.9.15`。
- `spec-dock dashboard service status --json`：package_version 0.9.15、server.version 0.9.15、running true、restart_pending false（自動で起動し直した。kickstart は不要）。
- 127.0.0.1:47800 の `/assets/views/graph.css` に `cl-base`・`is-busy`、`/assets/core/orca.js` に `commandSummary`、`/assets/views/graph/command.js` に `summaryKey`、`/assets/views/graph/command_view.js` に `is-busy` がある（すべて 200）。

## Verification

- 基準（開始のコミット `7355f9b44` の一時の detached worktree、Python 3.12）：`uv run --python 3.12 pytest tests/integration -k release` 98 passed、`make lint` 合格、`uv lock --check` 合格。
- Red：新しい試験を開始のコミットの上で走らせ、5件すべて失敗。
- Green（`d983c39dc` と同じ作業ツリー）：`uv run --python 3.12 pytest tests/integration -k release` 102 passed（0.9.14 の版固定の1件を外し、5件を足した）、`make lint`（ruff check・format・mypy）合格、`uv lock --check` 合格。
- 版の文字列 0.9.14 がほかの場所（fixture・uv.lock・migration.md・仕様を除く）に残っていないことを `rg` で確かめた。
- 最終品質ゲート（final-quality-gate、standard、2026-12-12）：
  - 合格したコミット：`d983c39dc859f056e5df4ecbb45839bcf04e71f0`（範囲：`7355f9b44`..`d983c39dc`）。試行1回で合格。
  - レビュー：review-run quality-gate、anthropic / claude-opus-5-5 / medium（subscription）。pass、coverage 完全、P0 0・P1 0・P2 0・P3 0（観点：functional-correctness、requirements-closure、test-adequacy、release-rollback）。second_opinion: none。Gemini のレーンは計画の指定なしで走らせない。
  - テスト：`make lint` exit 0、`uv run --python 3.12 pytest` exit 0（4855 passed, 7 skipped）。
  - 仕様の固定：requirement.cue・design.cue は仕様レビューの合格と同じ sha256。plan.cue は S-01 の status を done にしただけ（todo に戻すと合格時の `26baaf8f…` と一致することを確かめた）で、今の `2c6617ce…` で固定した。
  - 記録：`.workbench/final-quality-gate/iss-00726/closure.md`（この worktree の Git の外）。

## Residual Risks / Follow-ups

- AGENTS.md の人手のマージの文言（「Keep the repository's human PR merge gate」「a human performs the merge」）を、利用者が 2026-12-12 に許したエージェントのマージに合わせる。

## レビュー記録

### 仕様レビュー（spec-review、standard、2026-12-12）

- 主レーン：review-run --kind spec、openai / gpt-6.2-astra / high（subscription）。方針の値 GPT-6.3 Astra / high はこの環境の Codex で選べず、方針 §1 の5で置き換えた（review-response.md に記録。計画の execution.reviews.spec の opus / medium は書き誤りで、実行の値はこの行のとおり＝round 2 の P2）。
- round 1：fail（P1 2件：マージの指定とリポジトリの規約、導入の後の戻し方）。plan.cue と design.cue を直し、review-response.md に記録。
- round 2（--resume）：pass。P0 0、P1 0、P2 1（上の値の記録の食い違い）、P3 0。
- 結果：`.workbench/spec-review/iss-00726/round-2.json`、`round-2.check.json`、`review-response.md`（main のチェックアウトの Git の外）。
- Gemini のレーン：plan に gemini_share がなく none と同じため走らせない。
- 合格した文書（sha256。仕様は Git で扱わないため）：
  - requirement.cue `c49aeaf661196d1a21ecb7c7b70cc97cad68227f8d27422300281cb0857eb615`
  - design.cue `2f18369cf94b442fc246ef08e42d3adcdfc8f009f6cae96887b5f953a31aa481`
  - plan.cue `26baaf8f69a2046aa28df4a0fdaf85ccef93edfec6d98156b4feee69d8a557a2`
