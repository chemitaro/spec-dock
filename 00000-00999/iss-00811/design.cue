package spec

current: """
	基点 e0e8c16e3 の src/spec_dock/assets/dashboard/views/ では gantt.js の choose が同じ key・col で解除し、select は列を渡さない。loadDetail は即 showDetail する。graph.js と allgraph.js は sel があると renderPanel が表示し、電話の再タップ・Enter・PC の dblclick で goDetail が別ページに移る。
	"""
target: "関連を得るための選択と、読みたい人が詳細を開く意思を各ビューで分ける。時間差や取得完了を2回目の判定に使わない。"
design: {
	"D-01": {
		title: "画面内で選択キーと詳細の開閉を管理する"
		satisfies: ["R-01","R-02","R-03","F-01","F-02"]
		text: """
			状態はなし、選択(K)、詳細(K)。K は repository と Scope ID の組。今の各ビューが持つ selected / V.sel / A.sel に開閉の真偽値を添える。別キーなら詳細を隠して前の読取を無効化し選択(K)へ、同一なら詳細(K)へ。既に詳細なら何もしない。初回の GET scope は関連にも必要なので遅延させず、2回目は進行中または取得済みの内容を再利用する。
			×・シートの閉じ操作・詳細からの Esc は選択へ。詳細にフォーカスがあれば隠す前に検出し、表示中の同じキーの起点（再描画なら対応する箱・見出し）へ戻す。選択からの Esc と背景押下はなしへ。メニュー・凡例・他の専用パネルの処理を優先する。工程表では背景や空マスを押してフォーカスが root 外に出ても Esc が効くよう、フォーカスを表内に保つか、表示中だけ document で処理し dispose で解除。二重処理しない。
			同一キーの再描画・版更新では開閉を維持し、取得状態だけを既存規則で更新。キー消失・画面破棄は開閉も破棄。古い非同期結果は各ビューの世代とキーで拒否する。CSS だけで隠す案は読込中の一瞬の表示やシート用の移動を防げない。共有パネルの利用者全体には適用しない。
			"""
	}
	"D-02": {
		title: "工程表の行、マス、列を区別する"
		satisfies: ["R-01","R-02","R-03","R-04","F-01","F-02"]
		text: """
			gantt.js の click と keydown から Scope の操作を一本化。button・詳細内・代理端点を先に除く。data-number のある行の .gt-box とその子要素なら gantt/rows.js の prepare が圧縮後に決めた n.col を row 型の pick に入れる。未定は axis.max を unknown に正規化。名前と行本体は列なし。行の同一性は K だけで比較し、既に選択なら pick を書き換えない。再取得後は同じ箱由来なら新しい表示列で再計算する。
			.gt-track の箱以外は従来の座標で cell（同位置なら維持）、列見出しは column（従来の再押下解除）。型も比較し、いずれも selected を空にして詳細を破棄。外部・集約行を Scope に昇格させない。表の余白は解除し、操作部・スクロールバー・ドラッグ・選択の内訳は背景扱いしない。shade の行・列帯と見出しを再利用。paintSelection には selected と detail を渡し続け、非選択時は既存の空描画で矢印・帯を消す。
			closed の初期化と resetDetail を見直す。loadDetail の開始・成功・失敗、draw の再構成すべてで表示を開閉状態で制御。reading・token・current と応答検証は維持する。再試行は詳細を開いたまま。『選択へ』は初回の選択中は位置合わせだけにし、再表示は対象を再押下する。詳細内 onSelect は表示行なら直接詳細、非表示なら既存の遷移を保つ。
			"""
	}
	"D-03": {
		title: "両図の入力と描画をそろえる"
		satisfies: ["R-01","R-02","R-03","F-01","F-02"]
		text: """
			graph.js と allgraph.js の .gx-box / .gx-fh は既存の pointerup → onTap と onKey の Enter・Space を同じ遷移に通す。移動・取消・複数指を除き、click を追加しない。両図の dblclick と再タップ・Enter から goDetail への経路を除く。3画面ともキーの既定動作を抑止し repeat は無視。専用ボタンを巻き込まない。
			select は初回に paint と loadSelected を行い、token と選択キーを照合して path を更新。関連・祖先・配下、完了時の downstream_all、版更新失敗時の既存 keep、横断の軽量表示 syncRepo を保つ。renderPanel では agentPanel・wtPanel・cleanup 分岐の後、Scope 詳細を開くときだけ pn.show と dataset.panel を設定し、それ以外は pn.hide と属性解除。keepAbovePanel はシートを開く時に行う。closePanel と Esc を分け、解除経路（状態チップ、片付け候補、対象削除、破棄を含む）では開閉もリセットする。
			図の .sd-orca は同じ選択でも先に詳細を開いて openAgent し、指揮の強調を維持する。専用帯・作業ツリー・片付け一覧、data-goto、パネル内 onSelect は従来の直接操作・移動を保つ。工程表のエージェント展開ボタンも独立。既存の _shared/panel.js の show/hide/onClose を使う。
			"""
	}
}
compatibility: """
	epic-00781（iss-00782、PR #798）が優先。人のタスクや共通パネル・シェルは変えず、取り込み後は共通パネルと試験の差分を照合する。iss-00810 の上部タブは対象外。工程表の gantt.js と tests/browser/gantt.py・gantt.mjs は 812〜814 と重なり得る。812 が後で gantt/selection.js の経路・色・範囲を扱う。813・814 は見本第6版に従い rows.js、agents.js、gantt.css 等を変えるため、箱の当たり判定と表示列の試験を引き継ぐ。
	本人回答2で確定した黄色い統括線の選択時限定は統括指定により 812・813 に渡す。811 は gantt/commands.js の常時表示を保つ。815 と重なる graph.js は入力と Scope 詳細のみを変え、外部エージェントの配線・graph/command_view.js は変えない。統合時に専用印と黄色い線を再確認する。
	"""
