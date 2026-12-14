---
種別: レポート（Issue）
ID: "iss-00742"
関連GitHub: ["#742"]
最終更新: "2026-12-14"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

## レビュー記録

2026-12-14 に Phase A（standard）の spec-review が第1回で合格。P0・P1・P2・P3 は各0件。未決事項なし。実装・試験は Phase B に引き渡す。

- phase_a_base と審査対象 HEAD は `442f9dfba4769d97d8cbbdc4f1e2e07e0b147853`。直接選択は空で、統括指定の iss-00742 を scope show で確認した。
- `spec-dock scope check iss-742` は exit 0、エラー・対応漏れなし。対象外の explanation.html に既存の EXPLANATION_SKELETON 警告が残る。
- `review-run run --kind spec` は anthropic / claude-opus-5-5 / high（policy.md §2）で exit 0。課金経路は config.toml に従い自動選択。validate-review.py でも valid=true、pass。
- packet は `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00742/.workbench/spec-review/iss-00742/packet.json`。SHA-256 は `74f87482170decd7efc8f0f44ddf4e733f73b22fd0b8acc510f6be747dbf5616`。
- 結果は `.workbench/spec-review/iss-00742/round-1.json`、検証は同じ場所の `round-1.check.json`、実行情報は `round-1.meta.json`。
- レビュアー側で未実施のハッシュ照合を仕様担当が実施。下記6件は審査後も packet と一致し、作業ツリーは前後とも clean で digest 一致。

| 審査文書・参照した決定 | SHA-256 |
|---|---|
| `epic-00733/design.cue` | `fc8f72cf4c449b6201545c1fbe3e99de9bc1af63808f1934e494073abb4fd3c0` |
| `iss-00735/requirement.cue` | `1587e358cab25ce168507c21682216788ecd26acf648a3e305b00926e0ec26c2` |
| `iss-00735/design.cue` | `8c120dbf7419a33e9cc1bd1ec9f0499d6c99bf9e7b82c1858866a21836225961` |
| `iss-00742/requirement.cue` | `6173032f92d5b0d6f850d18fd6f3b8adbd417106277dce91af94fd018511e3da` |
| `iss-00742/design.cue` | `cf7f61c5500b1172ae37bd73dbb45ddfae4b2314ff80a9226028df56796e136e` |
| `iss-00742/plan.cue` | `69416e77500e9fa9a2152fe6f52778f2d8da36460a10890800d48a924f0d851b` |

## 2026-12-14 Phase B 実装

S-01 done。コミット `e97c834e6aeb39894fdc32211e9b29031ef74883`。開始時と実装後に正本3件の SHA-256 が上記の合格記録と一致した。指示に従い CUE は変更していない。

ラベル不完全で例外未観測のとき、通常と例外のどちらでも拒否される違反を保持する。FQG-005 は WRONG_LINK、exit 3。モードが未確定なら mode と target は null。片方が通り得て共通違反も競合もなければ READ_FAILED、exit 5。既存の一括処理が確定した拒否を保持するため、変更箇所は domain/pr_gate.py、commands/pr.py と tests/cli_runtime/test_pr_gate.py に限定した。

Python 3.11.10（UV_PYTHON=3.11、UV_PROJECT_ENVIRONMENT=.venv-py311）で検証した。

- 開始 SHA `442f9dfba4769d97d8cbbdc4f1e2e07e0b147853` で `make lint` 成功、`uv run pytest` は 5,348 件合格、7 件スキップ。記録は .workbench/implement/iss-00742/start.md と baseline.log。
- T-01〜03 の `uv run pytest tests/cli_runtime/test_pr_gate.py -k pr_gate_label --tb=short` は修正前に32件失敗、20件合格（red.log）。誤リンクの READ_FAILED、競合時の個別理由の消失、未確定時の close 表示を再現。修正後は52件合格。一括と各 PR の CLI を同じ fake で照合した。
- `uv run pytest tests/cli_runtime/test_pr_gate.py && make lint` は部分取得と収束を含む172件合格、Ruff 検査・整形確認・mypy 成功。`uv run pytest tests/unit/domain/test_pr_gate.py` は254件、`uv run pytest tests/integration/test_pr_gate.py` は wheel と gh スタブで1件合格。`git diff --check` 成功。
- 仕様との差、未決事項なし。外部 GitHub へのアクセス、最終品質ゲート、push、PR、マージは実施していない。変更後の全件試験は Phase C の担当。
