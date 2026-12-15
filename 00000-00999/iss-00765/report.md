---
種別: レポート（Issue）
ID: "iss-00765"
関連GitHub: ["#765"]
最終更新: "2026-12-15"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

## レビュー記録

2026-12-15、Phase A の仕様審査は第1回で合格した。基点は `chemitaro/iss-00765` の `936abe701cc6e0ad4ca4cea5398ddf5f1d2004ca`（PR #769 反映済み）。実装・テスト実行・配布・作業終了処理は行っていない。

- 直接選択は iss-00765、親は epic-00763。宣言・実効依存とも完了済みの iss-00764 のみ。外部 CLI 0.9.17 の scope check は errors、warnings ともに0、scope render は complete と valid がともに true。
- 通常閲覧27経路と解決できた todo settings で一度だけ通知し、変更41経路の停止と uninstall の停止は iss-00766 に渡す。常駐・登録同期・CI は既存の動作を維持する。6手順、15テスト、S-04 後に K1。分割提案・未決事項なし。
- 並行の iss-00761・iss-00759 と共有し得る `presentation/envelope.py` は、作業ツリーの版診断の描画と HTML の警告行だけを対象とする設計。循環診断・工程表や canonical check の既存出力を変えない。
- `review-run run --kind spec` の主審 anthropic claude-opus-5-5 high は pass（P0/P1/P2/P3 は 0/0/0/0）。結果は `.workbench/spec-review/iss-00765/round-1.json`。
- 追加 openai gpt-6.3-astra high は pass（0/0/0/1）。結果は `.workbench/spec-review/iss-00765/secondary/round-1.json`。両者とも review-run の自動選択で subscription を使用。各結果を validate-review.py で再検証し、同じ SHA で exit 0。審査前後の作業ツリーは clean、基点との差分は空、固定した9文書と packet の SHA-256 は不変。
- 追加 P3 は親 plan.cue の rollout 第1項にある旧集計（一致5、旧版8）。本人決定を反映した origin.md 最終追記と本 Issue の前提は一致13、旧版0、generic-mona は 0.9.17 で凍結中。親文書は対象外のため記録のみ。
- 通常のサンドボックスは正本への書き込み不可。設定は変更せず、この Issue の文書だけを権限付きで保存した。

### 審査対象の SHA-256

packet は当該 worktree の `.workbench/spec-review/iss-00765/packet.json`。文書の相対位置は `spec-dock/initiatives/00000-00999/` 起点。報告は審査後の記録であり固定対象に含めない。

| 対象 | SHA-256 |
|---|---|
| `packet.json` | `276e5c72001deb070e80e363d58fb91eae9d6f277c0e75ce96898cb1071dcad5` |
| `iss-00765/explanation.html` | `a2c463ce938dc0dc49ec1048a653957b2db2bb6ac2ff34aec02a338dc9e1179b` |
| `epic-00763/requirement.cue` | `0ddffee077502dc535bf8e63be8e145651d2d52abac454daf5eb11845436c96c` |
| `epic-00763/design.cue` | `06239304dcfbfde64d10b53ea95e5df5c9f1c17cdc5e3405b96775085f1822fb` |
| `epic-00763/plan.cue` | `c971d651002aeafa87930a622ee03096b4ffdae8ac34dd9081657f587055c803` |
| `epic-00763/discussions/owner-decision-01.md` | `bd5c4355bb5228c2bee521e102422dfdbb40a3760a02c87acbbe2373559ad5c6` |
| `epic-00763/discussions/origin.md` | `337b96cd4b9ab77b176edb1f52979b8c2ed5d41c7a435235e6b11d58f3d8c996` |
| `iss-00765/requirement.cue` | `e7031f616539b93ba5729965260876fe2505a915960de1977326a7b3a22ff89b` |
| `iss-00765/design.cue` | `f2592d7cbe982c824f0082948590247fbc48d6c79a2d8a9847bc772faa3032f3` |
| `iss-00765/plan.cue` | `f007386a721f3ed531eee5929f7ea990b49354eaf3a0ba3348a27e94a7ffcdfe` |

## Phase B 実装の記録（統括の転記、担当の記録 .workbench/implement/iss-00765/report.md、2026-12-16）

# iss-00765 Phase B
Python 3.11.10、UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。固定文書9件の SHA-256 一致。全件試験は依頼書を優先し S-06 後のみ。正本は書込対象外、plan.cue は固定。
## S-01 bdd5d402155e8901ac950a685734abc27c1fdd13
src/spec_dock/runtime/commands/canonical_dispatch.py、tests/unit/commands/test_issue765_routes.py。
uv run pytest -q tests/unit/commands/test_issue765_routes.py は VERSION_POLICY 未定義で1失敗 exit 1 → 1合格 → 既存選択含め18合格 → 変異例含め22合格（各 exit 0）。uv run pytest tests/unit/commands tests/cli_runtime/test_issue436_every_command.py は46合格 exit 0。make lint は Ruff 2件 exit 2 → 自動整形後 exit 0。spec-dock scope check iss-00765 --offline --json exit 0。
## S-02 192c0bcc91423e062dd04074b774cf57fabd6ac0
src/spec_dock/runtime/application/version_guidance.py
src/spec_dock/runtime/presentation/envelope.py
tests/unit/application/test_issue765_guidance.py
tests/unit/presentation/test_issue765_guidance.py
uv run pytest -q tests/unit/application/test_issue765_guidance.py -x は入口未定義 exit 1 → 14合格 exit 0。uv run pytest -q tests/unit/presentation/test_issue765_guidance.py -x は HTML 引用の変化 exit 1 → 48合格 exit 0。指定回帰954合格 exit 0。
uv run pytest tests/unit/application/test_issue765_guidance.py tests/unit/presentation tests/unit/domain/test_issue764_versions.py tests/unit/infra/test_issue764_marker.py tests/integration/test_issue764_installation.py。make lint、spec-dock scope check iss-00765 --offline --json は exit 0。
## S-03 84f4a6d7f82075e01e34ffa21a0fbe1ade599460
src/spec_dock/runtime/commands/runtime_dispatch.py
tests/cli_runtime/test_issue476_scope_render.py
tests/cli_runtime/test_issue715_experiment_guidance.py
tests/cli_runtime/test_issue765_reads.py
tests/support/canonical_scopes.py
uv run pytest -q tests/cli_runtime/test_issue765_reads.py -x は active show の観測欠落 exit 1 → 通常68件合格 exit 0。追加例の dry-run 用 effect 修正（85合格1失敗 exit 1）、HTML の既存無警告試験で欠損警告（21合格1失敗 exit 1）を確認し正常見本に版印を追加。指定197合格 exit 0。raw、catalog、実験追加後は -k 'raw_declared or admission_skips' 2合格 exit 0。
uv run pytest tests/unit/commands tests/unit/application/test_canonical_experiment.py tests/cli_runtime/test_issue765_reads.py tests/cli_runtime/test_issue476_scope_render.py tests/cli_runtime/test_issue440_schema3_stops.py tests/cli_runtime/test_issue715_experiment_guidance.py。make lint、spec-dock scope check iss-00765 --offline --json は exit 0。
## S-04 dd87a65fb936920ce4f781a105bb367b6e077509
src/spec_dock/runtime/application/todo_settings.py
src/spec_dock/runtime/commands/canonical_dispatch.py
src/spec_dock/runtime/commands/runtime_dispatch.py
tests/cli_runtime/test_issue429_canonical_status.py
tests/cli_runtime/test_issue673_canonical_status_antigravity.py
tests/cli_runtime/test_issue765_reads.py
tests/integration/test_issue765_reads.py
tests/support/canonical_writes.py
tests/unit/commands/test_issue765_routes.py
uv run pytest -q tests/cli_runtime/test_issue765_reads.py -k settings_resolution -x は broken の観測なし3合格1失敗 exit 1 → -k 'dual_routes or settings_resolution' 26合格 exit 0。uv run pytest -q tests/integration/test_issue765_reads.py は2合格 exit 0。指定初回2190合格47失敗7skip exit 1（s04.log）、正常見本3箇所に版印を補い2237合格7skip exit 0（s04-green.log）。fish 不在による既存のネイティブ補完7例。T-07 の補完生成3種は合格。
uv run pytest tests/unit/commands tests/cli_runtime tests/integration/test_issue413_shim.py tests/integration/test_issue765_reads.py。make lint、spec-dock scope check iss-00765 --offline --json は exit 0。
K1 は統括の追記で Opus と GPT を並行。review-execution.md §1 Input により Git 追跡外の .canonical にある権威文書を含むため Gemini は未送信・結果なし。

## K1 不合格、依頼書に従い停止
936abe701cc6e0ad4ca4cea5398ddf5f1d2004ca..dd87a65fb936920ce4f781a105bb367b6e077509、chemitaro/iss-00765、前後 clean。固定文書9件再照合済み。review-run run --kind code、axis both。結果は .workbench/code-review/iss-00765/ 以下。
- round-1.json、anthropic claude-opus-5-5 high、pass、0/0/0/0、exit 0。主審はシェルを使えず直接の git diff、status を未確認。静的読解と ref を使用。
- secondary/round-1.json、openai gpt-6.3-astra high、fail、0/2/1/0、exit 10。初回は API 上限と sandbox の CLI 権限で exit 20。再試行で subscription 成功。両者 validate-review.py --kind code --result 各結果 --expected-sha 上記HEAD で valid、exit 0 / 10。
- P1 非UTF-8の作業ツリー名で details.target のサロゲートが JSON 出力を壊す。P1 T-06 の partial/6、dry-run 成功に渡した effects が不正で PRECONDITION_FAILED 同士の比較になり得る。P2 T-03・05 の追加資産走査、通信、Git・正本・snapshot の副作用検出不足。いずれも未修正。
- Gemini は上記の入力制限により未取得。S-05、S-06、全 uv run pytest は未実施。仕様変更、push、PR、実利用先の変更なし。
## K1 修正 45541c1c515afb90ee0e700b9249c703b5dcca81
src/spec_dock/runtime/application/version_guidance.py
tests/cli_runtime/test_issue765_reads.py
tests/unit/application/test_issue765_guidance.py
tests/unit/presentation/test_issue765_guidance.py
K1 round 1 の追加審査への対応。S-01〜04 の累積範囲を再審査する。
- P1 非 UTF-8。os.fsdecode で得た 0xff、0x80 を含む root の版差両方向と欠損で UTF-8 復号失敗を再現。commit_tree と同じ backslashreplace で details.target を表示用に変換し、引数は元のパスで安全性を判断し ROOT に退避。3件合格。
- P1 T-06。status、プロセスと JSON の exit、effects、警告順序を対照側で固定し、partial 両例と dry-run 成功が終了3になっていたことを再現。部分結果は succeeded 効果、dry-run 成功は効果なしに修正して16件合格。
- P2 T-03・05。package_static_assets 呼出しの禁止と偽 gh の記録、両 checkout と Git・正本・状態領域の前後比較を追加。
- 関連246件、make lint 合格。仕様変更なし。S-05〜06 は合格後の作業。
uv run pytest tests/unit/presentation/test_issue765_guidance.py tests/unit/application/test_issue765_guidance.py tests/cli_runtime/test_issue765_reads.py tests/integration/test_issue765_reads.py tests/integration/test_issue764_installation.py exit 0。-k non_utf8 3失敗 → 3合格、-k result_preserved 3失敗13合格 → 16合格（各 exit 1→0）、-k "freshness or read_guidance" 15合格 exit 0。make lint、scope check exit 0。

## K1 round 2 不合格
範囲 936abe701cc6e0ad4ca4cea5398ddf5f1d2004ca..45541c1c515afb90ee0e700b9249c703b5dcca81。固定9文書一致、前後 clean。両者とも review-run run --kind code --resume --response-note を指定、.workbench/code-review/iss-00765/packet-2.json と review-response.md を使用。Gemini は今回の依頼で対象外。
- .workbench/code-review/iss-00765/round-2.json 主審 anthropic claude-opus-5-5 high は pass、指摘なし、exit 0。前回会話が見つからず review-run が自動で同一系列の fresh に切替、全16ファイルを確認。
- .workbench/code-review/iss-00765/secondary/round-2.json 追加 openai gpt-6.3-astra high は resume 成功、fail、P1 1件、exit 10。両結果とも validate-review.py --kind code --expected-sha 45541c1c515afb90ee0e700b9249c703b5dcca81 --result 各結果 は valid、exit 0 / 10。
- 前回 P1 2件は解消、P2 の試験を追加。新規 P1 は version_guidance.py:74 で不正バイトを表示変換すると続く疑似資格情報の単語境界が消えること。uv run python で os.fsdecode の 0xff と 0x80 各直後に ghp_ 形式の偽値を置き、元の redact_text で秘匿、JSON の details.target だけに漏れることを両方で再現（確認スクリプト exit 0）。通常のハイフン直後は漏れなし。反論不可。元パスの秘匿を表示変換前にも適用し、隣接例を固定する必要あり。
- 依頼で round 2 の P1 残存時は停止。新規 P1 は未修正、S-05・06 と全件試験は未着手、仕様変更なし。
## K1 第2回後の修正 fcd827320a265fb820b0de0456a55311106a6c63
src/spec_dock/runtime/application/version_guidance.py
src/spec_dock/runtime/presentation/envelope.py
tests/unit/presentation/test_issue765_guidance.py
0xff・0x80 直後の疑似資格情報と欠損・両方向の版差を検査。uv run pytest -q tests/unit/presentation/test_issue765_guidance.py -k redact_before は6失敗 exit 1 → 6合格 exit 0。uv run pytest tests/unit/presentation/test_issue765_guidance.py tests/unit/presentation/test_cli_envelope_vnext.py tests/integration/test_issue764_installation.py -k 'guidance or redact or credential' は74合格 exit 0。make lint、scope check exit 0。
a2d995642 と現行の redact_text とパターンは同じで、元文字列を秘匿できる。原因は iss-00765 の45541c1c5が秘匿前に表示変換したこと。版診断だけ再帰秘匿と理由の取得後に対象を表示変換。統括指示によりK1は第2回で終了。修正後は最終品質ゲートで審査予定。
## S-05 f694ae4614741e2e1379be0c7132c9db9e5bfce9
tests/cli_runtime/test_issue765_resident.py
T-10〜12 は現行挙動の回帰。uv run pytest -q tests/cli_runtime/test_issue765_resident.py を順次実行し、一覧・既読1、-k package_watch 10、-k 'registered or management' 5、初回から各 exit 0。make lint は clock.wait 代入の mypy 指摘で exit 2、時計サブクラスに整理し合格。指定126合格 exit 0（s05.log）。
uv run pytest tests/cli_runtime/test_issue765_resident.py tests/unit/application/test_dashboard_http.py tests/cli_runtime/test_issue529_dashboard_server.py tests/cli_runtime/test_issue530_serve_service.py tests/cli_runtime/test_issue430_canonical_sync.py tests/integration/test_issue691_service_version_missing.py。make lint、spec-dock scope check iss-00765 --offline --json は exit 0。
## S-06 0ca51b138f8e665abad4893d94cbea69a08547a4
tests/cli_runtime/test_issue765_commit.py
tests/integration/test_issue434_ci_check.py
tests/integration/test_issue434_workflow_sample.py
T-13〜15 は現行挙動の回帰。uv run pytest -q tests/cli_runtime/test_issue765_commit.py は初回8合格 exit 0。指定51合格 exit 0（s06.log）。
uv run pytest tests/unit/application/test_canonical_check.py tests/cli_runtime/test_issue765_commit.py tests/integration/test_issue434_ci_check.py tests/integration/test_issue434_workflow_sample.py。make lint、spec-dock scope check iss-00765 --offline --json は exit 0。

## 全件試験と事後修正
0ca51b138f8e665abad4893d94cbea69a08547a4 clean で UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest を指定どおり1回実行。6252合格、16失敗、7skip、exit 1、3076.28秒。full.log に保存。16件はすべて tests/unit/application/test_canonical_experiment.py の既存の二引数の先行処理代役に on_resolved を渡した TypeError。S-04 の指定試験にはこのファイルが含まれず、全件試験で顕在化した。
src/spec_dock/runtime/commands/runtime_dispatch.py で D-02 に合わせて設定経路だけ on_resolved を渡し、他は二引数に復元。既存試験は変更せず。uv run pytest -q tests/unit/application/test_canonical_experiment.py -k 'root_probe_fails or ancestors_outside_git or unexpandable_project' は18合格 exit 0。uv run pytest tests/unit/application/test_canonical_experiment.py tests/unit/commands tests/cli_runtime/test_issue765_reads.py tests/cli_runtime/test_issue765_resident.py tests/integration/test_issue765_reads.py tests/cli_runtime/test_issue715_experiment_guidance.py tests/cli_runtime/test_issue549_todo.py は全失敗例を含む212合格 exit 0（post-full.log）。make lint、scope check exit 0。
統括指定で全件再実行・K1第3回なし。最終候補での全件合格は未確認。最新の秘匿修正と設定引数の修正も含め、全範囲は最終品質ゲートで確認する。仕様変更・実利用先書込み・push・PRなし。
修正後 HEAD 0a88ab9bcc1da4b572755c21f99e369c4724ad7e clean
