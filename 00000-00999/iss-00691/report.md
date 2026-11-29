---
種別: レポート（Issue）
ID: "iss-00691"
関連GitHub: ["#691"]
最終更新: "2026-11-29"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

- 仕様のレビュー round-1（spec-reviewer opus / high、standard、HEAD 6630d8b84、clean）：**合格**。P0 0、P1 0、P2 1（F-02 の確かめが前面の T-03 にだけある）、P3 2（R-03 の「確かめを待たずに終わる」の受入がない、plan.cue の spec レビューの after が S-01）。結果 worktree の `.workbench/spec-review/iss-00691/round-1.json`、検査 `round-1.check.json`（valid、status pass）。P2・P3 は文書を変えず、実装担当への依頼書で、--service の F-02 と「None の直後に別の版で即 75」をテストに含めるよう頼んだ。
- 合格した文書の sha256：requirement.cue `9b0ad92585368af32e323ee64f83ae6fc06fd3d774f1138a2b37a9d00ef6321e`、design.cue `8fdfb7b7d252c19acd514a2c4f7bbfca68a31f1b01d0121614eb52fa71420de5`、plan.cue `1e74dc23e3b76faf8d0aa2b0bf17ad18e2c88be834405a867e82b7bab4681480`（以後 plan.cue は手順の status だけを書き換える）。

## 原因

常駐のサーバー（pid 6959、Python 3.12、版 0.9.10）が 0.9.11 への更新の後に終わらなかったのは、`uv tool install --force` が tool の venv を **別の Python（3.14）で作り直した** ためで、古いプロセスからはパッケージが見えなくなり、版の確認が `None` を返し続け、`serve` の輪が `None` を「分からない」として無視したから。

根拠：

1. 今の tool の venv：`~/.local/share/uv/tools/spec-dock/pyvenv.cfg` は `version_info = 3.14.10`、`uv = 0.13.7`。`lib/` には `python3.14` だけがあり、`lib/python3.12/site-packages` はない（2026-11-29 に `ls` で確かめた）。今の常駐（pid 26684）は `bin/python`（3.14）で動く。
2. 古いプロセスは 3.12 だった：service.log の traceback の道は `.../uv/python/cpython-3.12-macos-aarch64-none/...` と `.../uv/tools/spec-dock/lib/python3.12/site-packages/spec_dock/...`。
3. コード：`installed_version()`（`src/spec_dock/runtime/infra/dashboard_service.py`）は `importlib.metadata.version("spec-dock")` で、プロセスの `sys.path` だけを探す。`serve`（`src/spec_dock/runtime/application/dashboard_commands.py`）の輪は `if current is None or started_version is None: continue` で、`None` では何もしない。
4. 隔離した再現（scratchpad、一時の `UV_TOOL_DIR`・`UV_TOOL_BIN_DIR`、偽のパッケージ `fakepkg`、0.5秒ごとに `importlib.metadata.version` を読む常駐のプロセス）：
   - `uv tool install --force --python 3.12`（1.0.0 → 2.0.0、同じ Python）：読みは `1.0.0` → `2.0.0`。
   - `uv tool install --force --python 3.14`（3.12 の 1.0.0 → 3.14 の 2.0.0）：読みは `1.0.0` → `None`、その後ずっと `None`。
5. 同じ Python での更新では仕組みは働いていた：service.log に `dashboard: spec-dock was upgraded; exiting 75 to restart` と直後の起動が 8 回ある。今回の更新の前の最後の起動（log の 1256 行）から、`kickstart -k` の SIGTERM による正常な終わり（`"stopped": true`）まで、版の確認の終わりの記録はない。iss-00675 の report の「60秒ごとの版の確認で自動で起動し直す」は手順の説明で、そのときの確かめの記録ではない。

500 について：古いプロセスの読み込み済みのモジュールは動くが、消えた `lib/python3.12/site-packages` の下のファイル（まだ読んでいないモジュールや配る資産）を読む要求が失敗し、500 になった。プロセスが終わらない限り続いた。

ほかの仮説の否定：

- スレッドの死・例外の握りつぶし：輪は主のスレッドで動き、`kickstart -k` の SIGTERM の合図を受けて正常に終わった（`"stopped": true` の JSON が log にある）ので、輪は動いていた。
- 終了コード75と KeepAlive：plist の `KeepAlive` は true で、どの終わり方でも起動し直す。8 回の起動し直しが根拠。今回は終わっていないので関係しない。
- BrokenPipeError の多さ：Tailscale の端末が読み終える前に切ったときの、要求のスレッドの traceback。`daemon_threads` の要求のスレッドの中で起き、輪には触れない。量は多い（log に 109 件）が、今回の原因ではない。

## Outcome

`git diff 6630d8b84 579534cf8`（9ファイル）。

- S-01（実装担当、2705d2670）：`serve` の版の確認で、始めの版が読めていて今の読みが None なら、`VERSION_CONFIRM_SECONDS`（5秒）の後に読み直し、なお None なら `--service` は終了コード75で終わる。前面は標準エラーに1回知らせ、API の `installed_version` を null にする。`VERSION_CHECK_SECONDS` を 60 → 15。`ServeTiming.version_confirm` を足した。`dashboard_http.py` は `installed_version` の型注記（`str | None`）だけ。ランタイムのテスト `tests/cli_runtime/test_issue691_serve_version_missing.py`（仕様のレビューの P2・P3 に応えて、--service で始めの版が None のとき終わらないこと、確かめを待たない版の変化、確かめで別の版も含む）、定数のテスト。
- S-02（実装担当、721255809）：統合テスト `tests/integration/test_issue691_service_version_missing.py`。写した `spec_dock` と手で置いた dist-info を `sys.executable -I -S` の別のプロセスに見せ、`site/` を丸ごと移す（venv の作り直し）と終了コード75で記録が消え、dist-info を 1.0.1 にすると75。実装担当は、一時の写しで古い「None を無視する」条件に戻すと missing-site が15秒で時間切れになることを確かめた（テストが古い不具合を捕まえる）。終わり方の import の失敗は起きず、終わり方は変えていない（F-01）。Python 3.10.15 の子プロセスでも両方合格し、`serve` の経路は tomli を import しない。
- S-03（実装担当、579534cf8）：reference_cli.md の『版の更新』の項（提供側と dogfood はバイト一致）。static-inventory.json の reference_cli.md の行の sha256 を `8ccbf5cb…` にし、v0.9.11 のバイト `6ed916b1…` を known_old_sha256 の末尾に足した。0.9.11 のバイトの一時の導入先で `installation update --offline` が reference_cli.md だけを更新した。リリースの統合テスト（0.9.10、0.9.11）は変更なしで合格。

### 実装担当

- Codex GPT-6.2 Sol / medium（dispatch ctx_8ea855da69c7、receipt の agent・model・effort は計画と一致）。確認の画面で止まらず、S-01〜S-03 を1回で終えた。検証の記録は worktree の `.workbench/implement/iss-00691/verification.md`。

## Verification

- 最終品質ゲート iss-00691-fqg-1 attempt 1（579534cf8）：**合格**。
  - レビュー（quality-gate-reviewer opus / medium、2番目の意見なし）：P0〜P3 0、coverage complete。範囲は `6630d8b84..579534cf8`。
  - `make lint`：exit 0。`uv run pytest`：exit 0（4566 passed / 7 skipped、42分44秒）。
  - closure：worktree の `.workbench/final-quality-gate/iss-00691-fqg-1/closure.md`（Git の外）。
  - 区切りのレビューは、計画どおりなし。記録だけのコミットはない。
- PR #694（https://github.com/chemitaro/spec-dock/pull/694）：head は 579534cf8（合格のコミット）。CI は合格。observer の結果は exit 0、observable_ci PASS、merge_readiness READY（2026-11-29T03:18Z UTC）。マージは統括役。

## 逸脱と判断

- 仕様のレビューの P2・P3 は文書を変えず、実装担当への依頼でテストに含めた（テストは T-02・T-03 の範囲）。
- 最終品質ゲートのレビューの間に、タスク担当が authority の report.md に記録を書き足し、1回目の検査が sha256 の不一致で無効になった。固定したバイトに戻して同じ結果を検査し直し（valid、pass）、閉じた後に記録を戻した。要件・設計・計画は変わっていない。
- 実装担当の値は計画どおり（Codex GPT-6.2 Sol / medium）。
- explanation.html は骨組みのまま（`scope check` の警告 EXPLANATION_SKELETON。この Issue では書いていない）。
- `work finish iss-00691` は実行していない（マージの後に統括役が行う）。

## Residual Risks / Follow-ups

- uv が tool の venv の Python を変える条件（uv の既定の Python の選び方）は調べていない。版の確認はどちらの場合も働くようにした。
- BrokenPipeError の traceback で service.log が大きくなる（いま約 200KB）。別の Issue にするかは統括役が決める。
