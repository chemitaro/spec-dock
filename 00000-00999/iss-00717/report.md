---
種別: レポート（Issue）
ID: "iss-00717"
関連GitHub: ["#717"]
最終更新: "2026-12-15"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

Phase A 完了。統括回答 msg_7b6486a0bc2d に従い、読取専用の `experiment compare` と通常側の明示採用 `experiment adopt` を仕様化した。対象 Issue の既存 CUE 3文書だけを選択置換する。両側の別変更は停止し、全候補の独立審査に加え、受け入れ条件の変更には元の結果と変更理由の全件照合を求める。再照合、`catalog_changes`、同期と保存版の確認を順に行い、成否不明を含む部分失敗は exit 6 とする。

分割提案・未決の問いなし。保全先の表現は iss-00747、依頼書・試行の管理は iss-00748 に残す。実装、製品のテスト、Git 操作による仕様保存、GitHub の変更、work finish は行っていない。

## Verification

`spec-dock scope check iss-00717 --offline --json` は両回とも exit 0、checked/valid、CUE v0.17.1、エラー・対応漏れなし。オフラインの GITHUB_SNAPSHOT_STALE と EXPLANATION_SKELETON の警告あり。自動承認レビューが説明資料を含む書込を範囲外として拒否したため、説明資料は雛形のまま。正本の設定は変えず、対象3文書と本報告のみ承認付きで更新した。

## レビュー記録

2026-12-15 JST。基点 `3a730c5b0099c1a87b8b7158bee7d566bb42222d`、ブランチ `chemitaro/iss-00717`。証跡はこの worktree の `.workbench/spec-review/iss-00717/`。同一 packet で `review-run run --kind spec` を並行実行し、第2回は両者とも --resume。両回とも validate-review.py の再検証と保存済み check が一致し、作業ツリーは clean、審査中の固定値の変更なし。

- 第1回の主は合格、追加は exit 10。追加 P1 の配布元と dogfood の一致検査との矛盾を既存試験に照合し、D-08・互換性・S-05・T-13 を是正した。詳細は `review-response.md` と両レーンの `round-1.json`。
- 第2回の主 anthropic claude-opus-5-5 high は `round-2.json`、`round-2.check.json`、exit 0、P0/P1 なし、P2 2件、P3 3件。
- 第2回の追加 openai gpt-6.3-astra high は `secondary/round-2.json`、`secondary/round-2.check.json`、exit 0、P0/P1 なし、P2 2件、P3 なし。両者とも既定の経路切替で subscription を利用し、前回の P1 解消を確認した。

合格した packet_version 2 のファイルと documents 全件の SHA-256 は以下のとおり。

| ファイル | SHA-256 |
|---|---|
| packet.json | `1cd233872374d2d8f5383595af9db7a69101f31684fbc841401227d9c7a27e2f` |
| requirement.cue | `7d537a9ea8f75e9315f4be76affa27fc3704a621902ae0867d7331202279a38f` |
| design.cue | `fbe86b7189b8ffc57217de3b7f3e74e04801eab589dc804cfc684533f2b50c36` |
| plan.cue | `80be0bd77702aa3ff22894273bf0b3ec317a311b8260e442edefe50259c65bcb` |

## Residual Risks / Follow-ups

非阻害の指摘は記録のみ。主 P2 は無関係な保存による審査の失効と Base・Current の評価失敗時の扱い。主 P3 は JSON の omitted・review_state、eligible の文言、S-01 と T-03 の順序。追加 P2 は全コマンド一覧・回帰試験の更新範囲と、S-01 に後続の CLI 出力検査が含まれる点。実装は Phase B に引き継ぐ。

## iss-00717 Phase B 実装記録

ブランチは chemitaro/iss-00717。基点 3a730c5b0099c1a87b8b7158bee7d566bb42222d で report.md の strict 合格と CUE 3件の SHA-256、直接選択と親列をオフラインで照合。実装の指定は gpt-6.3-astra medium。証跡はこの worktree の .workbench/implement/iss-00717/。同期操作は行わない。

Python 3.11.10、CUE v0.17.1。以下の uv と make は UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 を指定した。基点の make lint 成功。基点で開始した全件は 5641 passed, 7 skipped、exit 0。基点で開始した uv run pytest は baseline.log に記録。基点試験の実行中に実装を進めたので、実行時にファイルを再読する試験の結果を基点の既存障害の証拠には使わない。

### S-01 174f639815b5c706cabf54940c38dd23f7c8ce9f

分類、実 Git の照合は未実装で Red、文書位置のディレクトリを受理する反例でも Red。修正後 uv run pytest -k 'issue717 and compare' は4件合格、make lint 成功。分類は欠落を含む125通り。diff の独立復元と同一 Base の2実験、正本の前進、隠れた編集を確認した。CLI の秘匿は S-02 で実施。

### S-02 4f9e4b7d58721140c5a7542df10c4d3a413db039

compare の未登録による exit 2、計画の未実装による exit 3 を確認。uv run pytest -k 'issue717 and plan' は5件合格、make lint 成功。dry-run は共通処理が can_apply と blockers を追加する。既存 CLI 契約・help・全操作・schema 3 の4ファイルで111件合格、7件 skip、件数の2件失敗。全件集合の照合を残し件数を65、77に合わせ、失敗2件を再実行して合格。

### S-03 f7515c76d91d121580d1a5b9fc6571f1b40f434c

未実装、権限変更前の識別情報の利用、ステージング中の HEAD 更新を見逃す反例で Red。権限の保持と再照合を修正。uv run pytest -k 'issue717 and publish' は10件合格、make lint 成功。選択1〜3件、途中の変更・置換失敗・記録失敗・二重障害、後片付けと changeset の実体を確認。

### S-04 92323c29301c4dc1251ab63c8ba7433ffcb9d248

未公開の実行が3で停止し、保存版不一致を unknown と誤表示する反例、無視対象の .workbench/notes.md を入力扱いする反例で Red。実ランナーは一時 HOME の Git 設定でテストの URL をローカル bare remote に限定し、gh 代役を使う。通常の保存と別 clone の競合、再採用拒否を確認した。仮想時計と状態の注入で時間切れ、保留・停止、読取不能、古い周期、別の変更記録、未 push を確認。

uv run pytest -k 'issue717 or issue716 or issue715 or issue430 or issue432 or issue473' の初回は428件合格、1件失敗（s04.log）。旧全操作 fixture が --decision に相対名を与えていた。絶対名に修正し拒否理由と終了値は維持。対象1件と make lint は合格。再実行は s04-recheck.log。全件の uv run pytest は full.log で、上記 fixture 修正前に収集済み。

S-05 では tests/unit/infra/test_issue436_docs.py と tests/integration/test_cli_docs_vnext.py の全件照合に合わせて reference_cli.md、README.md、cli-redesign-guide.html の81操作対応も必要。テストや文書の除外は行っていない。

修正後の S-04 指定回帰は 429 passed, 5250 deselected、exit 0。全手順で make lint（ruff check、ruff format --check、mypy）exit 0。全件 uv run pytest は 5668 passed, 7 skipped, 4 failed、exit 1。全件実行の収集後に修正した test_issue715_experiment_writes.py の1件は指定回帰で解消を確認。残り3件は S-05 の配布文書・件数で、test_cli_docs_vnext.py、test_issue436_docs.py、test_issue511_docs_and_templates.py。リポジトリ直下の README.md にも全79コマンドの記載があり、81件への追随が必要。全件試験の再実行は後続の文書対応後に行う。

### S-04 区切りのレビュー

基点から 92323c29301c4dc1251ab63c8ba7433ffcb9d248 まで、clean、axis both。review-run run --kind code --provider anthropic --model claude-opus-5-5 --effort high、既定の subscription 切替で exit 0。証跡は .workbench/code-review/iss-00717/ の packet.json、round-1.json、round-1.check.json。validate-review.py 再照合も pass、P0/P1 なし。レビュアーはシェルが起動せず git diff の取得・テスト実行を行えず、対象ソース・試験と D-01〜07 を読んで判定。P2 は OS の不要ファイルで比較・事後照合が停止する点と審査時点での実測記録未反映、P3 は既存診断の復旧案内の汎用化。CUE の状態欄は依頼の固定範囲のため変更していない。既存 remove・list、配布文書、実環境の設定・同期は変更していない。
