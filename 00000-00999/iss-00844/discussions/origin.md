# 発端（2026-12-19、CTO の handoff msg_b648fdaf2853）

本文の書き直しのとき、あるエージェントが `--by` を付けずに `spec-dock todo update` を実行し、履歴にその編集が「人（human）」の操作として残った（taikyohiyou の t-88f2）。答え（answered）と回収（collect）は人とエージェントの区別に依存するので、エージェントの側を明示的で安全にすることを検討してほしい。例：非対話・エージェントの実行では `--by` を必須にする、または省いたら警告する。設計と版は統括に任せる。

## 統括の観測（同じ日）

- `todo add`・`update`・`done` などは `--by {agent,human}` を持ち、省くと human になる（`todo add --help` の Preconditions「A person (--by human, the default)」）。
- 統括自身も同じ誤りをした：t-ncb2 の本文の更新（`todo update --body-file`、`--by` なし）は履歴に「更新 human body」と残った。t-ncb2 と t-d7dh は `todo add --by human` で作った（作ったのはエージェントの統括。本人に頼む todo なので human と取り違えた）。`--by` が「誰が作ったか・誰が操作したか」なのか「誰に頼むか」なのかが、使う側に伝わっていない。
- 既定を変えるのは CLI の外部仕様の変更。人がターミナルから打つ場合と、エージェントが `--json` や `--yes` で打つ場合の両方を設計で扱う。

## 版

0.9.21（統括の判断。0.9.20 は中身が決まって進行中なので入れない）。
