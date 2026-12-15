# 札：Structure View の段の不具合の説明資料

- 実体：`/Volumes/990p2t/workspace/company-os/tools/spec-dock/.workbench/coordinate/structure-bug/index.html`（Git の外。作業用は同じフォルダの work/）
- 配信：http://100.85.74.8:8765/structure-bug.html（tailnet の中だけ）
- 作成：2026-12-15 12:10（JST）頃、Opus 5.5 high の worker（dispatch ctx_27fdee0c4e38）
- 写しを置かない理由：実例の図に taikyohiyou_project の非公開の実データを使うため。

## 要約

- 原因：`src/spec_dock/runtime/domain/dashboard_model.py` の `child_stages`（421〜471行）が子とその配下全体をまとめて比べる（434〜453行）。Issue の線では循環がないのに、両向きの辺が Epic で5組、Initiative で1組でき、454行で循環とされた子は段から外れる。460行は循環の子への待ちを数えないので、待つ側の段も前にずれる。
- 実例：第1弾・第2弾の init-02359 で Epic 14 のうち 8、最上位の2つの Initiative が段から外れる。
- 画面：木の表示は段の空を段1として並べる（layout.js:231・681）。入れ子の表示は siblingEdges（layout.js:287・339）で線を捨て、モデルの段と一致しない。配下タブ（open_child_stages）はいまは正常。
- 開始の判定（canonical_readiness.py）は段を使わないので影響なし（統括が確認）。
- 直し方：A Issue の線で全体を数え直す（757 と二重）、B まとめた比較を残し循環を束にして同じ段に置く（小さい）、C 757・758 の後に別の Issue を立て、Structure View も工程表の段の計算の結果を使う、D 画面だけ直す（原因が残る）。推奨は C。開いたものどうしで偽の循環が出たら、B の一部を応急で先に入れる。
