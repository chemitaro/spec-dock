---
種別: レポート（Issue）
ID: "iss-00761"
関連GitHub: ["#761"]
最終更新: "2026-12-15"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# 依存の循環を見逃さないための仕様

本人は、コマンドで循環を防ぎ、同期したエージェントと両画面を見る人が気づけることを求めている。現行は取り込み時に異常を保存し、検査は終了7、本人や祖先に異常があれば開始不可。同期は循環だけでは失敗せず、構造の図は汎用の異常件数にとどまり、工程表は未実装。追加は同じ番号・コードのままの循環を見逃し、移動は付け替え後の依存を検査していない。

## Phase A

- 基点は `edf8ac8412d3e30bfc2c23a924c29ee4331d843c`、ブランチは `chemitaro/iss-00761`。外部 CLI 0.9.17 で直接選択と親 init-00079 / epic-00080 を確認。本人決定は init-00749/discussions/owner-decision-08.md の4。
- 依存追加は宣言と継承先を既存循環の前後まで検査する。移動は付け替え後の継承と親の完了待ちを検査する。両方とも予行を含む。import は既存関係の取り込みとして同期で通知する。
- 両同期とも他の観測と保存を続け、循環を終了7で報告する。保存失敗の3/6と観測不完全の主診断は維持する。常駐はログに記録して続行する。
- 統括回答 msg_7c1a63f278da、msg_57399608f8ae。構造の図と両画面共通の全体通知は本件。工程表の表示・実ブラウザ試験は統括が iss-00759 の受入に転記する（epic-00751/discussions/restructure-2026-12-15.md 末尾）。保存済みの dependency list --view effective で 759 が 758 と 761 を直接待ち、750 を継承することを確認。依存の追加は統括が実施。
- 今回は仕様のみ。実装、GitHub 変更、commit、push、マージ、work finish なし。サンドボックスの通常権限では canonical status が OS_ACCESS_DENIED。設定を変えず、承認付きで本 Issue の文書に限定して書き込んだ。

## レビュー記録

- `spec-dock scope check iss-00761 --json` は strict、CUE v0.17.1、valid=true、エラー・警告・指摘とも0件。
- `.workbench/spec-review/iss-00761/packet.json` を両審査に使用。review-run run --kind spec で並行実行し、第1回で合格。両方とも自動切替で subscription を使用。
- 主審 anthropic claude-opus-5-5 high は `round-1.json`、pass、終了0、P2 が3件。追加 openai gpt-6.3-astra high は `secondary/round-1.json`、pass、終了0、P2 が2件。両方とも P0・P1・P3 は0件、未確認範囲なし。validate-review.py の再検証結果は各 round-1.check.json と一致。
- 審査前後で packet と6文書の SHA-256 および worktree digest が一致。証跡以外の変更なし。git status は clean、git diff --name-status edf8ac841..HEAD は空。審査合格後はこの記録だけ追記。

### SHA-256

| 対象 | SHA-256 |
| --- | --- |
| `packet.json` | `b08499c48c7984eccc6be995eb180a8496e4ab75cbb1d50da9ca7873ca959a9a` |
| `owner-decision-08.md` | `510674dbe4e81e4308212d0b76728e64123cdf109d190705097dce74a0f5428e` |
| `restructure-2026-12-15.md` | `64df32b2100e5190dbf79a399daccf16e54bf0753cbe366cdc31bad774838106` |
| `explanation.html` | `7451439822007709d18f05c4f5ffe8dc06459aa402176e2ddd2f8914e6c6d36d` |
| `requirement.cue` | `07852c25794a52cf8598863fa0633e969c205d64a36181c597156993ef26ec90` |
| `design.cue` | `afe69f13312aa9027c2b2cd73b6c8d0133cb508f38ea3c05342a192c70aa12ef` |
| `plan.cue` | `b1bf70e37c33dd858c9e9d106cda7ccf49188421eadf3bb53284b8528bd18efc` |
| `round-1.json` | `957b369689600029d9034c1d384efaeeb8a5977f66a06e7dbb8e74219c40bbbd` |
| `secondary/round-1.json` | `e6491bdd6b6ebf8a27f8b31637f3d0a593d8330dca69346c219a2e47b5c96f5e` |

### P2 の記録

合格した仕様は変更していない。以下は実装担当と統括への注意点。

- 主審 D-06。配布する canonical.md の診断表（基点646行）は dependency add と構造の警告のみを記載。新しい終了値と移動の扱いが表に反映されないおそれがある。
- 主審 D-02。重複した依存追加の予行では基点が planned と unchanged の effect を組み合わせる。OperationResult の制約により終了3になり得るため、仕様の planned を現行動作と見なせない。
- 主審 R-02 の対象外。統括指示に従い import の予防は除外したが、canonical_scope_create.py の263〜293行では、親のない対象へ scope import github --parent で新しい親を書ける。継承で循環を生む余地があり、本件では同期で検知する。
- 追加 D-02。移動先の Initiative が通常 Issue や他リポジトリの親を持つとき、reread_parent が親なしへ変換し、再読前の異常が消える場合がある。
- 追加 D-03〜05。SnapshotStore が書込不能時にメモリへ退避すると、同じプロセスでの観測と別プロセスの画面・offline のディスク観測が異なり得る。

## 引き渡し

Phase A の未決の問いなし。実装と試験・配布確認は未着手。工程表側の受入は統括と iss-00759 の担当に引き継ぐ。

## Phase B S-01〜04（統括の転記、担当の記録 .workbench/implement/iss-00761/report.md）

# iss-00761 Phase B
Python 3.11.10、UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。基点 edf8ac8412d3e30bfc2c23a924c29ee4331d843c clean。3仕様は合格時の SHA-256 と一致。直接選択と親を offline で確認。正本は書込許可外のためここに記録。依頼に従い plan.cue は変更なし。
基点 make lint 0、uv run pytest 5845 passed / 7 skipped、exit 0（base.log）。
## S-01
uv run pytest tests/unit/domain/test_canonical_structure.py -k dependency_long_chain --tb=short は RecursionError 1 failed、exit 1。反復探索、宣言元・内部辺と診断を共通化。uv run pytest tests/unit/domain -k 'canonical_structure or dependency' 84 passed、exit 0。make lint 初回 mypy 変数型の衝突で2、変数名を分離。
make lint、spec-dock scope check iss-00761 --offline --json ともに exit 0。
f9439faac9e5271718690180bec42d84cfced949 feat: 依存関係の循環を待機グラフとして診断する
src/spec_dock/runtime/application/dependency_cycles.py
src/spec_dock/runtime/domain/canonical_structure.py
tests/unit/domain/test_canonical_structure.py

## S-02
uv run pytest tests/cli_runtime/test_issue761_dependency.py -q --tb=short の追加例で成分内の追加、前後への接触、移動、第三点だけの変更、反映欠落が planned/0、重複予行が3、外部の親を持つ移動先を許した。各 Red は exit 1。候補の禁止対・内部辺を比較し、追加時は各方向を独立に探索。重複追加の予行は予定の効果なしで planned、remove は現行のまま。別操作が直前の秒に同じ番号を再読した場合、既存 merge_refresh の同秒保護で観測が重なるため、別 Initiative の追加と移動は独立 fixture で検証。
uv run pytest tests/unit/domain tests/cli_runtime -k 'canonical_structure or dependency or scope_change or every_command' は 221 passed、exit 0。新規30件を含む。s2.log 参照。
make lint、spec-dock scope check iss-00761 --offline --json ともに exit 0。
d48ac639a11eca17fe5d3720fcd25e31ef567e16 fix: 依存追加とスコープ移動の循環・親階層検証を強化
src/spec_dock/runtime/application/canonical_dependency_write.py
src/spec_dock/runtime/application/canonical_scope_change.py
src/spec_dock/runtime/application/canonical_writes.py
src/spec_dock/runtime/domain/canonical_structure.py
tests/cli_runtime/test_issue761_dependency.py

## S-03
uv run pytest tests/cli_runtime/test_issue440_g4_sync.py -k sync_cycles -q --tb=short は succeeded/0 のため1 failed exit 1、変更後1 passed exit 0。混在・古い観測・validate/start の3件も exit 0。行の指摘の後に全体診断を追加、行のエラーがあるときは SYNC_INCOMPLETE を優先。
uv run pytest tests/cli_runtime tests/unit/infra -k 'sync or validate or start or github_snapshot' は 330 passed、exit 0（s3.log）。
make lint、spec-dock scope check iss-00761 --offline --json ともに exit 0。
0b3aa0a37c655c63795af34a8519b62b3f383b88 feat(runtime): 同期結果に依存関係の循環を報告
src/spec_dock/runtime/application/canonical_workspace.py
tests/cli_runtime/test_issue440_g4_sync.py

## S-04
uv run pytest tests/cli_runtime/test_issue430_canonical_sync.py -k reports_cycles -q --tb=short で保存後 succeeded/0、2 failed exit 1 → 2 passed exit 0。-k 'saved_cycles or priority_over or logs_only' は例外時の循環消失とログなしで2 failed 1 passed exit 1 → 3 passed exit 0。-k 'no_snapshot or displays_cycle' は2 passed exit 0。make lint の初回は既存 fake 戻り値 object により mypy 2箇所、exit 2。型注釈を FakeGithub に修正。保存失敗・一時停止を優先し、常駐は履歴に記録して次回へ進む。
uv run pytest tests/cli_runtime tests/unit -k 'sync or scheduler or github_snapshot' は 303 passed、exit 0（s4.log）。
make lint、spec-dock scope check iss-00761 --offline --json ともに exit 0。
b04db0c24ad6a76d0464e40df31718cdf079bf85 feat(canonical): 同期結果に依存関係サイクルの検出情報を追加
src/spec_dock/runtime/application/canonical_sync.py
src/spec_dock/runtime/presentation/envelope.py
tests/cli_runtime/test_issue430_canonical_sync.py

## 区切りのレビュー
phase_a_base edf8ac8412d3e30bfc2c23a924c29ee4331d843c と merge-base が一致。HEAD b04db0c24ad6a76d0464e40df31718cdf079bf85 clean、3仕様を review-run pin。review-run run --kind code --repo . --slug iss-00761 --packet .workbench/code-review/iss-00761/packet.json --provider anthropic --model claude-opus-5-5 --effort high --contract-dir /Users/iwasawayuuta/.agents/libexec/review-contracts は初回 pass、exit 0。circuit_open により subscription に自動切替。規約・仕様とも指摘なし。結果 .workbench/code-review/iss-00761/round-1.json、validate-review.py --kind code --result 同ファイル --expected-sha b04db0c24ad6a76d0464e40df31718cdf079bf85 も valid / pass、P0〜P3 各0、exit 0。審査側は試験実行なし。
既存事項として、辺のない dependency remove --missing-ok --dry-run は planned と unchanged の組合せが OperationResult に拒まれると審査側が言及。remove の挙動維持は D-02 指定のため変更しない。S-05 以降は未実装。

## 完了
S-04 の clean HEAD b04db0c24ad6a76d0464e40df31718cdf079bf85 で uv run pytest 1回、5897件収集、5890 passed / 7 skipped、exit 0、3347.03秒（full.log）。基点比で45件増、対象ステップの選択試験に skip なし。git diff --check edf8ac841..HEAD は exit 0。実装範囲の仕様変更なし、S-05・S-06、公開、実環境操作なし。正本への転記は統括担当。

## Phase B S-05・S-06（統括の転記、担当の記録 .workbench/implement/iss-00761/report.md、2026-12-15）

## S-05
本人決定09を確認。構造の図の並び・段・工程表・画面コードを変更せず、structure の既存通知欄に1件のエラーを追加した。uv run pytest tests/unit/application/test_dashboard_http.py -k dependency_cycle -q --tb=short は初回に汎用警告だけのため 1 failed exit 1、実装後 1 passed exit 0。DOM の未選択確認はツールバーの選択と区別するため描画領域に限定。-k cycle は3 passed exit 0。uv run pytest tests/unit/presentation tests/unit/application tests/integration -k dashboard は 887 passed exit 0（s5.log）。
### iss-00759 への引き渡し
tests/unit/application/test_dashboard_http.py の _cycle_structure() は P=2、Q=3、X=4、Y=5 の 2→3 と 5→4、終了済みの 6⇄7。GET /api/v1/r/github.com/o/r/structure の anomalies で code が DEPENDENCY_CYCLE の number の集合は [3,4,5,6,7]。notices に level=error で「依存が循環しています（対象 5 件、#3、#4、#5 ほか）。」が1件。next_steps は spec-dock workspace sync --source github と spec-dock workspace validate。古さや全異常の警告と共存する。
同じ repository・revision の工程表と組み合わせ、共通欄に一度だけ表示。版が違えば合成を待ち、揃えば最新に更新する。inherited=False の [6,7] は「これから」の全点が範囲外でも全体通知を残す。空・折り畳み・埋め込み・独立行選択は tests/js/dashboard_cycle_notices.mjs 参照。読取不能で最後のモデルがあればその通知と読取不能を併記、モデルがなければ循環を推定しない。正常版・他リポジトリに前の通知を残さない。工程表と実ブラウザでの確認は iss-00759 担当。
make lint、spec-dock scope check iss-00761 --offline --json ともに exit 0。
45035d3cdca98e748befd2a71675feff3b498d48 feat(dashboard): 依存循環をエラー通知に表示
src/spec_dock/runtime/presentation/dashboard_api.py
tests/js/dashboard_cycle_notices.mjs
tests/unit/application/test_dashboard_http.py

## S-06
UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。uv run pytest tests/integration/test_issue761_distribution.py -q --tb=short で新しい wheel を隔離環境に通常導入。試験側で通知本文を text に修正し、保存効果なしの正常な canonical sync は unchanged と照合。Red は dependency add の help に DEPENDENCY_CYCLE がなく 1 failed / 1 passed、exit 1。4 leaf の help、reference_cli.md、canonical.md と配布のハッシュを更新。統括の承認に基づき spec-dock/docs の同名2ファイルも配布元とバイト一致にし、各直前ハッシュを known_old_sha256 に追加。
Green は uv run pytest tests/integration/test_issue761_distribution.py tests/cli_runtime/test_issue440_g4_sync.py -q --tb=short で 24 passed、exit 0。0.9.16 の既知2文書の更新・バックアップと編集済み文書での停止を確認。ローカル bare Git と gh stub で、追加と移動が変更前に止まり、Web 側相当の #7 と #8 の循環で両同期が partial / 7、structure_document に通知1件。宣言元・前提を確かめ、不要な宣言を外すと両同期が終了0で通知も消える。手順に合わせて dependency list --view declared と workspace validate、書込件数も試験に加え、同じ wheel 試験だけを再実行して 2 passed、exit 0。
uv run pytest tests/unit/infra tests/cli_runtime tests/integration は 3413件収集、3406 passed / 7 skipped、exit 0（3059.04秒、s6.log）。
make lint、spec-dock scope check iss-00761 --offline --json ともに exit 0。
4a4f4014c2267194890020c818b56892499552da docs(spec-dock): 依存循環の検出と解消手順を記載
spec-dock/docs/canonical.md
spec-dock/docs/reference_cli.md
src/spec_dock/assets/spec_dock/docs/canonical.md
src/spec_dock/assets/spec_dock/docs/reference_cli.md
src/spec_dock/assets/static-inventory.json
src/spec_dock/runtime/cli/catalog.py
tests/integration/test_issue761_distribution.py

## S-06 後の候補
clean HEAD 4a4f4014c2267194890020c818b56892499552da で指定どおり uv run pytest は1回。5902件収集、5894 passed / 1 failed / 7 skipped、exit 1（4628.72秒、final.log）。スキップは基点と同じ test_help_completion_vnext.py の7件で、fish が PATH にない。失敗は tests/unit/presentation/test_dashboard_allgraph_rewrap_screen.py::test_the_frames_and_boxes_move_to_the_new_composition_in_200ms の332行。中間時点の middle["audit"]["animating"] が False。全体を繰り返さず、同じ HEAD で uv run pytest tests/unit/presentation/test_dashboard_allgraph_rewrap_screen.py -q --tb=short を実行して 25 passed、exit 0（rewrap.log）。tests/js/dashboard_allgraph_arrange_screen.mjs の92〜94・259〜261行は実時間に100msを加えて途中を観測するため負荷による時間超過が候補。原因は未確定。横断の図の実装、当該試験とハーネスは phase_a_base から差分なし。関連しない箇所に変更は加えず、最終ゲートの全試験 exit 0 の確認を統括に引き継ぐ。
git diff --check edf8ac841..HEAD は終了0、git status は clean。3仕様の SHA-256 は合格時と一致。画面の並び・段、工程表、仕様への変更なし。実際の同期や公開は行っていない。
