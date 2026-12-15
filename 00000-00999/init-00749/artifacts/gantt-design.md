# 札：工程表の画面の案（4案、推奨は案C）

- 実体：`/Volumes/990p2t/workspace/company-os/tools/spec-dock/.workbench/coordinate/gantt-design/index.html`（Git の外。生成スクリプト `gen.py`・`analyze.py` など同じフォルダ）
- 配信：http://100.85.74.8:8765/gantt-design.html（tailnet の中だけ）
- 作成：2026-12-15 10:05（JST）、Opus 5.5 high の worker（dispatch ctx_5c8d31389c30）
- 写しを置かない理由：taikyohiyou_project の非公開の実データ（ID・題名・依存）を図の全面に使っており、伏せると図の意味がなくなるため。

## 要約

- 実例：537 Scope（Initiative 6・Epic 69・Issue 462）、宣言された依存 626本（同じ親の兄弟 457、同じ Initiative の別 Epic 160、別 Initiative 9）、祖先から受け継ぐ依存 95本、全体で53段。第1弾・第2弾の Initiative では内部の依存の 63% が Epic をまたぐ。
- Epic や Initiative にまとめて数えると偽の循環が出る。今の Structure View の child_stages では、その Initiative で Epic 14 のうち 8 が段から外れる。Issue の線だけで数えると循環0。
- 案：A 段の列にカード、B 入れ子の行と全部の線、C 入れ子の行と共通の段、ふだんは印、選んだ行の線と前提の帯、D Epic の要約と1つの詳細。
- 本人は案C を採用（owner-decision-05.md）。
