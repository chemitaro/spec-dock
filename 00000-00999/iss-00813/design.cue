package spec

current: "8fa924ce4 の src/spec_dock/assets/dashboard/views/gantt/agents.js は placements で全観測から所属を照合し、paintAgents で数と開いた .gt-tray に印を描く。commands.js は印がなければ箱に接続する。集約後の行キーだけでは元の列や直属を復元できない。"
target: "実所属、表示する行と列、指揮の相手を分け、同じエージェントIDを点・左列・詳細・線で使う。"
design: {
 "D-01": {title: "観測を一度照合し、実所属を保って表示行に写す", satisfies: ["R-01","R-02","R-03","F-01","F-02"], text: """
  ctx.data の全件 scopes と worktrees、既存 ctx.orca.summary() の worktrees[].agents（id、name（orca-web 730dc8c の summary は返さない。返したときだけ使い、ないときは R-03 の「名前不明」と agentType・ID）、agentType、mark、workingMode、elapsedFrom、elapsedBasis、parent.id）、marks() の buildMarks・renderAgentMarks で足りる。Orca と Dashboard のAPI追加なし。所属は placements の ownWorktrees・matchWorktrees、ローカル先着ID重複除外と曖昧時の除外を維持。byScope と assigned から ID ごとに実Scope・worktree・表示行・列・範囲外フラグを保持。実Scopeを上書きしない。
  統括判断 msg_f5a5c96aa9b2。814の prepare 後の各実ノードの col を使い、visible.owners で最寄りの表示行へ。親自身は自分の末列（閉じた祖先に隠れたときも元の末列）。未定は末尾の未定列。範囲外で列がなければ従来の代理行の末列、done・cleanup集約行なら既存箱。代理なしは既存の Unscoped 判定を維持。
  per-row の全員で buildMarks の max を人数以上にして順序を確定し、列ごとにその順を保つ。Issue 上辺は通常8px間隔、帯は axis.center の左右に9px間隔、各段を中央揃えし下へ8pxずつ。過密ならIssueは1列内1段、帯は4体単位のまま段数を増やし、使用可能幅と高さに合わせ間隔・径・縁を共通比で縮める。数を丸めずIDと中心を分離。点は絶対配置で面のクリップ外、pointer-events:none。旧トレイと展開状態は撤去し選択による高さ変化をなくす。
  """}
 "D-02": {title: "色の原本と確認条件を固定する", satisfies: ["R-01","R-03","F-01"], text: """
  色の参照先は orca-web/web/embed/agent-marks-view.js の MARKS・buildMarks と agent-marks.js、agent-marks.css の --orca-mark-*。部品の既定を上書きしない。実読時は working（monitoring含む）、blocked、waiting、done、sleeping、unknown の6種。blocked は許可待ち、waiting は入力待ちで色も異なる。語だけで「待ち」を一括変換しない。第8版のマゼンタ・赤・白抜きと色上書きは廃止。
  色の確定欄は owner-decision-23.md の最新追記と gantt-layout-v9.html の本人 check 結果を参照する。点の色の着手前に、統括が確認済みの対応・縁/輪・明暗の値、原本の版、根拠を記録し、全6種と監視中で突合。未確認・原本との差・未提供の状態区分は推測せず統括に戻す。仕様変更なら再審査。配置と814は独立に進められる。状態語も詳細と読み上げに残す。
  """}
 "D-03": {title: "左の常設欄と詳細を同じ一覧から描く", satisfies: ["R-02","R-03","F-01","F-02"], text: """
  rows.js と gantt.css で814の固定列に graph/marks.js と core/ui.js の印を再利用。表示可能なデータだけを描き、題名は省略可能にする。先行は indexEdges の incoming から from が state=done（外部なら終了確認済みの lifecycle）の辺だけを除く。欠落・不明は残し、多重辺、継承、outgoing.length と説明用の全内訳は変えない。
  _shared/orca_marks.js と同じ部品を工程表の専用枠で使い、狭幅規則に応じ max=4/2、時間だけを左で非表示。+Nは総数から実表示人数を引く。gantt.js で専用操作を811の行判定より先に処理。印・+Nは対象行の全員の詳細一覧を直接開き、印ならそのIDにフォーカス。集約行でも行選択に昇格させない。工程表専用の一覧を既存詳細表示領域に設け、通常の2回目でも表示。閉じれば元の選択とフォーカスへ。共通の agents_tab の実Scope単位の操作や iframe に子のIDを混ぜない。名前等はテキストとして扱い、部品の状態語・経過を使い欠測は不明。照合不能なら個人操作を無効化。
  watch通知で一覧・点・説明・線を同時更新。取得不能、部分不明、範囲外数、配置と稼働の既存告知を保つ。印の例外時は取得済みの名前・数を残し、失敗を告知、対応不明の点・線は消す。復帰時に再生成する。
  """}
 "D-04": {title: "選択条件と端点の投影を別にする", satisfies: ["R-04","R-02","F-01","F-02"], text: """
  統括判断 msg_f5a5c96aa9b2 と812 Dの選択条件。選択行に片端があるかは集約前の byScope.get(selected.id) で決める。graph/command.js の commandPairs と既存の対象リポジトリ判定を使う。全ペアからの Unscoped 配置と余白を保ち、絞った組だけ描画する。
  commands.js で点の矩形を .gt-world 基準に変換しIDで引く。両点ありなら既存の箱接続を置換し、同じ行でも別IDを消さない。第8版 .work/gen8.py に合わせ両点の上端を結ぶ三次曲線。制御点は各端と同じx、上側から縦差60px未満で22px、それ以外34px上。上端で切れるときは描画可能域へ収める。統括判断 msg_a77d2c593062。通常形が縦線に退化する場合、または同じ統括の複数経路が重なる場合だけ、端点を固定し両制御点のxを描画域内で横にずらす。同じ統括の子ID順で左右の空きと異なる移動量を割り当てる。片側しか空かない端でも移動量を分け、共通始点や単一点の交差を除き経路を重ねない。上端の制限で同一行が直線になる場合も縦のふくらみを描画域内側に確保する。mocks/v8.css の --sd-cmd、丸い点線と光彩。光彩は本数に含めない。操作を遮らず既存の動きの抑制を尊重。
  Unscoped は既存の代替端点と実点、前回の commandSummary はその観測だけで照合した従来の代替端点を選択時だけ使用。二重描画せず、現在の点に前回の線をつながない。再描画毎に現選択で絞り、位置確定後に再計測。失敗・解除・破棄では線と動き、lastLayers、古いID対応を無効化。依存の paintSelection を止めない。
  """}
}
compatibility: "811の選択、812の線の対象、814の帯と左列を取り込んでから統合。811 R-04・init-00749 R-07 の常時指揮線は本人回答2で更新。811の専用展開は左の専用操作へ移す。gantt.js・rows.js・commands.js・gantt.css・ブラウザー試験の重複を照合。epic-00781優先。構造の図、横断、共通パネルの既定、実データは変更しない。"
