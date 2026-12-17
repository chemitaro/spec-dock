package spec

current: "8fa924ce4 の src/spec_dock/assets/dashboard/views/gantt/rows.js は prepare で葉の段を圧縮し、visible で折り畳みを投影。rowHtml は親も最終列だけに箱を置き、progress は summary.counts の直下 completed を使う。これでは孫 Issue や列別5状態が分からない。"
target: "同じ観測から二つの集計を導き、開閉に依存しない帯の座標を813にも渡す。"
design: {
 "D-01": {title: "列の偏りと全体の進みを分ける", satisfies: ["R-01","R-02","F-01"], text: """
  統括判断 msg_f5a5c96aa9b2。帯は今見ている時間軸の偏りなので当該 range、円は全体の進みなので全範囲。runtime/domain/gantt.py と presentation/dashboard_api.py は同じ Scope.state を range 別 gantt.nodes と全件 structure.scopes に載せる。追加 GET・API変更は不要。gantt/data.js の accept で repository・revision・range・snapshot を照合し、全件のID重複・未知の種類・5状態外など形式不正は同じ失敗経路へ。既存の親の診断は形式不正に含めない。統括判断 msg_a77d2c593062。全件の parent_id は未検証なので gantt.py の _parents と同じく、同一観測内の Issue→Epic、Epic→Initiative の各直接リンクだけを使う。外部親（canonical_structure.py が親番号を空にする）、欠落、種類違い、自己参照のリンクはその箇所で打ち切る。逆向きの children や番号で補わない。種類が上がる有効辺だけを最大2段たどるため循環を追わない。既に通った正常な辺への加算は残す。未所属行と既存診断は表示し、無関係な枝と工程表全体を拒否しない。stale の告知、旧応答の破棄を維持。
  prepare 後、visible より前に実 Issue から親をたどる。範囲内は n.parent と圧縮後の n.col（stage=null は max+1）、全件は parent_id で Epic と Initiative に1回ずつ加算。外部・欠落、親自身、集約行を数えない。summary.closing と直下内訳は説明用に残す。取りやめも done なら分子へ。番号別の疎な列集計と全件の5要素を観測更新で交換し、開閉や Orca 通知で再集計しない。
  """}
 "D-02": {title: "同じ軸に面と枠と印を重ねる", satisfies: ["R-01","R-02","R-03","F-02"], text: """
  rows.js の n.first〜n.col（空の親は自身の葉位置、子の空 Epic も区間に残す）を axis.interval で取る。第8版 .work/gen8.py の area_svg に従い標準時は左右3+2×深さpx内側、上3px、高さ16px、内側14単位。空の先頭は最初の有効分布を遡って使い、以後空なら前値を保持、全て空なら透明破線。各列は内高×件数比。2px未満の正の部分を2pxに固定し残りを未固定の件数比で再配分、違反がなくなるまで反復。0は0。1.5px縁でも実効2pxを下回らないよう内寸で計算。
  累積高さを SVG の境界にする。列境界 x の左右12pxの水平部を両制御点 (x,左高)、(x,右高) の三次曲線で結ぶ。同じなら直線。可変尺度では半幅を隣接列の半分以下に制限。下まで閉じた面を上から順に描き、背景との不透明な色混合で下層を透かさない。面だけを角丸で切り、点用の外層は切らない。gantt.css 内で第8版 mocks/v8.css の状態色と背景を混合（面72%、Issue 18%、円85%）。円は実比、最低高さ補正なし。展開時だけ別の透明枠を sizeFrames で子の下まで伸ばす。既存の行選択の帯や減光とは別に扱う。
  左列は --preferred と操作を維持し既定上限320を440に変更、現行49cqw・下限216・表に最低1列を残す制限を維持。既存600px未満のコンテナ規則でPを適用。縮小時は題名を先に省略し、印が収まらない手動幅にも狭幅の省略を適用。説明・読み上げには全範囲の内訳と範囲内の列別件数を区別して残す。
  """}
 "D-03": {title: "帯の操作と接続点を分離する", satisfies: ["R-03","F-02","F-01"], text: """
  統括判断 msg_f5a5c96aa9b2。親の .gt-box は区間全体で1つのフォーカス可能な操作対象。gantt.js で811 D-02の箱処理を拡張し、ポインターは track の矩形から引いた x を axis.column で表示列にし、キーは n.col。未定は既存 unknown。軸の由来と段を保存し、更新後は再投影、段が区間から消えたら末列。同じキーの2回目は軸を変えない。専用ボタンと代理端点が先、空マスと列の契約も維持。
  gantt/selection.js の .gt-end は末列の従来サイズの非操作アンカーとして残す。帯全体の中心に矢印を移さない。代理と .gt-anchor、非表示の実端点を保つ。813まで既存エージェント操作・印を末列の独立層に残し、commands.js の箱計測も末列基準にする。813には行キー、owners、各実ノードの col、axis.center と帯外周上辺を渡す。折り畳み・幅・スクロール・詳細・再描画で位置を再計測する。
  """}
}
compatibility: "811統合後に814、その帯の上に813。812とは選択・代理端点・gantt.js とブラウザー試験を取り込み時に照合。812の依存色と統括ペア条件はそのまま。814単体のPは既存のエージェント表示・操作を保ち、左の専用アイコンは813で完成。epic-00781 を優先し共通画面やAPIは変えない。"
