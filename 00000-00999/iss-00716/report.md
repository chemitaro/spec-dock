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
