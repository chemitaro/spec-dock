---
種別: レポート（Issue）
ID: "iss-00759"
関連GitHub: ["#759"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

2026-12-16、Phase A 合格。直接選択は iss-00759、親は epic-00751、上位は init-00749。基点と審査時の HEAD は chemitaro/iss-00759 の a2d995642b69877bb1ae9146371dc392568972a7。保存済みの effective は直接 iss-00758・iss-00761 と継承 epic-00750。いずれも completed。

- 第8回を親 D-02 より優先し、作業帯は範囲内の子孫 Issue の確定段だけ、親自身は◇とした。兄弟は完了点、開始段、番号の順。3範囲と全階層の両方向、選択時の前提帯、構造の図の外観、Orca の配置・稼働・黄色い指揮線を同じ画面で確認する。
- 全体の循環エラーは同版の structure が出す共通通知を1件だけ使用。範囲外と空を含む実ブラウザ試験、人工537 Scope・宣言626本の反復実測、758 の真偽値と不明件数の回帰2件を必須にした。実データは使用していない。
- 7手順・17試験。可視先と端点の結合を一人が担当するため分割提案なし。統括の主審 Opus 指定を最終にも適用し、実装は親の想定 Opus から別会社の codex gpt-6.3-astra medium にした。統括がマージ可能。版の更新は別 Issue で757〜759をまとめ、導入前に本人承認を得る。

## Verification

- spec-dock scope check iss-00759 --json は exit 0、CUE v0.17.1、valid=true、エラー・警告・指摘なし。
- 審査前後の worktree-digest は fbcc3d004629df3958e945edf620071ea9ff0c969cc9d4bbc4e67ed16d348696 で一致。git status は clean、git diff --name-status a2d995642..HEAD は空。対象は正本4文書とこの記録だけ。実装、製品試験、Git・GitHub の変更なし。
- canonical status の OS_ACCESS_DENIED に伴う案内は ~/.codex/config.toml の [sandbox_workspace_write] に writable_roots = ["/Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical"]。設定は変更せず個別の書込権限で保存した。

## レビュー記録

review-run 0.3.2、kind spec、1回目。記録の起点はこの worktree の .workbench/spec-review/iss-00759/。両者とも同じ packet.json で開始し、既定の経路切替で subscription を使用。各 check.json と validate-review.py の再検証は valid=true、exit 0。仕様の未審査範囲なし。

- 主審 anthropic claude-opus-5-5 high は round-1.json、round-1.check.json。pass、P0/P1/P2/P3 各0件。
- 追加 openai gpt-6.3-astra high は secondary/round-1.json、secondary/round-1.check.json。pass、P0/P1/P2/P3 各0件。
- Gemini 4 Neon は未取得、未送信。review-execution.md §1 Gemini in parallel の入力条件により、clean HEAD の追跡ファイルではない外部 canonical の正本が必須のため、範囲を削らず通常の二者で進めた。

### 固定した SHA-256

packet.json とその全19文書を再照合済み。文書の起点は spec-dock/initiatives/00000-00999/。

| ファイル | SHA-256 |
|---|---|
| packet.json | d79b2c3edbb7467b260a8831f0bca3ed9a37ba4094c9dbb09e5615c8e95ee9f6 |
| iss-00759/explanation.html | 390792e0bd5b75a8fd158249e31d68d5ff8fd69b51fe6257bfeb3d24a37e21fd |
| iss-00759/requirement.cue | ba821883d75465ebc39af91e931a860a90eb918d28935a1a07fd9d687c313386 |
| iss-00759/design.cue | f294dc1c8118941eee4ba58c81b4a1176aae9567d13aa3c3e657f85882996f05 |
| iss-00759/plan.cue | 3482f61f1e680c5d75e7e08dbcbbcc800c3770b6ca487fd295d8f153a6200f4c |
| init-00749/requirement.cue | f7f7264812d5805b73d512a7ec9eddf76398b283ec0251d75ca3577e7ec40d02 |
| init-00749/design.cue | 667588f9e94a733e4eb0d59c6a8c7c8259cee993df43e996fd8157f25a61d3fe |
| init-00749/plan.cue | 4c8c13b32e12ef5b60698001be62a7257cf96c2a8c84943293364e9d5454fd3f |
| epic-00750/requirement.cue | 77c87801eb70f583dbbb9e50809e9fbc24b43aea748f79997b022629497f4cb5 |
| epic-00750/design.cue | 8792be12b50fa90064e84edad4cf5fbba996e6710fcee165070bd52956a08324 |
| epic-00750/plan.cue | 7ce0c2f04a98719e057b25e3b6ee0db6be2c4c71da4ac1516fa4880c27a1a1ba |
| epic-00751/requirement.cue | b431051cfa2131b19c03c791214c55bf07e9ea42786b2241fd99f3fd0fffce04 |
| epic-00751/design.cue | 3890a3f3603a718b1217599afc8c4a391353ff75568b0a5472718d3c9f4cb31c |
| epic-00751/plan.cue | c62d66f6dc53b771f7b5969cee2c0ed3985536432a61f38e916b3c2ca0f79f0f |
| init-00749/discussions/owner-decision-04.md | c1e321d26dcae41948226b241175c00ddabd7ed90f4993147b41a89721f270f5 |
| init-00749/discussions/owner-decision-05.md | edd452507995cf4e50a887e7d2e588416166096cb723777f091a24caa41357eb |
| init-00749/discussions/owner-decision-06.md | f89801aa17b1aed9ff2ab1c5175ba6c88e0bac4b06dccf7793dbdb2a3e13b49f |
| init-00749/discussions/owner-decision-08.md | 510674dbe4e81e4308212d0b76728e64123cdf109d190705097dce74a0f5428e |
| init-00749/discussions/owner-decision-09.md | 05f0327a8f0cba25770648dc56bc67fcaf836cdac83944a2f6e3eb5404578143 |
| epic-00751/discussions/restructure-2026-12-15.md | 64df32b2100e5190dbf79a399daccf16e54bf0753cbe366cdc31bad774838106 |

## Residual Risks / Follow-ups

未決の問い・未解決の審査指摘なし。Phase B の実装・実測、Phase C の最終品質ゲート以降は未実施。審査時の plan.cue の手順は全て todo。

## Phase B 実装の記録（統括の転記、担当の記録 .workbench/implement/iss-00759/report.md、2026-12-16）

# iss-00759 Phase B 実装記録

基点 a2d995642b69877bb1ae9146371dc392568972a7、ブランチ chemitaro/iss-00759。Python 3.11.10、UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。基点は start.md 参照。各手順のパスとコミットを以下に記す。S-02〜07 の対象試験は uv run pytest -q tests/unit/presentation/test_dashboard_gantt_view.py。仕様3文書のハッシュを前後で照合し不変、依存3件は保存済み観測で completed。実データ、利用中の Dashboard と同期先、GitHub は不使用。


S-01 tests/support/dashboard_gantt.py test_progress_flags_and_direct_counts。uv run python で復号値の True→1、False→0、unknown→0 を個別に注入し各 AssertionError（37,38,44行、捕捉 exit 0）。実経路で uv run pytest tests/unit/presentation/test_dashboard_gantt.py tests/integration/test_dashboard_gantt.py 29 passed exit 0。make lint exit 0。製品変更なし。
dce10ac4e4d3494d4604d53c265ba6605a969c04

S-02 直リンクが graph のままで失敗、既存の画面一覧固定も失敗（934通過1失敗、exit 1）。工程表を追加し登録検査も拡張、936 passed。 uv run pytest tests/unit/application tests/unit/presentation tests/integration tests/cli_runtime/test_issue529_dashboard_server.py -k dashboard、make lint ともに exit 0。
2e5ee6e653c5d1c93babd172ab14d14f51cac53c

src/spec_dock/assets/dashboard/app.css
src/spec_dock/assets/dashboard/core/api.js
src/spec_dock/assets/dashboard/core/route.js
src/spec_dock/assets/dashboard/core/topbar.js
src/spec_dock/assets/dashboard/views/gantt.css
src/spec_dock/assets/dashboard/views/gantt.js
src/spec_dock/assets/dashboard/views/gantt/data.js
src/spec_dock/assets/dashboard/views/index.js
src/spec_dock/runtime/application/dashboard_http.py
tests/cli_runtime/test_issue529_dashboard_server.py
tests/integration/test_dashboard_gantt.py
tests/js/dashboard_gantt.mjs
tests/unit/presentation/test_dashboard_gantt_view.py

S-03 uv run pytest -q tests/unit/presentation/test_dashboard_gantt_view.py 初期行なしで exit 1 → 階層、帯、完了、尺度、開閉、型と直下件数を検査し exit 0。724 passed。 uv run pytest tests/unit/presentation -k dashboard、make lint ともに exit 0。
0e4c543751eda534fae213c6c6d4e85f1e41ab11

src/spec_dock/assets/dashboard/views/gantt.css
src/spec_dock/assets/dashboard/views/gantt.js
src/spec_dock/assets/dashboard/views/gantt/rows.js
tests/js/dashboard_gantt.mjs
tests/unit/presentation/test_dashboard_gantt_view.py

S-04 uv run pytest -q tests/unit/presentation/test_dashboard_gantt_view.py 選択で3本期待に0本 exit 1 → 合流・混合束・循環・解除を検査し exit 0。745 passed。 uv run pytest tests/unit/presentation tests/integration -k dashboard、make lint ともに exit 0。
d2663daf2e85ecd571514f8ef1f199463ad2c680

src/spec_dock/assets/dashboard/views/gantt.css
src/spec_dock/assets/dashboard/views/gantt.js
src/spec_dock/assets/dashboard/views/gantt/rows.js
src/spec_dock/assets/dashboard/views/gantt/selection.js
tests/js/dashboard_gantt.mjs
tests/unit/presentation/test_dashboard_gantt_view.py

S-05 uv run pytest -q tests/unit/presentation/test_dashboard_gantt_view.py 配置3体の表示なし exit 1 → パス優先・他リポジトリ除外・重複・通知・不明からの復帰 exit 0。724 passed。 uv run pytest tests/unit/presentation -k dashboard、make lint ともに exit 0。
72a5ab618a1db457c8996949846b415834467bf4

src/spec_dock/assets/dashboard/views/gantt.css
src/spec_dock/assets/dashboard/views/gantt.js
src/spec_dock/assets/dashboard/views/gantt/agents.js
src/spec_dock/assets/dashboard/views/gantt/rows.js
tests/js/dashboard_gantt.mjs

S-06 uv run pytest -q tests/unit/presentation/test_dashboard_gantt_view.py 指揮2本の期待に0本 exit 1 → 同枠・別枠・切断299999/300000ms・復帰・破棄 exit 0。745 passed。 uv run pytest tests/unit/presentation tests/integration -k dashboard、make lint ともに exit 0。
a4941f1249a841d11f03aba222c1c4e742c855c0

src/spec_dock/assets/dashboard/views/gantt.css
src/spec_dock/assets/dashboard/views/gantt.js
src/spec_dock/assets/dashboard/views/gantt/commands.js
src/spec_dock/assets/dashboard/views/gantt/rows.js
tests/js/dashboard_gantt.mjs

S-07 実ブラウザ off-center #1（geometry.log、exit 1）、uv run pytest -q tests/unit/presentation/test_dashboard_gantt_view.py で移動中の応答破棄後に再取得なし（60対61、exit 1）。◇の位置と再取得、印と線の重なりを修正。両方 exit 0、1625 passed。 uv run pytest tests/unit/presentation tests/unit/application tests/integration、make lint ともに exit 0。
90eb62d449353ecbb33090241d4a288a90c5d0a9

src/spec_dock/assets/dashboard/views/gantt.css
src/spec_dock/assets/dashboard/views/gantt.js
src/spec_dock/assets/dashboard/views/gantt/agents.js
src/spec_dock/assets/dashboard/views/gantt/data.js
src/spec_dock/assets/dashboard/views/gantt/rows.js
src/spec_dock/assets/dashboard/views/gantt/selection.js
tests/browser/README.md
tests/browser/gantt.mjs
tests/browser/gantt.py
tests/browser/marks.css
tests/browser/marks.mjs
tests/js/dashboard_gantt.mjs
tests/unit/presentation/test_dashboard_gantt_view.py


## S-07 初回候補の実ブラウザと計測

候補 90eb62d449353ecbb33090241d4a288a90c5d0a9。tests/browser/README.md に再現手順あり。uv build --wheel --out-dir "$d/build"、uv venv --python 3.11 "$d/verified"、uv pip install --python "$d/verified/bin/python" "$d"/build/*.whl pytest playwright、"$d/verified/bin/python" -m tests.browser.gantt "$d" は各 exit 0。$d は .workbench/implement/iss-00759 の絶対パス。wheel の SHA-256 は e83834096032c17a0f4cde5e8ffc5e7fa5287e8eb4af5bf4ddd84f5f7c0e329f。隔離した非 editable の site-packages と HEAD の Dashboard 73ファイルを全バイト照合して一致。

- Apple M4、macOS 27.2.1 arm64、Chrome 159.0.8154.59 headless、Playwright 1.66.0。専用一時プロファイル、MacAppCodeSignClone 無効、CDP Browser.close。固定時計の一時 DashboardServer と模擬 Orca を loopback 空きポートで起動し終了。Git 対応情報は人工 StructureFacts。個人のプロファイル・実在案件は使わなかった。
- 明1440×900・暗390×900、通常と embed=1。3範囲、履歴、空、循環2件・5件各エラー1件と訂正後の消去、別リポジトリ、実際の配布 CSS と import、5状態、折り畳み、選択、終了破線・混合実線、黄色の指揮線と切断・復帰を確認。HTTP 400以上・未捕捉エラーなし。colors-*、reference-*、cycle-*、large-* の PNG を参照。
- T-16 は人工537 Scope、宣言626、継承359。all 537件985辺、now 513件931辺、next 420件643辺。Node で全1470選択の入出・端点・境界・継承・宣言元・前提を JSON と比較。ブラウザは複数 Epic と Issue に計6体、指揮5組、全閉時は1組。縦横スクロールと通知中の連続操作後も最終選択、折り畳み、印、端点の欠落なし。
- 初回 browser.log の全展開中央値108.4ms、最大108.6ms。幾何検査を追加すると geometry.log で親 #1 の◇の左寄せを検出。段の中心に独立して配置し、指揮線が文字・印を覆う重なり順も調整。全537行で端点と目盛り中心の差1px未満を検査。修正後の数値は verified.log。展開時に短い描画待ちがある。選択と通知は次の操作を妨げず、操作継続不能・取りこぼし・端点ずれなしと判断。操作感は自動入力とフレーム・画像の観察による。50msは観測のみで合否の閾値ではない。
- 計測は明1440×900、キャッシュ無効、初期は遷移開始、操作は入力から期待状態を確認した次の requestAnimationFrame まで。通知は定周期なし、同一タスク内で連続選択と範囲変更の間に挿入し、復帰は次の操作。各3回、単位 ms、over50 は間隔50ms超の回数、longest は最長間隔。

|操作|1|2|3|中央値|最大|
|---|---:|---:|---:|---:|---:|
|initial|215.1|207.6|209.1|209.1|215.1|
|all|98.9|66.1|100|98.9|100|
|expand|122.6|110.4|110.6|110.6|122.6|
|select|28.5|23.4|22.1|23.4|28.5|
|replace|31.5|32.1|32.2|32.1|32.2|
|clear|33.2|34.6|33.8|33.8|34.6|
|vertical|17.7|16.6|17.7|17.7|17.7|
|horizontal|16.6|16.5|16.8|16.6|16.8|
|withNews|33.7|33.3|33.1|33.3|33.7|
|restore|32.3|32.5|31.8|32.3|32.5|
|collapse|34.4|33|34.2|34.2|34.4|
|now|65.4|67.1|66.5|66.5|67.1|
|next|68.3|66.5|67.3|67.3|68.3|
|returnAll|66.6|67.4|65.7|66.6|67.4|
|repeat|133.3|116.8|151.1|133.3|151.1|
|over50|2|2|2|2|2|
|longest|100|83.3|83.3|83.3|100|

## 範囲と引き継ぎ

利用者環境への導入・公開・push・PR・マージなし。実案件の補足計測なし。正本のリンク先は書き込み可能な範囲外のため、依頼書の代替先に記録。仕様の変更なし。S-07 後のみ全件実行の指定を優先し、基点は対象試験と lint に限定した。独立審査と最終品質ゲートは統括の担当。
S-07補正 90eb62d449353ecbb33090241d4a288a90c5d0a9 で uv run pytest は1回のみ。6103 passed, 7 skipped, 2 failed、3176.69秒、exit 1（full.log）。test_the_tabs_without_a_repository_are_three_and_keep_embed はリポジトリ側の期待を5タブに更新し、横断3タブ維持・埋め込み選択の検査を追加。test_slot_styles_stay_shared_and_leave_the_marks_to_orca_web は検査を維持し、印の装飾を模擬配信に移して工程表は sd-orca のスロットだけを指定。uv run pytest tests/unit/infra/test_dashboard_allgraph_route.py tests/unit/infra/test_dashboard_orca_views_js.py tests/unit/presentation/test_dashboard_gantt_view.py tests/integration/test_dashboard_gantt.py 52 passed exit 0。S-07 再検査1625 passed。 uv run pytest tests/unit/presentation tests/unit/application tests/integration、make lint ともに exit 0。
3ecf8c633d6cdd93316b1f605713e9fd3f9fc652

src/spec_dock/assets/dashboard/views/gantt.css
src/spec_dock/assets/dashboard/views/gantt/agents.js
tests/browser/marks.css
tests/unit/infra/test_dashboard_allgraph_route.py


## 最終候補の再計測

HEAD 3ecf8c633d6cdd93316b1f605713e9fd3f9fc652。上記と同じ手順で build を fixed-dist、verified を fixed に替えて新規構築・導入・計測し全て exit 0。wheel SHA-256 4b66903e6fbcce11bd33aaf78cf1943fe3a6958e2020f22a7674c918b6030836。site-packages 内の Dashboard 73ファイルを HEAD と全バイト比較し一致。fixed.log と PNG が最終結果。同一機材・条件で循環、復旧、明暗、5状態、終了破線と混合実線、指揮、配置、開閉・スクロールと最終選択、全行の座標に合格。遷移と全展開に短い待ちはあるが、継続不能・端点ずれ・入力の欠落は観測せず。全件再実行は依頼により行っていない。最終 HEAD の全件合格は未確認。

|操作|1|2|3|中央値|最大|
|---|---:|---:|---:|---:|---:|
|initial|213.7|208.3|283.6|213.7|283.6|
|all|100.1|66.2|100.6|100.1|100.6|
|expand|117.7|120.3|109.1|117.7|120.3|
|select|32.1|29.7|24.2|29.7|32.1|
|replace|33.3|33.3|33|33.3|33.3|
|clear|33.4|33.4|33.4|33.4|33.4|
|vertical|16.6|16.6|16.9|16.6|16.9|
|horizontal|16.7|16.7|16.7|16.7|16.7|
|withNews|33.2|32.1|33.1|33.1|33.2|
|restore|33.3|34.4|33.3|33.3|34.4|
|collapse|33.3|33.3|33.1|33.3|33.3|
|now|66.6|66.5|66.8|66.6|66.8|
|next|66.7|66.1|65.9|66.1|66.7|
|returnAll|65.7|117.2|67.4|67.4|117.2|
|repeat|117.6|133.4|133.3|133.3|133.4|
|over50|2|2|2|2|2|
|longest|83.3|100.1|83.3|83.3|100.1|

## 変更パス一覧

src/spec_dock/assets/dashboard/app.css
src/spec_dock/assets/dashboard/core/api.js
src/spec_dock/assets/dashboard/core/route.js
src/spec_dock/assets/dashboard/core/topbar.js
src/spec_dock/assets/dashboard/views/gantt.css
src/spec_dock/assets/dashboard/views/gantt.js
src/spec_dock/assets/dashboard/views/gantt/agents.js
src/spec_dock/assets/dashboard/views/gantt/commands.js
src/spec_dock/assets/dashboard/views/gantt/data.js
src/spec_dock/assets/dashboard/views/gantt/rows.js
src/spec_dock/assets/dashboard/views/gantt/selection.js
src/spec_dock/assets/dashboard/views/index.js
src/spec_dock/runtime/application/dashboard_http.py
tests/browser/README.md
tests/browser/gantt.mjs
tests/browser/gantt.py
tests/browser/marks.css
tests/browser/marks.mjs
tests/cli_runtime/test_issue529_dashboard_server.py
tests/integration/test_dashboard_gantt.py
tests/js/dashboard_gantt.mjs
tests/support/dashboard_gantt.py
tests/unit/infra/test_dashboard_allgraph_route.py
tests/unit/presentation/test_dashboard_gantt_view.py
