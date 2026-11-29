---
種別: レポート（Issue）
ID: "iss-00690"
関連GitHub: ["#690"]
最終更新: "2026-11-29"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## 調査（2026-11-29、タスク担当）

### 再現の環境

- 実機（iOS Safari）は使えない。Mac に iOS シミュレーターの実行環境がなく、入れるのは範囲外と判断した。
- Playwright 1.49.1 の WebKit と Chromium（headless）。`devices["iPhone 13"]`（DPR 3、タッチ、モバイル）で、図の領域を 390×664 にし、高さの変化は 390×664 ⇄ 390×740（差は約 11%、アドレスバーの出入りの模擬）。
- 比べたサーバー：v0.9.10（タグから一時の venv に入れたもの）と、0.9.11（worktree の main 6630d8b84）を、写した状態の置き場と別のポートで `--offline` で立てた（どちらも Orca の印はなし）。常駐の 0.9.11（Orca の印あり）でも測った。データは本人の 10 リポジトリ（この report には名前を書かない）。
- スクリプトと生の数：worktree の `.workbench/coding-task/iss-00690/repro/`（`probe.mjs`、`mem.mjs`、`anim.mjs`、`anims.mjs`）と `.workbench/coding-task/iss-00690/measure-before.md`。

### 測った事実

| 画面・範囲 | 手順 | 0.9.10 | 0.9.11 |
|---|---|---|---|
| 横断の構造・次（既定） | 開く（8 秒後） | WebContent 238MB、DOM 3925 | 233MB、DOM 3920 |
| 横断の構造・今 | 範囲を変える | 404MB、DOM 1.1 万 | 400MB、DOM 1.1 万 |
| 横断の構造・全体 | 範囲を変える | 最大 671MB、DOM 3.2 万 | 最大 680MB、DOM 3.1 万 |
| 横断の構造・全体 | 「整えて収める」×3 | 最大 794MB | 最大 894MB |
| 横断の構造・全体 | その後に高さの変化 ×10 | 793MB | 1156MB |
| 横断の構造・次 | 押した後に高さの変化 ×10 | （探索なし） | measures +1476 |
| 構造の図（1 リポジトリ）・全範囲 | 同じ手順 | 335MB 以下 | 335MB 以下 |

- 開いた直後に無限の描き直しはない（requestAnimationFrame・MutationObserver・routes の回数が止まる）。両版とも同じ。
- **A**：「整えて収める」の動きの終わりに、CSS の transition が一斉に始まる。`document.getAnimations()` のうち transform の transition が、横断の構造・今で 298 個、構造の図・全体で 341 個（150〜400ms 続く）。押す前は、無限の印の animation（Orca の印がないとき 7 個）だけ。原因は `graph/move.js` の `finish()` が、箱の `style.transform` を消すのと `is-arranging`（`transition: none`）を外すのを同じ同期の処理で行うこと。`.gx-box` は `transition: transform .15s`・`opacity .2s` を持つので、次のスタイルの計算で全ての動いた箱に transition が起きる。
- **B**：「整えて収める」の後は、高さだけの変化のたびに `arrange({resize: true})` が幅を探し直す（1 回で 148〜170 回の layout）。Chromium のモバイルの模擬で、横断の構造・今で高さを 10 回変えると、長いタスクが合計 5.5 秒、routes +44、measures +1690。
- **C**：横断の構造・全体は、両版とも DOM が約 3.2 万、world が約 12852×77522 CSS px（倍率 0.047）、開くだけで約 680MB。0.9.10 からある。

### 原因（推定を含む）

- 確実な事実：A と B は 0.9.11（iss-00682、iss-00683）で入った。C は 0.9.10 からある。
- 推定（実機では確かめていない）：iOS の WebKit は transform・opacity を動かす要素を1つずつ合成の層にし、各層の画素を DPR 3 で持つ。A で数百の層が一度にでき、B で探し直しのたびに大量の一時の物ができるので、C の大きな範囲や、端末のメモリーの上限に近いときに、ページのプロセスが落ち、Safari が読み込み直しを繰り返して「問題が繰り返し起きました」になる。最も疑わしいのは A。
- 本人の画面・範囲・時機・端末は、統括が確かめ中。

### 方針（統括の判断、2026-11-29）

A と B を直し、C は範囲外（統括が別の Issue にする）。高さの閾値は 25%（根拠は requirement.cue の R-02）。

## レビュー記録

- 仕様レビュー（spec-reviewer opus / high、standard）：1回目 fail（P1 2、P2 1：往復でカメラを収め直さない、getAnimations の数え方と線のフェード、例の系列）→ 直して 2回目 pass（P0 0、P1 0、P2 1：anim.mjs の数え方を対象の要素ごとに分ける必要。実装担当への依頼で扱う）。2026-11-29。
  - 合格の sha256：requirement.cue `8113c16710ecf2f04c7e2968daa3f447e303bb6c737e7aa4a0ca471848899863`、design.cue `478a95b9c995345e5d6c93bd4925f4674c225a1dc64820ae0e355c6922193d53`、plan.cue `167d133153c9e924a4f7d96c5078ebbc2e529e0fcced2ba2b6a511bf04fc6727`
  - 結果：worktree の `.workbench/spec-review/iss-00690/round-1.json`、`round-2.json`（と `.check.json`、`review-response.md`）

- 最終品質ゲート（quality-gate-reviewer opus / medium、standard、second_opinion none）：キャンペーン iss-00690-fqg1、1回目で合格。合格のコミット `f1824e9d9e93747c31e51e5a40bfc8b43a448396`（main 028ec5813 の取り込みを含む）。レビュー P0〜P3 すべて 0、coverage complete。`make lint` exit 0、`uv run pytest` exit 0（4592 passed、7 skipped）。closure：worktree の `.workbench/final-quality-gate/iss-00690-fqg1/closure.md`。2026-11-29。

## Outcome

実装担当（claude-opus-5-5 / medium、2026-11-29）。開始のコミット 6630d8b84。

- S-01（D-01）`6a36cb824`：`views/graph/move.js` の `finish()` で、各要素の transform・opacity を消した後に `void world.offsetWidth` を1回読み、`is-arranging`（`transition: none`）のままスタイルを確定してから `is-arranging` を外す。node のテスト `tests/js/dashboard_graph_move.mjs`・`tests/unit/presentation/test_dashboard_graph_move.py`（時間で終わる・`finish()` で途中で終わる・`cancel`）。
- S-02（D-02〜D-04）`88740d656`：`graph/arrange.js` に `ARRANGE.heightSlack`（0.25）と `keepsPlan(view, now)`。`graph.js` と `allgraph.js` の `relayout()` の plan の枝で、`keepsPlan` なら `refit()`（高さの記録とカメラだけ。`plan.view` は書き換えない）。横断の構造は `busy()`・`resizePending` のときは今のまま。テストは keepsPlan（node）と、両画面のページのテスト（800→740／900→800、ズームの後、続けた変化で 25% 超え、往復）。
- S-03（D-05）：wheel を一時の venv に入れて直す前（開始のコミットの wheel、47813）と後（HEAD の wheel、47812）を同じ写した状態で立て、WebKit（iPhone 13 の模擬）と Chromium（モバイルの模擬）で測った。コードの変更はない。

### 直す前・後の測定（R-01、R-04）

動かした要素（`.gx-box`・`.gx-frame`・`.gx-clean`・`.ax-repo`）を対象とする CSS の transition の最大数（WebKit、押す前 / 動きの間 / 終わった後）：

| 画面・範囲 | 動かす要素 | 直す前 | 直した後 | 線の層の opacity の戻り（後、数えない） | 無限の印（押す前から、数えない） |
|---|---|---|---|---|---|
| 構造の図・次 | 12 | 0 / 0 / 8 | 0 / 0 / 0 | 4 | 4 |
| 構造の図・今 | 66 | 0 / 0 / 30 | 0 / 0 / 0 | 4 | 4 |
| 構造の図・全体 | 383 | 0 / 0 / 341 | 0 / 0 / 0 | 4 | 4 |
| 横断の構造・次 | 142 | 0 / 0 / 78 | 0 / 0 / 0 | 11 | 4 |
| 横断の構造・今 | 436 | 0 / 0 / 298 | 0 / 0 / 0 | 11 | 4 |
| 横断の構造・全体（2回目の押下） | 1373 | 0 / 0 / 1152 | 0 / 0 / 0 | 13 | 4 |

直す前の数はすべて transform の transition。直した後は、線の層と無限の印を除いた数（その他）が前後とも 0 で、押す前（0）を超えない。横断の構造・全体の1回目の押下は読み込みの途中で待ちになり動きがなかったので、2回目を載せた。

範囲を変え、「整えて収める」×3、高さの変化（390×664 ⇄ 390×740）×10（WebKit の WebContent の RSS、MB）：

| 画面・範囲 | 押した後の最大 前→後 | 高さ×10 の後 前→後 | 高さ×10 の measures / routes の増え 前 | 後 |
|---|---|---|---|---|
| 構造の図・次 | 191→197 | 190→197 | +240 / +10 | +0 / +0 |
| 構造の図・今 | 206→210 | 214→210 | +240 / +10 | +0 / +0 |
| 構造の図・全体 | 337→344 | 358→329 | +240 / +2 | +0 / +0 |
| 横断の構造・次 | 259→254 | 289→254 | +1480 / +20 | +0 / +0 |
| 横断の構造・今 | 436→440 | 481→440 | +1690 / +26 | +0 / +0 |
| 横断の構造・全体 | 920→859 | 1198→734 | +1960 / +10 | +0 / +0 |

- Playwright の crash は前後ともない。高さの変化の後にメモリーは増え続けない（横断の構造・全体で 1198MB → 734MB）。
- 長いタスク（Chromium のモバイルの模擬、`probe.mjs` の全範囲の手順）：構造の図は合計 2070ms → 2236ms、高さ×10 の間は前後とも 0ms。横断の構造は合計 12230ms → 9517ms、高さ×10 の間は「今」で 3490ms → 0ms。measures の増えは「次」+1480・「今」+1690 → +0。横断の構造・全体は、この手順の待ち（6 秒）の間に読み込みが終わらず plan がなかった（前後とも同じで、比べていない）。
- 同じ時間に別の pytest が走っていたので、時間の数は目安。生の数とスクリプトは worktree の `.workbench/coding-task/iss-00690/`（`measure-after.md`、`measure-raw/`、`repro/anim2.mjs`、`repro/run-all.sh`）。

### 逸脱と判断

- 直す前のサーバー：47811 は worktree の editable な `.venv` なので、S-01 の後は直したコードを配っていた。直す前は、開始のコミットを `git archive` で書き出して wheel を作り、一時の venv（`venv-before`）で 47813 に立てた。
- `anim.mjs` を、仕様レビューの P2 に従い、対象の要素（動かした要素、線の層、無限の印、その他）と種類（transition の性質、CSS animation）ごとに数える `anim2.mjs` にした。
- ベースラインの `uv run pytest` は、作業中の変更を読まないよう、開始のコミットを書き出した写し（scratchpad）で、worktree の `.venv` と `PYTHONPATH` をその写しの `src` にして流した。

## Verification

- ベースライン（開始のコミット 6630d8b84 の写し）：`make lint` 合格、`uv run pytest` 4556 passed、7 skipped。前からの失敗はない。
- S-01：`uv run pytest tests/unit/presentation/test_dashboard_graph_move.py` を直す前に流して 2 failed（`remove:is-arranging` が `read:offsetWidth` より先）、直して 4 passed。
- S-02：足したページのテストは直す前に両画面とも 4 failed（構造の図・横断の構造。横断の構造は allgraph.js だけを戻して確かめた）、直して passed。keepsPlan のテストは足す前に失敗し、足して 34 passed。
- 各手順の後：`uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu or motion"` 481 passed（S-01 の後）、503 passed（S-02 の後）。
- 最後（HEAD 88740d656）：`make lint` 合格（ruff check、ruff format、mypy）、`uv run pytest` 4582 passed、7 skipped。
- `spec-dock scope check iss-690`：valid、errors 0、warnings 0。
- 実ブラウザー（S-03）：上の Outcome の表。HEAD の wheel（`uv build --wheel`）を一時の venv に入れ、写した状態の置き場と別のポート 47812 で `--offline` で立てた。測定の後に 47812・47813 を止めた（47810・47811 はタスク担当のもので触っていない）。

## Residual Risks / Follow-ups

- 実機（iOS Safari）では確かめていない。A・B がなくなったことは WebKit の模擬で測った。落ちる原因が C（横断の構造・全体の大きさ、高さの変化の後でも約 730MB）なら、この修正だけでは止まらない。
- PC で、選んだ幅があるときにウィンドウの高さだけを 25% 以下変えると、選び直さずに全体を収め直すようになった（R-02 の意図した変化）。
- C（横断の構造・全体の大きさ）：DOM 約 3.2 万、world 約 12852×77522 CSS px、WebKit の WebContent 約 680MB（開くだけ）。範囲ごと：次 約 3900 の DOM・2104×10964 px・約 235MB、今 約 1.1 万・約 2520×33600 px（押す前）・約 400MB、全体 約 3.2 万・約 12852×77522 px・約 680MB。統括が別の Issue にする。
