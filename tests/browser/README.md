# Browser check for explanation documents

`explanation-check.mjs` checks, in a real headless Chrome with the network blocked, that thin explanation
documents render with the shipped design system (`src/spec_dock/assets/spec_dock/design-system/`) and the
diagram parts bundled in the package (`src/spec_dock/assets/vendor/`). It is a local, optional check
(Epic epic-00425 R-E4); it is not collected by pytest and does not run in CI.

Requirements: Node.js 22 or later (built-in `WebSocket` and `fetch`) and Chrome or Chromium.

```sh
node tests/browser/explanation-check.mjs                       # all scenarios
node tests/browser/explanation-check.mjs --scenario local-http # one scenario
node tests/browser/explanation-check.mjs --design-system spec-dock/design-system  # the dogfood copy
node tests/browser/explanation-check.mjs --file PATH/explanation.html --cdn-from-package
```

Every request that leaves the machine is blocked. Only `file:` URLs and the tool's own `127.0.0.1` server
pass. `--cdn-from-package` (and the scenarios marked below) answer requests to the pinned CDN URLs used by
`ds.js` with the bundled parts, so the standalone-file path is checked without the internet.

| Scenario | Opens | Diagram parts | Expected |
|---|---|---|---|
| `canonical-file` | `file:` under `spec-dock/.canonical/…` | CDN answered from the package | renders; parts from `cdn` |
| `initiatives-file` | `file:` under the `spec-dock/initiatives` link | same | renders |
| `local-http` | local server, page with `<meta name="ds-vendor-base" content="/vendor/">` | served at `/vendor/`; CDN blocked | renders; parts from `local` |
| `local-fallback` | local server, meta pointing to a missing place | CDN answered from the package | renders; parts from `cdn` |
| `offline-standalone` | `file:` | everything blocked | body renders; each diagram shows why it could not load |
| `missing-marked` | tree without `vendor/marked.umd.js` | everything blocked | `__dsState.ready` stays false; the page asks for `installation update` |

A rendering pass requires: `__dsState.ready` and `__plantumlDocumentState.completed`, no uncaught exception,
no `.ds-unknown`, equal counts of fenced `plantuml` blocks, expected, rendered, and figures with one SVG each,
no diagram error, and no horizontal overflow at 390px. Output is one JSON line per scenario and a final
`VALIDATED` or `FAILED`. Chrome is started with `--disable-features=MacAppCodeSignClone` and closed with CDP
`Browser.close`.

## 工程表の配布試験（iss-00759）

macOS の Google Chrome、Python 3.11、uv を使う。リポジトリ直下で、未使用の出力先を指定する。
Chrome を起動する最後の行はサンドボックス外で実行する。Chrome は自動化専用の一時プロファイルで起動し、CDP の Browser.close で終了する。

```sh
d="$(mktemp -d "$PWD/.workbench/gantt.XXXXXX")"
uv build --wheel --out-dir "$d/dist"
uv venv --python 3.11 "$d/env"
uv pip install --python "$d/env/bin/python" "$d"/dist/*.whl pytest playwright
"$d/env/bin/python" -m tests.browser.gantt "$d"
```

wheel の site-packages からロードしたことを確認し、一時の HOME、登録簿、人工のスナップショット、固定時計で DashboardServer と印の配信を loopback の空きポートに起動する。Git の読み取り結果は人工の StructureFacts に置き換える。通常のアプリが取得する設定・購読と同じ経路で模擬通知を渡す。実際の Orca、GitHub、利用中のカタログは使わない。

明暗・通常幅と狭幅で構造の図と工程表の PNG を比較する。計測は 1440×900、キャッシュ無効、人工537件、6体、指揮5組。初期はナビゲーション開始、操作は入力時の performance.now() を起点に、対象の行・線・印が反映された次の requestAnimationFrame までを測る。通知は操作の間に同期的に差し込み、保持・復帰も検査する。各3回のミリ秒、50ms を超えたフレーム間隔の回数と最長、中央値と最大値を標準出力に出す。通常の pytest では Chrome は起動しない。

### iss-00776 の比較と再撮影

上の4コマンドを clean な各候補で実行する。基点は `708f15795` の wheel と S-01（`8fdcdf0d8`）の試験、候補は実装完了時の wheel と試験を組にする。各実行は別の出力先を使う。試験は読み込んだ site-packages の JS・CSS をソースと照合する。標準出力に機材・Chrome と各3回の時間、出力先に `run.json`、各 PNG と同名の `.state.json`（範囲、開閉、選択、スクロール座標、指揮、実行環境）、個別の計測 JSON を保存する。エラー時には例外と対象の番号・実辺をログで確認する。

- `density` は全体へ切り替え全展開を1回押す。候補の `individual` は続けて #4、22、58、59、218、219 の配置ボタンを開く。基点は全展開時に既に個別印6体が開く。高さは行だけでなく軸と配置欄を含む。完全行のうち Scope だけの数は `visibleScopes`。末尾への移動は縦横とも実際のスクロール限界で確認する。
- `selection-{row,column,cell,bar}` は crowd の #34 と第3列。実クリックで網掛けの端、見出し、依存、詳細を確認し、明暗の PNG で交点・単独の帯・背景・格子を検査する。凡例は `[data-help]` だけ。閉・開・Escape の PNG と HTML は `legend-*`。狭幅では `[data-act="view"]` の後に `[role="menuitemradio"][data-range="all"]`、広幅では `.tools-pc [data-range="all"]` を押す。
- `crowd-13` は7件の鎖、34 は前後各4件、77 は7本の合流、85 は別 Epic から上向きに受ける例。`.gt-relations summary` を開き、`[data-bundle]` から1束ずつ追う。対応する `.gt-link[data-route]` が前面に出る。写しは `focus-*`。座標は SVG の回転を画面座標に戻し、実バーと照合する。矢尻位置、余計な折れ、矢尻欠落、破線の反転、格子の重ね順を崩した5例は検査が拒否し、復元後は通ることを確認する。
- 別依頼の写しでは新しい環境を使い、元の撮影用ファイルは読み取り専用とする。行は `.gt-row[data-number="60"] .gt-name` または同じ行の `.gt-box`。空きセルは位置選択なので行の中央を押さない。親は `[data-toggle]`、配置は `[data-agents]`、個別印は同じ `.gt-unit` の `.gt-marks .orca-mark`。欠落行は `[data-row="outside-999"]`。依存の実端は `data-pairs`（例 `59→58`）、次数は `.is-p1` と `.is-p2`、終了は `.is-done`。#60 で #59→#58 の細い破線を確認し、#4 は出側の例として扱う。選択変更後は対象行の `data-highlight="selected"` と詳細、必要な線と印、次の描画フレームを待つ。旧資料の再制作・公開はこの試験には含まない。

### iss-00779 の枠と進捗

上の配布試験を基点 `d33e3df9a` と候補の各 clean SHA で別々に実行する。最後のコマンドの標準出力と終了値を残す。Chrome の起動引数には `--disable-features=MacAppCodeSignClone` を指定済み。基点の `density.json` と `individual.json` は完全表示23列。候補は番号列の総数も `totalColumns` に出し、総数が23未満なら全列が見えることを検査する。

- 候補の人工例は `/r/github.com/o/progress/gantt`。全体・全展開で #10 を軸の下へスクロールし、配置の反映と描画を待つ。`progress-{1440,390}-{light,dark}.png` と同名の `.state.json`、14枠の計算色・矩形・文字の `.json` を保存する。#11 は取りやめを含む閉じ待ち、#21 は同じ1/2で完了、#30 は2/2で閉じ待ち、#41 は1/4。構造の図は末尾 `-graph`、その選択は `-graph-selected`。同じ番号の状態印と四辺を照合する。
- #20 の開閉と終了 Issue の集約、固定列の縮小、#21 の選択・凡例・「選択へ」の後が `-selected`。解除して「これから」から全体に戻した写しは `-restored`。固定列の幅は最小216px（画面内に表を1列確保）。補助情報は行のフォーカスと行の情報で確認できる。
- colors で #218 を選び、#4 の展開・畳み・再展開を `endpoints-{expanded,folded,reopened}-幅-テーマ.png` に保存する。58→218 と59→218 が畳んだときだけ欄外2対になり、内訳から追える。crowd の #85 で #80 を畳んだ `crowd-proxy.png` は表内の代理1個。基点の試験にこれらの追加撮影はない。
