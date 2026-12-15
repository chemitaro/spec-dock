# 本人の決定（第4回）：Milestone は作らず、Gantt Chart だけを足す

- 受領：2026-12-15、CTO の handoff msg_be29d19a7da8 経由。
- 本人の原文（チャット）：「この推奨案を採用したいです。マイルストーンは作成しない、追加しない。ガントチャートのみを追加するようにします。このイニシアチブ・エピック・イシューの依存関係を時系列で可視化する。」
- 第3回の資料（artifacts/milestone-gates.html）の4問はすべて推奨で決定：
  1. 工程表は依存で並べるものだけ。日付と見積もりは扱わない。
  2. 節目は Epic と題名で分かる Issue で表す。新しい種類やラベルは作らない。
  3. GitHub Milestone とは連携しない。
  4. 節目の Issue は、判定する人が中身の完了を確かめてから閉じる。
- init-00749、epic-00750・00751 を組み替える（前の Milestone の基盤と書き込みのコマンドは外す）。
- 次：依存が Epic・Initiative の境界と階層をまたぐときの Gantt Chart の画面設計（Opus 5.5 high、HTML で複数案、実例は taikyohiyou_project を読むだけ）。
