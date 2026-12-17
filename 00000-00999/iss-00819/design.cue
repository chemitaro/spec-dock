package spec

current: "main 8fa924ce4。app.js:95,240–257 は一覧を起動時に保持し再確認はserverだけ。overview.js:111–117 は全札、allgraph.js:144 は全枠、allgraph/compose.js:39–56 は親欠落で根にする。todos.js:141–160、todos/logic.js:62–81 はURLの積だけ。specdock.allgraph.v1 等の好みは画面ごと。"
design: {
	"D-01": {title: "共有の状態を1か所で読む", satisfies: ["R-01", "R-02", "F-01"], text: "新設 assets/dashboard/core/repositories.js が localStorage の specdock.repositories.v1 に {excluded:完全なrepositoryキー配列, order:nullまたは820の親別順} を保存。除外だけで対象を表し、一覧そのものは保存しない。型違い・破損は該当欄を既定へ、重複除去、未知キーを表示根拠にせず一時不在の記憶は保持。保存前に最新を読み変更欄だけ更新、競合は最後に保存された組で収束。自タブ即通知、他タブは storage（削除・clear込み）で再読込し書戻さない。例外時はメモリーに退避しページ内で最新値を維持。グラフ等の既存キーは不変。"}
	"D-02": {title: "全件と表示用の木を分ける", satisfies: ["R-02", "R-04"], text: "project(listing, prefs) は /api/v1/repositories の現行キーだけを母数とし、原本を変更せず全木、選択木、除外群、概況の列、選択キー集合、母数と選択数を返す。元の parent 表で祖先を巡回検知付きで探索し、欠損・循環は根へ。既定は兄弟名前順、概況はAPIの全体名前順。818の切り替えへ選択木と薄い除外群、ページ内には選択木だけを渡す。820の順、821の再取得、後続の横断工程表に同じ project と変更購読を公開。"}
	"D-03": {title: "状態変更の描き直し", satisfies: ["R-01", "R-02", "R-03", "R-04"], text: "app.js が起動・既存 checkServer 再取得・画面復帰・購読で viewCtx と core/topbar.js を更新。API失敗を選択0と混同せず初回はエラー、更新時は前回値と警告。母数0は既存の空表示。app.css で折返しと縦送り、帯の高さを構造の表示領域に反映。再描画中も検索・開閉・フォーカスを保つ。views/overview.js と views/allgraph.js へ選択済みの列と親を渡す。集合・順・親の変更で古い割付、除外対象の選択パネル・検索・通知を破棄、世代で遅い読込を捨て、再選択時は再取得。構造の範囲設定は保持。"}
	"D-04": {title: "統括判断 msg_c34c9f6488d5 と789の積", satisfies: ["R-01", "R-02", "R-03", "R-04"], text: "検索は名前の部分一致で候補だけ絞り、一括操作は検索に無関係に現行母数の全件。埋込の横断にも同じ選択と順を適用。views/todos.js と views/todos/logic.js は789・784・818 Q1 統合後、status=all の横断取得に選択キーを先に掛け、対象の警告を残し、repo・kind・tag 等の積を789の分類に渡す。外れた ?repo は0件と解除導線（選択0なら復帰操作も残す）。横断起点の詳細は次候補を同じ積で再計算し戻り条件を保持。個別起点は対象外。別タブ変更や5秒更新で詳細・入力を作り直さず、古い取得の次候補を復活させない。"}
}

compatibility: "変更元は src/spec_dock/。epic-00781 を優先し、789・784 のマージ前は人のタスク本体に触らない。epic-00809（811〜814）の工程表と assets/dashboard の app.js、app.css、core/、HTTP 経路、配布資産・ブラウザー試験の重なりを着手前と統合時に照合。個別工程表の経路・表示・検索を保つ。横断工程表は統括判断（msg_c34c9f6488d5）で後続が819の共有口から同じ集合と820の順を読む。"

