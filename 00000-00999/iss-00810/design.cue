package spec

current: """
	e0e8c16e3 の src/spec_dock/assets/dashboard/ で core/topbar.js の renderTop は同じリンク群を .tabs と .mtabs に置く。app.css は app 幅900px以下でアイコンを省き、640px以下で独立行に替える。両方が overflow-x: auto で縦も auto になり、選択線の bottom: -1px が帯の下端を越える。
	人工の o/r・工程表を renderTop だけで描いた macOS の測定（検索未装着）。Chrome 159 では1440pxで縦41/40px（scrollHeight/clientHeight）、右と下に各15pxの溝。390pxで43/42px、右15px。WebKit 27.2 は同じ幅順に56/55、43/42で溝なし。641pxでは横が Chrome 516/279、WebKit 385/287pxで実際に不足。写しだけから本人のブラウザーや幅は断定しない。
	"""
design: {
	"D-01": {
		title: "選択線を帯の内側に収める"
		satisfies: ["R-01", "R-02", "F-01"]
		text: "app.css の .tab[aria-selected=true]::after の下端を帯内に置き、線の太さと左右位置を保つ。両 nav の横は auto を維持し、実際に幅が足りず横バーが場所を取っても、文字と線を収める。必要な調整はこの帯に限定。全面の overflow: hidden やバーの非表示だけでは縦寸法と到達性を保証できない。見える nav の寸法、端での実操作、選択後に横移動して確認した線と文字の写しで判定する。"
	}
}
compatibility: "既存の配置切替とリンク、選択状態、画面本体は維持。再描画で横位置が戻る場合も再度端まで移動できること。"
risks: ["epic-00781（#798）が触れ得る共通帯・人のタスク入口は取り込み後にも再検証し、競合時はそちらを優先。iss-00811〜00815 の画面別 CSS・JS・試験には踏み込まない。共通 app.css が重なる場合はタブ関連規則だけを照合。tests/browser/gantt.py と tests/integration/test_dashboard_gantt.py は隔離手順の参照に留め、新しい試験を別ファイルに置く。"]
