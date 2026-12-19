---
種別: レポート（Issue）
ID: "iss-00820"
関連GitHub: ["#820"]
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

- explanation.html `68ec959c8db93cd4ba98b7d6d87ca527c842e06afe9918de0e57ad251a0e3c6c`
- requirement.cue `960fba28f81ae5b5ecb79aeb5a1e6c12a266b8b1bd7b9ac4355266525dcf3b7e`
- design.cue `c0fd131676c9afa30575cf5584ad631a19eae7f6f71709fe1ca5a83b16153572`
- plan.cue `880d82b7cd48dc86187c522e77b0626b570ce13aff00b7c184758fb83d260652`

## Phase B 実装 S-01（2026-12-19）

- impl は codex gpt-6.3-astra medium。chemitaro/iss-00820 の開始点 d8daa01bbba4452d8d0199a149ae56ff9d1a521c は clean。Phase A 基点 8fa924ce4 から first-parent 15件、114ファイル変更。818、819、789、784、811〜814を含む。819 の repositoryPreferences、order、excluded、project と各画面の受け口を確認。Phase A 記録の CUE 3件の SHA-256 と一致。
- コミット cb77b5e7246fc0ce0b6707fedf58feb5f4a4c207。全木の兄弟順を確定し、除外前の深さ優先順を共有。タスクは候補だけに適用。配布文書と同名の追跡文書を揃え、旧ハッシュを履歴末尾に追加。版変更、コードの移動・改名、consumer への installation update、実データ操作なし。
- UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。依頼により全試験と lint は最後の各1回。uv run pytest tests/integration/test_dashboard_repositories.py -k issue820 は累積で実行。T-01 操作なし、T-02 新規の末尾が z のまま、T-03 タスク候補が旧順、不正な空の順が残るケースを各 exit 1 で確認し、各修正後 exit 0。最終 2 passed、4 deselected、skip なし。途中の CDP キー入力、非表示タブ、診断コードの構文の試験側エラーも修正。Node 26.15.0、隔離 Chrome、人工データ、port=0。1440×900、390×844、明暗、ドラッグ・キーボード・タッチ、埋込・再配置・保存拒否・別タブ・別プロファイルを確認。
- spec-dock scope check iss-00820 --json は文書修正前後とも exit 0、valid=true、errors と warnings は空。手動 CLI は launchctl、systemctl、loginctl の身代わりを PATH 先頭で確認。make lint は exit 0（ruff check、format、mypy）。
- uv run pytest tests/ は exit 1、6859件中 6835 passed、17 failed、7 skipped（6339.03秒）。リポジトリの実ブラウザー試験6件は全件合格。失敗は reference_cli.md の二面の不一致と known_old_sha256 の履歴順。配布元と spec-dock/docs/reference_cli.md の SHA-256 を 2c827af0d272c352d5bc7b1790758c7e4ce1eee94a51198d3169bb41bda2bd20 に揃え、既存履歴順を復元した後、uv run pytest $(awk '/^FAILED tests\// {print $2}' .workbench/pytest.log) は exit 0、17 passed。ログは .workbench/{step,lint,pytest,retry}.log。全件再実行なし。git diff --cached --check は exit 0。
- 仕様変更なし。レビュー、最終品質ゲート、PR、マージは統括担当。
