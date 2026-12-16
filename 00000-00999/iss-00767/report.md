---
種別: レポート（Issue）
ID: "iss-00767"
関連GitHub: ["#767"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

### S-01（docs、claude-opus-5-5 medium、2026-12-16）

- コミット f428aef9e7b1841c7f1e3f1ec059bf3859f7edbf（親 708f15795bd7445365ca94444cdcbc71feb11eaa）。変えた資産は D-01 の5つ（reference_cli.md、migration.md、canonical.md、両スキル）、inventory の対応5行、dogfood の投影5ファイル。投影は隔離した新規導入から写した。
- Red：新しい tests/unit/infra/test_issue767_docs.py は、変更前に 10 failed、2 passed（exit 1）。基点の5資産と inventory の5行は tests/fixtures/issue767/ に置き、SHA-256 を試験の中に別に固定した。
- Green：plan の S-01 の command（UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest tests/unit/infra/test_issue767_docs.py tests/unit/infra/test_issue436_docs.py tests/unit/infra/test_issue551_todo_rules.py tests/unit/infra/test_provider_distribution.py tests/integration/test_issue756_release_0_9_17.py tests/integration/test_issue761_distribution.py）は 38 passed（exit 0）。関連の tests/unit/infra 全体は 946 passed（exit 0）。5資産か inventory を参照する integration・cli_runtime の42ファイルと新しい試験は 353 passed（exit 0）。make lint は ruff check、ruff format、mypy とも合格（exit 0）。全 uv run pytest は流していない（最後の担当が流す）。
- inventory：5行とも sha256 を実バイトに合わせ、直前の値を known_old_sha256 の末尾に一度だけ足した。path、source、mode、init_only と過去の値は変えていない。
- 仕様審査の P2（台帳の置き場と配布済み discussions 規則の不整合）：仕様と rules を変えずに、配布文書の中で解消した。migration.md の新しい手順と spec-dock スキルに「discussions/rules.md の『日常の作業で新しいファイルを作らない』はこの台帳に当てはまらない。台帳は本人の決定で置き場を決めた運用の記録で、作るのと追記は所管の GM・PM だけ」と書いた。
- 仕様との差はない。plan.cue の status は、Phase A で固定した SHA-256 を保つため書き換えていない。

## Residual Risks / Follow-ups

## レビュー記録

2026-12-16、Phase A の仕様は第2回で合格。親 epic-00763 の R-01〜07 と F-01〜06 を4手順・10試験に対応付けた。分割・未決事項なし。凍結と台帳未確認は同版でも変更計画を含め発行ゼロ。切替・解除・復旧は隔離した見本で検証する。実装、試験の実行、共有本体や製品への適用は行っていない。

- 基点は chemitaro/iss-00767 の 708f15795bd7445365ca94444cdcbc71feb11eaa。作業ツリーは開始時・各審査後とも clean、基点からの Git 差分なし。scope check は errors 0、warnings 0。直接選択、親、宣言・実効依存 iss-00766 を確認。
- 証跡の起点はこの作業ツリーの .workbench/spec-review/iss-00767/。review-run 0.3.3 の spec。主審 anthropic claude-opus-5-5 high、追加 openai gpt-6.3-astra high は両回とも validate-review.py で再検証。課金経路は CLI が subscription へ切り替えた。件数順は P0/P1/P2/P3。
- 第1回は round-1.json が pass 0/0/2/0、secondary/round-1.json が fail 0/1/0/0。旧版記事の前方バイトを固定する #756・#740 と衝突する配置指定を D-01 で修正。案内は「static資産の更新・削除」節の先頭に置く。初回の design.cue は c19256c0545c830fbac0a0acf2d2247534da0c6e92a4c5faeb1add11500d0f0a。ほかの8文書は不変。
- 第2回は両者とも再開。round-2.json が pass 0/0/1/0、secondary/round-2.json が pass 0/0/0/0。P1 解消。P2 は運用台帳の置き場と discussions の既存案内の関係。記録のみ。応答は review-response.md。
- 並行追加の Gemini 4 Neon は両回とも未取得。親子の CUE 6文書を送り、形式制約により explanation.html と親 discussions の2文書を除いた。初回は送信前に worktree の指定を絶対パスへ修正。毎回予約し、専用環境、preview の全コピー、canonical_head、git_blob とハッシュを確認。第2回は予約待ち後に再開し旧新比較も確認した。両回とも送信後に worktree_changed で invalid、recover でも終了20・回収不可で確定。再送せず予約解放済み。無効な回答は採用せず P0/P1 がないことだけ確認した。
- canonical は第1回 f4a363e9..a434d5f1 で iss-00776/design.cue、第2回 4b368b8b..139fdc87 で iss-00776/plan.cue のみ変更。対象9文書の各回のハッシュと開発側 HEAD・digest は不変。Gemini の状態は gemini/state.json。失敗記録は以下の2件。
  - gemini/failed-runs/rr-af3782aba66e4e38a84df390eeea7a6b-spec-r1-google-9641f9b7e1864c78aa5b4669969404ff.json
  - gemini/failed-runs/rr-af3782aba66e4e38a84df390eeea7a6b-spec-r2-google-fc02c189f74840878ecd81bc47161150.json

### 審査対象と packet の SHA-256

| ファイル | SHA-256 |
|---|---|
| packet-gemini-r1.json | 145f15b60737de4e9471363731fade2b7886d1f5ac3747e6b8e796f6ca6dded5 |
| packet-gemini.json | 4a24bb54fe4a23ff06c0524c72e98e008d17ab22523ed3bf2a1f5ca45f5230ae |
| packet-r1.json | 3de79e83e13dff370a5c32022b9efdd3c3d88919046639fc55e63973b5787b2b |
| packet.json | 879b841fd56a7abe5938b99ab65e25765101d7c03783b1fd3e0c61a20059242b |
| epic-00763/requirement.cue | 0ddffee077502dc535bf8e63be8e145651d2d52abac454daf5eb11845436c96c |
| epic-00763/design.cue | 06239304dcfbfde64d10b53ea95e5df5c9f1c17cdc5e3405b96775085f1822fb |
| epic-00763/plan.cue | c971d651002aeafa87930a622ee03096b4ffdae8ac34dd9081657f587055c803 |
| iss-00767/explanation.html | 548f8bc1add3ebc60e323b576f9b282b087ea21a489ce18bc0b6812552e60b3c |
| epic-00763/discussions/owner-decision-01.md | bd5c4355bb5228c2bee521e102422dfdbb40a3760a02c87acbbe2373559ad5c6 |
| epic-00763/discussions/origin.md | 337b96cd4b9ab77b176edb1f52979b8c2ed5d41c7a435235e6b11d58f3d8c996 |
| iss-00767/requirement.cue | bcf1be28ba5b4d54aa1e66519516b9de225d5b74213c5b5d26f79ccb66aaea90 |
| iss-00767/design.cue | 5cd4ad2c05947b75c90b14e23ac7fbedb851a902c017afcaf0542a0eec90b608 |
| iss-00767/plan.cue | 143a38b0ab50dcc7dd50b0f679f7bff744264f8385c342854d69a0d1f93af4b1 |

### S-02（impl、gpt-6.3-astra medium）

- 確認根拠は統括返信 msg_b220254ec704「この worktree での提供側のコードと試験の変更、一時ディレクトリでの試験は、所管である統括がこの返信で確認した未凍結の先への作業として扱います」。凍結決定は generic-mona のみで、実台帳は未作成。実利用先・共有本体への適用なし。
- 1f37fa21d10e69affb99b6c064a67c8a5bcab749。runtime/cli/catalog.py の7 leaf と tests/integration/test_issue767_distribution.py。以下共通で UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。S-01 の start.md はなく、正本の記録を引き継いだ。全件の事前実行なし。
- uv run pytest tests/integration/test_issue767_distribution.py -q は変更前に installation show の data.result がなく1 failed（1）、変更後1 passed（0）。同版の前版5資産・未知編集と実出力を追加。診断表の所在を canonical.md に修正し、単一 sync の非対応引数 --dry-run（2）を除き、単一停止3と空の登録同期0を検証。uv run pytest tests/integration/test_issue767_distribution.py tests/unit/commands/test_issue765_routes.py tests/unit/infra/test_issue436_docs.py は31 passed（0）。make lint は import 整理後に全項目合格（0）。

### S-03（impl）

- 6fba81d261ea50208b08b9c35d3e1bcf8580e950。tests/integration/test_issue767_rollout.py。uv run pytest tests/integration/test_issue767_rollout.py -q で故意の禁止発行を素通しする検査が DID NOT RAISE（1 failed、1）、検査実装後は依頼・割当・実行を検出（1 passed、0）。継続時の --offline 固有警告 GITHUB_SNAPSHOT_STALE を別途照合。uv run pytest tests/integration/test_issue767_rollout.py tests/cli_runtime/test_issue765_resident.py tests/cli_runtime/test_issue440_g1_work_finish.py は49 passed（0）、make lint は型注釈整理後合格（0）。
- 切替前、候補0.9.17、復旧用0.9.16。登録9、識別済み repository 8、root 11。旧版4、凍結4、旧版かつ凍結3、要対応5、未確認2。登録簿破損なら母数不明で延期。集計中の gh 要求0。匿名の表の分類順は current / known-old / missing / unknown / unsafe。全行で更新前の PR・保全先なし、開発再開は保留。

|対象・担当|root と状態|版・分類|判断|
|---|---|---|---|
|A・GM、非表示|main|同版 98/0/0/0/0|台帳1行目で凍結維持|
|B・PM|main、別 clone、linked feature|旧版、各89/9/0/0/0|台帳2行目で凍結、3行目の共有確認まで停止|
|C・PM、申告|未登録 main|旧版 89/9/0/0/0|所管確認後に更新候補|
|D〜F・GM|各 main、逆方向、不正、同版改変|各97/0/0/1/0|本体選択または手動照合|
|G・GM|main、欠損|97/0/1/0/0|補充の許可を照合|
|H、I|名前不明、root 消失|同版98/0/0/0/0、観測不能|所管へ返す|

- 各読取可能 root の branch と HEAD を Git から取得。別演習で同版と旧版の各3 root、凍結・未確認・矛盾・解除決定のみ・追記未共有の5時点とも禁止発行0、対象差分0。凍結前の依頼・割当各2、解除共有後の依頼・割当・計画各2。未完了 worker は保存済みカタログ HEAD、選択 iss-00003 を維持。候補の finish は3、効果・追加要求0。独立本体なしなら延期、独立0.9.16 で選択を読めた。修復後の明示 finish は #440 が確認。

### S-04（impl）

- f4429dc77fae60c228df4f2cfb6d82b73b8942ca。tests/integration/test_issue767_rollout.py に T-06〜09 を追加。uv run pytest tests/integration/test_issue767_rollout.py -k wrong_tag -q --tb=short は、誤対応を見逃した場合に Check まで進み終了7で1 failed（1）、対応 wheel 照合を追加して1 passed（0）。タグ未提供は pipx 代役が終了1、Check 未実施。不一致は保留。
- uv run pytest tests/integration/test_issue767_distribution.py tests/integration/test_issue767_rollout.py tests/integration/test_issue764_installation.py tests/integration/test_issue434_ci_check.py tests/integration/test_issue434_workflow_sample.py tests/cli_runtime/test_issue765_commit.py tests/cli_runtime/test_issue766_switch.py tests/cli_runtime/test_issue766_worktrees.py -rP --tb=short は150 passed（0、226.34秒）。make lint は argv の型を明示後に合格（0）。証跡は .workbench/implement/iss-00767/s04.log。
- この試験の提供側ソースは 6fba81d261ea50208b08b9c35d3e1bcf8580e950 と S-04 のコミットで同一。候補 spec_dock-0.9.17-py3-none-any.whl の SHA-256 は b42c1e9f1ef154f7b74a73e53556285e7d93b4398d1de3f2f83f284ab3975bb6、復旧用 spec_dock-0.9.16-py3-none-any.whl は 0f1e4cac04e8ceb940f0e12c9d5a478ea409f5a8dd5d1e99e5708a4f84698da8。復旧用は隔離複製で #756 の8資産と残るスキル1点、版と inventory を合わせた試験用。過去の実装や公開タグの互換性・提供状況は未検証。各試験環境は pytest の一時領域。
- 外部 CLI と shim は cwd と --project を入れ替えて観測。版印だけ旧版、逆方向、判定不能で閲覧0、既存のオフライン警告保持、追加の版警告各1。finish と計画は3、effects 空。逆更新計画・適用、未知編集、不正保全先は3、置換なし。許可した故障試験の変更発行は22（3条件×2入口×3、逆更新2、改変と保全先各1）。hook・gh 要求0。
- 通常先と解除共有済みの先とも、旧側 init → 更新用 linked の upgrade → 検査 → main に fast-forward → 再開検査 → 全差分 revert → 検査 → main に fast-forward → 復旧検査。各先で依頼・割当・実行各11。利用 branch は取り込みまで不変。別 clone と凍結維持用の見本は両時点で HEAD、branch、ファイルとモード不変、候補で警告各1。

|対象|更新検査 SHA・終了値|取り消し検査 SHA・終了値|
|---|---|---|
|通常先|e94f686626cef22f8c76c261f536c51463e9d639・0|fda4abb5b2f95eeea922b4656980694b6d050cd2・0|
|解除先|7a7ccc98cc675578bc2debfd3f1edf2b5260dfb6・0|c83ac86d73127d92fa5eb7883d3ac13100fb43e3・0|

- 両先とも更新前は候補0.9.17対0.9.16、checkout_older、current 89 / known-old 9。外部 preserved/static に9点の旧バイト・モード一致、計画と実績の末尾は版印。更新後は0.9.17同士、復旧後は0.9.16同士で各 match、current 98、再計画 planned で effects 空、退役残なし。PATH と shim の版、閲覧、branch create --dry-run 成功を照合。復旧時は元の Git tree と9点のバイト・モード一致、候補からは再び89/9。実環境は変更していない。
- 部分停止は #764 test_interrupted_order と #766 test_changed_after_checkout で確認。終了6で保全済み・退役前後の効果と残差、checkout 成功と未実施の選択を照合し、再送しない。提供側 SHA は #434、指定 commit と作業中の差分の逆転は #765 で確認。常駐と登録同期は #765 の隔離例で判定した。

### T-10 と引き渡し

- S-04 後の clean HEAD f4429dc77fae60c228df4f2cfb6d82b73b8942ca で UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest を1回実行。Python 3.11.10、6,640件収集、6,633 passed、7 skipped、終了0、3,870.33秒。ログ .workbench/implement/iss-00767/full.log（末尾に終了値を付記、SHA-256 314d85a31931c106704713bd3b2a1ef282f8eb3c2b998579cd92f9c98f952eea）。7件は tests/cli_runtime/test_help_completion_vnext.py の native fish 補完。fish がなく未実施。bash と zsh は実行。#764〜767 の試験に skip なし。
- R-01 / F-01、F-02 は #764 versions・marker・installation の比較、読取競合、保全と順序、T-01〜03、06〜07。R-02〜04 / F-03、F-04 は #765 routes・reads・guidance の全経路、既存失敗・HTML と #766 admission・commit・switch・worktrees の主対象、固定先、hook、remove、部分結果、T-02、05〜07、09。R-05 / F-05 は #765 resident と #691、T-02〜03、09。R-06 / F-05 は #434 と #765 commit、T-07〜09。R-07 / F-06 は T-01、03〜05、07、09。実サービス、実際のタグ、製品展開は対象外。
- 固定した3仕様の SHA-256 に変化なし。S-02〜04 の Git 差分は3ファイル、git diff --check 合格。今回の範囲は提供側 help と隔離試験。凍結を判定する製品ロジックは追加していない。全件の事前基準は未取得。Phase C の審査・最終品質ゲートと公開作業は統括へ引き渡す。
- 記録後、全件実行の pytest 一時領域から本件の演習用 root、両試験モジュールの候補 wheel・旧 wheel と専用 venv を片付けた。
