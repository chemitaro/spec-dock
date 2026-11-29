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

## Outcome

## Verification

## Residual Risks / Follow-ups

- C（横断の構造・全体の大きさ）：DOM 約 3.2 万、world 約 12852×77522 CSS px、WebKit の WebContent 約 680MB（開くだけ）。範囲ごと：次 約 3900 の DOM・2104×10964 px・約 235MB、今 約 1.1 万・約 2520×33600 px（押す前）・約 400MB、全体 約 3.2 万・約 12852×77522 px・約 680MB。統括が別の Issue にする。
