package spec

current: "main 8fa924ce4。views/todos.js:143–146 の .sd-seg は views/_shared/parts.css:105–107 の overflow:hidden と nowrap で幅2840を1390に切る。todos.css:66–69 の狭幅だけ横送り。core/topbar.js:34–50、app.css:182–190,250 は一覧最大幅360、名前3件が省略され高さ上限なし。"
design: {
	"D-01": {title: "切り替えの枠と入力", satisfies: ["R-01", "F-01"], text: "assets/dashboard/core/topbar.js と app.css に限定した .repo-menu の幅拡張、viewport左右余白、開いた位置から下端までの最大高（安全領域込み）、overflow-y:auto、min-width:0 と overflow-wrap:anywhere。トリガーは省略可、全文をアクセシブル名に残す。全件→表示群→外した群、既存 item.path と現在印を維持。embed-hide を維持。ボタンで開閉、展開値とフォーカスを同期、矢印・Enter、外側クリック、Escape、リサイズに対応。app.js の定期 renderTop 中も開閉・位置・対象キーを保つ。"}
	"D-02": {title: "URLの1条件を扱う", satisfies: ["R-02", "F-01"], text: "789・784 マージ後の views/todos.js、views/todos/、todos.css で横断の repository 列だけを単一ボタンと折返し可能な選択一覧に置換。狭幅は安全領域内の下部シート。同じ開閉操作を用い、選択後に閉じる。?repo の既存値形式と789の許可済みパラメータ、戻り先、埋込指定、集計、急ぐ順を保つ。個別一覧・詳細・回答欄は変更しない。"}
	"D-03": {title: "受け渡し", satisfies: ["R-01", "R-02"], text: "818単独時は一覧APIの repository と parent を使い全件表示・兄弟名前順、外した群なし。819が共通の計算を提供してこの入力を表示木と除外群に接続し、820が順を与える。相互に完成を待たない。821の隠した名前は両方から除く。統括判断 msg_c34c9f6488d5 により対象外の ?repo は積0件と解除導線を保つ。"}
}

compatibility: "変更元は src/spec_dock/。epic-00781 を優先し、789・784 のマージ前は人のタスク本体に触らない。epic-00809（811〜814）の工程表と assets/dashboard の app.js、app.css、core/、HTTP 経路、配布資産・ブラウザー試験の重なりを着手前と統合時に照合。個別工程表の経路・表示・検索を保つ。横断工程表は統括判断（msg_c34c9f6488d5）で後続が819の共有口から同じ集合と820の順を読む。"

