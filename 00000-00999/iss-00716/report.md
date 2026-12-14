---
種別: レポート（Issue）
ID: "iss-00716"
関連GitHub: ["#716"]
最終更新: "2026-12-14"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

## レビュー記録

2026-12-14 JST、Phase A の spec-review（strict）は第1回で合格。基点は `cab7e8e1b00c8a22725ec648a43dccecc97f5b07`（0.9.16）。`spec-dock scope check iss-716 --offline` は仕様のエラー・警告とも0件（構造は保存済みの観測）。実装と実機試験は未実施。

- 作業場所 `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00716-specify/.workbench/spec-review/iss-00716/`
- `packet.json` SHA-256 `6ee26c57ce13e1403d4e93a45ca808b26f67b567c7a4edbedf40ef696bea72bd`。下記は packet_version 2 の documents 全件。正本は SpecDock の自動保存に任せる。
- 主 anthropic `claude-opus-5-5` high、`round-1.json`・`round-1.check.json`、exit 0、P0/P1 なし、P2 3件、P3 1件。
- 追加 openai `gpt-6.3-astra` high、`secondary/round-1.json`・`secondary/round-1.check.json`、exit 0、P0/P1 なし、P2 1件、P3 なし。起動失敗後、同じ値で再実行。両者とも課金経路は config.toml に委任。再検証でも両者 valid、基点・作業ツリーの digest と全 pin は不変。

| 役割 | ファイル | SHA-256 |
| --- | --- | --- |
| decision | `/Volumes/990p2t/workspace/company-os/content/governance/decisions/20261212-adaptive-sdd-pstack-initial-decisions.md` | `b6f1caee456bfcf86b784524f73f91b7181bdbe169addf86bf98f8aef69a6783` |
| decision | `/Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical/00000-00999/iss-00718/report.md` | `726711ae32b6d7f098fd10ef8c153de71c30028eda1ab06e8af8476fd0b4f6ab` |
| decision | `/Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical/00000-00999/iss-00719/report.md` | `686a2fa131833d5b90ca46ae1d64b6ccf3e22decfb4fd5c62f8871abe879647a` |
| requirement | `/Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical/00000-00999/iss-00716/requirement.cue` | `36032e90ab1fbc421f634762271cb3924dd6bf383267d34fb7271606aefcf4ac` |
| design | `/Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical/00000-00999/iss-00716/design.cue` | `ce10395847d42a9bc2206db89d9de0503ae6de375f5b7adc44f3aeae99b05969` |
| plan | `/Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical/00000-00999/iss-00716/plan.cue` | `8f7acc589a70361720f0bfbebf65f88427fe682c1a8df89f8066e7cd467d1e11` |

### 合否に影響しない指摘

- 主 P2 は sidecar の Git 設定の信頼境界、祖先の編集を状態表示・差分・削除でどう扱うか、配布skillの正本自動保存の説明と sidecar の手動commitとの区別。
- 追加 P2 は親なしの解釈。現行の構造判定では親なしで終われるのは Initiative のみで、Issue・Epic は PARENT_MISSING。
- 主 P3 は D-03 の表記。`spec-dock/canonical` はブランチ名で、実パスは `spec-dock/.canonical`。

指摘は記録のみ。実機での新しい配置の編集・commit と定期同期の隔離は T-12・T-13 で確かめる。

### 2026-12-14 JST　D-01 の結果契約の再レビュー（Phase A、strict）

統括の決定に従い、F-01・F-02、D-01、S-03・S-06、T-05・T-06・T-10 と検証手順を更新した。実験処理の失敗時は適用済みまたは成否不明の効果があれば `partial/6`、なければ原因に応じて `failed/3・4・5` とし、いずれも原因コードを保つ。予約後の Git 障害、最初の書込が不確実な場合、保全後の再編集、削除中・削除後の障害を区別した。実装・テストコードの変更なし。

- 上記作業場所の新しい `packet.json` の SHA-256 は `a5863a1cbe1f061c27da7b22c0b49de8b4cb96d4a93c4718bbcaa45962696748`。前回分は `packet-round-1.json`。基点と decision 3件は第1回と同じ。
- `spec-dock scope check iss-00716 --offline` は valid、仕様のエラー・警告・指摘は0件。構造は保存済みの観測を使用したため GITHUB_SNAPSHOT_STALE が付いた。
- 両者とも `review-run run --kind spec --resume` で同じ6文書を確認。課金経路は config.toml に委任。再検証も両者 valid、exit 0、P0/P1 なし。作業ツリーの digest と全 pin は不変。
- 主 anthropic `claude-opus-5-5` high は前回の会話が見つからず、review-run が同じ設定の新規セッションに自動で切り替えて合格（`round-2.json`・`round-2.check.json`、resumed=false）。P2 1件は StartLock との排他の共有、P3 1件は D-03 の正本パス表記。
- 追加 openai `gpt-6.3-astra` high は前回の会話を再開して合格（`secondary/round-2.json`・`secondary/round-2.check.json`、resumed=true）。P2 1件は親なしの解釈、P3 なし。P2・P3 は記録のみ。

| ファイル | SHA-256 |
| --- | --- |
| `requirement.cue` | `0c9f4c6e09f13469da90198da205907640d46b6f262fcb09822fb0bee1f01463` |
| `design.cue` | `4de8cbcc451c0b8caa64d40c894727834e4d51e65d413b390b692512ab851deb` |
| `plan.cue` | `fa93a870b67c865a47b53389aa9248b4271784fa030ea3937973e0ad17afe90c` |

## Phase B 実装記録

Python 3.11.10（UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311）。基点 cab7e8e1b で make lint 成功、uv run pytest は 4951 passed・7 skipped（.workbench/implement/iss-00716/start.md、pytest.log）。第2回の3件の SHA-256 一致を確認。CUE の status は固定し、本欄で進捗を記録する。

- S-01 done b5e516704。T-01 は dispatch 未登録、重複・排他・期待値と help の9件、確認処理の代役に到達しない失敗から、uv run pytest -k 'issue716 and admission' 23 passed。基点検査中の初回試行は .workbench の候補で行い、実パスでも確認。CLI の契約・help・436・440・715の関連6ファイルは133 passed・7 skipped・1 failed（schema 3 の件数）、68→73に更新後 test_issue440_schema3_stops.py は16 passed。make lint は import 順を修正後成功。操作本体は後続手順。配布資料の全コマンド表は S-08 担当へ。
- S-02 done 50b328001。T-02・03 は作成計画の拒否、リンク省略漏れ、危険な配置・追跡制御先・名前衝突・非整数版の受理を再現後、uv run pytest -k 'issue716 and source' は8 passed。構造の異常、正本前進、異なる千番帯、外部処理を要する構成も検査。make lint は dict リテラル化後成功。
- S-03 done 28a032809。T-04・05 は作成拒否、予約後の失敗が failed/5 になる問題、未展開の予約先を再利用できる問題を再現して修正。uv run pytest -k 'issue716 and create' は12 passed、make lint 成功。別プロセスでの同一ID・同一パス競合、2件の独立性、予約の成否不明単独と各段階の部分失敗を確認。
- S-04 done e44e99f58。T-06・07 は一覧・詳細の拒否、version=true の受理を再現し修正。uv run pytest -k 'issue716 and observe or issue715' は50 passed、make lint 成功。実験内と通常側からの拒否、別checkoutの開始・同期、読取前後のファイル比較を実施。git-autocommit の件名のみ英語、本文は日本語。履歴は書き換えていない。
- S-05 done c191fb7db。T-08 は diff の未実装による拒否を再現。uv run pytest -k 'issue716 and diff' は7 passed、make lint 成功。独立した復元器、バイナリ、改行名、相殺、祖先編集、競合や特殊ファイル拒否と読取前後のハッシュ・mtimeを照合。
- S-06 done 8574a2fb9。T-09〜11 は削除・保全の未実装、保全後の patch.json 差替えで削除される問題を再現。保全先も再照合し、uv run pytest -k 'issue716 and remove' は30 passed、make lint 成功。git clean -nd で .agent は候補外、-nffdx で候補。削除後に初期木＋patch と独立コピー、commit・index・無視メモを照合。
- S-07 done 9ff6a7cb1（T-12 と下記の統括による T-13 で完了）。uv run pytest -k 'issue716 and isolation' は1 passed、make lint 成功、uv run pytest -q -k issue716 は96 passed。T-12 は既存実ランナーの直接検証で初回から成功。隔離した HOME・XDG・state root、ローカル bare origin に対する --registered --loop の result=ok と pushed=True、正本の目印だけの反映、両 sidecar の HEAD・index・作業ファイル・状態、登録先の不変、SIGTERM 後の終了値0を確認。
- T-13 初回（実装担当）は実機の確認前に停止。Codex CLI 0.177.3、隔離した HOME・CODEX_HOME、資格情報なし、使い捨て clone の exp-a を cwd に codex sandbox -P :workspace -C W を実行。sandbox-exec: sandbox_apply: Operation not permitted（exit 71）。Base 2040b3d94804fd01e884b98ebc19dc2642db822a、S の HEAD dda7eeac8fdd03e63734c5dbf528cd0995f9596d、別実験 256aa0a241a2a7b31d3b74d2beccb75e0f3dea31 は不変、show のフラグは全て偽、diff は空。内側のコマンドは起動しておらず、編集・commit・書込禁止の成立は未確認。権限追加なし。実効権限不明のため本稼働不可。統括へ返却。再現手順は作業ツリーの .workbench/implement/iss-00716/t13.py と t13.log。

- T-13 再試行（実行者は統括）合格。実装担当の入れ子の seatbelt が sandbox_apply で拒否されたため、統括が HEAD `9ff6a7cb10c91883c6d6d50836097c3ecb3169b2` で外側から `PYTHONPATH="$PWD" UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest -p tests.conftest -q -s .workbench/implement/iss-00716/t13.py` を実行し、1 passed（2.53秒）。証跡 `.workbench/implement/iss-00716/t13-coordinator.log` の SHA-256 は `aa5be983e115212a37b5899c2506c74bc05e6bd6d661b87c1bb1b40016b74773`。
  - codex-cli 0.177.3、profile `:workspace`、cwd は使い捨て clone の exp-a。HOME・CODEX_HOME を隔離し、資格情報を渡さず gh は代役に限定。実験側の権限追加・承認要求なしで書込、git add、commit が成功（returncode 0）。S の HEAD は `7c3e681f945a2a3dbb6861fd7cf0e2cc61995c83` から `ff0ec6303e6778ac010268027b860ecd17b10388` に変化。通常側の show は committed のみ true、diff は `00000-00999/iss-00003/requirement.md` への put 1件（100644）。
  - 正本の forbidden、exp-b の forbidden、gh 代役の fake-api/changed は全て Operation not permitted で作成されず、正本の HEAD `e994b6d232ab87d87f90ff6cc475429983f4ee3d` と exp-b の HEAD `7c3e681f945a2a3dbb6861fd7cf0e2cc61995c83` は不変。観測範囲はこの隔離環境に限る。実運用で昇格可能・他領域書込可能・実効権限不明なら本稼働不可。最終候補での再確認は統括が担当する。
- S-08 done c7d9ee624。D-07 の案内を配布元 `docs/canonical.md` の「実験のworktree」に入れた（5つのコマンド、始める前、実験の担当がしないこと・権限の限界、終わったら、消える条件、止まったときの回収）。「印を書くコマンドは、まだありません」を `experiment create` が書く旨に改めた。`reference_cli.md` に C72〜C76 と実験のエラー、`cli-redesign-guide.html` に同じ5行、公開の数を 71→76（ルートの README.md、docs/README.md、HTML の4か所）。help は `experiment create` の Preconditions に開始条件（統括、Codex workspace-write、実効の権限の確認、Claude Code・Antigravity 不可）、実験の Does not に担当の起動・権限の強制をしないことと `git clean -ffdx` 等での消失と `remove --save` を加えた。`static-inventory.json` の4件の sha256 を更新し、0.9.16 の値を known_old_sha256 に足した。
  - 先に tests/unit/infra/test_issue716_experiment_docs.py（6件）が失敗することを確かめてから実装。test_cli_docs_vnext.py・test_issue436_docs.py の 71 を 76 に更新。
  - `UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest -k 'issue716 or provider_distribution or issue715'` は 140 passed（4920 deselected）。`uv run pytest tests/unit/infra tests/integration/test_cli_docs_vnext.py tests/cli_runtime/test_help_completion_vnext.py tests/cli_runtime/test_issue436_every_command.py` は 934 passed・7 skipped。`make lint`（ruff check・format・mypy）成功。
  - dogfood：既存の一致の検査（test_issue551_todo_rules.py、test_issue436_docs.py 等）のため、`spec-dock/docs/` の README.md・reference_cli.md・cli-redesign-guide.html・canonical.md の4件だけを配布元と同じにした（統括の承認、iss-00735 と同じ扱い）。ほかの `spec-dock/` は変えていない。`spec-dock/system/spec-dock-version` は 0.9.16 のまま。dogfood の導入（installation update）は行っていない。
- T-14 合格。worktree の外の `/private/tmp/iss-00716-t14.366c96/` に `uv build --wheel` の `spec_dock-0.9.16-py3-none-any.whl`（SHA-256 `dedc4b45c5696909e19f51a131b10cd691d0216500aa2c40fe9b620d5d12ec0b`）を作り、Python 3.11 の新しい venv に非 editable で導入（読込先は venv の site-packages）。`uv tool`、本物の canonical、GitHub、launchd には触れていない（HOME・XDG・state を一時に隔離、gh は代役、launchctl は試験の stand-in）。
  - 手順 `.workbench/implement/iss-00716/t14.py`（SHA-256 `1ac8ef1cb98fbfe11662797ef92f6fd6d4e5b0db7a687573f8cd4468645880c6`）、観測 `t14-observations.log`（`6e1f9f41898f616d0b4a408522acbde4aa21f6be8958fb60a1aca190e0411a73`）、1 passed。
  - 外部 CLI の `installation init` で作った新しい consumer の `spec-dock/docs/` の4件が、導入したパッケージの目録の sha256 と一致。canonical.md に開始条件・誤復旧の防止・消える条件・権限の限界・回収手順、reference_cli.md に「公開76 leaf」と C76、5つの help に Recovery と `git clean -ffdx` を確認。
  - 一巡（実験の操作はすべて外部 CLI）：create の計画（planned、W 未作成）、exp-a・exp-b の作成（ready、sidecar の remote なし）、exp-a だけを commit・未ステージ・新規で編集、list（2件）、show（committed・unstaged・untracked が true）、diff（put 3件、初期の木に当てて最終と一致）、exp-b の diff は空。拒否は処置なしの remove が EXPERIMENT_BLOCKED（3、effects 空）、実験内の `experiment list`・`canonical link` が CANONICAL_EXPERIMENT_CHECKOUT（3）、未知IDが EXPERIMENT_NOT_FOUND（4）。remove の計画の後 `--save --yes` で W が消え、`.git/spec-dock-experiments/v1/saved/exp-a/` の patch.json から初期の木に復元した内容と独立コピーが最終と一致、`git fsck --full` 成功、list は exp-b だけ。正本の HEAD・状態、main の HEAD・ブランチ、exp-b の HEAD・状態、GitHub の代役への呼び出し回数（4）は不変。
  - 途中の試行で一度、世界の用意（試験の補助のその場の `scope show`）が exit 5 を返した。次の実行では再現せず、外部 CLI の操作ではない。記録のみ。

### 2026-12-14　T-13 の最終 SHA での再確認（統括）

- 実行者は統括。入れ子の Codex sandbox では `sandbox_apply: Operation not permitted`（exit 71）になるため、worktree `iss-00716` の外側のシェルから実行した。
- 対象 HEAD `c7d9ee624e2809698199cec5640673c730e5a5de`（clean）。試験 `.workbench/implement/iss-00716/t13.py`（SHA-256 `c92fad6435408b10e750efa88f7d0a01e1f8e2d841b45105888bcbfbccb3f03c`、9ff6a7cb1 から不変）。
- コマンド：`PYTHONPATH="$PWD" UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest -p tests.conftest -q -s .workbench/implement/iss-00716/t13.py`
- 結果：1 passed（4.04秒）。codex-cli 0.177.3、profile `:workspace`、returncode 0。実験の仕様への書込とコミットは成功（before `f0401e93` → after `e5dba82b`、show の `changes.committed` が true、diff は `00000-00999/iss-00003/requirement.md` の put 1件）。canonical・別の実験 exp-b・gh の代役への書込はいずれも Operation not permitted で、canonical の HEAD（base `9a073daf`）と exp-b の HEAD（`7cdc8ef5`）は不変。
- 証跡：`.workbench/implement/iss-00716/t13-coordinator-c7d9ee624.log`（worktree 内、Git 管理外）。

## 2026-12-14　差分の秘匿に関する統括判断

統括の決定（msg_eb88b9bb5818）。通常の秘匿で複数の相対名が同じ値に変わると、初期木に適用しても原値に戻らない。D-01 の不整合と R-04・D-05 の復元契約に従い、共通の秘匿は維持する。experiment diff のパスまたは内容が秘匿で変わる場合は EXPERIMENT_BLOCKED（3、effects 空）とし、理由と非公開の remove --save による原値の回収方法を返す。仕様改訂なし。

## 2026-12-14　Phase C 第1回の是正と T-14 再確認

候補 9feef48dfeecbdd158c0c1a20bd5a028de89798c。追加担当の P1 11件と ChatGPT の参考 P1 2件を採用し、修正・試験した。詳細は .workbench/final-quality-gate/iss-00716/review-response.md。Python 3.11 で make lint 成功、uv run pytest -q -k 'issue716 or issue715' は150件成功。最終ゲート再審査前。

従来の T-14 は導入先 fresh と操作対象 world.main が別だったため、先の記録の「新規 consumer での一巡」はこの結果で更新する。.workbench/final-quality-gate/iss-00716/t14.py（SHA-256 7e1885a701ac7ca4394109c6b430e68c3e9347e0c771140336e7eac9645114e7）では新しい wheel を一時環境に非 editable で導入し、installation init した fresh をそのまま commit して実験の操作対象とし、main == fresh を検査した。2件の作成、一方の編集、一覧・詳細、比較、拒否、保全削除、復元、他方と正本の不変を確認。候補 SHA で1 passed（10.29秒）。同ディレクトリの attempts/01/final-009.log、t14-observations.log 末尾に記録。

### 2026-12-14　T-13 の再確認（統括、最終品質ゲートの是正後）

- 対象 HEAD `9feef48dfeecbdd158c0c1a20bd5a028de89798c`（clean、作成・隔離の経路を含む是正の後）。実行者・方法・コマンドは前項と同じ（入れ子の sandbox の外側）。t13.py の SHA-256 は `c92fad64…`で不変。
- 結果：1 passed（3.39秒）。実験の仕様への書込とコミットは成功（before `9814b413` → after `ed9383ed`、`changes.committed` true、diff は `requirement.md` の put 1件）。canonical・exp-b・gh の代役への書込はいずれも Operation not permitted（3件）で、canonical の HEAD（base `faae6df7`）と exp-b の HEAD（`d91a313b`）は不変。
- 証跡：`.workbench/implement/iss-00716/t13-coordinator-9feef48df.log`。

## 2026-12-14　回復審査の統括決定（msg_fbce8187f9ea）

共通秘匿で別の実験を指す表示を防ぐ。変形する物理パスは作成予約前に EXPERIMENT_BLOCKED（3、effects 空）で拒否する。既存分は編集不可とし、誤ったパスを出さず ID と台帳原値の照合を案内し、原値を厳密に確認した remove --save は維持する。同一デバイスでも外部領域の削除を防ぐため観測前と削除前にマウントを調べ、不明時は削除しない。外部フィルタの起動を防ぐため worktree 固有を含む実効設定を予約前・展開直前に検査する。製品履歴の消失を防ぐため ORIG_HEAD と reflog に永続参照から到達不能な履歴が残る場合は全処置を拒否し、通常の作成履歴は許す。仕様改訂なし、同じキャンペーンで回復審査は1回のみ。

### 2026-12-14　T-13 の再確認（統括、回復の候補）

- 対象 HEAD `7f2de5437ec523c17795b342d69049be0b122811`（clean、FQG-014・B1〜B3 の修正後）。実行者・方法・コマンドは前項と同じ。t13.py の SHA-256 は `c92fad64…`で不変。
- 結果：1 passed（5.80秒）。実験の仕様への書込とコミットは成功（before `2de90973` → after `2daa7fcb`、`changes.committed` true）。canonical・exp-b・gh の代役への書込は3件とも Operation not permitted で、canonical の HEAD（base `275a4e04`）と exp-b の HEAD は不変。
- 証跡：`.workbench/implement/iss-00716/t13-coordinator-7f2de5437.log`。

### 2026-12-14　T-13 の再確認（統括、main 取り込み後の回復の候補）

- 対象 HEAD `e70ceb56ec60450b0d83dfbe1d843d7db09d2b90`（clean、main `442f9dfba` を merge で取り込み済み）。実行者・方法・コマンドは前項と同じ。t13.py の SHA-256 は `c92fad64…`で不変。
- 結果：1 passed（3.48秒）。実験の仕様への書込とコミットは成功（before `8d2c1f09` → after `17b3d305`、`changes.committed` true）。canonical・exp-b・gh の代役への書込は3件とも Operation not permitted で、canonical の HEAD（base `0a48acaf`）と exp-b の HEAD（`e54223ae`）は不変。
- 証跡：`.workbench/implement/iss-00716/t13-coordinator-e70ceb56e.log`。
