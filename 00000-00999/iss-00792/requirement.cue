package spec

schema: "specdock/v1"
assurance: {
	level:  "standard"
	reason: "iss-00783 で既知の制限とした誤検知の後続"
}
purpose:    "0.9.19 の Dashboard で、todo の図中の普通の語を命令と取り違えず、判断材料を図として読めるようにする。"
background: "discussions/origin.md と iss-00783 の既知制限。783 は main に統合済み。"
includes: ["親 todo 本文の閉じた plantuml / puml 囲み。単独・埋込で共有する入力検査。"]
excludes: ["図種の追加、汎用パーサー、描画器や配布版番号の変更、CLI・保存形式・回答の変更"]
requirements: {
	"R-01": {title: "普通のラベルを描画に進める", acceptance: ["@startuml と @enduml の間の Alice -> Bob: に続けて <<include>>、metadata: ok、x@endnote、語 ! 語、word ! word を個別または同じラベルに書くと prohibited は false。参加者名と本文の語を変えても同じ。", "同梱描画器で各例の figure[data-status=success] に可視 SVG が1枚、参加者とラベルの内容、線と矢印が見え、details の原文は囲みを含み保持される。ステレオタイプの括弧は描画器の字体変換を許す。", "783 の割合表記・既存シーケンス図・構成図・開始終了を省略した既存入力の判定を維持する。"]}
	"R-02": {title: "参照・命令は描画前に拒否する", acceptance: ["D-02 の拒否表はすべて prohibited が true。許可語との混在、別行、大小文字差、先頭空白でも該当図を renderToString に渡さない。拒否図だけなら描画部品を取得しない。", "@startmindmap、@startgantt 等の別図種は引き続き拒否。拒否した図だけ failed、SVG なし、禁止理由と開いた details 内に原文。後続の正常図・本文・選択肢は読める。"]}
	"R-03": {title: "783 の多層防御を維持する", acceptance: ["本文由来の外部・ローカル参照要求、スクリプト実行、意図しない遷移、保存 bytes の変更が各0。隔離 iframe、CSP ヘッダー、SVG 許可リストは変えない。", "イベント属性付き SVG は DOMParser より前に拒否。危険な要素・属性・診断 SVG は DOM に入らず、失敗した図の原文を読める。"]}
}
failures: {
	"F-01": {title: "禁止語に一致し、通常のラベルか判別できない", impact: "正常図も拒否し得る", recovery: "現行の拒否と原文表示を選ぶ。"}
	"F-02": {title: "構文エラー、部品欠落、時間切れ、安全でない SVG", impact: "図が描けない", recovery: "従来の理由別の表示と原文、他の本文を維持する。"}
}
