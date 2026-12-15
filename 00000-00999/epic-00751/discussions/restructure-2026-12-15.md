# 組み替え（2026-12-15）

本人の決定（init-00749/discussions/owner-decision-04.md）で Milestone は作らず、Gantt Chart だけを足すことになった。題名を変えた。この Scope の requirement・design・plan の中の Milestone の基盤（取得・ID・順序のメタデータ・系列の検査・書き込みの CLI）は外す。仕様の書き直しは、画面設計（.workbench/coordinate/gantt-design/）の選択の後に specify で行う。それまでこの Scope の CUE は古い前提の下書きとして扱い、実装の根拠にしない。
- iss-00759 の仕様化で受け入れに入れる（統括の約束、2026-12-15）：工程表の循環のエラー表示と実ブラウザの試験。iss-00761 の同じ版の structure の全体診断を使う（範囲別の nodes だけでは全部の循環が範囲外のとき見逃す）。依存 iss-00759 → iss-00761 を追加済み。
