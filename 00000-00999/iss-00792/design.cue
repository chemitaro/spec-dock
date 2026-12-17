package spec

current: "src/spec_dock/assets/dashboard/views/todos/body.js の prohibited が全体の include、data:、@end、空白後の ! と英単語に一致する。語 ! 語 の日本語だけなら現状でも通る。"
design: {
	"D-01": {title: "単純な関係のラベルだけを字句で識別する", satisfies: ["R-01", "F-01"], text: "改行をまたがず行全体を照合。水平空白を許し、両端が ASCII 識別子（英字始まり、以後英数字と _）又は両端とも丸括弧で囲った同形式、矢印は ->、-->、..>、その後の最初の : から行末をラベルとする。例 (Login) ..> (Auth) : <<include>> も入力検査を通す。他の形式は現行判定。ラベルは Unicode 文字・数字、水平空白、_、.、,、:、- と D-02 の例外トークンだけから成る場合に限定。改行類・制御文字・コメント・継続・引用・エスケープ・別構文の混在には例外を広げない。"}
	"D-02": {title: "一致位置ごとに判定し、検査対象を消さない", satisfies: ["R-01", "R-02", "F-01"], text: "検査用の判定だけを分離し原文はそのまま渡す。D-01 内の完全な <<include>> 内の include、英字の直後に連結する data: と @start… / @end…（metadata:、x@endnote 等）、語と語の間に水平空白を両側に伴う単独 ! の一致だけを免除。! の次が命令にならないよう後続語は英数字・日本語のみの通常語に限り、include 系、import、define、pragma、theme 等の命令語は免除しない。行頭 ! は常に禁止。残る全一致を大文字小文字を問わず検査し一つでも禁止なら図全体を拒否。特に !include x（ラベルでも）、!includeurl、!include_once、!import、!define、%date ()、%load_json、%load_yaml の呼出し、裸の include/import/url/sprite/load_json/load_yaml、[[…]]、画像・svg・a タグ、従来の全スキームと ://、連続バックスラッシュ、独立した非 uml の @start/@end は拒否。data: の直前が区切りなら免除しない。既存の % 関数検査は無変更。例外で禁止一致の隣や次行を読み飛ばさない。"}
	"D-03": {title: "描画と公開を従来の境界内に保つ", satisfies: ["R-02", "R-03", "F-02"], text: "drawDiagrams の部品取得前の判定位置、遅延ロード、図ごとの例外処理・30秒の期限、safeSvg の解析前 on 属性検査と許可要素の新規構築を保持。sandbox・通信経路・CSP・vendor には触れない。原文は textContent で表示する。"}
}
compatibility: "図種を増やすと別の命令体系と SVG 出力の検証が必要になる。今回は uml の既存範囲を守り、複雑な記法の誤検知は残る。"
