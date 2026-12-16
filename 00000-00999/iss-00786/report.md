---
種別: レポート（Issue）
ID: "iss-00786"
関連GitHub: ["#786"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# iss-00786 仕様審査

2026-12-16 Phase A 合格。実装・版更新・実データの変更なし。未決の問いなし。直接選択 iss-00786、親 epic-00080、init-00079。判断材料の明示更新は更新後の全体を検査し、旧記録の無関係な変更は許す。警告は open と snoozed の親に限定する。

## レビュー記録

review-run 0.3.3、spec、基準 215e5cb7a70f16643d09f99b3d612aa3e6dd44fc。以下の相対パスはすべて次の審査ディレクトリから。

/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00786/.workbench/spec-review/iss-00786

### 第1回

- packet-1.json SHA-256 526e4b721fbb11a7065876cefbfc6a80c42adc756b7b95acb414fddda620bbf3
- gemini-packet-1.json SHA-256 dc60e26efd44bf2a0ce14ed95a4fdf305d12ce391abec2df786aa24387f36bfb
- requirement.cue SHA-256 31afb8b287c23c08555b5c446c101e098662e4d1ff702f714924d32f2835f1f5
- design.cue SHA-256 1b0c43c3ca9da3b2be9c5c6cf95949da837dd140c09729c55588bf99703b90e4
- plan.cue SHA-256 ade1c4559190f41c49a768c23ec2142b8766fb4ee1a82fca812b749fc7697f7c
- Opus 5.5 high round-1.json pass P0 0件、P1 0件、P2 2件、P3 1件
- GPT-6.3 Astra high secondary/round-1.json fail P0 0件、P1 1件、P2 1件、P3 0件
- Gemini 4 Neon gemini/spec-1.json pass P0 0件、P1 0件、P2 0件、P3 0件

GPT の P1 を採用。AC7・D-03・S-02・T-04 に、隔離先から開発ブランチの追跡対象3点への反映と #551・#613 のバイト一致検査を追加。review-response.md に記録。初回 packet は -1 を付けて保全。

### 第2回

- packet.json SHA-256 80ebafa5c04b88d5d1c45007cda97005a6ce19bbcf38d1b4366dfc3ba28da143
- gemini-packet.json SHA-256 2f80b6febaef717e859b0f7b8685677cf9199edb90b822cb7742957745d3f46b
- requirement.cue SHA-256 ad176ac8e45a4bf75fc55adf5cbb13026c6cf6797ffefe236861805cc9f94511
- design.cue SHA-256 e01ab5cc2aebd07957f53e1354cd2c6946aab793da69f05a2b85bb4cadd24eb0
- plan.cue SHA-256 d88382bad7af2d71b0d17d3c32a4773786c30117ac5d007942f32c6ec7c558d2
- Opus 5.5 high round-2.json pass P0 0件、P1 0件、P2 2件、P3 1件
- GPT-6.3 Astra high secondary/round-2.json pass P0 0件、P1 0件、P2 1件、P3 0件
- Gemini 4 Neon 未取得。gemini/failed-runs/rr-2b668e43d38c4e328dd35ec32a16b797-spec-r2-google-5eedd01ae7874b9f85afcf51ad3a3818.json

共有枠の待機中に主審と GPT が先に終了。Gemini は送信後 worktree_changed（終了20）。recover も invalid、recoverable=false。canonical_head は 95654f0a135fbca028ea60cb98b4e738a59293ee から 1a8c35cae808a9005475b7542f12bcd0a05a8616 に変化。3点の SHA-256、開発 HEAD と worktree digest は不変。未検証回答は指摘なし、合格には算入せず再送なし。両回とも予約は解放済み。Gemini の packet は出力先を分け、0.3.3 がパスとして扱う worktree 欄（通常は clean）を省略し、同じ3点を固定。各 preview の canonical_head、git_blob、ハッシュとコピーを照合。説明 HTML、report、discussions は送付対象外。

主審と GPT の再審査で P1 解消、未確認範囲なし。情報指摘は P2 が診断表の範囲、推奨片方のみの先行診断、既存の異常型例外の3件、P3 が wheel 検証の配置1件。仕様審査の規則に従い記録のみ。

## 検証

scope check iss-00786 は終了0、誤り・警告・指摘なし。説明資料は同検査の範囲で確認。git status は clean、基準から HEAD の差分なし。実装試験と最終品質ゲートは後続担当。

## Phase B 実装

担当 impl（gpt-6.3-astra medium）。指定の開始 SHA、clean、直接選択と親、再審査の3ハッシュを確認。Python 3.11.10、UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。開始時 make lint 終了0。依頼に従い全試験は S-02 後に1回だけ実行し、plan.cue の status は変更せず本記録で進捗を示す。

### S-01 完了 b7917f664829c2a996abb3cd11912778f7d43e14

- uv run pytest -q tests/cli_runtime/test_issue549_todo.py -k 各選択名 --tb=short。decision_add は人の題だけの判断を受理、agent の空白本文を不足に数えず3失敗（終了1）→3合格（0）。partial_recommendation は missing が空で1失敗（1）→1合格（0）。decision_update は種類変更だけで受理し1失敗（1）→1合格（0）。
- 更新候補と同値指定を検査し、通常と dry-run で拒否時の保存バイト・ファイル一覧・changesets の不変を確認。推奨片方の P2 は D-01 どおり単独の不足診断に固定。既存の v1 読取・状態操作は維持。
- uv run pytest tests/unit/domain/test_todo_record.py tests/cli_runtime/test_issue549_todo.py は46合格（終了0）。make lint は初回 mypy のテスト変数型不一致（終了2）を変数分離で解消し最終終了0。git diff --check 終了0。

### S-02 完了 d489daf6df175692a12c71c55cd5ed2f81283f66

- uv run pytest -q tests/cli_runtime/test_issue549_todo.py -k check_missing_content --tb=short は警告6件に対して0件で2失敗（終了1）。既存の見出しに続く集計行を照合するよう試験を修正し2合格（0）。CUE あり・なし、9件の有効ファイルと形式違反4件の追加、両JSON配列・標準出力・標準エラー・保存不変を検証。
- P2 の異常型を追加して2失敗（終了1）。配列・オブジェクトの推奨キーで check_todos → validate が TypeError になるため、既存の文字列キー照合で集合検索の前に型を確認。受理する v1 の条件と CUE は不変。再試験2合格（0）。D-02 の警告と AC6 の形式違反を共存させるための修正。
- P3 の wheel 試験は tests/unit/infra/test_provider_distribution.py に配置。uv run pytest -q tests/unit/infra/test_provider_distribution.py -k wheel_decision --tb=short は旧 help で1失敗（終了1）→配布元修正後 --basetemp=/private/tmp/iss-00786.8bfusZJS/fresh で1合格（0）。uv build --wheel、uv venv、uv pip install --no-index --no-deps、使い捨て Git 内の installation init、3コマンドの --help と文書・在庫ハッシュを確認。
- AC7 の3点は /private/tmp/iss-00786.8bfusZJS/backup に退避して cmp。rsync の --only-existing は未対応（終了1）のため --existing に訂正。rsync --dry-run -ci --existing と diff で3点限定を確認後、同じ隔離先から rsync -ci --existing と cmp で反映・照合（終了0）。既存環境に installation update なし。P2 の canonical.md 診断表は D-03 の対象外で未変更。判断材料と警告は C62・C65・C70 と対象文書2点に反映。
- uv run pytest tests/cli_runtime/test_issue549_todo.py tests/unit/cue/test_todo_type_parity.py tests/unit/infra/test_issue551_todo_rules.py tests/unit/infra/test_issue613_repository_nesting_docs.py tests/unit/infra/test_provider_distribution.py は41合格（終了0）。make lint は初回テストの異常型変数に型注釈がなく終了2、修正後と反映後とも終了0。git diff --check 終了0。spec-dock scope check iss-00786 --offline は終了0、valid=true、errors=0、warnings=0、別途 GITHUB_SNAPSHOT_STALE の通知あり。

### 全試験と引き継ぎ

- clean HEAD d489daf6df175692a12c71c55cd5ed2f81283f66 で UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest を1回実行。6,626件収集、6,619合格、7スキップ、失敗なし、4436.87秒、終了0。ログは当該 worktree の .workbench/implement/iss-00786/full.log。S-01・S-02 の指定試験にスキップなし。
- 仕様3点の変更なし。実在の todo、同期、共有環境への導入、push、PR、マージは実施せず。Phase C と iss-00782 統合時の再確認は後続担当。
