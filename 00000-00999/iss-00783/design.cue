package spec

current: """
	215e5cb7a の src/spec_dock/assets/dashboard/views/todos.js は card で open の状態語を省き、oneView は views/todos/logic.js の safeMarkdown を呼ぶ。draw が DOM を置換し、詳細は shell の revision、横断は5秒の tick で更新。runtime/application/dashboard_http.py の DashboardHttp は Host を検査し、/assets/ は screen_asset、/ds/ と /vendor/ は CORS 付きで配信する。既存の POST は seen。
	"""
target: "親画面が表示対象と原文、選択肢、推奨を持ち、本文だけを固定の隔離ページに渡す。Epic D-08・09・11 を以下の各 satisfies と観測点で具体化する。"
design: {
	"D-01": {
		title: "一覧と詳細、後続の回答操作の位置"
		satisfies: ["R-01", "R-11", "F-01"]
		text: """
			card は derived.effective_status 優先で open も「開いている」と表示。並び・絞り込みは維持。oneView は題・状態の後に判断用のまとまりを置く。順番は .td-body（iframe と親側の「本文の原文」）、.td-options（option.key と text、recommendation.key の一致行に既存の推奨バッジと強調）、推奨理由、ここまでの直後に C が回答操作を差し込める位置、一般情報・サブタスク・完了記録・リンク・経緯。判断用のまとまりの末尾に DOM コメントで位置を固定し、空の表示部品は置かない。任意欄は値があるものだけ。題だけでも同じ位置がある。C は親側だけで操作を追加し、長い履歴を間に置かない。
			親は esc と textContent で題・選択肢・理由・履歴等を文字表示。本文の HTML をテンプレートに入れず、draw 後に専用 JS が原文と frame を取り付ける。親の原文は通常は details に置き、失敗時は開く。本文なしなら frame も原文欄も作らない。六項目は書き手の見出しまたは番号を描く。自動分類や不足項目の補完、専用データ欄は設けない。
			観測はカードと詳細の DOM 順、frame 内の見出し列または ol 直下の6件、入れ子、題だけの親。CLI の _body が --body-file を UTF-8 で読み改行を正規化する現行仕様を維持。非機密の入力で保存値・show・GET・原文の textContent を照合する。既存の秘匿処理を優先。
			"""
	}
	"D-02": {
		title: "本文だけを受ける固定ページ"
		satisfies: ["R-01", "R-08", "F-01"]
		text: """
			DashboardHttp._get に /todo-body の固定 GET・HEAD を独立追加。HTML は専用応答内の定数にし /assets/ に別名で置かない。本文・ID・クエリを埋め込まない。_base の no-store、nosniff、no-referrer と専用 CSP を常に返す。Host は既存検査を通った構成済み host と port から http の origin を再構成。frame-ancestors は既存 embed_ancestors。CSP sandbox と親の iframe sandbox はともに allow-scripts allow-popups allow-popups-to-escape-sandbox の3つだけ。allow-same-origin なし。title は「人のタスクの本文」。
			default-src、connect-src、object-src、base-uri、form-action、frame-src、img-src は各 'none'。script-src はその origin の /assets/views/todos/body.js（classic script）、/ds/vendor/marked.umd.js、/vendor/plantuml/1.2026.6/ の viz-global.js と plantuml.js の個別絶対 URL と 'wasm-unsafe-eval' のみ。style-src は /ds/ds.css と /assets/views/todos/body.css の絶対 URL のみ。inline、JS の eval、CDN は許さない。classic は通常の script src、stylesheet は通常の link、動的 import は既存 vendor の CORS を使用。/assets/ の CORS は広げない。HTTP 応答と実ブラウザで直接・単独・埋込の許可先と拒否を確認。
			親はリポジトリ・親 ID・描画世代と接続中の frame を照合し、固定 src の初回 load でだけ contentWindow に MessageChannel の片端を渡す（opaque origin 宛ての * はこの初期化だけ、本文は含めない）。子は parent!==self、event.source===parent、event.origin===new URL(location.href).origin、固定種別、port 1つの初回のみ受ける。子の ready 後に親が同じ port で本文文字列だけを一度送る。子からはその port の ready、本文組立成功・失敗の列挙値と、レイアウト用の有限の正の高さだけを受ける。HTML・URL・操作要求や window の通知は親に反映しない。
			子は図を待たず本文の組立を通知し、内容の ResizeObserver で高さを通知。親は範囲を制限し超過時は縦スクロール可能にする。親は初めから原文を保持し、ページ・JS・marked・必須 CSS 欠落、初期化・組立失敗または10秒無応答で frame を外し理由と原文を表示。再度の load、差替、遷移、dispose 時は port とタイマーを閉じ、旧世代の応答と古い GET を捨てる。同じキーへの戻りも要求の世代で区別。内容不変の再描画で読んでいる frame を作り直さないよう、詳細 DOM の置換前に同一対象・同一表示データなら更新を省く。C の下書きは扱わない。
			"""
	}
	"D-03": {
		title: "DS の記法を許可した DOM に変える"
		satisfies: ["R-01", "R-02", "R-08", "R-11", "F-01"]
		text: """
			html-explain contract 3 と共通の配布 DS 1.0.0+specdock.1 の CSS と marked を使う。ds.js は文書全体の差替え・外部フォント・CDN fallback を伴うため実行しない。専用 body.js で marked の GFM lexer と囲み用拡張を使い、ds.js の scanLines、splitSections、parseAttrs、splitItem、各 DS.component を書式の基準にする。バッククォート・チルダのコード内では ::: を解釈せず、入れ子は開始と同じコロン数で閉じ、節は最も浅い同階層の見出しで区切る。壊れた囲み・未知の種類・扱えないトークンは raw を文字表示する。
			段落・改行（br と空行の間隔）、strong/em、h1〜6、blockquote、ol/ul/li、表（.ds-table と .ds-table__scroll）、pre/code と inline code、a を再帰構築。本文の通常文は改行を保ち、記号が構文なら Markdown を優先。リスト内の複数段落と子リストを親 li に保つ。生 HTML・画像は文字。DOM は createElement、textContent と固定のクラス・属性だけ。marked の HTML 出力、ユーザー由来の id・style・イベント・属性の一括転写は使わない。
			装飾とテストの対応表。summary は題・要点リストまたは本文を .ds-summary、note/tip/warning/danger/success は各 data-tone と題・本文を .ds-callout、details は題と open フラグを details.ds-details にする。compare は表と狭幅用カードを .ds-compare、recommend または 推奨 に一致する見出し列に is-rec と文字。proscons は2節を .ds-pair、decision は題・状態・日付・導入・各節の説明リストを .ds-decision。steps と flow は「**題** — 説明」のリストを .ds-steps、.ds-flow-chain。cards は各節を .ds-cards 内の .ds-card、sources は資料リストを .ds-sources。DS の下位要素・装飾を合わせ、表示オプションは既知の列数・配置・色調等に限定して固定値に写す。各種の題、内容、構造と computed style を見る。
			Markdown リンク・裸 URL・cards の href/link・sources と親の todo.links・resolution.record に同じ判定を適用。復号後の候補を trim や URL 正規化する前に制御文字、空白、逆斜線、空の authority、資格情報を拒否。http:// または https:// で始まる絶対形だけを基底なしの URL で解析し、protocol、hostname、username/password も確認。許可した href は解析結果、target=_blank、rel=noopener noreferrer、referrerpolicy=no-referrer。自動取得・ping・先読みなし。不許可は文字だけ。リンクを含むカードにリンクを入れ子にしない。テストは許可先の別タブと不許可例の DOM・要求を照合。
			"""
	}
	"D-04": {
		title: "図を一つずつローカルに描き直す"
		satisfies: ["R-01", "R-08", "F-01"]
		text: """
			plantuml/puml の閉じた囲みを順番に figure.ds-diagram と原文表示用 details にする。任意の id は記法として受け入れ、DOM の識別は内部連番。同一 id でも衝突しない。先に全文を組んでから、描ける図がある場合だけ同梱 viz-global.js を classic で読み、plantuml.js を import。@plantuml/core 1.2026.6 の renderToString に行配列と成功・失敗 callback を渡し、1件ずつ処理。文字列丸ごとでは先頭の @ だけが指令と解釈される。外部・ローカル参照と前処理を許さず、! の命令（include 系、import、定義・展開等）、外部読込関数、URL・画像・リンク構文等を事前に拒否。未知の参照記法も許可しない。CSP を併用し本文由来のロード先を作らない。
			失敗 callback、例外、部品欠落、非同期の無応答（1件30秒）、非 SVG、XML エラー、診断図（data-diagram-type=error、Syntax Error?、An error has occurred、版と行番号付き診断、Diagram not supported 等）は成功から除外。失敗した枠に短い理由と開いた原文を表示し、後続へ進む。期限後の callback は無視。ロード失敗は対象各図に表示。図の前後や他の正常図を消さない。
			出力の DTD・実体宣言・処理命令を拒否し、DOMParser の image/svg+xml で分離解析。SVG 名前空間の svg、g、title、desc、rect、circle、ellipse、line、polygon、polyline、path、text、tspan を createElementNS で新規構築。空の defs・コメント等は捨てる。異種名前空間、script、foreignObject、image、a、use、アニメーション、イベント、href、外部参照など能動要素・属性のある図は拒否。ノード移植なし。viewBox と寸法は正の幅・高さ、座標と変換は有限数の専用文法、d と points は幾何の文法、文字は textContent と検査済みサイズ・配置・太さ等だけ。style は残さず、直接の presentation 属性と同じ検査で宣言を個別に変換。stroke/fill は単色または none、stroke-width は非負、stroke-dasharray は非負有限数列、opacity は0〜1。url、var、エスケープ、未知宣言は不採用。文字の空白は固定 CSS で保つ。可視内容が失われた結果を成功扱いしない。
			観測根拠。2026-12-16 同梱版を一時 HTTP・Chrome の sandbox と制限 CSP で読み、行配列で sequence と component の SVG、構文誤りで診断 SVG を確認。生成中の分離ノードへの style 設定も style-src-attr inline として拒否された（正常2図で5件と2件）。CSP を緩めず、この拒否は発生元を照合して記録。実装時は最終 DOM の style 属性0、予期しない違反0、可視なラベル・線・矢印と寸法で判定する。件数固定にはしない。
			"""
	}
	"D-05": {
		title: "表示領域と配布境界"
		satisfies: ["R-01", "R-08", "R-10", "R-11"]
		text: """
			親の CSS は views/todos.css の [data-view="todos"] 内、子は専用 CSS に閉じる。仮置きの390px は詳細を1列、URL と選択肢を折返し、表・コードは内部スクロール、図は viewBox で幅内に収め、拡大時は図内で移動できるようにする。親ページ・本文と実際のスクロール容器を測る。
			新規 JS/CSS は wheel の assets/dashboard/views/todos/。配布済み marked と PlantUML（各 MIT、後者は展開約10 MiB）を二重同梱せず assets/vendor/manifest.json、LICENSE と bytes を維持。wheel 内容・増分で照合。共通側は DashboardHttp の専用読取分岐まで。app.css、core/api.js、工程表、版判定、envelope、静的 inventory・consumer を変えない。A と独立し、C の POST と分離。iss-00767・776・779 合流時は HTTP・CSS・JS・配布差分、iss-00786 は todo_record・CUE とテスト入力の適合を再照合。登録検査を複製しない。
			"""
	}
}
compatibility: "保存形式、API の既存応答、CLI と既存の閲覧経路は維持。旧式の平文にも原文を残す。ダッシュボードの資料配信や外部 skill 自体は変えない。"
risks: ["同梱部品とブラウザの実装差があるため、SVG 文字列だけで合格にしない。隔離は CPU・メモリの別プロセス保証を提供しない。同期的な過大処理にタイマーが必ず割り込める保証もない。"]
