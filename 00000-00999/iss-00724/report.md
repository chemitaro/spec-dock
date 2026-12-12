---
種別: レポート（Issue）
ID: "iss-00724"
関連GitHub: ["#724"]
最終更新: "2026-12-12"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

- S-01（c41169b40）：`views/graph/command.js` に `summaryKey`（最上位の generatedAt と connection.checkedAt だけを除いた JSON。WeakMap で覚える）を足し、`commandKey` と `views/allgraph/command.js` の `crossKey` の要約の部分をこれにした。時刻だけが違う新しい要約では、構造の図・横断の構造とも指揮の線・帯の層を作り直さない。
  - 既存のテストの期待を3つ改めた（R-01 の意味どおり）：同じ中身の別オブジェクトの要約で鍵が同じ（graph と allgraph の key の検査）、next の画面の `copied` の線の層が同じ要素。横断の構造の F-05（帯の形の作り直しは同じ入力で2回まで）の「別の要約で数え直す」手順は、中身の違う要約（枝の名前が違う）にした。- S-02（74f23b388）：`createMotion` に長いタスクの見張り（`watchBusy`。PerformanceObserver の longtask、既定 window 5000・enter 1000・calm 10000・leave 250）を足し、`state()` に `busy` を足した。`graph.css` に is-busy の4つの規則（data-ph 0 以外を display: none、data-ph 0 を animation なし・opacity 1、波紋を止めた輪、cr-b を隠す）。graph.js・allgraph.js の呼び出しは変えていない。
  - テスト：`tests/js/dashboard_graph_command_busy.mjs`（偽の時計・見張り）で付け外し、窓、静かな時間、F-01（見張りなし・投げる・PerformanceObserver なし・longtask なし）、F-02。画面の偽の DOM（`fake_motion.mjs` に偽の longtask の見張りを足した）で、構造の図と横断の構造とも、is-busy が付いても図の HTML と層の要素が同じ（作り直さない）、作り直しても is-busy が残る、dispose で外れて見張りが止まる。CSS の規則の検査。既存の `state()` の全体を比べる検査4つに `busy: False` を足した。
- S-03（実ブラウザー。コードの変更なし）：下の「S-03 実ブラウザーの確かめ」。is-busy の閾値は既定の値（窓5秒・合計1000ms で付け、直近10秒・250ms 未満で外す）のまま決めた。負荷のない状態（CPU の絞りなし）では、要約が毎回変わる最も重い場合でも付かず、CPU を6倍に絞ると付いたため、調整の理由がない。

### S-03 実ブラウザーの確かめ（T-05）

- 環境：HEAD `74f23b388` から `uv build --wheel`（spec_dock-0.9.14、worktree の外の一時の場所）、一時の venv に入れ、`dashboard serve --port 51870 --state-root <一時の状態の場所>` で起動（`XDG_CONFIG_HOME` も一時の空の場所）。状態の場所には、本番の登録（canonical-registry.json の catalogs。scheduler は除く）と構造のスナップショットの写しを置き、14のリポジトリの横断の構造を本番と同じ大きさで開いた。本番のサービス :47800、本番の状態の記録、利用者の環境の spec-dock は使っていない・変えていない。ブラウザーは `--disable-features=MacAppCodeSignClone` で自分で起動した headless の Chrome（一時のプロファイル、CDP、終わりに `Browser.close`）。測ったときの PC の負荷平均は 34〜52。
- Orca の要約：orca-web は別の番号の Origin を拒むため、CDP の `Fetch` で 8791 への要求を横取りした。`/embed/*` は orca-web の本物のファイル、要約は本物の要約（ワークツリー222、エージェント233、親のある13）を1回読んで凍らせた写しを返した。「times」は読むたびに generatedAt と connection.checkedAt だけを新しくし、「since」はそれに加えて親のあるエージェント1人の since を読むたびに変える（線を毎回作り直させる、生きた画面の最も重い場合）。横断の構造の線は71本、流れる線5本（点の絵 60枚）、波紋3。
- (a) 絞りなしで30秒：times で長いタスク1回（176ms）、since で0回。どちらも is-busy は付かなかった（250ms ごとの見本 120 回とも付かない）。点の絵は60枚すべて表示。合成の層（トレースの LayerTreeHostImpl のスナップショットの層の数）は 234。
- (b) `Emulation.setCPUThrottlingRate` 6、要約は since：29.6秒で is-busy が付いた（その間の長いタスク7回・合計1665ms・最大1128ms）。付いている間、表示される点の絵は 60 → 5（線1本に1枚）、合成の層は 234 → 76。絞りを1に戻すと次の確かめ（1.0秒後）で外れ、絵は60枚・層は234に戻った。写し：`20261212t024512z--iss-00724-s03-b-busy-throttled.png`（付いている間）、`20261212t024511z--iss-00724-s03-a-normal.png`（絞りなし）。
- (c) MutationObserver（`.gx-world` の子の `.gx-cmd`・`.gx-cmd-top`・`.gx-band` の出入り）：times の要約を4回知らせた40秒で、線の層の作り直しは0回（run4）。since に切り替えると、知らせるたびに作り直した（run3：since 2回で作り直し2回＋下の印の幅による1回）。
  - 別の測り（run3）で、times の45秒にも作り直しが3回あった。同じ時刻に、エージェントの印の経過時間の表示（例「9m」→「10m」）が変わっていた（run4 で印の書き換えを記録）。印の幅は commandKey・crossKey の marks（測った幅）に入るため、幅が変わると線を作り直す。要約の時刻ではなく、時間の経過による印の幅の変化で、R-01 の範囲の外（Residual Risks に記録）。
- 数（`artifacts/20261212t024513z--iss-00724-s03-measurements.json`）：run2（a・a-since・c・b）、run3（c2）、run4（diag）。LayerTree の事象は headless の Chrome では来なかったため、層の数は Tracing（`disabled-by-default-devtools.timeline.layers`、`disabled-by-default-cc.debug`）の最後のスナップショットの active_tree.layers の数で数えた。

## Verification

- 基準（開始コミット 5951979f4）：`uv run pytest tests/unit/presentation -k "command or motion"` 191 passed、`make lint` 合格。全体の pytest は iss-00721 の FQG の結果を引用（tests/cli_runtime/test_os_support_retirement.py の9件が Python 3.15 で失敗、3.11 で合格）。
- S-01：新しいテストが実装前に失敗することを確かめた（鍵の node の検査17件、画面の検査2件）。実装後 `uv run pytest tests/unit/presentation -k "command or motion"` 208 passed、`uv run pytest tests/unit/presentation` 735 passed、`make lint` 合格。
- S-02：新しいテストが実装前に失敗することを確かめた（単体7件、画面2件）。実装後 `uv run pytest tests/unit/presentation -k "command or motion"` 218 passed、`uv run pytest tests/unit/presentation` 745 passed、`make lint` 合格。
- S-03：上の「S-03 実ブラウザーの確かめ」のとおり (a)(b)(c) を確かめた。
- 最終品質ゲート（2026-12-12、キャンペーン iss-00724-fqg-1、attempt 1 で合格）：合格したコミット `74f23b388dd60964411bcebfb8ad9cbaacc152e4`（範囲 5951979f4..74f23b3）。quality-gate-reviewer（review-run、anthropic / claude-opus-5-5 / low、subscription）が pass、P0 0・P1 0・P2 0・P3 0、coverage complete（追加の観点：iss-00646 の方針、鍵から読まれる項目の漏れ、改めた既存のテストの期待）。`make lint` exit 0。`uv run pytest` は 9 failed・4842 passed・7 skipped で、失敗は tests/cli_runtime/test_os_support_retirement.py の9件だけ（Python 3.15 の環境による既存の失敗。同じ HEAD を 3.11 で 11 passed）。決めた扱いどおり合格とし、PR の Provider CI（3.11）を証拠にする。記録：worktree の `.workbench/final-quality-gate/iss-00724-fqg-1/closure.md`。

## Residual Risks / Follow-ups

- 指揮の線は、要約の時刻では作り直さなくなったが、エージェントの印の経過時間の表示の幅が変わると（分の桁が増えるなど）作り直す（S-03 の (c)。14のリポジトリ・エージェント233で、45秒に3回ほど）。減らすには、印の幅の測りを丸める、または幅が変わっても線の端が動かない形にする別の Issue が要る。
- is-busy はページ自身の長いタスクを合図にする。S-03 では、要約が変わらない間はページの主スレッドの仕事がほとんどなく、CPU を6倍に絞っても60秒で長いタスクは2回・合計126ms で付かなかった（run1：要約は times、`artifacts/20261212t024555z--iss-00724-s03-run1-times-throttled.json`）。合成のスレッドや GPU だけが詰まる重さでは付かない（要件の decisions のとおり、OS の負荷はブラウザーから読めない）。
- S-03 の測りは、PC の負荷平均 34〜52 の下、本物の要約を凍らせた写しで行った。

## レビュー記録

### 仕様の自己確認（self-check、2026-12-12）

- 保証レベル light のため、独立した仕様レビューの代わりに自己確認とした。
- 確かめたこと：`spec-dock scope check iss-724`（errors 0、warnings 0）。要件・失敗の条件と設計・手順・テストの対応（R-01→D-01/S-01,S-03/T-01,T-02,T-05、R-02→D-02,D-03/S-02,S-03/T-03〜T-05、F-01,F-02→D-02/S-02/T-03、F-03→D-03/S-02/T-04）。すべてに対応がある。iss-00646 の方針（合成スレッドだけで動く）と矛盾しないこと。
- 固定した文書（sha256。仕様は Git で扱わないため）：
  - requirement.cue `f2eef15d58f807789a68e1f2e62b416ebd5c850ab8ee1292c0c50c2b38452787`
  - design.cue `a2126fb537f091c7c8aa1f91c0d247c4f77a6bae6702ec4edfaf320ac3800dac`
  - plan.cue `b5eefed1ae2e06f49eed408fe1d1ba7aa4bc46537d993e66977d822fecae9ab3`
