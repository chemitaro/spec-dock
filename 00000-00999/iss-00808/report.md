---
種別: レポート（Issue）
ID: "iss-00808"
関連GitHub: ["#808"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

Phase A の仕様審査は初回合格。所管の共有先で台帳なしを確認した場合と、正常な台帳に対象行がない場合は未凍結。読取不能・未同期などは統括に返す。統括回答により両スキルと同規則を繰り返す版診断の2分岐も対象。未決の問いなし。0.9.19 向けで版更新は別作業。

## Verification

- chemitaro/iss-00808、HEAD と phase_a_base は e0e8c16e312ed89c5efdaa1ea2cf3b62286b2eb7。作業ツリー clean、起点からの差分なし。spec-dock scope check iss-00808 は errors=0、warnings=0。
- 審査記録の基点は `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00808/.workbench/spec-review/iss-00808`。主審は `round-1.json`、追加は `secondary/round-1.json`。各結果と同じ場所に .meta.json と .check.json を保存。対応記録は `review-response.md`。Gemini は `gemini/previews/` に2回の準備記録を保存。

## 仕様審査 第1回

- 主審 Opus 5.5 high、追加 GPT-6.3 Astra high ともに exit 0、検証済み。P0・P1・P3 は各0件。両者とも review-run が subscription に自動切替（主審 circuit_open、追加 API 上限）。モデルと推論は指定どおり。
- 主審 P2 は日常作業で所管と同期を確認する具体的方法、#798 の取込が遅れた場合の扱い。追加 P2 は tests/integration/test_issue767_rollout.py の permission と test_freeze_boundaries が、空配列で別の判断がない場合を停止例としている点。現物でも確認した。いずれも記録のみで、合格後の仕様変更はしていない。
- Gemini 4 Neon は未取得。現行 review-execution.md §1 に従い review-run 0.5.0 の共通 FIFO を使用。canonical の送信対象は CUE 3点だけで、discussions/origin.md と explanation.html は除外した。初回の canonical_head は 7f78580644e0657457bf365cedd257258009ed09、再固定時は 6d4f6367b9f2461a2d676fa59f0518571db6a293。両回とも3点の git_blob と SHA-256、全文と写しを照合後に承認したが、混雑待ちの後、送信前の再検査で stale_preview（exit 20、queue gate は done / stale）。送信0、回答0、保留なし。結果ファイルなし。審査回数には算入しない。

### SHA-256

上の記録基点にある packet と、この Scope 内の審査対象を示す。

- `discussions/origin.md` — `02b0898c71e27d4e83e6ce2969ee4f00df309ffe67df26a71e6886d079741ede`
- `explanation.html` — `1d1007bc27e5282190f56db6fafffcb70f1ab4bafbabddbfaf7868a2642be5f5`
- `requirement.cue` — `7ef92bf0546af94038cb756e2694f9420d190f7df53b2aaf52faabdc0ba11789`
- `design.cue` — `af5baf127d59aff6b309dfb0240e8b4cb3e956d632a50083dbd3b4cb44ff7a58`
- `plan.cue` — `d22e60898eb637b5ed9de955bcf568fdd82c2f0b0458a5d0becac531275618e2`
- `packet.json` — `6eba6feeb1aad0c70c891d938e47883a3a2b6d2e315f54c96c1790810b7d47c7`
- `gemini-packet.json` — `eb60a5985e17095a54d51c34b89081f2f3a5cd9803f413b5aa541fdba6eaa0ca`
- `gemini-packet-b.json` — `c03e9c57ea27dfcc1826079752570e7e0f5f5f0175d778f155a7e5d2aac31bf2`

## Residual Risks / Follow-ups

#798 取込後の実装起点で重複箇所と旧資産を再確認する。実装・pytest・最終品質ゲート・PR は未実施。ほかの Scope、実環境、GitHub の変更なし。

## Phase B 実装記録（S-01）

- 2026-12-17、impl、codex / gpt-6.3-astra medium。#798 取込後の chemitaro/iss-00808、起点 8fa924ce41fea3faaa64f200ae96da312c14591a、開始時 clean。直接選択 iss-00808 と親を確認し、開始時とコミット前に CUE 3点の SHA-256 が Phase A と一致。仕様変更なし。
- コミット 4162df1300945c01eac80c0790dd19e3280aeaed（chemitaro、親は上記起点）。配布元の両スキル・3文書と写し、inventory、4コマンドの help、checkout_older の両枝を変更。#798 の変更と canonical sync --registered の説明を保持。台帳の自動判定、コマンド動作、版と権限は変更なし。
- 主審 P2 には対象の host/owner/name を所管が示すカタログ・Scope と照合し、共有済み最新版を確認する手順を明記。手元の写しだけで不在とはしない。追加 P2 には test_issue767_rollout.py の演習を更新し、共有済みの空配列や他の frozen 行だけなら別の判断記録なしで進め、未同期や対象行の根拠不足なら止める例を検証した。
- 旧5資産と履歴を tests/fixtures/issue808 に固定。ステージ時に起点の全バイトと照合し、inventory 全体が対象5件の直前値の追記と現値変更だけであることを確認。新規 wheel の隔離 consumer で従来版と直前版の known-old → current、旧内容の退避、未知編集の拒否と5点の原状保持を検証した。

### 実装時の試験

全て UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。ログは .workbench/implement/iss-00808/ の start.md、base.log、focused.log、final.log。

| コマンド | exit と結果 |
| --- | --- |
| 起点 make lint / uv run pytest tests/ | 0 / 0、6748 passed、7 skipped |
| uv run pytest tests/unit/infra/test_issue767_docs.py -k freeze_decisions | 1 → 0、不在時の進行条件が欠落 |
| uv run pytest tests/unit/infra/test_issue767_docs.py -k pre_808 | 1 → 0、履歴末尾に直前値なし |
| uv run pytest tests/unit/application/test_issue765_guidance.py -k freeze_guidance | 1 → 0、両枝で案内不足 |
| uv run pytest tests/integration/test_issue767_distribution.py -k version_help | 1 → 0、wheel の help に進行条件なし |
| uv run pytest tests/integration/test_issue767_rollout.py -k freeze_boundaries | 1 → 0、他の frozen だけで未確認扱い |
| uv run pytest tests/unit/infra/test_issue767_docs.py tests/integration/test_issue767_distribution.py tests/unit/application/test_issue765_guidance.py tests/integration/test_issue767_rollout.py | 0、58 passed |
| make lint | 0、ruff check・format・mypy 合格。事前の部分検査で検出した空行・折返しは ruff format で修正済み |
| uv run pytest tests/ | 0、6753 passed、7 skipped、4540.80秒 |
| git diff --cached --check | 0 |

実装時の最終検査はコミット直前の同一内容で実施。コミット後 clean。仕様との差、実装上の未解決事項なし。Phase A の Gemini は stale で2回とも未送信。実環境への適用なし。最終品質ゲート・PR・マージは統括の後続作業。

## Phase C 最終品質ゲート

起点 8fa924ce41fea3faaa64f200ae96da312c14591a から合格コミット e0f345400c5705e55205cc8dd6013c43cf0badda までの全差分を第1回で検証した。4162df130 に origin/main 66b22984d（PR #822）を競合なく merge した。前後の HEAD・clean digest と campaign 外の Workbench 一覧は一致した。record_paths は空で記録コミットなし。

- attempts/01/review.json、review.meta.json、review.check.json、review.validation.json は Anthropic claude-opus-5-5 high、subscription。依頼書の high を plan.cue の medium に優先。全観点を審査し exit 0、指摘なし。
- attempts/01/review-secondary.json、review-secondary.meta.json、review-secondary.check.json、review-secondary.validation.json は OpenAI gpt-6.3-astra high、subscription。全観点を審査し exit 0。P0/P1 なし。P2 FQG-001 は main 由来の tests/browser/topbar.py で一時 HOME により既定の WebKit が見つからない場合がある。情報として残す。P3 なし。
- Gemini 4 Neon は未取得。attempts/01/google.log と gemini/failed-runs/ に STALLED、worktree_changed、late、exit 20。CLI は sent、review-run は unknown。回答・follow_up なし。queue gate は stalled、recover は queue_timeout（attempts/01/recover.log）。gemini/state.json の pending 1、依頼 rr-600ba080d90f4fd88b1c6654c4875a89-quality-gate-r1-google を保全。再送せず、後続は recover のみ。遅着時は別途統括へ報告。
- attempts/01/tests/manifest.json、manifest.check.json は exit 0。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 で make lint は exit 0、uv run pytest tests/ は exit 0（6753 passed, 7 skipped in 5054.49s）。
