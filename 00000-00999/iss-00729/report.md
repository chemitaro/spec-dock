---
種別: レポート（Issue）
ID: "iss-00729"
関連GitHub: ["#729"]
最終更新: "2026-12-13"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

S-01 完了。chemitaro/iss-00715-r01-followup に cf7488c1d030f783051be1899b348b69fdc34c8e を push した。runtime_dispatch.py の render で保護拒否時に redirect_link_guidance を呼ぶ。印から写したリンク案内は EXPERIMENT_RECOVERY に置き換え、復旧手順は EXPERIMENT_PROTECTED_RECOVERY のまま保つ。判定、ファイル操作、印のない環境の処理は変更していない。

## Verification

- tests/cli_runtime/test_issue715_experiment_worktree.py の T-01 は修正前に sidecar の未置換で 1 件失敗（exit 1）、修正後は 1 件成功（exit 0）。提示案に空の effects の検査を追加した。
- make lint は 3 検査成功（exit 0）。計画の関連テストは 73 件成功（exit 0）。
- uv run --python 3.12 pytest は 4947 件成功、7 件スキップ（4066.76 秒、exit 0）。作業ツリーの .workbench/r01/ に red.log、green.log、lint.log、focused.log、full.log、full.exit を保存した。

## Residual Risks / Follow-ups

共有カタログの既存ロックは統括が復旧し、通常の自動保存を確認した。仕様の変更は S-01 の進捗のみ。最終品質ゲート、PR、マージと Issue 完了は統括に引き継ぐ。

## レビュー記録

2026-12-13 JST self-check 合格。仕様を固定した自動保存コミットは 066ff90ad409af6ba43fe6a7aa3f9e131eb97cc9。spec-dock scope check iss-729 はエラー・警告・指摘なし。R-01 を D-01、S-01、T-01 に照合し、両コマンドでの案内置換、保護専用の復旧手順、対象の不変、印なしの動作を確認する計画とした。依頼に従い独立仕様レビューと Gemini は使用しない。

## Phase C 最終品質ゲート

iss-00729-c01 は cf7488c1d030f783051be1899b348b69fdc34c8e で第1回合格。依頼書指定の GPT-6.3 Astra / high で起動エラー後にレビューのみ再実行し、全4観点 complete、P0〜P3 各0件。計画の backward-compatibility を compatibility-regression で確認した。Gemini レビューと第二意見は使用していない。make lint、計画の関連テスト、全 pytest はすべて exit 0。証跡は対象 worktree の .workbench/final-quality-gate/iss-00729-c01/closure.md にある。

PR https://github.com/chemitaro/spec-dock/pull/730 を main 向けに作成。Refs #729 で関連付け、自動クローズなし。作成時点で Provider CI は実行中。CI の最終確認とマージは統括に引き継ぐ。
