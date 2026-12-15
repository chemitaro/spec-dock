# 札：工程表を Issue から組み立てる案と Structure View の案A の分析（第7回）

- 実体：`/Volumes/990p2t/workspace/company-os/tools/spec-dock/.workbench/coordinate/gantt-issue-first/index.html`（Git の外。報告は同じフォルダの report.md）
- 配信：http://100.85.74.8:8765/gantt-issue-first.html（tailnet の中だけ）
- 作成：2026-12-15 13時台（JST）、GPT-6.3 Astra high の worker（dispatch ctx_989c38585f73）
- 写しを置かない理由：taikyohiyou_project の実データを図に使うため。

## 要約

- 循環の安全装置：正常な構造への追加は拒否（直接・推移・祖先）。GitHub から直接張られた循環は取り込んで異常として保存し、検査（終了7）と開始不可で止まる。実データは Issue の有効辺 585・全体 721・完了条件込み 1,254 でいずれも循環0。見逃し：既に循環がある所への追加の辺は拒否できない例がある（別課題に提案）。
- Issue に集約：待つ側は祖先の依存を受け継ぐ。待たれる側の親（Epic への依存 95本、空の Epic 6件）は残るので、Issue の帯に親自身の完了の ◇ を別に置く。
- 並べ方：兄弟の中で完了の ◇ の順 → 最初の作業の段 → 番号。実例の 14 Epic の 91 組で、完了順の逆転0、開始順14、番号順17。
- 案A を工程表と Structure View で共用。前の案C の「同じ計算を共有する」部分は両立する。親で横軸をゆがめると前後が壊れる（本人の「偽りの Gantt Chart」の見方を支持）。
- 範囲：757・758 の契約は維持、759 は帯と行の順を改訂、Structure View の移行と循環の追加検査は別の Issue。
- 本人への問い4つ（帯の範囲、並べ方、Structure View の移行の時期、循環の追加検査）。
