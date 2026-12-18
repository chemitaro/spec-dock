# 発端（2026-12-19、CTO の handoff msg_2072e19e5226）

本人の 0.9.19 への感想：todo の詳細の本文が狭い。本文が html-explain の資料のように豊かでなく、ただの Markdown に見える。

CTO の調べ：
- `body.js` はすでに `:::` の部品（callout、details、decision、cards、proscons、compare、summary、steps、flow、sources）と plantuml を描く。
- `.td-body` は `src/spec_dock/assets/dashboard/views/todos.css` で `max-width: 760px`。
- `docs/todo.md` が `:::` の部品を一度も示していないので、エージェントはただの Markdown で書く。

依頼：
1. 広い画面で、本文の読む幅を html-explain の資料の幅くらいに広げる。スマートフォンの配置は保つ。
2. `docs/todo.md`（と CLI の help に書き方の説明があればそこも）に、部品の書き方と、判断（decide）の例を1つ載せる。
3. 0.9.20 か小さな版か、統括が決めて、版と日付を CTO に伝える。共有のスキルの questions.md は CTO が直す。

統括の確認（2026-12-19）：html-explain（`design-system/ds.css`）の本文の幅は `--ds-measure: 46rem`（約736px）で、760px とほぼ同じ。html-explain が広く見えるのは、図・cards などを `ds-bleed`（`data-size="wide"`、最大 `--ds-wide-max: 1640px`）で本文の外へ広げる仕組みと、目次の横の配置による。文字の行の長さを広げすぎると読みにくくなるので、文字の行は読みやすい幅に保ち、部品・図・表を広い画面で広げる形を設計で検討する。

版：0.9.20 に入れる（統括の判断）。
