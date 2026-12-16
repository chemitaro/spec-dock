---
種別: レポート（Issue）
ID: "iss-00791"
関連GitHub: ["#791"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Phase A の結果

2026-12-16 に仕様を作成し、scope check は終了0、エラー・警告・指摘なし。仕様審査は第1回で合格。実装、実機操作、版更新なし。Git は chemitaro/iss-00791、6b8c9b46be4fe8dc368d1b5c300b8dfced3d6440、clean、基点からの差分なし。

## 統括の判断

Orca msg_f25948c8cc8a の Q1・Q3 により、正規の HOME と plist で既定 root または同じジョブに記録済みの同じ独自 root を許す。新規の独自 root は変更前に拒否する。試験の保証外は要件に記載。
Q2 で統括が本件の続行を決定。epic-00763/discussions/origin.md と owner-decision-01.md Q3 の凍結決定は generic-mona が対象で、統括によれば chemitaro/spec-dock への凍結決定はない。2026-12-14 に本人が本リポジトリの開発・マージを統括に委任（iss-00757/plan.cue の merge_permission）。freeze-ledger.json は配布時に所管 GM・PM が作るもので本件の範囲外。台帳の確認済みという意味ではない。

## レビュー記録

review-run 0.4.2、spec、基点は上記 HEAD。証跡の基準ディレクトリは `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00791/.workbench/spec-review/iss-00791`。2担当の結果と check、meta、latest を照合し validate-review.py でも再検証した。

- 主審 anthropic claude-opus-5-5 high は round-1.json、終了0、P0/P1 各0、P2 2、P3 1。注入 runner の扱い、別 root 拒否との優先順、子の環境から除く pytest 変数に注意。
- 追加 openai gpt-6.3-astra high は secondary/round-1.json、終了0、P0/P1 各0、P2 2、P3 0。親 pytest の印による T-02 の検証の混同、事前検査後に拒否へ変わる例の不足を指摘。いずれも情報として記録。
- 追加 google neon は未取得。現行 §1 に従い共通 FIFO を使用。browser status と doctor --kind task は成功したが、--preview が worktree_changed（終了20、validated=false）で停止。作業ツリーは clean、3文書の SHA-256 一致。canonical_head と git_blob を含む照合が成立せず、承認・送信なし。予約取消と gate の cancelled を確認。実同期には触れず、保存・共有は未確認。全担当の審査対象は CUE 3文書。explanation.html、report.md、discussions は Gemini の許可対象外で審査入力に含めていない。
- 対応記録は review-response.md。未決の問いなし。

### SHA-256

- `packet.json`  `4decb65625288d6a3f913be289ecb9688678f8b8492b77013ce9204088dd2505`
- `gemini-packet.json`  `010b9dbf267541be02fbdf480dd55ce5514fbe8d48cbc8e2485aed4fbf7b5020`
- `requirement.cue`  `58ad10e0c3cdc2b5c5e804b469ed55c8db9177287368acbe3c1975fffb3dfdef`
- `design.cue`  `350526a38f93c5b6d8089ab91e7e8964686d5369aa9d3bae7cea6c53b0347b49`
- `plan.cue`  `590b3da8324a1835e580e82bdb2b921e0fcd387bc5e52545d67f552cc8e5d6c8`
- `explanation.html`  `b5c554f7bc593d0ee13e57eebda227d5f7ce6c3b0ed4ddee2e1dacbf28ed7e00`

## Phase B 実装 S-01（2026-12-16）

chemitaro/iss-00791 の基点は Phase A と同じ。着手前と完了時に CUE 3点の SHA-256 が上記記録と一致した。impl は gpt-6.3-astra medium。コミット `c30a14fc6636a84dfa3e9f6c568aa8a9b9c07909`（chemitaro）、親は `6b8c9b46be4fe8dc368d1b5c300b8dfced3d6440`、作業ツリー clean。

直下の conftest.py は統括回答 msg_7ba55df00512 に基づく防護設定。読込時から終了処理まで3コマンドを差し替える。実 runner は pytest の印でも止め、明示注入の記録 runner は pytest 下で既存の隔離先を使える。手動の launchd 操作は本人 HOME、plist、既定または同じジョブに記録済みの root を計画時・操作時に検査する。既存の別登録の拒否を先に保った。事前検査後の拒否は既存の partial 契約に従う。help、ガイド、inventory と旧版ハッシュを更新した。

### 試験と結果

`UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311`。外側の記録用代替3点を PATH 先頭で確認。実サービス操作、実カタログの同期、外部導入更新は行っていない。ログは作業ツリーの `.workbench/implement/iss-00791/`。

- `uv run pytest tests -k 'scheduler or service_manager or launchd or issue791 or canonical_link or dashboard_service'` は基点121件、実装後138件、各終了0（base.log、focused.log）。全件は依頼どおり最後の1回だけ。
- T-01 の `uv run pytest tests/test_issue791_guard.py -q` は修正前に外側の記録へ到達して3失敗・通常例1合格、修正後4合格。T-02 の同ファイル `-k without -q` は修正前に収集中の plist 作成を検出、修正後1合格。親の試験印を継承させず、子 pytest が渡す印を調べた。
- T-03 の `uv run pytest tests/test_issue791_launchd.py -k home -q` は2失敗（予行の拒否なし、非 editable wheel が終了6）。修正後、同ファイル `-q -x` は6合格。初期のこの試験では Git の一時クローンを pytest の tmp_path に作った。試験ファイルは常に tests/ 内。以後は一時クローンも tests/ 内の fixture に統一した。
- T-04、T-05 は維持する正常系。上記ファイル `-k 'registered or no_schedule' -q -x` は初回から3合格。別名、更新順、同一内容、別 root、停止拒否、即時依頼、後続リンク、直接同期を確認。追加の `-k 'start or direct or again' -q` は2合格、リンクのない checkout で active show が終了3となり1失敗。直接選択の保存先を WorkTargetStore で検査して解消。実行時の拒否と既存の bootstrap 失敗の partial を確認。
- `uv run pytest tests/test_issue791_guard.py tests/test_issue791_launchd.py tests/integration/test_issue413_assets.py -q` は隔離した新規導入を含め93合格、終了0（step.log）。`uv run mypy src/spec_dock tests conftest.py`、`make lint`、`git diff --cached --check` は各終了0。
- `uv run pytest tests` は1回、6,668件中6,659合格、7スキップ、2失敗、終了1（full.log、6871.16秒）。失敗は配布元と追跡文書の不一致2件。統括回答 msg_310ee840fd27 に従い全試験の実行中、該当検査後にこのブランチの spec-dock/docs/canonical.md と reference_cli.md のみ配布元からコピーし、cmp で双方一致。完走後の `uv run pytest tests/cli_runtime/test_issue533_dashboard_removal.py::test_the_shipped_assets_documents_and_help_match_the_removal tests/cli_runtime/test_issue550_todo_aggregate.py::test_the_shipped_reference_and_the_help_name_the_new_contract` は2合格、終了0。全件を再実行した結果ではない。
- 仕様変更なし。Phase C の同一 SHA 全試験、審査と PR は統括担当。正本はローカル追記のみで自動共有の完了は未確認。
