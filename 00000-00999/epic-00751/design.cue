package spec

current: "src/spec_dock/assets/dashboard/ の core/topbar.js、core/route.js、views/index.js と runtime/application/dashboard_http.py の SCREENS がリポジトリ別の入口。views/graph.js・views/graph/layout.js は兄弟の配置、views/timeline.js は履歴を扱う。このどちらにも工程表の段を混ぜない。"
design: {
	"D-01": {
		title: "タブ、観測と画面の寿命"
		satisfies: ["R-01", "F-02"]
		text: """
			既存の入口に工程表 gantt を加える。/r/<host>/<owner>/<name>/gantt をタブ・直リンク・履歴移動・embed=1 で開く。views/gantt.js と専用スタイルを配布し、app.js の render/dispose に従う。既存の seen 以外の書き込みを増やさない。
			epic-00750/design.cue D-05 の 範囲別 GET をこの画面でのみ読む。ctx の repository と structure の revision と選んだ range に合わせ、同じ組の再描画は取得中の処理または取得済みの結果を使う。リポジトリ、版、範囲、要求の世代、画面の世代が一致した応答だけを丸ごと反映。移動・版変更・範囲変更で旧描画を外し、遅着を無視する。不一致は同期待ちを示し、既存の更新で版が揃えば再取得する。取得不能・形式不正は理由と再試行、正常な空は対象なし、古い正常応答は時刻と警告を示す。題名や診断を HTML として解釈しない。
			"""
	}
	"D-02": {
		title: "固定した階層と横軸"
		satisfies: ["R-01", "R-04", "F-01"]
		text: """
			親の下に番号昇順の子を置く。対象の全 Initiative を同列に並べ、親は各階層で畳む。不正な所属は未所属欄へ。行名と目盛りを追えるよう固定し、表内で縦横にスクロールできる。Issue は1枠、親は子孫の確定範囲の帯、全観測での直下の完了・取りやめ・残り・不明の数と自分の◇。閉じ待ちと未詳細を文字で示す。状態・開始可否・理由を JSON から表示し、段と混同させない。
			子が対象範囲にいない場合も実際の未詳細とは区別する。各行の点は番号をキーとする。横軸だけが尺度の入力から目盛り、点の横位置、区間の両端を返す。現在は stage を入力とし、未確定点は理由付きの別欄に置く。未確定の子孫があれば範囲は判明分と示す。棒・◇・矢印・帯は同じ位置変換を使う。別間隔の人工尺度を注入して端点一致を検証する。将来は Issue Fields の日付などを別入力にできる。今は日付を取得・補完しない。
			"""
	}
	"D-03": {
		title: "行選択と矢印"
		satisfies: ["R-02", "R-03", "F-01", "F-02"]
		text: """
			選択範囲の edges だけで、行ごとに本人の入辺を左、出辺を右に集計し、境界名と本数、うち継承の本数を記す。0も分かるようにする。親が畳まれていても本人の数と配下の数を混ぜない。各 Scope 行の開閉ボタン以外をクリック、またはキーボードで選択する。選択は1件。別行で置換、再選択・Escape で解除。選択を隠す折り畳み・範囲変更や更新による消失は解除し、残る場合は新しいデータで再描画する。
			選択点への入辺と選択点からの出辺を同時に描く。矢尻は後続に置く。親の端は自身の◇、未確定は別欄の点。継承は「継承」と宣言元、境界は名称の札で識別する。直接以外の依存線は引かない。畳まれた相手は最も近い可視の祖先または集約行の専用の印へ寄せ、親自身の◇に付け替えない。同じ可視端・方向・境界・継承区分を束ねて本数を付け、実端点と宣言元の一覧で照合できる。通常 Issue と欠落番号は欄外の番号札を端点にする。座標を再配置したら線も追従する。
			focus の直接は実線枠、間接は破線枠。選択行に最初の確定前提から自分までの帯、直接・間接・合計を表示する。確定した段を持つ前提がなければ長さを描かず、件数は残す。選択点が未確定なら長さを描かず、判明分の数と理由を残す。説明用の子には別の印を添える。隠れた前提は可視の集約先に直接＋間接の札を付け、重複して足さない。下流を上流の合計に足さない。
			"""
	}
	"D-04": {
		title: "構造の図と同じ3範囲を切り替える"
		satisfies: ["R-01", "R-02", "R-03", "R-04", "F-01", "F-02"]
		text: """
			views/graph/draw.js の RANGES の値・表示名と説明を使う。全体（all）、いま（now、既定）、これから（next）を PC と狭い画面の両方で選べる。特定の Initiative を起点とする絞り込み、別 Initiative 専用の枠、全体番号の保持や切り替えは設けない。
			対象は epic-00750/design.cue D-06 で確定済み。対象行をさらに状態で除外しない。next の不明と、子のために残った終了親の枠も同じ選択操作を持つ。終了端の依存が next にないことと、親から子に継承済みの有効辺が子に残ることを区別する。範囲内の件数と明示し、全観測の状態理由や親の件数と区別する。空でも切り替えを残す。
			now は graph/layout.js の folds に合わせて cleanupCodes が空でなく keep_visible でない片付け候補をまとめ、展開して本人を選べるようにする。親の開閉と、同じ親の終了済み Issue をまとめる操作は表示だけに効く。完了・取りやめ件数を分け、集約行は開閉専用にする。集約の重複は避け、最も近い可視の集約先に寄せる。選択後にだけその行の入出辺を描き、依存の全辺を非表示で常設しない。
			"""
	}
	"D-05": {
		title: "構造の図のノードと依存の矢印を共通の段に載せる"
		satisfies: ["R-01", "R-02", "R-05", "F-01"]
		text: """
			基準は main c29405809 の src/spec_dock/assets/dashboard/。app.css の --sd-* と [data-st]、core/ui.js の STATES・stateMark、views/graph/draw.js の boxHtml・frameHtml、views/graph.css の .gx-box・.gx-frame を使って明暗両方に追従する。ready は青の再生印、doing は緑の進捗環、blocked は黄褐色の一時停止と箱の左の斜線、unknown は紫の疑問符と破線、done は淡いチェック。親は枠内に見出しと状態印を持ち、帯と◇を残す。子なし・段未確定でも四角い枠を置く。模型の白い背景には固定しない。
			D-01 の照合後に ctx.data（structure）の同じ id・番号の Scope とその全階層を stateMark に渡す。構造の図と同じ motion 指定、movedAt・isLive による直近30分の動きと進捗を使う。これは Scope の状態印の規則で、Orca の稼働判定には使わない。
			views/graph/layout.js の pairs と同じく先行側の state が done なら終了の破線、ほかは待ちの実線。束は全て終了時のみ破線。通常 Issue は closed を終了相当とし、不明端は理由を添える。graph/draw.js の edgeClass、graph/router.js の svg、graph.css の .gx-edges の線と三角の矢尻に合わせる。直接の依存は is-p1 の強調色と太さを優先し、終了の破線は残す。工程表の矩形を避けて後続へ入り、継承・境界で線種と色を塗り替えない。凡例で依存・指揮と前提の枠を区別する。
			"""
	}
	"D-06": {
		title: "構造の図の購読を使い、配置と稼働をノードに集約する"
		satisfies: ["R-01", "R-04", "R-05", "R-06", "F-02", "F-03"]
		text: """
			runtime/application/dashboard_http.py の /api/v1/repositories が渡す server.orca_web から app.js が createOrca を一度作る。core/orca.js は設定済み origin の /embed/agent-marks.js と CSS を読み、watchWorktreeSummary で orca-web.worktree-summary/v1 を購読する。工程表は views/graph.js と同じ ctx.orca を views/_shared/orca_marks.js の createOrcaWatch で追い、dispose で自画面の購読・寸法監視・描画予約だけを解除する。新しい接続、API、CSP の緩和は不要。
			配置は status() が ok の現在の summary() を使う。D-01 の同一リポジトリ・版の ctx.data の worktrees.status・paths・items と scopes[].worktrees を用い、forScope と core/orca_match.js の matchWorktrees に従う。末尾の / を除いたパスを優先し、ローカルのパスで project.id が確認できた場合だけブランチを照合する。複数の worktree を _shared/orca_logic.js の slotWorktree と同じ順でまとめる。D-07 と共通の自リポジトリの集合に絞り、有効な agent.id ごとに summary 内の最初の1件を採る。無効な識別子や対応の破損は診断し、別人に寄せない。
			配置ありをエージェントがいる作業中の場所として示す。稼働数は graph/command.js と同じく mark が working のエージェントだけを数える。待機・終了などは配置のみ。Scope の doing や進捗環、段から補わない。正常な空と、off・読込中・接続不能・worktrees 取得失敗を区別し、後者では現在の印と人数を外して状況を示す。
			「閉じる」は画面上の開閉。Initiative・Epic を畳むと自分と隠れる配下の配置数と「n体稼働」をその枠に集める。展開すると直接配置された印を親に残し、配下は最も具体的な表示先へ移す。Issue は自身の枠内の集計と個別の印を開閉できる。開閉操作は行選択と分ける。個別表示は graph/draw.js の orcaSlot の all 指定と paintOrcaMarks の buildMarks・renderAgentMarks に合わせ、照合済みの全員を並べる。既存の描画部品には、この画面で絞り込み・重複排除した worktree を返す forScope を渡し、共有の購読は変えない。多数の場合は枠の高さを広げ、段と行名の対応を保つ。
			配置先と指揮線の端は共通にする。全構造で対応付け、現在の範囲で本人の枠、折り畳みの集約行、最も近い表示中の祖先の順に置く。範囲外から祖先に寄せた分は内訳に示し、対象の行や段は増やさない。どこにも置けない指揮線の端と未所属の worktree は graph/unscoped.js の unscopedItems に従いチャート上部の Unscoped に置く。枠に置いた印は帯で再掲しない。範囲外で表示先も指揮関係もない Scope の配置はその範囲では表示しない。未所属に段は付けない。
			"""
	}
	"D-07": {
		title: "黄色い指揮線を依存の選択とは独立に描く"
		satisfies: ["R-02", "R-05", "R-06", "R-07", "F-02", "F-03"]
		text: """
			views/graph.js の paintCommand と同じく ctx.orca.commandSummary()、graph/command.js の ownWorktrees・commandPairs・placeAgents・commandModel を使う。既存の placeAgents は片端が自リポジトリなら残すので、工程表はその前に ownWorktrees（パスまたは確認済みの project.id）で summary の worktree を絞る。両端とも自リポジトリの組だけを扱い、帯にも外部の情報を渡さない。agents[].parent.id から親→子を一組ずつ作り、親不在・自己参照・重複を除く。構造上の親子や依存から推測しない。
			工程表の枠と印の実測位置を渡す。markIds の描画順で端点を決め、位置不明なら枠の上辺中央を使う。同じ枠で二つの印が分かれば弧、同じ集約先なら線を省き、展開で復元する。graph/command_view.js の layersHtml・createMotion、command_motion.js と graph.css の .gx-cmd・.gx-cmd-top に従う。--sd-cmd と --sd-cmd-glow の黄色、親に波紋、子に矢尻と印の囲み。子の mark が working なら流れ、done なら淡い線、その他は静止した点線。動きを減らす指定でも向きを読めるようにする。
			切断時は core/orca.js の commandSummary が保持する最後の正常な指揮線・帯だけを「前回の観測」と区別して表示する。最終正常取得から HOLD_MS（300000ミリ秒）未満に限り、期限で消す。現在の稼働数には流用しない。worktree の照合不能時には引かない。復帰時に再照合し、リポジトリ・版・範囲の変更後は古い描画を再利用しない。
			"""
	}
	"D-08": {
		title: "描き直す範囲を絞り、実ブラウザで測る"
		satisfies: ["R-02", "R-04", "R-06", "R-07", "R-08", "F-02"]
		text: """
			入出辺の索引は応答ごとに構築し、選択時は該当分を描く。Orca 通知では段を取得し直さず、印・人数と指揮線を更新する。graph.js と同じく ResizeObserver で寸法の変化を拾い、印の順序、配置、構造、範囲、summary の変化を commandKey 相当で検出する。寸法変更時は行と両種の線を合わせて再配置する。更新が重なれば描画をまとめ、D-01 の有効な画面で最新の状態だけを反映する。
			iss-00759 で配布物を実ブラウザから開き、初期表示は遷移開始から操作可能な描画まで、操作と通知は入力から行・線の更新を表示するフレームまでを同じ方法で反復測定する。件数・測定条件・結果と連続操作中の観察を残す。公開判断に必要な確認を API の応答時間だけで済ませない。
			"""
	}
}
compatibility: "リポジトリ横断画面、既存のルート、構造の図、時間の軸、ボード、詳細、既存の更新通知は維持する。"
