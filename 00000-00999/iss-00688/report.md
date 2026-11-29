---
種別: レポート（Issue）
ID: "iss-00688"
関連GitHub: ["#688"]
最終更新: "2026-11-29"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

- 仕様のレビュー round-1（spec-reviewer opus / high、standard、固定 a80fad692（S-01 の後、clean）と sha256）：**合格**。P0 0、P1 0、P2 0、P3 1（R-03 の受入れ条件2と T-03 の「0.9.9〜0.9.0」は、挙げたテストが実際には 0.9.9〜0.8.0 の consumer を確かめる。挙げたテストをすべて流せば受入れは成り立つので、記録だけにした）。結果 worktree の `.workbench/spec-review/iss-00688/round-1.json`、検査 `round-1.check.json`（valid、status pass）。
- 合格した文書の sha256：requirement.cue `4803cc13e8b65e37ed72c8146a8a3d9ecfc6f3ed964a3c4167d5ddd5eae9f086`、design.cue `13e916b8ace15018fed87996e636e1a184534aa2df98031154ef5af4117e9b73`、plan.cue（S-01 の status を done にした後）`59612a8d4f00712166882cab4d41c91a802726a6d5cd0b1cb70073a6ec13fd32`（以後 plan.cue は手順の status だけを書き換える）。

## Outcome

SpecDock 0.9.11 のリリースの変更を作った（`git diff bf04b804a 7d1dbf962`、11ファイル）。機能のコード（ダッシュボード、ランタイム）は変えていない。

- S-01（タスク担当、a80fad692）：`migration.md`（提供側と dogfood はバイト一致）の「## 0.9.10 への更新」の直後に「## 0.9.11 への更新」を足した。中身は iss-00682・iss-00683・iss-00685 の要件と report.md、`git diff v0.9.10 bf04b804a`。0.9.10 からは配布資産が2つ（migration.md、版のファイル）だけ変わる（`git diff --stat v0.9.10 bf04b804a -- src/spec_dock/assets/spec_dock src/spec_dock/assets/install_root src/spec_dock/assets/static-inventory.json` が空）。0.9.10 の節には注を足していない（0.9.11 で変わる記述がない）。
- S-02（実装担当、a02c28276）：版を 0.9.11 にし（`pyproject.toml`、`uv.lock`、版のファイルの提供側と dogfood）、`test_issue675_release_0_9_10.py` の版固定を外した。
- S-03（実装担当、7d1dbf962）：`static-inventory.json` の2行の `sha256` を今のハッシュ（migration.md `d4ed2d81…`、版のファイル `afb95cbb…`）にし、v0.9.10 のバイトのハッシュ（`5a8a1108…`、`cd8f34a6…`）を `known_old_sha256` の末尾に足した。fixture `tests/fixtures/issue688/` の2つは v0.9.10 のタグのバイトと一致する（タスク担当が `cmp` で確かめた）。統合テスト `tests/integration/test_issue688_release_0_9_11.py`（版、節の語、0.9.11 の節より前が v0.9.10 のバイトと同じ、inventory、0.9.10 の consumer の `installation update` で2つだけ変わる）。
- S-04（タスク担当）：`git archive 7d1dbf962` を `/private/tmp/sd688-s04-1795912134/src` に展開して作った wheel `spec_dock-0.9.11-py3-none-any.whl`（sha256 `fba07fb965e2f5f54b445a5ba2475854366a4a6deb9c7af6b14e9dab176a8d3a`）を隔離した一時の venv（Python 3.12）に入れ、`spec-dock --version` が `spec-dock 0.9.11` を返した。同じ venv で `canonical check --dry-run --offline --json` が、この worktree（版のファイル 0.9.11）、spec-dock の main のチェックアウト（0.9.10）、orca-web と company-os（0.9.0）で valid=true、failures=0。道具の環境は 0.9.10 のまま（`spec-dock --version`）。

### 実装担当

- Codex GPT-6.2 Sol / medium（dispatch ctx_3136c3a48ae9、launch.effective：codex・gpt-6.2-sol・medium、計画と一致）。確認の画面で止まらず、S-02・S-03 を1回で終えた。
- 基準（a80fad692）：リリースの統合テストは、S-01 で migration.md のバイトが変わったことによる inventory の不一致で収集エラー（exit 2、既知）。実装後：指定の12ファイル 39 passed、`-k release` 86 passed、`uv lock --check`、`make lint`、`scope check` 合格。記録は worktree の `.workbench/implement/iss-00688/start.md`。

### マージの後の手順（統括）

0.9.10 の実際の手順から書いた。根拠：v0.9.10 は PR #680 のマージのコミット 836d52501 を指し、`.github/workflows/release-tag.yml` が main への push で `pyproject.toml` の版の変化を見て自動で作った（iss-00675 の report.md）。常駐のダッシュボードの扱いは `docs/reference_cli.md` の C59・C60 と「版の更新」の項。

1. タグ：この PR をマージすると、`release-tag.yml` が `v0.9.11` を**自動で**そのマージのコミットに作る。手でタグを作らない。`git fetch --tags origin` の後に `git rev-parse v0.9.11^{commit}` がマージのコミットと一致することを確かめる（`gh run list --workflow release-tag.yml --limit 1`）。ワークフローが失敗したときだけ、`git tag v0.9.11 <マージのコミット>` と `git push origin refs/tags/v0.9.11`。
2. wheel：タグのきれいな取り出しから作る。`mkdir -p /private/tmp/spec-dock-v0.9.11-src && git archive --prefix=src/ v0.9.11 | tar -x -C /private/tmp/spec-dock-v0.9.11-src`、続けて `cd /private/tmp/spec-dock-v0.9.11-src/src && uv build --wheel --out-dir /private/tmp/spec-dock-v0.9.11-dist`。中身はこの PR の head と同じなので、sha256 は S-04 の値と同じになるとは限らない（build の時刻）が、`spec-dock --version` は 0.9.11。
3. 導入：`uv tool install --force /private/tmp/spec-dock-v0.9.11-dist/spec_dock-0.9.11-py3-none-any.whl`、`spec-dock --version` が `spec-dock 0.9.11`。リリースしたタグの wheel だけを入れる。
4. ダッシュボードの再起動：常駐（launchd、`io.github.chemitaro.spec-dock.dashboard`、番号 47800、Tailscale あり）は60秒ごとの版の確認で、版が変わると終了コード75で終わり、launchd が新しい版で起動し直す（`dashboard service install` のやり直しは要らない）。導入から1〜2分の後に `spec-dock dashboard service status --json` で `server.version` が `0.9.11`、`running` が true、`restart_pending` が false を確かめる。2分を過ぎても古い版のままなら `launchctl kickstart -k gui/$(id -u)/io.github.chemitaro.spec-dock.dashboard` で起動し直す。開いているページは読み込み直す。
5. 実画面で確かめること（`http://127.0.0.1:47800/`、PC 1440 × 900 程度とスマホ幅 390 × 844、明・暗）：
   - 構造の図（`/r/<リポジトリ>/`）と『横断の構造』（`/graph`）の帯で、「整えて収める」（sparkle）、形（入れ子・木。構造の図だけ）、範囲（全体・いま・これから）が文字のないアイコンだけで、ホバーで名前（title）が出る。形は入れ子・木の2つで、選んだ方が強調される。『これから』は sparkle でない新しいアイコン。
   - 「整えて収める」を押すと 0.2 秒ほどで並べ直り、構造の図は画面の比率に合う幅、『横断の構造』は兄弟のリポジトリが横に並んで、前より大きく収まる。`0` キーと「配置を変えずに収める」は配置を変えない。拡大・縮小・100% の後も配置は保たれる。
   - スマホ幅では、形と範囲が『表示』ボタン1つにまとまり、開くとアイコンと名前のメニュー、選んでいるものに印。選ぶとメニューが閉じて切り替わる。Esc で閉じる。
   - 横スクロールがなく、ブラウザーのエラーがない。範囲『全体』で押すと数秒止まることがある（既知。iss-00683 の Residual Risks）。
6. 各リポジトリの `installation update`：**必須ではない**。
   - 0.9.11 の inventory は 0.9.10〜0.9.0 のバイトを `known_old_sha256` で受け入れる。S-04 で、版のファイルが 0.9.10（spec-dock の main）と 0.9.0（orca-web、company-os）のチェックアウトが 0.9.11 の wheel で valid=true になることを確かめた。
   - 機能はパッケージ（ダッシュボードの画面）が届ける。配布資産で変わるのは migration.md と版のファイルだけ。
   - 版をそろえたいときだけ、パッケージを 0.9.11 にしてから各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行し、通常の PR でコミットする。この repo の dogfood は、この PR で 0.9.11 になる。
7. `spec-dock work finish iss-688`（統括）。

### 次の版の移行の注記に要る契約の変更

なし。


## Verification

- 最終品質ゲート iss-00688-fqg-1 attempt 1（7d1dbf962）：**合格**。
  - レビュー（quality-gate-reviewer opus / medium、second opinion なし）：P0〜P3 0、coverage complete。範囲は `bf04b804a..7d1dbf962`。
  - `make lint`：exit 0。`uv run pytest`：exit 0（4556 passed / 7 skipped、34分53秒）。
  - closure：worktree の `.workbench/final-quality-gate/iss-00688-fqg-1/closure.md`（Git の外）。
  - 区切りのレビューは、計画どおりなし。記録だけのコミットはない（記録は Git の外）。
- S-04 の wheel の確かめは上の Outcome。
- PR #689（https://github.com/chemitaro/spec-dock/pull/689）：head は 7d1dbf962（合格のコミット）。記録のコミットはない。CI は合格。observer の結果は exit 0、observable_ci PASS、merge_readiness READY（2026-11-29T01:19Z UTC）。マージは統括。

## 逸脱と判断

- 仕様のレビューの P3（round-1、旧版の範囲の表記）は、受け入れに影響しないので記録だけにした。
- 0.9.10 の節には注を足さなかった（0.9.11 で変わる記述がない。requirement.cue の decisions）。
- 逸脱なし（実装担当は計画どおり Codex GPT-6.2 Sol / medium）。

## Residual Risks / Follow-ups

- `work finish iss-00688` は実行していない（マージの後に統括が行う）。
- マージの後のタグの確かめ、wheel、導入、ダッシュボードの再起動、実画面の確かめ、必要なら配布資産の更新は、統括が行う（上の手順）。
- 範囲『全体』で「整えて収める」を押すと数秒止まること（iss-00683 の Residual Risks）は、0.9.11 の既知の振る舞いとして migration.md に書いた。
