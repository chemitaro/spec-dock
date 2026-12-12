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

## Verification

- 基準（開始コミット 5951979f4）：`uv run pytest tests/unit/presentation -k "command or motion"` 191 passed、`make lint` 合格。全体の pytest は iss-00721 の FQG の結果を引用（tests/cli_runtime/test_os_support_retirement.py の9件が Python 3.15 で失敗、3.11 で合格）。
- S-01：新しいテストが実装前に失敗することを確かめた（鍵の node の検査17件、画面の検査2件）。実装後 `uv run pytest tests/unit/presentation -k "command or motion"` 208 passed、`uv run pytest tests/unit/presentation` 735 passed、`make lint` 合格。
- S-02：新しいテストが実装前に失敗することを確かめた（単体7件、画面2件）。実装後 `uv run pytest tests/unit/presentation -k "command or motion"` 218 passed、`uv run pytest tests/unit/presentation` 745 passed、`make lint` 合格。

## Residual Risks / Follow-ups

## レビュー記録

### 仕様の自己確認（self-check、2026-12-12）

- 保証レベル light のため、独立した仕様レビューの代わりに自己確認とした。
- 確かめたこと：`spec-dock scope check iss-724`（errors 0、warnings 0）。要件・失敗の条件と設計・手順・テストの対応（R-01→D-01/S-01,S-03/T-01,T-02,T-05、R-02→D-02,D-03/S-02,S-03/T-03〜T-05、F-01,F-02→D-02/S-02/T-03、F-03→D-03/S-02/T-04）。すべてに対応がある。iss-00646 の方針（合成スレッドだけで動く）と矛盾しないこと。
- 固定した文書（sha256。仕様は Git で扱わないため）：
  - requirement.cue `f2eef15d58f807789a68e1f2e62b416ebd5c850ab8ee1292c0c50c2b38452787`
  - design.cue `a2126fb537f091c7c8aa1f91c0d247c4f77a6bae6702ec4edfaf320ac3800dac`
  - plan.cue `b5eefed1ae2e06f49eed408fe1d1ba7aa4bc46537d993e66977d822fecae9ab3`
