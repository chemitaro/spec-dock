---
種別: レポート（Issue）
ID: "iss-00782"
関連GitHub: ["#782"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

2026-12-16、iss-00782 の Phase A（仕様）合格。親の history に回答・訂正・回収を追加し、未回収の間だけ answered とする。回収後は open に戻し、追記と再回収後の古い ID による完了・取消を拒否する。共通保存と CLI を5手順・16試験で検証する計画を作成。実装・版更新・公開・実在 todo の操作は行っていない。

公開 leaf の追加と既存の配布一致検査を両立するため、統括回答 msg_105721e4747b と改訂 Epic D-10 を採用。Phase B の S-05 で公開契約3文書、inventory、列挙試験を更新し、隔離確認後に A の実装 worktree だけに静的更新する。利用手順・最終同期は D1。今回は静的更新なし。

## Verification

- 外部 spec-dock 0.9.17 で active と階層を確認。0.9.19 は目標版。scope check iss-00782 は valid=true、errors・warnings 各0、cue v0.17.1。
- node tests/browser/explanation-check.mjs --file 対象資料 --cdn-from-package は VALIDATED。外部通信を遮断し同梱部品を使用、図1/1、例外0、390px で scrollWidth=390。初回の権限昇格指定はホストの never 設定が拒否したため、既定の full access で実行。確認対象は説明資料のみ。製品の DOM は C が検証する。
- chemitaro/iss-00782、HEAD と phase_a_base は 215e5cb7a70f16643d09f99b3d612aa3e6dd44fc。Git clean、基点からの差分なし。仕様は自動保存。テンプレート配下の .workbench 8件は追跡済みの配布物だったため、指定 worktree 直下に use-workbench の作成処理で専用領域を用意し ensure で確認。

## レビュー記録

review-run 0.3.3、kind=spec。審査ディレクトリは `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00782/.workbench/spec-review/iss-00782`。以下はそこからの相対パス。各結果に同名の .meta.json と .check.json があり、全件を validate-review.py で再検証。通常2担当は自動フォールバックで subscription を使用。

| 担当 | 結果 | exit | P0/P1/P2/P3 |
| --- | --- | --- | --- |
| 主審 anthropic claude-opus-5-5 high | round-1.json | 0 | 0/0/1/0 |
| 追加 openai gpt-6.3-astra high | secondary/round-1.json | 0 | 0/0/1/0 |
| 追加 google gemini-web neon | gemini/spec-1b.json | 0 | 0/0/0/0 |

通常 packet の10件をカタログ d63e0a8ae7746f80d712e6c0cb0789d35235f4a1 と照合。Gemini は予約取得、診断成功。送信前の binding_mismatch は worktree を実パス指定して解消。自動保存で stale_preview となり未送信を確認後、再準備し ce35ce6dbf8ac2fb3627484926b0899418de61fa の9件の blob・SHA-256・全コピーと prompt、manifest を照合。承認入力 e1b92458df142eb60b803b2969fba0222663c312de0843d2d953626f5beb3303 で1回送信し、結果確定後に予約解放。report と discussions は審査対象外。

### 固定した SHA-256

| ファイル | SHA-256 |
| --- | --- |
| packet.json | `16313d5d9dcc3de4b81be0ba6357200a2612a4fb0acee2ba760fd7a01de53582` |
| gemini-packet.json | `13833c17faafdff6f0a56d3cbbcc341578cc6e1c5f6a75cb88301358e4d8bf07` |
| round-1.json | `10258224e16daeae5ebe554f32ed3e7f77ada0979f89aeca6d8402fa8b7a2fee` |
| secondary/round-1.json | `03f287d5f58a0c4fef13bc24db216d8a6cb23346e4de9b5f8f3deba4d6dfa395` |
| gemini/spec-1b.json | `5f8fe1bf56f480a110214bf73c920a4b374eeec0561fcbfc42066f73497f84e1` |
| iss-00782/explanation.html | `9abac194b099f8a0fce55448ac5c2b970367c9932976d9dc287052544ecffdcb` |
| init-00780/requirement.cue | `930b678381e84aac90ed0cfcfb96b077cb5fda2f7e626f36bd27379881f334cc` |
| init-00780/design.cue | `65cbdf189ab7208b5c8feae5ba107902924321cc12dab494fb75753107b21128` |
| init-00780/plan.cue | `5f58d71691d03901a4c184565ca5f303dff851075e4cf49d3133004264b32bd1` |
| epic-00781/requirement.cue | `377afe101f4c7b6f1bf72bb81bb8e1763ee9537c40b4b7d7bce222b1d03cc2c5` |
| epic-00781/design.cue | `72b1bd8822e5235bf49892baab494fd9e0c886d2059d38e399c6d078f7139545` |
| epic-00781/plan.cue | `c72dc1cf6d80e4618be339cbabcd7c4280796f58454b9e7e5dd3b802c59088a9` |
| iss-00782/requirement.cue | `7b5dff215657f3b87a2546c5ef2d2718d788d43e2290d00543f85c49a1581ab7` |
| iss-00782/design.cue | `19e68b645e01c1f81dcacbf338f6c6a888176614bdc8746647383570199b84af` |
| iss-00782/plan.cue | `4bc32b2e15ba5a1c9a668b515a145fb1c50503a162cdb7c69f28c3d82aad1743` |

## Residual Risks / Follow-ups

第1回は全員 pass、P0/P1 なし。P2 の2件は記録のみ。

- Opus。元ファイルが未回答で写しだけに回答がある場合は、機械的な完了拒否を保証しない。F-03 と Epic D-05 に従い、写しの統合と検査まで反映・完了を止める。
- GPT。説明資料の完了行の「反映先」は担当が別途照合する。--record が示すのは原文の参照先であり、反映先の保存は保証しない。
- Gemini。指摘なし。規則により説明資料を除外し CUE 9件を審査。

スマホ幅は仮置き・未採用（t-5cwq の答え待ち）。統括が反映し、A の保存・CLI は変更不要。

## Phase B 実装記録

chemitaro/iss-00782。開始時の HEAD・clean・9件の仕様ハッシュ・impl 設定一致。active show と scope show は --offline --json で確認（キャッシュは stale）。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。基点 make lint 成功、S-01 の対象90件成功。依頼どおり全 pytest は S-05 後に限定。各手順の command は plan.cue の同番号、実行結果は以下。仕様の status は固定のため変更しない。

- S-01 90def83044f6a2a9fdf6b9e03279f2c6453dc711。uv run pytest -q tests/unit/cue/test_todo_type_parity.py -k answer で answer_state 欠落、実 CUE の禁止欄エラーが unmatched、tests/cli_runtime/test_issue549_todo.py -k privacy で診断に原文混入（各1件失敗、exit 1）。禁止欄を値を許さない制約で表現し、UTF-8 と診断を修正。uv run pytest tests/unit/domain tests/unit/cue tests/cli_runtime -k todo は92件、make lint はテスト変数の型修正後成功（各 exit 0）。
- S-02 973d785da86ec7a9df5b836a37e34c59bf0c9d0d。uv run pytest -q tests/unit/domain/test_todo_record.py -k handoff は未知の answer で1件失敗（exit 1）。親の検査を子分岐の前に置き、uv run pytest tests/unit/domain -k todo は53件、make lint とも exit 0。
- S-03 8f7f4d77b382a047c88be9e00258c7bed0c1d61f。uv run pytest -q tests/cli_runtime/test_issue549_todo.py -k revision_and は revision 欠落で1件失敗→1件成功。-k 'serialized or misplaced' は2件成功。uv run pytest tests/unit/application tests/unit/infra tests/cli_runtime -k todo は73件成功・履歴語彙の一致1件失敗（exit 1）。Epic D-10 の実行パッケージ専用 views/todos/logic.js に3操作の訳だけ追加。既存検査は維持し74件成功、make lint 成功（各 exit 0）。共通 JS・HTTP・静的コピーは変更なし。
- S-04 328951041224a8a646ce95760444c020c0102c81。uv run pytest -q tests/cli_runtime/test_issue550_todo_aggregate.py -k pending で counts.answered 欠落1件失敗→成功。uv run pytest tests/unit/domain tests/unit/application tests/unit/infra tests/cli_runtime -k todo は128件成功・既存の表示順1件失敗（exit 1）、件数を末尾へ移し129件と make lint 成功（各 exit 0）。

### S-05 の隔離・配布確認と逸脱

- uv run pytest -q tests/cli_runtime/test_issue549_todo.py -k collect_cli は未登録で USAGE_ERROR 1件失敗→成功。uv run pytest -q tests/unit/commands/test_issue765_routes.py tests/unit/infra/test_issue436_docs.py tests/integration/test_cli_docs_vnext.py は列挙差分で3件失敗・31件成功、provider 更新後は未更新の写し1件だけ失敗・33件成功（各 exit 1）。tests/unit/application/test_todo_handoff.py は2件成功、版の4要素24通りと訂正・回収・完了の両順序、変更記録・外部要求を確認。
- T-15 で一時 HOME の人工カタログを使う .workbench の pytest 初回に tests/conftest.py が適用されず、WriteWorld.create の canonical link から実機の launchctl bootstrap が呼ばれた。Bootstrap failed 5 Input/output error、CANONICAL_SCHEDULER_FAILED、exit 6、effect unknown、pytest は1件失敗 exit 1。禁止境界の逸脱として統括に報告（msg_f6392c164147）。統括の読取確認 msg_3a7ebc4d4da6 によれば実機の plist・job の増加なし、後片付け不要。実機照会や再操作は実装担当では行っていない。再発防止として -p tests.conftest で自動 fixture を明示し、periodic_jobs を必須引数にして、launchctl の PATH が guard であり scheduler_for が代役を返すことを WriteWorld 作成前に assert。新しい一時環境で WHEELS=/private/tmp/iss-00782.IUOGeZD7 uv run python -m pytest -p tests.conftest -q .workbench/implement/iss-00782/test_wheels.py は1件成功 exit 0。旧版は旧親を読み、pending・回収後・完了後は list で警告除外、show と update は3で拒否し bytes 不変。候補は旧親の更新と全状態の読取が成功。
- T-16。基点の git archive（初回は存在しない MANIFEST.in を指定したため除外して修正）と候補から uv build --wheel、別々に uv venv と uv pip install --python。いずれも 0.9.17、非 editable。旧 wheel SHA-256 d8db600d17778451c64e5a9138552d1e5fb7470940546e4c0eaf950802eee601、候補 be695aae89d17d9e8eff84c0c4c30c6ca61c32df471b911e3480ed46e6a859b6。外部 console の help・版を確認し、新旧の隔離先に installation init、旧先の installation update --target 絶対パス --backup-dir 新規外部パス --dry-run --json、3件だけの予定を確認して --yes。新規・更新先の3文書が provider に一致、バックアップは基点に一致。
- 同じ候補で /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00782 だけに同手順で適用。dry-run と実行とも exit 0、変更3件のみ、作成・廃止なし、backup_verified と restore_verified とも true。/private/tmp/iss-00782.IUOGeZD7/worktree-backup/static 内を git show HEAD の旧 bytes、更新先を provider と cmp して一致。spec-dock scope check iss-00782 --offline --json は valid=true、errors・warnings 各0、exit 0。基点記録は .workbench/implement/iss-00782/start.md。
- D1 向け更新後 SHA-256 は README.md dc6bef39cc8881a4992c96575cbd9ecd601b531c62146c7184011c5c0c5e6e00、cli-redesign-guide.html 18008f001dcbdd6f4ee82d00ff1eb078c5ccdf3321a2419ed42555afacd6be07、reference_cli.md 3c5c0f29f3c4091b1840aa6059a3108dd71aa7d4cca6584c17967822a6000239。利用手順、skill、最終同期は D1。P2 2件は写しだけの回答がある場合の停止・統合と --record が原文参照であること、実際の反映先との別途照合を公開契約に明記。P3 なし。

### C への引継ぎ

- application.todo_list.todo_revision(store, repository, path, payload) に読取時と同一の snapshot.payload を渡す。show_from_store の revision と同じ。application.todo_commands.save_answer(catalog, repository, todo_id, text, revision, recheck=...) に実カタログ、GithubRepository（不明は None）、親 ID、原文、必須版を渡す。recheck は引数なしで排他内の登録・可視性・実験除外等を再検査し真偽値を返す。成功は OperationResult.data.result に todo、derived、revision、path 等。人工例は tests/unit/application/test_todo_handoff.py と tests/cli_runtime/test_issue549_todo.py。
- 入力不正は TodoError の TODO_INVALID（2）、未発見 TODO_NOT_FOUND は404、TODO_ANSWER_STALE・TODO_ANSWER_STATE・TODO_CONFLICT_COPY・TODO_ID_AMBIGUOUS は409。読取不能・破損、排他等の CanonicalCommandError、結果 partial（6、TODO_WRITE_INCOMPLETE）は503として再送を避ける。効果 succeeded は置換確認済み、unknown は未確認。HTTP・画面・反映の自動検証は A の合格範囲外。

## 統括による変更（2026-12-16、本人の t-5cwq の答え）

本人が t-5cwq で iphone（出先で iPhone でも見えるようにする）を選んだ（CTO の status msg_221a78dec1fd）。スマホの幅の要件の「仮置き・未採用」を「採用」に直し、未決の問い（questions）から外した。要件・受け入れの中身は変えていないので、仕様の審査はやり直していない。plan.cue の mobile の戻し方は記録として残した。

### S-05 の結果

- 555f80f4fed78b85124fe81c3a449df9bda17231。uv run pytest tests/unit/domain tests/unit/application tests/unit/infra tests/cli_runtime -k todo は133件成功、make lint は全項目成功、各 exit 0。
- uv run pytest tests/unit/cue tests/unit/commands tests/cli_runtime tests/unit/infra/test_issue436_docs.py tests/integration/test_cli_docs_vnext.py tests/integration/test_issue748_distribution.py は2799成功・2失敗・7 skip、exit 1。test_issue436_every_command の canonical handler 数を68→69、test_issue440_schema3_stops の該当数を80→81に修正し、失敗2件の個別試験は成功。上記に -rs を付けて再実行し2801成功・7 skip、exit 0。未導入の native fish だけが skip。候補 wheel で Bash・Zsh 実補完、fish 生成スクリプトの todo collect、--expect-revision、done/cancel の --expect-collection を別途確認し成功。ログは .workbench/implement/iss-00782/{extra,extra-green}.log。
- 統括の採用連絡 msg_c94977c097b0 後も scope check iss-00782 --offline --json 成功。390 CSS px は採用済み。実装担当は仕様3件を編集していない。

### 全試験と最終 HEAD

- S-05 後の 555f80f4fed78b85124fe81c3a449df9bda17231 で uv run pytest を指定どおり1回実行。6622成功、1失敗、7 skip、exit 1（3477.34秒、.workbench/implement/iss-00782/full.log）。唯一の失敗は tests/unit/infra/test_issue511_docs_and_templates.py::test_the_readme_command_count_is_the_cli_catalog_leaf_count。静的更新3件以外のリポジトリ直下 README.md のリンク表示に旧件数84が残っていた。公開 leaf の件数照合に直接必要なためこの1行だけを85へ修正。uv run pytest tests/unit/infra/test_issue511_docs_and_templates.py は4件成功、make lint 成功（各 exit 0）。補正コミット 5ef1c8e87ead53c5929e7fc7b7ff6f9052c13def。配布する静的ファイル・実装は補正で変えていない。全試験の同一 HEAD 合格は未確認で、Phase C で必要。
- chemitaro/iss-00782、最終 HEAD 5ef1c8e87ead53c5929e7fc7b7ff6f9052c13def、clean。基点からの変更ファイルは以下。仕様は Git 管理外。公開・マージ・実利用先の更新は実施せず。
    README.md
    spec-dock/docs/README.md
    spec-dock/docs/cli-redesign-guide.html
    spec-dock/docs/reference_cli.md
    src/spec_dock/assets/dashboard/views/todos/logic.js
    src/spec_dock/assets/spec_dock/docs/README.md
    src/spec_dock/assets/spec_dock/docs/cli-redesign-guide.html
    src/spec_dock/assets/spec_dock/docs/reference_cli.md
    src/spec_dock/assets/static-inventory.json
    src/spec_dock/cue/todo/v1/todo.cue
    src/spec_dock/runtime/application/todo_aggregate.py
    src/spec_dock/runtime/application/todo_check.py
    src/spec_dock/runtime/application/todo_commands.py
    src/spec_dock/runtime/application/todo_list.py
    src/spec_dock/runtime/cli/catalog.py
    src/spec_dock/runtime/commands/canonical_dispatch.py
    src/spec_dock/runtime/domain/todo_model.py
    src/spec_dock/runtime/domain/todo_record.py
    src/spec_dock/runtime/infra/todo_store.py
    src/spec_dock/runtime/presentation/todo_document.py
    tests/cli_runtime/test_cli_vnext_contract.py
    tests/cli_runtime/test_help_completion_vnext.py
    tests/cli_runtime/test_issue436_every_command.py
    tests/cli_runtime/test_issue440_g1_contract.py
    tests/cli_runtime/test_issue440_schema3_stops.py
    tests/cli_runtime/test_issue549_todo.py
    tests/cli_runtime/test_issue550_todo_aggregate.py
    tests/integration/test_cli_docs_vnext.py
    tests/integration/test_issue748_distribution.py
    tests/unit/application/test_todo_handoff.py
    tests/unit/commands/test_issue765_routes.py
    tests/unit/cue/test_todo_type_parity.py
    tests/unit/domain/test_todo_record.py
    tests/unit/infra/test_issue436_docs.py
