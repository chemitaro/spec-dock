# 札：Structure View の移行の説明資料（単独、分かりやすい版）

- 実体：`/Volumes/990p2t/workspace/company-os/tools/spec-dock/.workbench/coordinate/structure-migration/index.html`（Git の外。スクリプトとデータは同じフォルダの work/）
- 配信：http://100.85.74.8:8765/structure-migration.html（tailnet の中だけ）
- 作成：2026-12-15 13時台（JST）、Opus 5.5 high の worker（dispatch ctx_fbabacf1d2f7）。本人の第8回の3を受けて作った。
- 写しを置かない理由：taikyohiyou_project の実データを図に使うため。

## 要約

- 図1：今と移行後を同じ実例（init-02359 の 14 Epic）で左右に並べる。図2：2つの Epic の Issue を拡大。図3：段の計算の共有の絵。見た目は Dashboard の今の配色・枠・印・線を使う。
- 何が変わるか：段のなかった 8 Epic に段が付く。前にずれていた Epic が正しい位置に戻る。Epic の札に帯と完了の ◇ が出る。箱の段の番号が工程表と同じ全体の番号になる。
- なぜ別の Issue か：757・758・epic-00751 の仕様は今の Structure View を変えない約束で、移行は大きい（モデル、API、配置、木、配下タブ、横断の画面、画面の試験 約30ファイル）。工程表を先に1つの版で出し、移行はその後に自分の確認を経て出す。
- どう共有するか：段の計算は 757 の1か所。Structure View は 758・759 の共通の処理を通して段・帯・◇・兄弟の順を借りる。見た目、2つの形、3つの範囲、選択の強調、片付けの折りたたみ、Orca の印は今のまま。
- 未確認：移行後の画面はまだないので図は模式。「いま」「これから」の範囲ごとの前後、横断の画面の移行後は未確認。入れ子の列を ◇ の順で並べるのは資料の試算で、移行の Issue で決める。
