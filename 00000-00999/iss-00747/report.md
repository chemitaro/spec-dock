---
種別: レポート（Issue）
ID: "iss-00747"
関連GitHub: ["#747"]
最終更新: "2026-12-15"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

2026-12-15 JST、Phase A。基点 `3a730c5b0099c1a87b8b7158bee7d566bb42222d`、ブランチ `chemitaro/iss-00747`。外部 CLI 0.9.16 の `spec-dock scope check iss-00747 --json` は exit 0、valid、エラー・警告・参照漏れなし。実装・製品試験・導入・リリースは行っていない。

`review-run run --kind spec` 第1回 **合格**。審査記録の基点はこの worktree の `.workbench/spec-review/iss-00747/`。packet は `packet.json`（version 2）。以下は SHA-256。

| 対象 | SHA-256 |
|---|---|
| `packet.json` | `beb2cc049518a0ec7f326c698f448c9c83e9e9c2cabef7f23296874d21e8b811` |
| `discussions/origin.md` | `fd38707f6102f28cb3c09c0d72a06196a7f15f87608947633e90d214e18f605a` |
| `requirement.cue` | `f9ad0740689590d07807890ce7a0be5d3e160819318edc5513010ff6314ce05a` |
| `design.cue` | `3777ad2afad38a358d3753b4304d728f695860138f5220becc2fae4558b59096` |
| `plan.cue` | `a834294d999d072649e2c1a416c56d4ccdda21c48ce99956984b797c53b2bb8c` |
| `explanation.html`（説明用、審査対象外） | `ffbc02dc4a8b8a009563951619824623a61aee9b2170a118573d01d094f20572` |

- 合否担当 anthropic claude-opus-5-5 high は `round-1.json`・`round-1.check.json`、exit 0。P0・P1・P3 各0、P2 3件。
- 追加担当 openai gpt-6.3-astra high は `secondary/round-1.json`・`secondary/round-1.check.json`、exit 0。P0・P1・P3 各0、P2 1件。初回は実行制限で起動失敗（exit 20、審査回数外）、同じ値で再試行。
- 両結果を validate-review.py で再検証し、いずれも valid・pass。合否担当自身は一時ディレクトリ作成制限で文書ハッシュを再計算できなかった。review-run の固定と別に、仕様担当が前後の packet・全4文書の SHA-256 一致、HEAD・ブランチ・clean・worktree digest と Workbench の変更範囲を確認。追加担当も照合。応答記録は `review-response.md`。
- 起点の7件は全て修正対象。保全先は同一 clone の Git common dir 基準の saved_ref で示し、変形する絶対パスは null。観測と保全コピーと復元結果の一致を削除条件とする。未決の問いなし。#717 の三方向比較・還元は含まない。マージまで実験機能を含む版のリリース・この環境への導入は禁止。

### 今回の審査の P2（情報のみ、合格後の仕様変更なし）

1. S-06 の個別コマンドでは test_issue716_experiment_docs.py が選択されず、配布文書の回帰の一部は全 pytest での検出になる。
2. clone の移動・改名で removed の保存先原値が現在の基点と一致しなくなると、台帳を読む全操作が3で止まり得る。移行は対象外。
3. コピー中の元の変更とコピー破損の区別について、元の再照合の判定時点に余地がある。
4. test_issue716_observe.py の test_observe_damage は removing/removed の phase だけを変えるため、D-02 の処置との整合条件が既存 fixture に影響する。

## Phase B 実装記録（S-01〜S-05）

基点 `3a730c5b0099c1a87b8b7158bee7d566bb42222d`、ブランチ `chemitaro/iss-00747`。担当 impl（gpt-6.3-astra medium）。着手前・実装後とも上記 CUE 3点の SHA-256 が合格記録と一致。全て `UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311` で実行。基点の `make lint` と `uv run pytest` は終了値0（5,641件合格、7件スキップ）。

各行は plan.cue の同番号の `uv run pytest -k` と `make lint`（Ruff 検査・整形検査・mypy）を実行。全行で両コマンドの終了値0。試験は `tests/cli_runtime/experiments/test_issue747_*.py` に収録。

| 手順 | コミット | 修正前に確認した現象 | 修正後の指定試験 |
|---|---|---|---|
| S-01 | b2338f61b | locator_recovery が別の実在先を表示。locator_corrupt で矛盾した台帳を受理 | 82件合格。linked worktree 追加後に recovery 4件も合格 |
| S-02 | 671e06137 | diagnostic_read の文字出力に ID・段階なし。旧実験の失敗理由が隠れる | 76件合格 |
| S-03 | 08044b25d | ordering が exp-a-b を exp-a より先に列挙 | 18件合格 |
| S-04 | 2b0c852f6 | link の通常ファイルで diff が5 | 58件合格。lstat 障害注入は試験自身の計測を除いて実施 |
| S-05 | 2e8bf41b8 | snapshot_observe の同長変更で計画が0。snapshot_preserve の古い final で削除呼出に到達。コピー中の元の変更と検証後の保存物消失が I/O 扱い | 211件合格。T-03 の秘匿条件を重ねた例も追加 |

remove --save の原値と公開用の参照を分離し、元と独立コピーの全体、復元した木とコピーの実ファイルを照合。試験は一時 Git・gh 代役を使用。既存 test_observe_damage の removing/removed は処置 clean を明示し、処置欠落は別に拒否を検査。仕様変更・未決の問いなし。S-06、最終品質ゲートと PR は後続担当。

最終 HEAD `2e8bf41b8fd23a30b57ea253bd7b2bd684ecf134` で `uv run pytest` は 5,725件合格、7件スキップ、終了値0。基点と最終のログは当該 worktree の `.workbench/implement/iss-00747/{baseline,final}.log`。

## Phase B 実装記録（S-06）

基点 `2e8bf41b8fd23a30b57ea253bd7b2bd684ecf134`、担当 docs（claude-opus-5-5 medium、plan の値と一致）。着手時に CUE 3点の SHA-256 が合格記録と一致。全て `UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311` で実行。

- 配布元：`src/spec_dock/assets/spec_dock/docs/canonical.md` の「実験のworktree」で、remove の項に `saved_ref`・`disposition`・`null` の読み方、「終わったら」に `--save` の計画→同じ指定に `--yes` の順、処置なしの3、C（`git rev-parse --path-format=absolute --git-common-dir`）の下の保全物と回収、「止まったときの回収」に途中停止の表示と状態、新設「旧表示からの回収」（D-06）を記述。`reference_cli.md` の C79 に表示契約。iss-00717 の範囲には触れていない。
- 目録：両文書の sha256 を実ファイルから更新し、直前の値を `known_old_sha256` に追加（canonical.md `8badb6ed…` → `72acc5db…`、reference_cli.md `ba58a090…` → `5c3f43d6…`）。
- dogfood：統括承認のとおり `spec-dock/docs/` の canonical.md・reference_cli.md だけを配布元と同一にした。ほかの写しの変更なし。
- 試験：`tests/unit/infra/test_issue747_saved_docs.py`（案内の文言、C79、目録と dogfood の一致）、`tests/integration/test_issue747_saved_recovery.py`（T-09）。T-09 は新しい wheel を一時 venv に非 editable で入れ、その console の `installation init` で作った consumer を製品 Git として commit・clone し、テスト用正本と Scope を用意。help の `--save` 例と案内のコマンド、目録ハッシュを照合し、処置なしの3、`--save` 計画、保全先占有の3（ID・stage・saved_ref・recovery 案内、効果なし）、`--save --yes`、C 基点の復元（パッチ再生とコピー、fsck）、旧表示だけの exp-b の台帳原値と保全物の照合を通す。製品・正本・remote の不変と gh 呼出ゼロを確認。
- 初回の全 pytest で既存 test_issue716_experiment_docs.py が `` `--save --yes` `` の文言の欠落で1件失敗（P2-1 のとおり個別コマンドでは選ばれない）。既存の検査は弱めず、案内に同じ文言を戻して再実行。
- Red：変更前の文書・目録に戻すと新規4件が失敗。Green：新規4件合格。`pytest -k 'issue747 or issue436 or issue551 or provider_distribution'` 128件合格・終了値0、`make lint` 終了値0。
- 再実行（修正後の同じ作業ツリー）：指定 pytest 128件合格・終了値0、`make lint` 終了値0、全 pytest 5,729件合格・7件スキップ・終了値0。ログは `.workbench/implement/iss-00747/s06-{targeted,lint,full}.log`。
- 観察：試験作成中、保全先の親を 0755 で作ると `Experiment integrity check failed`（3）になった。private_dir の権限検査による意図どおりの拒否で、製品の不具合ではない（試験は 0700 で作成）。単発で1回、fixture の `scope show` が失敗したが再現せず（10回以上連続合格）、理由未特定。
- コミット `d490d85f8`（親 `2e8bf41b8`）。仕様変更・未決の問いなし。最終品質ゲートと PR は後続担当。
