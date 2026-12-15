package spec

current: """
	基点 a2d995642 の src/spec_dock/runtime/application/dashboard_http.py は gantt の GET を扱うが SCREENS に工程表はない。presentation/dashboard_api.py の gantt_document と structure_document は同じ形式の repository、revision、snapshot、notices を返す。domain/gantt.py の _summary は子 Epic の完了点も数え、_focus は完了を説明する子もたどる。
	以下の画面ファイルは src/spec_dock/assets/dashboard/ が起点。index.html に既に #notices と #view がある。app.js が structure、5秒の版確認、閲覧記録、共有の ctx.orca と画面の寿命を管理する。構造の図の layout は兄弟を配置するためのもので、工程表の座標には使わない。
	"""
design: {
	"D-01": {
		title: "リポジトリ別の入口と画面の寿命"
		satisfies: ["R-01","R-04","R-05","F-02"]
		text: """
			SCREENS、core/route.js の parseRoute、core/topbar.js の TABS、views/index.js の VIEWS に gantt を加える。/r/<host>/<owner>/<name>/gantt とし、withEmbed と既存の履歴処理を使う。横断の ALL_TABS・既定画面は不変。PC とモバイルで追加タブまで届くよう必要なら app.css のタブ列だけを横スクロール可能にする。
			views/gantt.js が id・title・icon・styles・render(root,ctx)・dispose() を提供する。専用の views/gantt.css と views/gantt/ 以下のデータ照合・行・尺度・選択・Orca・描画を分ける。初回は now、親と Issue 内の印は閉、選択なし。同じ画面内のテーマ変更などでは維持する。別画面への移動と別 repository では一切持ち越さない。
			画面世代ごとにイベント、createOrcaWatch、ResizeObserver、動きと描画予約を所有し、破棄時に解除、世代を失効、索引と DOM 参照を解放。共有の読取自体は止めない。ctx.current() が null の移動中や別画面への反映は禁止。再入時は新しい画面で取得し直す。
			"""
	}
	"D-02": {
		title: "範囲別の取得と同じ版の照合"
		satisfies: ["R-01","R-04","R-05","R-09","R-10","F-01","F-02"]
		text: """
			core/api.js に既存の api と getJson を使う関数を足し、この画面だけが GET /api/v1/r/<host>/<owner>/<name>/gantt?range=all|now|next を1値で要求する。ctx.repository と同じ ctx.data の正常な structure が必要。画面世代・repository・structure.revision・range と要求世代を保持。同じ組の再描画は進行中の要求か採用済みの結果を使い、失敗中は再試行を待つ。範囲・版の変更と再試行では要求世代を進める。旧図・印・両種の線を外し、連続切替で同じ組に戻っても旧世代の成功・失敗・描画予約を捨てる。
			適用直前に現在の組と照合。schema=specdock.dashboard/v1、repository、revision、gantt.range が揃い、snapshot.status=ok のときだけ一括採用する。全 Scope は structure.scopes の同じ id と number、kind に対応させる。id=null の external・missing は別扱い。配列と必須項目の型、番号の一意性、stage は正整数か null、親子の種類と参照、edges の端点、Scope ごとの focus とその参照を確認。diagnostics.cause など範囲外の原因は許す。段・対象・依存・開始可否を作り直さない。
			版違いは同期待ち。既存の更新で structure の版が変われば再取得する。同版で止まっても再試行できる。通信・404・503・形式不正や組の不一致は理由を出し、工程表の再取得、structure 側の失敗にはページ再読込を案内する。正常な空は「対象なし」。snapshot.fetched_at と stale または SNAPSHOT_STALE の警告を示す。通知の重複は D-07 で避ける。文字列は textContent または core/ui.js の esc、属性・クラスは許可値や検証済み数値で構成し、題名・診断・エージェント名を HTML やコードにしない。
			"""
	}
	"D-03": {
		title: "階層ごとに Issue の作業帯と本人の完了点を分ける"
		satisfies: ["R-01","R-04","R-10","F-01"]
		text: """
			nodes を番号で引き、Scope の parent で森にする。Initiative 以外で親のないものは未所属欄に部分木のまま置く。外部端は含めない。表示上の開閉を適用する前に下から子孫 Issue の確定 stage の最小・最大と未確定 Issue 数を集める。Issue 自身はその1段、親の作業帯は両端の段を含む。未確定が混ざれば「判明分」と件数、全て未確定なら長さなし。子 Epic の段を含む summary.minStage・maxStage・unplaced をこの計算に代用しない。親の◇には本人の stage だけを使う。
			根同士、各親の直下同士、未所属の根同士をそれぞれ (本人の stage、最初の確定作業段、number) の数値昇順で並べ、親の直後に子を再帰的に置く。Issue は開始も本人の stage。段不明・作業なしは該当キーで既知値の後、同じなら次のキーへ。開閉で変えず、範囲・版の変更時に作り直す。
			全観測の直下の summary.counts を open・completed・not-planned・unknown 別に示す。empty は未詳細、empty=false で範囲内の子が0なら範囲外、closing は閉じ待ちと表示する。lifecycle と Dashboard の state・reason、readiness の state・ready・in_progress・blockers・unknown を区別して確認可能にし、範囲内の依存が0でも開始可と推定しない。P2 の回帰は tests/support/dashboard_gantt.py の GanttExamples を通し、JSON 復号後の実型を固定する。API 変更なし。
			"""
	}
	"D-04": {
		title: "3範囲と折り畳みを独立させる"
		satisfies: ["R-01","R-02","R-03","R-04","R-06","F-02"]
		text: """
			views/graph/draw.js の RANGES の値・表示名・説明で切り替える。基準は構造の図の nest、focus なし。all は全件、now は開いた行と対象の祖先、開いた親が全子孫終了でないときの終了した子を含む。next は候補外の未終了の葉（不明を含む）とそれを包む枠。終了した親枠も選択可能。終了端の依存が消えても子への有効な継承は残り得る。これらは GET の検算用で、返った行や辺を再び絞らない。
			親の開閉、now の cleanupCodes が空でなく keep_visible でない候補の集約（初期は集約）、同じ親の終了 Issue の任意集約（初期は個別）を別々に持つ。候補を優先し二重集約しない。兄弟の並びで最初の対象の位置に開閉専用の行を置き、対象の完了・取りやめ・他の件数を区別する。展開で元の並びに戻す。候補を開けば個別の行も選べる。
			各番号に対し、本人から上へたどり最初に見える本人・集約行・畳まれた祖先を一つ対応させる。上位の折り畳みに隠れた集約行は使わない。開閉状態は同じ repository で残る同一 Scope に限り引き継ぎ、新規は初期値。選択は一件。行の開閉や明細操作と分け、行クリックと Enter・Space で選択・置換・再選択解除、Escape で解除する。畳んで隠したら解除。範囲・版変更中は候補 ID のみ保持し、採用時に同じ id・番号の行が見えれば新しい値で再選択、他は解除する。フォーカスは残る操作元または開閉元に戻す。
			"""
	}
	"D-05": {
		title: "共通の尺度と構造の図の表現"
		satisfies: ["R-01","R-02","R-03","R-05","F-01"]
		text: """
			表内で縦横にスクロールし、行名列と目盛りを固定する。全行共通の尺度が目盛り、点の中心、段区間の左右端を返す。箱・作業帯・◇・前提の帯・矢印の端を同じ内容座標で決める。段1から最大の確定段までを使い、空・全件未確定では目盛りを捏造しない。配置とは別に番号と段を保持し、テスト用の異なる間隔、将来は番号に結合する日付を尺度の別入力にできる。
			各行にチャート内の四角いノードを持たせる。親は見出し・印の枠と作業帯、別の◇。段 null の Scope は未確定欄の点と枠にし、diagnostics の code と原因番号を示す。確定した子の帯は残す。状態不明でも段があればその位置を保つ。external（同じリポジトリの通常 Issue）と missing は欄外の番号札にして開閉状態または欠落・種類競合などの理由を添える。
			app.css の --sd-*、[data-st]、core/ui.js の STATES と stateMark（同版の structure の Scope と全件の byId、motion=true、movedAt・isLive の30分と進捗）を使う。graph/draw.js の boxHtml・frameHtml と graph.css の箱・親枠に合わせ、ready は青の再生、doing は緑の進捗環、blocked は黄褐色の一時停止と箱の左の斜線、unknown は紫の疑問符と破線、done は淡いチェック。両テーマで文字も添える。構造の図の兄弟の段は持ち込まない。
			"""
	}
	"D-06": {
		title: "方向別の束と、選択した行の前提の帯"
		satisfies: ["R-02","R-03","R-04","R-05","F-01","F-02"]
		text: """
			採用時に edges を to と from の両方で索引化する。左（入）・右（出）に本人の境界別本数と、うち inherited の本数。same_epic・other_epic・other_initiative・unknown・external・missing を同じ Epic、別 Epic、別 Initiative、所属不明、通常 Issue、欠落として区別する。親の数に配下や完了用の親子を加えない。
			選択時だけ両索引の該当辺を同時に描く。親自身への端は◇、隠れた相手は D-04 の集約先に付ける専用の印、未確定・外部は D-05 の点・札。可視端の組・方向・境界・継承区分が同じなら束ね、本数と実際の from→to、両端の種類、継承表示と declaredBy の一覧を読めるようにする。本人の◇と配下の印を区別し、束の展開で実端を復元する。
			線は枠間の余白を通し、必要なら余白を広げて他の矩形を避け、後続に三角の矢尻。graph/draw.js の edgeClass、graph/router.js と graph.css の .gx-edges に合わせる。先行が done または external の closed なら終了、束は全員終了時だけ破線（4 3）、他は待ちの実線。不明は理由付き。直接の is-p1 相当の強調色と太さを優先し破線は維持。境界と継承は札で示す。
			選択番号の focus.direct は実線枠、indirect は破線枠。両集合の件数と和を示し、childrenOfPrerequisites は完了説明の印だけを重ねる。隠れた前提は集約先ごとに番号を一度だけ直接・間接別に数える。下流を足さない。両集合のうち最小の確定段から本人の点まで選択行に前提の帯を重ねる。未確定混在は判明分、確定前提なし・本人未確定なら長さを描かず件数と理由を残す。作業帯・前提枠・依存・指揮は凡例で区別する。
			"""
	}
	"D-07": {
		title: "範囲の外も含む循環を一度だけ知らせる"
		satisfies: ["R-09","F-01","F-02"]
		text: """
			iss-00761 の structure.notices を app.js が core/topbar.js の renderNotices で #notices に出す。全体の該当番号は structure.anomalies で code=DEPENDENCY_CYCLE の集合。エラー1件に対象数、昇順先頭3件までと超過時の「ほか」、spec-dock workspace sync --source github と spec-dock workspace validate を表示する。汎用異常・古さ・版の通知と共存し、操作で消さない。gantt.notices を二重に描かず、nodes から全体診断を推測しない。
			同版の行にだけ D-05 の理由を出す。版違いの間も共通欄は現在の structure に従う。読取不能で最後のモデルがあれば取得不能とその通知を併記し、なければ循環有無を断定しない。正常版や移動先の通知で置換する。
			"""
	}
	"D-08": {
		title: "配置と稼働を一人一か所に対応させる"
		satisfies: ["R-04","R-05","R-06","R-07","F-03"]
		text: """
			app.js の createOrca が既に読んでいる ctx.orca を views/_shared/orca_marks.js の createOrcaWatch で追う。現在の配置は status()=ok の summary()（orca-web.worktree-summary/v1）と照合済みの structure から得る。接続や権限、CSP は増やさない。
			worktrees.status=ok の paths・items と scopes[].worktrees を使う。graph/command.js の ownWorktrees で末尾 / を除いた自リポジトリのパス、またはそのパスで確認した project.id に限定してから、core/orca_match.js の matchWorktrees でパス優先、確認済みプロジェクト内だけブランチで照合。空・不正なキーを照合に使わない。自リポジトリに絞った summary 順で有効な agent.id の最初の1件だけを残す。同じ絞り込み結果とオブジェクトを印と指揮線の両方に渡す。
			全構造で照合してから D-04 の可視先に集める。対象外の Scope は全構造で最も近い表示可能な祖先の可視先に寄せ、範囲外の内訳を示す。対応不能な循環した親鎖は反復を止める。表示先のない範囲外は指揮端だけ、未所属の worktree は graph/unscoped.js の unscopedItems に沿って上部の Unscoped に置く。枠に置いた人は同じパスやブランチで上部にも出ないよう除外する。段・Scope 行は増やさない。
			枠ごとに配置全員と mark=working の人数を「配置n体・m体稼働」と表示。待機・終了は配置にのみ数える。閉じた親は自分と隠れた配下、開いた親は自身と残る集約分。Issue は集計から個々の印を展開可能。開いた枠では対象を絞った forScope を持つ画面内アダプターを介し、_shared/orca_logic.js の slotWorktree の順と paintOrcaMarks の all 指定で buildMarks・renderAgentMarks を使う。印は折り返し高さを確保する。
			正常な0人と off・読込中・接続不能・対応情報取得失敗を分ける。後者は現在の印と人数を外し状態を表示。破損・曖昧な対応は診断して該当分を不明とし、別人で補わない。印の描画だけが失敗した場合は位置を推測せず集計と警告を残す。Scope の doing や進捗環から稼働を判定しない。
			"""
	}
	"D-09": {
		title: "指揮の親子を現在または前回の観測として描く"
		satisfies: ["R-02","R-06","R-07","F-02","F-03"]
		text: """
			ctx.orca.commandSummary() を D-08 と同様に限定してから commandPairs を呼ぶ。agents[].parent.id の親→子を一組ずつ、親不在・自己参照を除外する。既存の placeAgents は片端が自リポジトリでも残すので、必ず両端を先に制限する。placeAgents に枠・集約行と全構造の階層を渡し、D-08 と同じ表示先に揃える。unscopedItems の返した places と上部の行を commandModel へ渡す。
			markIds の描画順と実測矩形で印の上の端点を決める。位置不明なら枠上辺中央。同じ枠で2印が分かれば弧、同じ集約先に隠れれば線を省き、開くと復元。graph/command_view.js の layersHtml・createMotion、command_motion.js と graph.css の .gx-cmd・.gx-cmd-top に従い、単独の直リンクでも必要なスタイルを読み込む。--sd-cmd と --sd-cmd-glow の黄、親の波紋、子の矢尻と印の囲み。子が working なら流れ、done は淡く、その他は静止点線。動きを減らす場合も向きは残す。依存の解除では消さない。
			切断時、現在の集計は不明に戻す。core/orca.js が最終正常取得から HOLD_MS（300000ミリ秒）未満だけ保持する commandSummary の指揮線と上部の帯に「前回の観測」を明示し、期限通知で消す。独自の延長なし。照合不能なら出さない。復帰、リポジトリ・版・範囲変更で旧描画を外し、現観測と表示先で照合し直す。
			"""
	}
	"D-10": {
		title: "変更をまとめ、配布物で操作を測る"
		satisfies: ["R-01","R-02","R-04","R-05","R-06","R-07","R-08","R-09","F-02","F-03"]
		text: """
			選択で描くのは索引から引いた本人の関係だけ。Orca 通知では GET せず配置・人数・指揮を更新。commandKey 相当で構造・範囲・配置・印順・寸法・summary の変化を検知し、取得状態と保持期限も別に反映する。ResizeObserver で行高や印の位置が変われば両種の線を合わせ直す。入力は順に受け取り、描画をフレームごとにまとめて最新世代だけを反映する。
			runtime/infra/dashboard_assets.py の配布元は wheel 内の assets/dashboard。静的導入や static-inventory.json は変更しない。隔離した通常導入の配布物で HTTP、実ブラウザの描画、操作後の端点を確認する。計測手順は plan.cue の T-15〜17 と verification に固定する。
			"""
	}
}
compatibility: "既存タブ、横断画面、詳細、検索、履歴、埋め込み、版と取得状態の通知、既存の seen の契約を維持。構造の図の配置と範囲、API・CLI・永続データ、利用中の導入環境には手を加えない。"
