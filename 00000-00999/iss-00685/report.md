---
種別: レポート（Issue）
ID: "iss-00685"
関連GitHub: ["#685"]
最終更新: "2026-11-29"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

- 仕様のレビュー round-1（spec-reviewer opus / high、standard、sha256 で固定、開始のコミット 0de029617）：**合格**。P0/P1 0、P2 2、P3 1。結果は worktree の `.workbench/spec-review/iss-00685/round-1.json`、検査 `round-1.check.json`（valid、status pass）。
  - P2（形を押す今のテスト）：`[data-act="mode"]` の最初を押して反転させる今のテスト（golden、arrange_screen）は、選ばれていない方のボタン（`[data-act="mode"][aria-pressed="false"]`）を押すように直す。golden はその直した手順で作り直し、帯の外の差分がないことを確かめる。R-06・T-07 の「帯の HTML の確かめを直すほか」に、この押す対象の直しを含めると読む（タスク担当の解釈）。
  - P2（PC の幅に変わったとき）：`restore()` で、開いているのに「表示」ボタンが描かれていない（`getClientRects().length === 0`、container query で隠れている）ときは閉じた状態にする。幅を測らず、隠れているかだけを見る。fake DOM では隠れの判定を差し替えて確かめる（タスク担当の解釈）。
  - P3（アイコンの重なり）：互いに違うことを確かめる対象は、帯の上のボタン（メニューの項目を除く）とする。
- 合格した文書の sha256：requirement.cue `8a091ad53f2353662af8b1f290f96104a7f5f29fecc21b537820a8d103a245da`、design.cue `2b0b46a300b40fc656f15f674109376c725b27cfa5f0751b6888fc0d3ac4ed89`、plan.cue `464fc72a029a6168dd1f12b9fed169f5c20a6837df2f4b299c7e651dff17b6c7`（以後 plan.cue は手順の status だけを書き換える）。

## Outcome

- S-01（95e337fb3）：`core/ui.js` に `ahead`（「これから」）と `sliders`（「表示」）を足した。`draw.js` に `MODES`・`arrangeHtml`・`modesHtml`・`viewMenuHtml` を足し、`rangesHtml` をアイコンだけ（`tool is-icon`、aria-label「見せる範囲：<名前>」、title は今のまま）にした。新しい部品 `views/graph/view_menu.js`（`bindViewMenu`）。`graph.js` の帯をこれらに替え、形は `data-mode` のボタンの形にする（同じ形を押しても変わらない）。画面の Esc はメニューが開いていれば何もしない。`graph.css` に PC/スマホの出し分けとメニューの見た目（今の `--ds-*` だけ）。
- S-02（bb15230a3）：`allgraph.js` の帯を同じ部品にし（`mode: null`、id `ax-view-menu`）、mount と dispose でメニューを作る・外す。横断の構造は範囲の変更の後の描き直しが非同期で2回起きるため、フォーカスの戻し方を直した（下の「逸脱と判断」1）。`allgraph.css` は変えていない（graph.css の `.gx` の規則で足りた）。
- S-03（コードの変更なし。終わりのコミットは bb15230a3）：実ブラウザーの前後の確かめ（下）。

### 実ブラウザーの確かめ（S-03）

- 立て方：前＝0de029617、後＝bb15230a3 から `uv build --wheel` した wheel（どちらも 0.9.10）を、それぞれ一時の venv（`/private/tmp/sd685-venv-{before,after}`、Python 3.12）に入れ、状態の置き場の写し（server.lock・server.json・ログを除く、前後で別の写し）とポート 47851（前）・47852（後）で `spec-dock dashboard serve`。ヘッドレスの Chrome（`--headless=new --disable-features=MacAppCodeSignClone`、CDP `Browser.close` で閉じた）。常駐のダッシュボード 47800 と道具の環境は変えていない。終わった後に一時のサーバーを止めた。
- 対象：本人の環境の1つのリポジトリの構造の図（`/r/<リポジトリ>/`）と横断の構造（`/graph`）。
- スクリプトと結果：worktree の `.workbench/browser/check.mjs`、`.workbench/browser/{before,after}/result.json`、写し（前16枚、後24枚）`.workbench/browser/{before,after}/*.png`（Git の外。`*-bar.png` が帯の切り抜き、`*-menu.png`・`*-menu-crop.png` がメニューを開いた写し）。

| 場面 | 前 | 後 |
|---|---|---|
| 構造の図 1440 × 900 明・暗：`.gx-tools` の幅 | 595px（見えるボタン 9） | 359px（10。形が2つになった） |
| 横断の構造 1440 × 900 明・暗：`.gx-tools` の幅 | 500px（8） | 282px（8） |
| 構造の図 390 × 844 明・暗：`.gx-tools` の高さ | 270px（8） | 170px（5） |
| 横断の構造 390 × 844 明・暗：`.gx-tools` の高さ | 232px（7） | 170px（5） |

- 後の PC：整えて収める・形2つ・範囲3つの `innerText` は空、すべて 32 × 32px。aria-label と title は要件どおり（範囲の title は今の長い説明）。形の aria-pressed は今の形（入れ子）だけ true。整えて収めるにポインターを重ねると、`:hover` のボタンの title は「配置を整えて画面に収める」（ヘッドレスではネイティブの吹き出しは写らないので属性で確かめた）。
- 後のスマホ：形と範囲の個々のボタンは描かれず（getClientRects 0）、「表示」ボタンだけ（aria-label「表示：入れ子・いま」／横断の構造「表示：これから」）。メニューを開くと、構造の図は 168 × 250px、横断の構造は 168 × 146px で、画面の中に収まる。項目はどれも高さ 36px、名前（入れ子・木・全体・いま・これから）が見え、選ばれたもの（入れ子・いま／これから）に aria-checked true と check の印。
- キーボード（スマホ、明・暗、両画面）：fit にフォーカス → Tab で「表示」（`tool:view`）→ Enter で開き、選ばれた最初の項目（構造の図 入れ子、横断の構造 これから）へ → ↓ で次（木／全体）→ Esc で閉じて「表示」へ戻る（aria-expanded false）。
- メニューで「全体」を選ぶと、範囲が全体になり、メニューは閉じ、描き直しの後もフォーカスは「表示」ボタン（両画面）。
- 横のスクロールは、前後・全場面でなし。明・暗は body の地の色（明 rgb(255,255,255)、暗 rgb(17,19,24)）で切り替わりを確かめた。
- ブラウザーのエラー：ページのスクリプトの例外と console.error は 0。ログに出たのは、外の orca-web の埋め込み（ポート 8791）が一時のポートの origin を CORS で断ったものだけで、前（16件）と後（20件）で同じ種類（後は範囲を選び直した分だけ読み込みが多い）。この Issue の変更とは関係しない。

## Verification

- 基準（開始のコミット 0de029617、Python 3.12.11）：`make lint` 合格。`uv run pytest` 4530 passed、7 skipped（34分40秒、既存の失敗なし。worktree を編集しながら走らせるため、開始のコミットの写しと別の venv で実行）。記録は worktree の `.workbench/implement/iss-00685/start.md`、`baseline-{lint,pytest}.log`。
- S-01：新しいテスト（`tests/unit/presentation/test_dashboard_view_menu.py`、ハーネス `tests/js/dashboard_view_menu.mjs`）と直した帯のテストが、実装前に失敗することを確かめた（13 failed、12 errors）。実装後に `uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu"`：471 passed、1 failed（横断の構造の帯のテスト。S-02 で直す範囲）。golden は直した手順（`{act: "mode"}` は aria-pressed false の方を押す）で作り直し、差分は各手順の `tools` だけ（39 件）であることを確かめた（作り直しの書き出しは Orca の run の凡例の2行を含むので、写しの約束どおり除いた）。`make lint` 合格。
- S-02：横断の構造のメニューのテストで、選んだ後のフォーカスが古いボタンに残る不具合を見つけて直した。`uv run pytest tests/unit/presentation/ -k "graph or allgraph or view_menu"` 476 passed。`uv run pytest tests/unit -k "dashboard and not (graph or allgraph or view_menu)"` 455 passed。`make lint` 合格。
- 最後（HEAD bb15230a3）：`make lint` 合格（ruff check、ruff format check、mypy）。`uv run pytest` 4552 passed、7 skipped（33分22秒。基準より 22 件多いのは足したテスト）。ログは worktree の `.workbench/implement/iss-00685/final-{lint,pytest}.log`。
- `spec-dock scope check iss-685`：valid（plan.cue の S-01〜S-03 の status を done にした後）。

- 最終品質ゲート iss-00685-fqg-1（bb15230a3、開始 0de029617）：**合格**。レビュー（quality-gate-reviewer opus / medium、second opinion なし）P0〜P3 0、coverage complete。`make lint` exit 0、`uv run pytest` exit 0（4552 passed、7 skipped、32分31秒）。closure：worktree の `.workbench/final-quality-gate/iss-00685-fqg-1/closure.md`（Git の外）。計画の観点 "accessibility" は契約にないため、e2e-user-flow と、アクセシビリティの review_questions で代えた（タスク担当）。

- PR #687（https://github.com/chemitaro/spec-dock/pull/687）：head は bb15230a3（合格のコミット）。記録のコミットはない。CI は合格（SpecDock check、Provider CI、Commit identity）。observer の結果は exit 0、observable_ci PASS、merge_readiness READY（2026-11-29）。マージは統括。

## 逸脱と判断

1. フォーカスの戻し方（D-03 の「`returnFocus` の印」）：横断の構造は、範囲の変更の後に帯を非同期で2回描き直すため、印を1回の `restore()` で消す形では、2回目の描き直しでフォーカスが落ちた。部品は文書の `focusin`（capture）で「表示」ボタンが最後にフォーカスを持ったかを覚え、`restore()` で、フォーカスが body か外れた要素にある（描き直しで落ちた）ときだけ新しいボタンに戻す。ほかの場所へ移したフォーカスは取らない（テストで確かめた）。外の pointerdown でも覚えを消す。結果として、閉じたままの描き直しでも「表示」ボタンのフォーカスが保たれる（R-05 の範囲内の改善）。
2. `bindViewMenu(root)` は `onEscape` を受け取らない（使う画面がなく、Esc は部品が capture で止め、画面の `onKey` はメニューが開いていれば何もしない）。
3. メニューの見た目の規則はスマホの container query の中に置き、PC には `.tool-view { display: none }` と `.view-menu[hidden] { display: none }` だけを置いた。`allgraph.css` には足す規則がなかった。
4. テストの seam：fake DOM（`tests/js/fake_dom.mjs`）は変えず、新しいハーネスの中で `focus`（activeElement と focusin）、`isConnected`、`getClientRects`（P2 の「描かれていない」を差し替え）、文書の capture の順と stopPropagation を足した。
5. メニューで選ばれている形・範囲を選んだときも、画面は今の範囲と同じく保存と描き直しを行う（値は変わらない。R-02）。
6. 開いている間に選びが帯の外から変わったとき（F-01）は、開いたときの aria-checked の並びと違えば `restore()` で閉じる。

## Residual Risks / Follow-ups
