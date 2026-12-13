package spec

goals: ["epic-00733 の D-04・D-07 に従い、公開 workflow から最新の検査と後処理を実行する。"]
design: {
	"D-01": {title: "信頼した入力だけで実行する", satisfies: ["R-01","F-01"], text: "D-07 の provider 側 LabelDefinition と作成処理を含む。固定する実行部を先に検証・公開し、その確定 SHA を参照する再利用定義を用意する。公開前の検査は fixture で行い、実際の公開と実機操作は統括の確認後のみ。"}
	"D-02": {title: "再走査で現在の HEAD とラベルを更新する", satisfies: ["R-02","F-01"], text: "巡回と投稿は固定実行部に含める。PR ごとの不合格と基盤失敗を分け、同一 SHA・異なる SHA、途中での変更、全件再走査を確認する。公開後に caller 用の workflow SHA と dispatch の仕様を引き渡す。"}
}
risks: ["権限の誤用、古い緑、イベントの欠落。巡回失敗を明示し、原因除去後に手動で全件再走査する。"]
