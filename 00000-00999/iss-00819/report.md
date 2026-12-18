---
種別: レポート（Issue）
ID: "iss-00819"
関連GitHub: ["#819"]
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

- explanation.html `641d0d89a074536877801acd555cb3a839b82f086f890b3cc76e8eafd62d65e6`
- requirement.cue `3b90919c3be882c60cc8878742e22fc56545c3e46d512e391a5cbc0662238d9b`
- design.cue `1cd2d9e158d8a85d511b5cf4882010c35757dfdefd36ada7aa6cc094f481da23`
- plan.cue `035f8efa51a015faac0baab6b750e96dbc31e5e49129073ea69f47385b5d03d4`

## Phase B 実装（2026-12-18）

- 仕様3点の SHA-256 は上記と一致。active は iss-00819。Phase A 8fa924ce4 から統合基点 0c730740e1067939d6798decca1e58a3d49078fe まで80ファイル、6806行追加、400行削除。開始 e68ec9c0d に origin/main 64dcbf106 を merge。#825、#830、#831、#833、#834 を含む。
- 全試験の環境は UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。依頼の全件1回を優先し開始時の全件試験は省略。手動 CLI は .workbench/implement/819 の3身代わりを先頭に置き launchctl の解決先を確認。Chrome は require_escalated が Never で拒否されたため、サンドボックス無効環境で一時プロファイル、指定フラグ、CDP Browser.close を使用。
- S-01 96cca3e6363775c8a853541f01a25f61b8eecded。uv run pytest tests/integration/test_dashboard_repositories.py -k issue819 は漏斗なしで exit 1、実装後 exit 0（1件）。追加試験でシート下端55pxを検出し844pxへ修正。uv run pytest tests/integration/test_dashboard_repositories.py tests/unit/infra/test_dashboard_allgraph_route.py は個別画面での例外を修正し exit 1→0（12件）。spec-dock scope check iss-00819 は exit 0、errors=warnings=0。818の人工 renderTop 上書きは実操作に置換。
- S-02 a2a81305f226789d9a01933981ac8c020fd226cc。uv run pytest tests/integration/test_dashboard_repositories.py -k issue819_tasks は最初の更新でメニューのフォーカスが消えて exit 1。再描画で開閉・選択位置を復元し、戻り値の比較はクエリのキー順に依存しない形にした。uv run pytest tests/integration/test_dashboard_repositories.py -k issue819 は exit 0（2件、skipなし）。選択を status=all の行と診断に適用し、横断起点の次候補を再計算。別タブ変更と5秒更新をまたいだ下書き、個別一覧、混在データでの分類・順を確認。818 P2 と人工入力の競合に対応。P3 は本文フレーム保持時の上部の高さ差を補正したが、元のずれの個別再現とピクセル測定は未実施。
- make lint は exit 0（ruff check、format、mypy）。uv run pytest tests/ は1回、exit 1（6825件中6805 passed、13 failed、7 skipped、6695.73秒）。.workbench/impl819/tests.log。リポジトリ選択4件、タスク本文15件は合格。13件は配布文書と作業ツリー内の同名文書の不一致。362c56a44541781a12e5a3fff298703b277e9b69 で配布元と同じ2行を spec-dock/docs/reference_cli.md に反映。両者 SHA-256 45a24bf0c009b57e64eec7a140914f1e75e14f4fbf46aee0bb5d06cb907a1663。uv run pytest $(awk '/^FAILED tests\// {print $2}' .workbench/impl819/tests.log) は exit 0（13 passed）。S-02と文書反映後の spec-dock scope check iss-00819 は各 exit 0、errors=warnings=0。git diff --check 0c730740e HEAD は exit 0。CUE 3点は終了時も一致。
- 仕様変更、移動・改名、外部導入、push はなし。4階層と循環はブラウザー内の project 関数で、複数プロファイルは独立した Chrome BrowserContext で検査。最終候補の全件再確認、審査、PR、CI、マージは統括に移管。
- 追加検証 f1cc02604c2d142df82a5d57bf811a24131394b8。人工登録4階層で構造の深さ3→1→0→3、除外した親のパネル消去、構造操作中の CDP 通信が GET のみで URL と本文に設定の印がないことを確認。uv run pytest tests/integration/test_dashboard_repositories.py -k issue819_selection は exit 0（1件）、同 -k issue819 は exit 0（2件）。tests/integration/test_dashboard_repositories.py の uv run ruff check、uv run ruff format --check、uv run mypy および spec-dock scope check iss-00819 は各 exit 0。

## 最終ゲート試行03後の修正（2026-12-19）

- 354e2ea9b → f89ed0ca66a943849f9728cc337f257cc4da6907。FQG-008 の原因はモジュール共通の初期化フラグ。allgraph.js で表示先をキーにした WeakMap に切り替えた。独立した画面は保存値から初期化し、同一画面の再マウントは保存失敗や読取拒否をまたいで現在値を保持する。FQG-002 の dispose 時の depths.clear() は維持。仕様と既存試験は変更なし。
- UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。修正前の uv run pytest tests/unit/presentation/test_dashboard_allgraph_screen.py::test_next_is_the_default_and_the_range_is_kept_in_its_own_key は exit 1（saved-all が all ではなく next）。
- 修正後の uv run pytest tests/unit/presentation/test_dashboard_allgraph_{command,arrange,light,rewrap}_screen.py tests/unit/presentation/test_dashboard_allgraph_screen.py tests/unit/presentation/test_dashboard_view_menu.py は exit 0（198 passed）。uv run pytest tests/integration/test_dashboard_repositories.py -k issue819 は exit 0（2 passed、親変更後の折返し・保存拒否・保存成功後の読取拒否・全解除後の復帰を含む）。Chrome の require_escalated は approval policy Never で拒否されたため、サンドボックス無効環境で通常実行。make lint は exit 0。統括の指示により全件は未実行。新ゲートは統括が担当。
- 未解決の P2 は、bfcache 復元時に古い選択が残る、選択中のタグを持つリポジトリを外すとタグ解除操作が消える、別タブの絞り込みで個別工程表の名簿が閉じる、連続選択で残ったリポジトリの構造取得が重複する、の4件。いずれも今回変更した範囲設定の読み書きの対象外。
