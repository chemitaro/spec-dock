---
種別: レポート（Issue）
ID: "iss-00700"
関連GitHub: ["#700"]
最終更新: "2026-11-30"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

- 仕様のレビュー round-1（spec-reviewer opus / high、standard、固定 ca9bbcf58（S-01 の後、clean）と sha256）：**合格**。P0 0、P1 0、P2 1、P3 0。結果 worktree の `.workbench/spec-review/iss-00700/round-1.json`、検査 `round-1.check.json`（valid、status pass）。
  - P2：`test_issue688_release_0_9_11.py` の見出しの隣接の検査（`["0.9.10 への更新", "0.9.11 への更新", "新規導入"]`）と `known_old_sha256[-1:]` の末尾の位置の検査が、0.9.12 の節と v0.9.11 のハッシュの追加で必ず落ちる。意味を変えない解釈として実装担当に渡す：design の risks の2つ目に従い、この2つを「その版の今を固定する検査」として扱い、見出しは「0.9.10 の直後に 0.9.11」だけを確かめる形にし、末尾の位置の検査は外す（`.count(previous_hash) == 1` は残す）。旧資産の受け入れと 0.9.10 の consumer の更新の検査は残す。
- 合格した文書の sha256：requirement.cue `3f977bb5337291c003813b795eb2f5c39ae38dcbcc1d430559ac1befe31555b2`、design.cue `9047eb62203d369edac4b3c36c0e5e43c1dba642848f16534c6ce222586abeb9`、plan.cue `5cd9a84f4a6a6d7606b5287380f73de13a2e1bcb69f986cc54e848a4a76a131e`（以後 plan.cue は手順の status だけを書き換える）。

## Outcome

SpecDock 0.9.12 のリリースの変更を作った（`git diff 2d0b70f55 24b58738e`、12ファイル）。機能のコード（ダッシュボード、ランタイム）は変えていない。

- S-01（タスク担当、ca9bbcf58）：`migration.md`（提供側と dogfood はバイト一致）の「## 0.9.11 への更新」の直後に「## 0.9.12 への更新」を足した。中身は iss-00690・iss-00691・iss-00692・iss-00693・iss-00696 の要件と report.md、`git diff v0.9.11 2d0b70f55`。0.9.11 から変わる配布資産は3つ（migration.md、版のファイル、reference_cli.md。reference_cli.md と その inventory の行は #694 で済み）。0.9.11 の節には注を足していない（前の節を変えない規則。0.9.12 の節で、0.9.11 のサーバーが起動し直さないことがあることを書いた）。
- S-02（実装担当、cc485e644）：版を 0.9.12 にし（`pyproject.toml`、`uv.lock`、版のファイルの提供側と dogfood）、`test_issue688_release_0_9_11.py` の版固定を外した。
- S-03（実装担当、24b58738e）：`static-inventory.json` の2行の `sha256` を今のハッシュ（migration.md `dcdc7f89…`、版のファイル `71e12a37…`）にし、v0.9.11 のバイトのハッシュ（`d4ed2d81…`、`afb95cbb…`）を `known_old_sha256` の末尾に足した。fixture `tests/fixtures/issue700/` の3つは v0.9.11 のタグのバイトと一致する（タスク担当が `cmp` で確かめた）。統合テスト `tests/integration/test_issue700_release_0_9_12.py`（版、節の語、0.9.12 の節より前が v0.9.11 のバイトと同じ、inventory の3行、0.9.11 の consumer の `installation update` で3つだけ変わる）。仕様レビューの P2 に従い、`test_issue688` の見出しの隣接の検査を「0.9.10 の直後に 0.9.11」だけにし、`known_old_sha256[-1:]` の末尾の位置の検査を外した（`.count == 1` と 0.9.10 の consumer の更新の検査は残る）。
- S-04（タスク担当）：`git archive 24b58738e` を `/private/tmp/sd700-s04-1795998052/src` に展開して作った wheel `spec_dock-0.9.12-py3-none-any.whl`（sha256 `4d4abd4421f86f7b6397368ae0265abd65b3c5c3e466d53676817c3892d45b83`）を隔離した一時の venv（Python 3.12）に入れ、`spec-dock --version` が `spec-dock 0.9.12` を返した。同じ venv で `canonical check --dry-run --offline --json` が、この worktree（版のファイル 0.9.12）、spec-dock の main のチェックアウト（0.9.11）、orca-telegram（0.9.11）、orca-web と company-os（0.9.0）で valid=true、failures=0。道具の環境は 0.9.11 のまま（`spec-dock --version`）、常駐のサービスには触れていない。

### 実装担当

- Codex GPT-6.2 Sol / medium（dispatch ctx_95150c52f34e、launch.effective：codex・gpt-6.2-sol・medium、計画と一致）。確認の画面で止まらず、S-02・S-03 を1回で終えた。
- 基準（ca9bbcf58）：リリースの統合テストは、S-01 で migration.md のバイトが変わったことによる inventory の不一致で 14 passed・25 failed、`-k release` は収集エラー1（既知）。`make lint`、`uv lock --check` は合格。実装後：指定の13ファイル 43 passed、`-k release` 101 passed、`uv lock --check`、`make lint`、`scope check` 合格。記録は worktree の `.workbench/implement/iss-00700/result.md`、`start.md`。
- Codex のサンドボックスが canonical に書けない（OS_ACCESS_DENIED）ので、plan.cue の S-02・S-03 の status はタスク担当が done にした。

### マージの後の手順（統括）

0.9.11 の実際の手順（iss-00688 の report.md、`.github/workflows/release-tag.yml`）と、iss-00691 の report（0.9.10 → 0.9.11 で常駐が起動し直さなかった原因）から書いた。

1. タグ：この PR をマージすると、`release-tag.yml` が `v0.9.12` を**自動で**そのマージのコミットに作る。手でタグを作らない。`git fetch --tags origin` の後に `git rev-parse v0.9.12^{commit}` がマージのコミットと一致することを確かめる（`gh run list --workflow release-tag.yml --limit 1`）。ワークフローが失敗したときだけ、`git tag v0.9.12 <マージのコミット>` と `git push origin refs/tags/v0.9.12`。
2. wheel：タグのきれいな取り出しから作る。`mkdir -p /private/tmp/spec-dock-v0.9.12-src && git archive --prefix=src/ v0.9.12 | tar -x -C /private/tmp/spec-dock-v0.9.12-src`、続けて `cd /private/tmp/spec-dock-v0.9.12-src/src && uv build --wheel --out-dir /private/tmp/spec-dock-v0.9.12-dist`。sha256 は S-04 の値と同じになるとは限らない（build の時刻）が、`spec-dock --version` は 0.9.12。
3. 導入：`uv tool install --force /private/tmp/spec-dock-v0.9.12-dist/spec_dock-0.9.12-py3-none-any.whl`、`spec-dock --version` が `spec-dock 0.9.12`。リリースしたタグの wheel だけを入れる。導入の前後に `cat ~/.local/share/uv/tools/spec-dock/pyvenv.cfg` の `version_info` を控える（Python が変わったかが次の手順の判断の材料になる）。
4. 常駐のダッシュボードの再起動（launchd、`io.github.chemitaro.spec-dock.dashboard`、番号 47800、Tailscale あり）：
   - いま動いているのは 0.9.11 のサーバーで、#694 の直しを持たない。uv がツールの venv を**同じ Python** のまま入れ替えたなら、60秒ごとの版の確認で版の変化を見て終了コード75で終わり、launchd が 0.9.12 で起動し直す。**別の Python** で作り直したなら、古いサーバーは版を読めないことを無視して終わらず、ページが 500 を返し続ける（0.9.10 → 0.9.11 のときの観測）。
   - 導入から2分の後に `spec-dock dashboard service status --json` で `server.version` と `package_version` が `0.9.12`、`running` が true、`restart_pending` が false を確かめる。0.9.12 でなければ（または `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:47800/` が 500 なら）、`launchctl kickstart -k gui/$(id -u)/io.github.chemitaro.spec-dock.dashboard` で一度だけ起動し直し、もう一度 status を確かめる。`dashboard service install` のやり直しは要らない。
   - 0.9.12 のサーバーが動いた後は、版の確認は15秒ごとで、別の Python での作り直しも5秒の確かめの後に終了コード75で終わる。直しの確かめは、次の版の更新のとき（またはここでは確かめない）。service.log（`spec-dock dashboard service status --json` の `state_root` の下）に `exiting 75 to restart` があるかで、どちらで起動し直したかを記録する。
   - 開いているページは読み込み直す。
5. 実画面で確かめること（`http://127.0.0.1:47800/`、PC 1440 × 900 程度とスマホ幅 390 × 844、明・暗）：
   - 版：画面の上の知らせの帯に起動し直しの促しが出ない。`/api/v1/repositories` の `server.version` と `server.installed_version` が 0.9.12。
   - 幅に合わせて並べ直す（#697）：構造の図（`/r/<リポジトリ>/`）と『横断の構造』（`/graph`）の道具の帯の収めるの組に、「整えて収める」（sparkle）と「配置を変えずに収める」の間に新しいアイコンのボタン（`|←→|`）があり、ホバーで「今の幅と倍率に合わせて並べ直す」が出る。「整えて収める」で小さく収めた後に拡大してからこのボタンを押すと、倍率は変わらず、0.2 秒ほどで見える幅いっぱいに折り返して並べ直り、横は画面の幅に収まり、見ていた Scope が縦の位置に残る。ズーム・パン・`0` キーの後も配置は保たれ、範囲を変えると既定の配置に戻る。スマホ幅でも同じ組に縦に並び、『表示』メニューは変わらない。
   - 『横断の構造』の「整えて収める」（#698）：範囲『全体』と『これから』で、押すと、兄弟のリポジトリの枠の組み合わせが詰まり、0.9.11 より大きく収まる（右下などの空きが少ない）。画面が落ち着いてから押すとすぐに描く。読み込み直してすぐに押しても画面は止まらず（パン・ズームができ、ボタンは待ちの表示）、数秒で描く。押した操作が捨てられない（続けて範囲を変えなければ必ず描く）。
   - スマホの直し（#695）：スマホ幅（またはスマホの実機）で「整えて収める」の後、動きの終わりにちらつきや二重の動きがない。ウィンドウの高さだけを少し変えても配置は選び直されない（カメラだけ合う）。PC でも、高さだけを少し変えたとき配置は変わらない。
   - 『横断の構造』「全体」の軽さ（#699）：スマホの実機（iPhone の Safari、Tailscale の URL）で範囲『全体』を開き、拡大・縮小・パン・「整えて収める」を繰り返しても「問題が繰り返し起きました」で落ちない。小さく見える倍率では部品が中身のない形で描かれ、拡大すると見える部品が詳しく描かれる。Worker が止まった後の最初の「整えて収める」は6秒ほどかかるが画面は止まらない。PC の見た目と振る舞いは 0.9.11 と同じ（中身のない形にならない）。
   - 横スクロールがなく、ブラウザーのコンソールにエラーがない。
6. 各リポジトリの `installation update`：**必須ではない**。
   - 0.9.12 の inventory は 0.9.11〜0.9.0 のバイトを `known_old_sha256` で受け入れる。S-04 で、版のファイルが 0.9.11（spec-dock の main、orca-telegram）と 0.9.0（orca-web、company-os）のチェックアウトが 0.9.12 の wheel で valid=true になることを確かめた。
   - 直しと機能はパッケージ（常駐のサーバーとダッシュボードの画面）が届ける。配布資産で変わるのは migration.md、版のファイル、reference_cli.md だけ。
   - 版をそろえたいときだけ、パッケージを 0.9.12 にしてから各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行し、通常の PR でコミットする。この repo の dogfood は、この PR で 0.9.12 になる（reference_cli.md の dogfood の写しは #694 で済み）。
7. `spec-dock work finish iss-700`（統括）。

### 次の版の移行の注記に要る契約の変更

なし（前面の `serve` の `installed_version` が `null` になりうることは 0.9.12 の節に書いた）。


## Verification

- 最終品質ゲート iss-00700-fqg-1 attempt 1（24b58738e）：**合格**。
  - レビュー（quality-gate-reviewer opus / medium、second opinion なし）：P0〜P3 0、coverage complete。範囲は `2d0b70f55..24b58738e`。
  - `make lint`：exit 0。`uv run pytest`：exit 0（4724 passed / 7 skipped、32分41秒）。
  - closure：worktree の `.workbench/final-quality-gate/iss-00700-fqg-1/closure.md`（Git の外）。
  - 区切りのレビューは、計画どおりなし。記録だけのコミットはない（記録は Git の外）。
- S-04 の wheel の確かめは上の Outcome。
- PR #701（https://github.com/chemitaro/spec-dock/pull/701）：head は 24b58738e（合格のコミット）。記録のコミットはない。CI は合格。observer の結果は exit 0、observable_ci PASS、merge_readiness READY（2026-11-30T01:09Z UTC、coverage ACTIONS_AND_COMMIT_STATUSES）。マージは統括。

## 逸脱と判断

- 仕様のレビューの P2（round-1、test_issue688 の2つの検査）は、意味を変えない解釈として実装担当に渡し、その2つだけを緩めた（レビュー記録）。
- 0.9.11 の節には注を足さなかった（requirement.cue の decisions）。
- plan.cue の S-02・S-03 の status は、Codex のサンドボックスが canonical に書けないので、タスク担当が done にした。
- そのほかの逸脱なし（実装担当は計画どおり Codex GPT-6.2 Sol / medium）。

## Residual Risks / Follow-ups

- `work finish iss-00700` は実行していない（マージの後に統括が行う）。
- 0.9.11 → 0.9.12 の更新で uv がツールの venv を別の Python で作り直すと、0.9.11 の常駐のサーバーは自動で起動し直さない（#694 の直しは 0.9.12 のサーバーから効く）。手順4の `launchctl kickstart -k` で一度起動し直す。
- 各 PR の既知の残り（実機の iOS Safari で確かめていない、スマホの範囲『全体』のメモリーが約 491MB、Worker が止まった後の最初の押下がおよそ6秒、まれに数秒止まる）は iss-00690・iss-00693・iss-00696 の report のとおりで、この版で変わらない。
