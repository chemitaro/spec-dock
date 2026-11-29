---
種別: レポート（Issue）
ID: "iss-00692"
関連GitHub: ["#692"]
最終更新: "2026-11-29"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

## レビュー記録

- 仕様のレビュー（spec-reviewer opus / high、standard）：2回目で合格（2026-11-29）。1回目は P1 1件・P2 2件（新しいデータの routing の受け入れ条件、帯のテストの並びの直し、F-01 の判定）を直した。2回目 P0〜P3 すべて 0。
  - 合格の sha256：requirement.cue `3aaafeaed9ea1dfa4a7cf3258186f4a0935b173e39a89b2efab5b60626ed7cf3`、design.cue `d444b31a75c107e774810fa2a7060dec4301291f25ac35c15f976fb1265119d6`、plan.cue `b5a1e5b9c231cf73c92835f72450671fece81d71363a7094d5ca6d078a3bbf0c`
  - 結果：worktree の `.workbench/spec-review/iss-00692/round-1.json`、`round-2.json`（と `.check.json`、`review-response.md`）。P2/P3 の残り 0。

## 実装の記録

- 開始のコミット：`8f507427c453665c42d15c4b24bda0e37edabbbd`（origin/main、PR #695 のマージ）。worktree は Orca の `orca worktree create`、`spec-dock work start iss-692 --branch iss-00692`。
- 実装担当：claude-opus-5-5 / medium（plan の `execution.sessions.impl` と同じ）。最初で唯一のセッション。始める前に3つの仕様の sha256 が合格の値と同じことを確かめた。
- ベースライン（開始のコミット、worktree の `.venv` の Python 3.12）：`make lint` 合格（ruff check・ruff format check・mypy すべて pass）。`uv run pytest` は、全体が長いので、開始のコミットを一時の場所に `git clone --shared` して同じ `.venv` の Python で流した（実装と並べて走らせるため。結果は下に書く）。

### S-01 アイコン fitWidth と帯のボタン（D-01）

- 変更：`core/ui.js` の `ICONS.fitWidth`（`|←→|`、D-01 の path のまま）。`views/graph/draw.js` の `arrangeHtml({disabled, rewrapDisabled = disabled})` が収めるの組を [arrange, rewrap, fit] にする。構造の図の `renderBar` は `rewrapDisabled: o.mode === "tree"`、横断の構造は今のまま `disabled: busy()`（rewrap も一緒に disabled）。
- テスト（T-01）：`test_dashboard_graph_toolbar.py`（組の3つの並びと rewrap の class・title・aria-label・svg だけの中身・木の形で disabled、帯のアイコン 11 個がすべて違う、data-act の並び）、`test_dashboard_allgraph_arrange_screen.py`（組の3つ、アイコン 9 個がすべて違う、読み込みの途中で rewrap が disabled で、終われば外れる）。先に直して 8 件の失敗（Red）を見てから実装した。
- golden：`tests/fixtures/issue614/graph_dom_golden.json` を書き直した。書き出しの道具は Orca の凡例の行も書き込むので、古い写しを元に、各段の `tools` だけを新しいものに置き換えた（39 段）。古い `tools` に rewrap のボタン1つを足したものと新しい `tools` が同じこと、`tools` 以外（world・legend など）が変わらないことを、置き換えのスクリプトで確かめた。golden のテストの説明に iss-00692 の1行を足した。
- 確かめ：`uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu or toolbar or motion"` 503 passed、`make lint` 合格。
- 帯の CSS：今の `.tool-group`・`.tool.is-icon` の規則のまま（D-01。スマホは S-04 で見る）。

### S-02 構造の図の rewrap と plan の種類（D-02、D-03、D-05）

- 変更（`views/graph.js`）：`onClick` に `rewrap`。`rewrap({resize})` は D-03 のとおり（F-02 の隠れたビュー、木の形、F-01 の表示領域と倍率の判定、W = max(1, round(seenWidth ÷ s))、measure 1回で折返しを比べ、同じならカメラも動かさない、違えば描き直し、`anchorOf` と `cameraAfter(true, anchor)`、resize か reduced motion なら即時、それ以外は `animate`）。`arrange()` の plan と `lastArrange` に `kind: "fit"`。「良くない」枝は前の plan の種類を保ち、`width` なら `moved: true` のまま。`relayout()` は `keepsPlan` でなければ種類で `rewrap({resize: true})` か `arrange({resize: true})`。`arrangeAudit().plan` に `kind`。
- テスト（T-02〜T-05）：新しいファイル `tests/unit/presentation/test_dashboard_graph_rewrap_screen.py`（今のハーネス `tests/js/dashboard_graph_arrange_screen.mjs` をそのまま使う。24 件）。先に書いて 18 件の失敗（Red）を見てから実装した。
- 確かめ：`uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu or toolbar or motion"` 527 passed、`make lint` 合格。

### S-03 横断の構造の rewrap と plan の種類（D-02、D-04、D-05）

- 変更（`views/allgraph.js`）：`onClick` に `rewrap`。`rewrap({resize})` は D-04 の手順（resize のとき A.width・深さ・A.height を今に、F-02、busy なら resize のときだけ `A.resizePending` と render、F-01、W = max(1, round(seenWidth ÷ s))、外 = W − 16、`limits` = `bodyWidth(W, 深さ)`、`breaks: null`、`moved: true`、各リポジトリを `layoutRepo`、`draw()`、layout がなく枠の矩形がすべて同じならカメラを動かさない、違えば `anchorOf` と `cameraAfter(true, anchor)`、resize・reduced motion・前の枠なしなら即時、それ以外は `animate`）。`arrange()` の plan と `lastArrange` に `kind: "fit"`、R-09 の枝は前の plan の種類を保ち `width` なら `moved: true`。`relayout()` と `stepLayout()` の待ちの後は、新しい小さな関数 `reapply()`（`kind === "width"` なら `rewrap({resize: true})`、それ以外は `arrange({resize: true})`）。`arrangeAudit().plan` に `kind` と、`width` の plan なら `width`。
- テスト（T-06、T-07）：新しいファイル `tests/unit/presentation/test_dashboard_allgraph_rewrap_screen.py`（23 件）。ハーネス `tests/js/dashboard_allgraph_arrange_screen.mjs` に `{pauseLayouts}` / `{resumeLayouts}`（ページの `stepLayout` の待ちを止めて再開する）を足し、幅の plan のまま「リポジトリが layout を待つ間に幅が変わる」場面を作った（R-04 の3つ目）。テストを書く前に実装を書いてしまったので、元の `allgraph.js`（HEAD）に一時に戻して新しいテストが 18 件失敗する（Red）ことを確かめてから、実装に戻した。
- 確かめ：`uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu or toolbar or motion"` 550 passed、`make lint` 合格。
