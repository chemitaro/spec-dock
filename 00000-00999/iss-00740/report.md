---
種別: レポート（Issue）
ID: "iss-00740"
関連GitHub: ["#740"]
最終更新: "2026-12-14"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

S-01 完了。chemitaro/release-0916 の e2bad3967d115f3e62c4bb971df0bd06c3ac26e3 を push し、リモートと一致。版の4か所、移行案内の両写しと inventory の2行を更新した。#728 で更新済みの canonical.md、SKILL.md を含む4件の fixture を v0.9.15 から取得し、旧版からの更新とバックアップを検証した。機能のコードは変更していない。

## Verification

- 新規 tests/integration/test_issue740_release_0_9_16.py は変更前5件失敗（exit 1）、変更後5件合格（exit 0）。
- make lint、uv lock --check と git diff --cached --check は各 exit 0。
- uv run --python 3.12 pytest tests/integration -k release は106件合格、277件対象外、exit 0。
- uv run --python 3.12 pytest は4951件合格、7件スキップ、2233.85秒、exit 0。実行中は作業ツリーと .venv を変更していない。
- ステージした4件の fixture とタグのバイト一致、提供側と dogfood の一致を確認。push 後にローカルの追跡設定が拒否されたため、同一 SHA を確認し対象の参照取得と upstream 設定を完了した。

## Residual Risks / Follow-ups

統括に最終品質ゲート（b8f279b0b7acc7112f5917fcb161ddcc7af7d277..e2bad3967d115f3e62c4bb971df0bd06c3ac26e3）、PR、マージ、本人承認後の S-02 と work finish を引き継ぐ。未公開。

## レビュー記録

2026-12-14 JST light self-check 合格。自動保存コミット 74e017d0dfd8e56cdb96c0d14dbb3762649774f9。scope check iss-740 のエラー・警告は0件。R-01〜03 は同番号の D・T と S-01、R-04 は D-04・T-04 と統括の S-02 に照合。タグとの差分から既存の2資産も更新対象と確認。独立仕様レビューと Gemini は使用していない。

- design.cue 0ec52fa6264ea93cf7b156528d9488cc60f6a3cf04b78a57771829a96443fadc
- plan.cue bd8c1f4a7a3217321af42fcb8815c22102267e0ce6bb1cf58fda459b3e66443d
- requirement.cue 012eecd3543f416186eb3c30bfd4803802f509f28996612b16790940c0f04a97

完了時は S-01 の status だけを done に変更。最終 plan.cue SHA-256 は 86a66bf85c6a68a33ce944cecd81c5cc9988df343cc12305f713f3c0e732ab63。

## 配布の確認（S-02、2026-12-14、統括）

- 本人の承認：2026-12-14、Company OS の統括との会話（「承認します。」）。
- タグ：`release-tag.yml` が自動で作成（run 49192234752、success）。`v0.9.16^{commit}` は、マージのコミット `cab7e8e1b00c8a22725ec648a43dccecc97f5b07` と一致した。
- wheel：`git archive v0.9.16` で展開したきれいなツリーから `uv build --wheel` で作り、`spec_dock-0.9.16-py3-none-any.whl` を `uv tool install --force` で導入した。
- CLI：`spec-dock --version` は `spec-dock 0.9.16`。`runtime/infra/experiment_marker.py` が入っている。
- 常駐：`dashboard service status --json` は `package_version` と `server.version` がともに 0.9.16 で、2026-12-14T01:47:31Z に起動し直した。
- 47800：`/assets/views/graph.css` と `/assets/core/orca.js` の sha256 は、タグの中のファイルと一致した（d255a36d…、85cd7e20…）。
