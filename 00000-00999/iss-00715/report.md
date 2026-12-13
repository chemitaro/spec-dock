---
種別: レポート（Issue）
ID: "iss-00715"
関連GitHub: ["#715"]
最終更新: "2026-12-12"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

## レビュー記録

- 仕様レビュー（`spec-review`、保証 `strict`）：**合格**（2026-12-12、4回目）。主レーン `review-run` openai `gpt-6.2-sol` / high、副レーン anthropic `claude-opus-5-5` / high。
- 回の経過：1回目 主 fail（P1×7）・副 pass／2回目 主 fail（P1×5）・副 pass／統括が追加の1シリーズを承認（2026-12-12、Orcaのメール msg_0551f40a05e0）／3回目 主 fail（P1×2）・副 pass／4回目 主 pass・副 pass。
- 合格した文書の `sha256`（カタログの実パス `spec-dock/.canonical/00000-00999/iss-00715/`）：
  - `requirement.cue`：`87bd591f8546f5e3cc5e8cb5e07b4ca9ffaf7a24278e2c08137552b599db69d4`
  - `design.cue`：`73aee3e11705d40b6ed8c0bb756a9a5f444e5f567f3e9124bdb4e2e279fd592b`
  - `plan.cue`：`4812a4dd2519c1aca739395e88212e10f7130e9cac5915a0701231bb88a6e329`
  - 判断の文書：`iss-00718/report.md` `726711ae32b6d7f098fd10ef8c153de71c30028eda1ab06e8af8476fd0b4f6ab`、Company OS `content/governance/decisions/20261212-adaptive-sdd-pstack-initial-decisions.md` `6b2332ca7890a42d61d0fc40196cf094e6cb45ac9a2a1c24b3b095d6b2c968ee`
- 結果（作成時のworktree `iss-00715-specify` の `.workbench/spec-review/iss-00715/`、Gitの管理外）：主 `round-4.json`・`round-4.check.json`、副 `secondary/round-4.json`。指摘への対応は `review-response.md`。
- 合格の回のP2/P3：P2×1（主：R-04・T-11の「宣言のある実験」が、宣言が受理されて診断まで進む場合を指すことが文面で区別されていない。実装では「`resolve_context` が受理した版4の宣言」と読む）、P3×0。


- 仕様の見直し（最終品質ゲート `iss-00715-c01` の `FQG-715-001` を受けて。`spec-review`、保証 `strict`）：**合格**（2026-12-12、7回目）。主レーン `review-run` openai `gpt-6.2-sol` / high、副レーン anthropic `claude-opus-5-5` / high。どちらも前の回からの `--resume`。
- 見直しの回の経過：5回目 主 fail（P1×2：印の値の表示と `spec-dock canonical link` の全文禁止の衝突、`~` の展開の失敗で R-06 を破る。P2×1）・副 pass／6回目 主 fail（P1×1：D-07 の置き換えが `; next: ` の後ろだけで、checkout 名に文字列が残る）・副 pass／統括が修正の案と追加の1回を承認（2026-12-12、Orca task_0b7f3d3a6474）／7回目 主 pass・副 pass。
- 変えた内容：F-06（Gitの根の調べが失敗したら、根を推測せず全祖先の印を調べて止める）、R-03・R-04・R-06・F-03・R-01 の調整、decisions の7、excludes の2文（Gitの内部の個々の異常は列挙しない。UTF-8で表せないパスのJSON＝`FQG-715-010` は既存の描画の制約で範囲外）、D-02・D-03・D-07・D-09、S-09（session `fix`）・T-18・T-19、最終品質ゲートの範囲を S-09 まで。S-01〜S-08 は `done`。
- 合格した文書の `sha256`（カタログの実パス `spec-dock/.canonical/00000-00999/iss-00715/`）：
  - `requirement.cue`：`f378add13cf33f5741767b1d1dbd61b216fd1a033f7250853ef81360e4ff6a05`
  - `design.cue`：`356e8572cefa4b37ed44a267083a2f4ba27e11d71034f3a9aa5a6f44349844d6`
  - `plan.cue`：`091a17ba65508ded50d7457ba769e34b3ca7f2e5ba5c1d8fbf3f7da251df601c`
  - 判断の文書：上の2つと、統括の依頼書の抜粋 `.workbench/spec-review/iss-00715/coordinator-brief-20261212-fqg.md` `b258d21b5f931660fc182cd44929fca2be21291340c6e4cf06ec4d34b3c52c68`
- 結果：主 `round-7.json`・`round-7.check.json`、副 `secondary/round-7.json`（作成時のworktree `iss-00715-specify` の `.workbench/spec-review/iss-00715/`）。指摘への対応は同じ所の `review-response.md` の「Series 3」。
- 合格の回のP2/P3：0。

- 仕様の見直し2（本人の判断「仕様で閉じる」、todo `t-75j5`。`spec-review`、保証 `strict`）：**未合格**（2026-12-12、10回目で停止）。主レーン `review-run` openai `gpt-6.2-sol` / high、副レーン anthropic `claude-opus-5-5` / high。どちらも前の回からの `--resume`。
- 回の経過：8回目 主 fail（P1×2）・副 pass（P3×1）／9回目 主 fail（P1×2）・副 fail（P1×1）／統括が不変条件の案と追加の1回を承認（2026-12-12、Orcaのメール msg_c0ddcfa6792b）／10回目 主 fail（P1×1）・副 pass。
- 残った P1：D-12 の `"; next: "` の置き換えが、その文字列を含むcheckoutのパス（`details.marker` など）まで書き換える。修正の案は `.workbench/spec-review/iss-00715/review-response.md`（作成時のworktree `iss-00715-specify`）の「Round 10 の結果」。
- 10回目に固定した文書の `sha256`（合格ではない）：`requirement.cue` `49ad01c0c84ec07518d2841df331055fdc03dd131237d63eb657af720c61a387`、`design.cue` `a30d443aa7c1763a933de42b12e5254e241905902239aaa2d902a9a2e8385de2`、`plan.cue` `1bc4496a107719521a66fbb224ca62569f0efae0ee69630efe7aec694bfddee3`。判断の文書に統括の依頼書の抜粋 `coordinator-brief-20261212-close.md` `fe4357285f0d588d1a176e7c9334b81155ceff6a1fb198867afba51d0408adf4` を足した。結果は主 `round-10.json`・副 `secondary/round-10.json`。

- 仕様の見直し2（続き）：**合格**（2026-12-13、11回目）。本人が10回目の P1 の修正の案の適用と追加の1回を承認（2026-12-13、統括の依頼 task_5d80cbe49874）。主レーン `review-run` openai `gpt-6.2-sol` / high、副レーン anthropic `claude-opus-5-5` / high。どちらも前の回からの `--resume`。11回目 主 pass・副 pass。
- 変えた内容（見直し2の全体）：background（c01〜c03 の経緯と、版3の宣言の実験での `NOT_MIGRATED_RECOVERY` の実測）、excludes（変わった書き方の明示のパスを狭く外す）、R-03（確定した根の直後の判定、字面だけの許可の比較、実験の中の `~` の失敗の拒否、受入の8〜10つ目）、R-04（許可したコマンドの案内の不変条件、`tools`・`access` を判定しない、受入の7〜9つ目）、R-06（パスの再解決とGitの呼び出しの不変、受入の2・3つ目）、F-03・F-04、decisions の8〜12、D-02・D-03・D-07・D-09、D-11（`admit_root`・`ExperimentAdmission`）、D-12（`redirect_experiment_guidance`。`"; next: "` の置き換えは `details.next_step` で終わる本文の末尾だけ）、risks、S-09 を `done`、S-10・S-11（session `fix2`、Codex `gpt-6.3-astra` / medium）、T-20〜T-25、verification と `test_commands` に Python 3.10〜3.13 の重点のテスト、`gates.final_quality_gate` の範囲を S-11 まで・`triage`。
- 合格した文書の `sha256`（カタログの実パス `spec-dock/.canonical/00000-00999/iss-00715/`）：
  - `requirement.cue`：`542a768b67511e306a852a68471ec29be96d6d7927976b3ca4db940901fb745f`
  - `design.cue`：`71fba85a870bf53fa9018cc7eae637315e1311e57a9dc7ff050e5df79153b97f`
  - `plan.cue`：`6b27af999052a680b74ee791e417d9421bd1a49b740722e50689e877d1b237a1`
  - 判断の文書：`iss-00718/report.md` `726711ae…`、Company OS の決定 `6b2332ca…`、統括の依頼書の抜粋 `coordinator-brief-20261212-fqg.md` `b258d21b…` と `coordinator-brief-20261212-close.md` `fe435728…`
- 結果：主 `round-11.json`・`round-11.check.json`、副 `secondary/round-11.json`（作成時のworktree `iss-00715-specify` の `.workbench/spec-review/iss-00715/`）。指摘への対応は同じ所の `review-response.md` の「Series 4」以降。
- 合格の回のP2/P3：0。
- S-10・S-11 の担当の識別子：`gpt-6.3-astra` は Codex の利用できるモデルの一覧（`~/.codex/models_cache.json`、codex-cli 0.177.3）にあり、推論レベル low〜max（既定 medium）。`policy.md` §2 の表は名前「GPT-6.3 Astra」で書き、`~/.agents/libexec/codex-model-effort/README.md` の識別子の表にはまだない（2026-12-13 に確認）。

- 仕様の修正（実装の担当が見つけた T-22 (c) と D-03・D-11 の矛盾。統括の決定、2026-12-13、task_b0cc665dac7e）：**合格**（2026-12-13、12回目）。主レーン `review-run` openai `gpt-6.2-sol` / high、副レーン anthropic `claude-opus-5-5` / high。どちらも前の回からの `--resume`。12回目 主 pass・副 pass。
- 変えた内容：入口で印が見えず、確定した根にだけ印があるときは、許可の一覧のコマンドも宣言を読む前に `CANONICAL_EXPERIMENT_CHECKOUT` で拒む（R-03 の本文と受入の8つ目、R-04 の前提の文、decisions の13、D-03 に1文、D-11 の `check_root` の条件に `self.marker is None`、S-10、T-20 (a)）。セッションの値とステップの割り当ては変えていない。
- 合格した文書の `sha256`（カタログの実パス `spec-dock/.canonical/00000-00999/iss-00715/`）：
  - `requirement.cue`：`aa204945a3a97fc8c889340df3a1dac4a2d4d1fbd46a2e8559acd39c5c2c05fe`
  - `design.cue`：`44a2a4ff6ab7c580b394937e03039c5a140dcef1fb53a452034ff974331606e8`
  - `plan.cue`：`c183aaef237c2a5623c495aac32f9cb9966683cb4cbb934e4125c72e7dfed488`
  - 判断の文書：11回目と同じ4つ
- 結果：主 `round-12.json`・`round-12.check.json`、副 `secondary/round-12.json`（作成時のworktree `iss-00715-specify` の `.workbench/spec-review/iss-00715/`）。
- 合格の回のP2/P3：P3×1（両レーンが同じ点：D-03 の102行の描画の注記「`admission.marker`。確定した根で見つかった印を含む」が変更の前の記述の残り。振る舞いは D-11 の `check_root` と描画の注記で一意に決まり、許可のコマンドが進むときの `admission.marker` は入口の印と読む）。P2×0。

- 最終品質ゲート（`final-quality-gate`、キャンペーン `iss-00715-c04`、保証 `strict`）：**合格**（2026-12-13、回復の1回＝attempt 03）。合格のcommit `7e67dadc1378c8c37bfea3063f310736a81e5927`。主レーン `review-run` openai `gpt-6.3-astra` / high、2人目 ChatGPT Strict（Latest / Extra High、推論レベルの選択は未確認）と、その代わりの `review-run` openai `gpt-6.3-astra` / high。Gemini のレビューのレーンは本人の指示（2026-12-13）で使っていない。
- 回の経過：attempt 01（`062259d0`）主・副 fail（P1 `FQG-715-C04-01`：`"; next: "` を含むパスで診断本文が欠ける。R-04・D-12）→ `b5f6f5c8`／attempt 02 同じ原因が残る → 収束しないときの外部の分析（ChatGPT Strict・Gemini Task。主原因は設計の不良：末尾を区切りの位置で推測していた）→ `2c19940e`（`details.next_step` で末尾を特定）・`7e67dadc`（整形）／attempt 03 主 pass・副 pass・ChatGPT pass。
- テスト（`7e67dadc`）：`make lint` 0、`uv run --python 3.12 pytest` 0（4902 passed・7 skipped）、Python 3.10〜3.13 の重点のテスト 0。
- 未決（本人の判断）：mainからの `worktree remove/bootstrap` の `CANONICAL_EXPERIMENT_PROTECTED` で、印から写した値の `spec-dock canonical link` が置き換わらない（R-01 と D-03 の食い違い。保護の突破なし、`effects` は空）。統括の決定（選択肢B）で直さずに PR を出し、修正のパッチをキャンペーンの `open-items/r01-protected-redirect.patch` に置いた。仕様の変更か後追いの修正かを本人が決める。
- 記録：作業のworktree `iss-00715-impl` の `.workbench/final-quality-gate/iss-00715-c04/`（`closure.md`、`review-response.md`、`escalation/`）。
