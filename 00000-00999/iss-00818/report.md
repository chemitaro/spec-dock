---
種別: レポート（Issue）
ID: "iss-00818"
関連GitHub: ["#818"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Phase A 仕様審査（2026-12-17）

iss-00818〜00821 合同1系列。仕様合格。main 8fa924ce41fea3faaa64f200ae96da312c14591a、work start なし。統括指示により main checkout の --project で確認。4件の scope check は通常実行で各 valid=true、errors=0、warnings=0。実装・実ブラウザーでの製品試験・版変更・Git操作による仕様保存はしていない。

本人決定は init-00816/discussions/owner-decision-01.md の全13問A。第1版の本文と .work/v1.md の一致を確認。見本本体は審査に未添付で、視覚的一致は審査対象外。追加判断は統括 msg_c34c9f6488d5。789・784の両マージ後に818のページ内選択と819のタスク連携、820は819の順の欄を使用、821は優先1後にCLIの印を共用。横断の工程表は後続へ共有口の契約のみ。未決の問いなし。

### 固定した入力と結果

- /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00819/.workbench/spec-review/repositories/packet.json SHA-256 `114ec18be8f60179062047855fddd1eb985a3a968e30f067e25d70fcb16e4ed6`
- /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00819/.workbench/spec-review/repositories/neon.json SHA-256 `ccb29b9ba459a478fbad68969f62965b2c3f67ebd4f3bd722a3233718e9bb0cd`
- claude-opus-5-5 high、exit 0、再検証 valid、P0/P1なし。/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00819/.workbench/spec-review/repositories/primary-high/round-1.json （同じ場所の round-1.meta.json、round-1.check.json も確認）
  - [P2] 埋込の横断で同じ選択と順を共有できる前提が保存領域の分離を扱っていない。情報として記録。
  - [P3] 既定順で親を外したとき、繰り上げた子の並び位置が一意に定まらない。情報として記録。
- gpt-6.3-astra high、exit 0、再検証 valid、P0/P1なし。/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00819/.workbench/spec-review/repositories/secondary/round-1.json （同じ場所の round-1.meta.json、round-1.check.json も確認）
  - [P2] 並べ替え中の一覧更新で保存値が変わる場合の試験判定が曖昧。情報として記録。

初回のOpusは effort を明示し忘れ medium で動いたため、/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00819/.workbench/spec-review/repositories/round-1.json は合否から除外。入力を変えず独立に high を明示した primary-high を採用。GPT は初回から high。両者とも review-run 自動経路で subscription に移った。

Gemini 4 Neon は未取得。review-run 0.5.0 の queue register / gate を使用。説明HTMLと本人のdiscussionsを除く12 CUEを固定。自動保存前の preview は worktree_changed。保存後の canonical_head dd9a3d95cecd79c6cf7370bfeb10a5c0f3c685e5、git_blob、内容とコピーを照合し、preview 30c13e4a9a20eca48fcbd5864675e6e82f1989484a07dd595b80fb3f5bb0192f を承認。混雑中に正本HEADが a3533d7ddbabc3fbdb8fad4f01005ab3ae6c33b4 へ進み、送信前に stale_preview（exit 20、gate done/stale、未送信、保留なし）。/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00819/.workbench/spec-review/repositories/gemini/state.json。再送なし。全18入力の内容は終了時も固定値と一致。追加の未取得として主審とGPTで判定。

### このIssueのSHA-256

- explanation.html `170b1e8179d6f1f39890dc20478cd0434922948e59608784554bfe346ccc29aa`
- requirement.cue `aefbd03a818bfc260c71f4c856baaf5ce1fd0ebdbfc4e5c0f75f609caa5d5713`
- design.cue `f287ddcb607b7ffd6f22b9a1a0d158aa6eb44257aa4ba5cc6749a562d7370a65`
- plan.cue `2d354354ab5d382944cfa0cb764a9b36cff1100a5cc6cd22e736ea34426c1799`

## Phase B 実装（2026-12-18）

Phase A の3 CUE の SHA-256 は上記と一致。選択 iss-00818、親 epic-00817、init-00816。基点 e68ec9c0d84b80b3d4eeeadc0b1d03cb1b1f83e6 は clean。Phase A 基点から #822、823、824、825（789）、828、829、830（784）が統合済み。工程表・検索・帯・API と人のタスクの差分を照合。既存の tabs、item.path、検索スロット、HTTP 経路、個別画面を維持。統括指定で全検査は最後の1回に限定。UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。手動 CLI は3サービスの身代わりを PATH 先頭で確認。

### S-01 / T-01

304bf0be39611a87f1e76b478a0a15b223728f09。uv run pytest tests/integration/test_dashboard_repositories.py -k issue818 は変更前に親直後の子がなく exit 1。途中で再描画後の scrollTop 消失を検出し DOM の置換前に保存。除外群の試験期待値を API の末尾 / に合わせ、最終 exit 0（1 passed）。人工14件、除外5件、長名3件、390×480、1440×900、5秒更新、個別遷移、埋込を実 Chrome で検査。uv run pytest -q tests/unit/infra/test_dashboard_allgraph_route.py は9 passed。uv run ruff check、uv run ruff format --check、uv run mypy は新設 Python 試験が対象。以上と spec-dock scope check iss-00818 --json は各 exit 0、Scope の指摘なし。

### S-02 / T-02

fc3dc5bb52ad81ed1b67325a843e8fee4c91da41。uv run pytest tests/integration/test_dashboard_repositories.py -k issue818 はボタン未実装で2 failed（exit 1）、変更後と再描画待ちの改善後は各2 passed（exit 0）。人工登録14件・9件で検証。1440×900の明色と390×844の暗色、タッチ選択、矢印・Enter・Escape、外側クリック、長い名前、種別・タグ・closed と詳細から戻ったときの repo、解除、対象外の0件と embed、個別一覧と回答欄を検査。S-01 の5秒更新は要素の置換を待って確認。既存のボタン禁止試験は一覧の選択専用ボタン1個だけを許容し、回答以外の書き込み禁止を維持。

- uv run pytest -q tests/unit/infra/test_dashboard_todos_js.py tests/integration/test_dashboard_todo_body.py -k 'not issue818 and (turn_list or next_unanswered or partial_todo_list or dashboard_todos_js)' は14 passed、12 deselected、exit 0。
- uv run ruff check、uv run ruff format --check、uv run mypy は変更した Python 試験2件で各 exit 0。spec-dock scope check iss-00818 --json は exit 0、valid=true、errors と warnings は空。
- make lint は exit 0（ruff、format 704件、mypy 622件）。ログは .workbench/implement/iss-00818/lint.log。
- CUE 変更、配布先への導入、実在タスクの操作、サービス管理、常駐 Dashboard への接続なし。コードの移動・改名に伴う参照書き換えなし。819 の実際の共有処理は後続。上の帯の excludedRepositories は人工入力で確認。Chrome は require_escalated の初回が approval policy never で実行前拒否のため、制限なしの通常環境で一時プロファイルと指定フラグ、CDP Browser.close を使用。

### 再開後の全試験（2026-12-18）

- chemitaro/iss-00818 の fc3dc5bb52ad81ed1b67325a843e8fee4c91da41 で再開。S-01・S-02 と make lint は完了済み。main 3a3e748d7 の追加差分と変更ファイルの重複はなく、git merge-tree で競合なし。マージは行わず、候補を維持した。
- 再起動前の全試験は tests.log が 2%、tests-resume.log が 17% で中断し、終了値なし。旧プロセス消失を確認後、サービス管理コマンドの身代わりを PATH 先頭で確認。require_escalated は approval policy never で起動前に拒否されたため、通常の制限なし環境で復旧した。
- UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest tests/ は exit 0。6,817件中 6,810 passed、7 skipped、5338.95秒。skip は tests/cli_runtime/test_help_completion_vnext.py に限られ、T-01・T-02 はともに成功。ログと終了値は .workbench/implement/iss-00818/tests-recovery.log と tests-recovery.exit。
- git diff --check e68ec9c0d HEAD は exit 0。終了時も clean、3 CUE の SHA-256 は Phase A 記録と一致。仕様との差なし。最終品質ゲート、PR、CI、マージは統括担当。
