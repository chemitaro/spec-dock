# 発端（2026-12-19、CTO の依頼）

0.9.20 の Dashboard の回答通知（iss-00832）の送信元は、CTO の指示で、この Mac の専用の Orca 端末 `term_a48c320e-96ab-442d-b3a8-5fd41d26dc77`（題名「SpecDock Dashboard 回答通知の送信元」）にした。CTO の Home Chat のセッションは、Orca が `session_caller_chat_not_declarable` で拒否した。チャットは自分の環境からしか名乗れない。

受け取る側から見ると、通知の差出人はこの端末になる。CTO の依頼は「本人の回答を Dashboard が中継した通知だと、文面ではっきりわかるようにする」こと。

いまの文面（design.cue D-02）：

- 件名「SpecDock に回答があります」
- 本文「<repository> <id> の最新の回答を確認してください。 <url>」

直す範囲は、件名と本文の文字列と、それを確かめる試験だけ。送り方と送信元の仕組みは変えない。方針は quick で、レビューとゲートはなし、CI の合格でマージする。
