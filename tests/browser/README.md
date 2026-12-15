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
