# 依存の工程表（Gantt Chart）の経緯と再開の入口

この Initiative（init-00749）を、議論と資料の格納の場所にする（本人の依頼、2026-12-15、CTO の handoff msg_fdf55be6d5b0）。統括を引き継ぐときは、このファイルを読み、下の「今どこまで」から再開する。

- 統括：SpecDock の開発の統括（Orca Run `run_47b7f9db827f`、CTO の配下の task `task_b1815763a916`）。本人の言葉は CTO（orca_session_id:698a1674…）経由で届く。
- 運用：本人の原文を受け取るたびに `owner-decision-NN.md`（決定）か `owner-answers-NN.md`（答え・考え）に保存する。節目（決定・資料・Issue の作成やマージ）ごとに、このファイルの「今どこまで」を直す。
- 構造：init-00749 → epic-00750（段の計算と API）→ iss-00757、iss-00758／epic-00751（表示）→ iss-00759。

## 経緯（時系列）

| 日時（2026-12-15） | ファイル | 要点 |
|---|---|---|
| 00:18 | `request.md` | 本人の元の依頼：Milestone による段階的な計画と、工程表（Roadmap View）。 |
| 00:18 | `investigation.md` | 事前の調査（GitHub Milestone の能力、SpecDock の今の実装、衝突点）。 |
| 01:00 | `owner-answers-01.md` | 第1回の答え：Description に機械情報を置かない、owner の概念なし、順序は GitHub の情報だけ、Milestone の順で開始を止めない、親子の受け継ぎ・上書きの案。 |
| 01:08 | `premises-v2.md` | 第1回の答えで直した前提（worker が作成）。 |
| 09:37 | `owner-answers-02.md` | 第2回の考え：Gantt は依存が主体、Milestone は補助、順序を守らせるなら「Milestone のゲート」の Issue に依存を集める。Q-A〜Q-C は保留。 |
| 09:39 | `owner-answers-03.md` | 第3回の考え：新しい機能なしで、Milestone は Epic や題名付き Issue で表せる。追記：階層を越える Milestone は破綻しやすい。 |
| 09:52 | `owner-decision-04.md` | 決定：Milestone は作らず Gantt Chart だけ。日付・見積もりなし、節目は Epic と題名付き Issue、GitHub Milestone と連携しない、節目の Issue は人が確かめて閉じる。Scope の題名を変えた。 |
| 10:56 | `owner-decision-05.md` | 決定：画面は案C、どの行でも上流・下流の両方向の矢印、日付の横軸は将来（段の計算と描画を分ける）。追記：全 Initiative を含む全体、3つのスコープ（すべて・現在・これから）は Structure View と同じ、段はスコープごとに1から。 |
| 11:18 | `owner-decision-06.md` | 決定：範囲は1つの repository（全プロジェクトのビューは将来）、公開は 757〜759 がそろってから1つの版で導入前に本人の承認、500件規模は 759 で確認。追加：Structure View のデザインの継承、Orca のエージェントをノードに出す（作業中と稼働を区別、黄色い線、折りたたみで「n体稼働」）。 |
| 13:00頃 | `owner-answers-07.md` | 第7回の考え：工程表は Issue の依存で並べ、Epic・Initiative は属する Issue の最初から最後の帯をかぶせる（下から組む）。並びは階層の順と時系列の両立（完了の点で並べる案）。Structure View は案A（Issue の線で全体を数え直す）を基本にし、偽の循環は示さない。循環の安全装置の確認。直前の「推奨どおり（案C）」は誤送信。分析を依頼。 |
| 14時台 | `owner-decision-08.md` | 第7回の答え：帯は Issue だけ＋親の ◇、並べ方は完了の点→開始の段→番号。Structure View の移行は単独の分かりやすい資料を作る（Opus）。循環はコマンドで作れない仕組みを維持し、見逃しも直し、同期でエラー＋Structure View・工程表の画面にエラー表示（別の Issue）。 |
| 15時台 | `owner-decision-09.md` | Structure View は工程表に合わせて移さない（構造を示す図で、コンパクトさと一枚の全体を優先。工程表とは役割が違う）。移行の Issue は作らない。段から外れた Epic が段1に並ぶ件も「修正不要」（追記）。 |
| 16時台 | `owner-answers-10.md` | サブの提案（急ぎでない）：Structure View をコンパクトで美しく見せる案。横に広がる原因を実データで示し、2〜3案を見本の図で。実装はせず本人が選んでから。 |
| 夕方 | `owner-answers-11.md` | サブの2問の答え：完了札で全部伏せる案は採らず、「今」は実施中・実施可能・ブロック中と、それらに依存でつながるもの（終わったものも含む）を出し、つながらないものを札に伏せる。Epic をまたぐ線を1本にまとめる案は採らない（宣言された Epic どうしの依存だけ線にする）。本人の案で測り直す。 |
| 夕方 | `owner-answers-12.md` | 決定：Structure View の範囲「今」は、実施中・実施可能・ブロック中と、それらから上流へ全部たどってつながるもの（終わったものも含む）を表示し、つながらない終わったものは札にまとめる。Epic どうしの線は宣言された依存だけ。依存のない未完了は表示したまま。実装は工程表の後。 |

## 資料（artifacts/）

| ファイル | 中身 | 置き方 |
|---|---|---|
| `milestone-decisions.html` | 第1回の判断の資料（Milestone の前提と問い） | 実体 |
| `milestone-inheritance.html` | 第2回：受け継ぎ・上書きと順序の方式 | 実体 |
| `milestone-gates.html` | 第3回：ゲートの Issue、新しい機能なしの案、階層を越える Milestone の評価。推奨は既存の階層と依存、追加は工程表だけ | 実体 |
| `gantt-design.md` | 画面の4案（推奨・採用は案C） | 札（実体は Git の外。taikyohiyou_project の実データを含むため） |
| `gantt-issue-first.md` | 第7回の分析：Issue から組み立てる案、並べ方（完了の ◇ の順を推奨）、案A の共用、循環の安全装置の確認 | 札（実体は Git の外） |
| `structure-compact.md` | サブ：Structure View をコンパクトに見せる案（推奨は案1＋案2：終わったものを完了札に、Epic をまたぐ線を1本に） | 札（実体は Git の外） |
| `structure-migration.md` | Structure View の移行だけの分かりやすい資料（前後の図、何が変わるか、なぜ別の Issue か、工程表とどう共有するか） | 札（実体は Git の外） |
| `structure-bug.md` | Structure View の段の不具合の説明（推奨は C：757・758 の後に別の Issue で Structure View も工程表の段を使う） | 札（実体は Git の外。同上） |

配信は tailnet の中の http://100.85.74.8:8765/（milestone-gates.html、gantt-design.html など）。

## 今どこまで（2026-12-20 時点、0.9.22 を出した後）

- 仕様：init-00749、epic-00750、epic-00751 は第5回までの決定で書き直し、spec-review に合格（主審 Opus 5.5 high、追加 GPT-6.3 Astra high）。子の採番後の再審査も合格。
- 子の Issue：iss-00757「有効な依存と親の完了から全体の段・前提集合を求める」（strict）、iss-00758「工程表の範囲別データを Dashboard の読み取り API で渡す」（strict、757 を待つ）、iss-00759「工程表の3範囲を切り替え、選択行の両方向と前提の帯を描く」（standard、758 を待つ）。
- 進行中：
  - 第6回の決定を init-00749・epic-00750・00751 に入れ、再審査に合格（主審・追加とも1回目で pass、P0/P1 なし）。新しい Issue は不要。iss-00758 の受け入れに R-07（1つの repository、structure と同じ版の照合）、iss-00759 に R-05〜08・F-03（構造の図の外観、既存の ctx.orca からのエージェントの配置・稼働・集約、両端が自 repository の黄色い指揮線、537件の実測）を足した。iss-00757 は変わらない。残る P2：公開の契約と版の更新の担当、速さの数値基準、KIND_LABEL_MULTIPLE の端点の分類。
  - iss-00757：マージ済み（PR #762、687ea9002、Issue completed）。`src/spec_dock/runtime/domain/gantt.py`。
  - iss-00758：マージ済み（PR #768、5a01527b7、Issue completed）。範囲別の Gantt の読み取り API（`presentation/dashboard_api.py`、`application/dashboard_http.py`）。最終品質ゲートの追加審査の P2 2件（試験の抜け：`readiness.in_progress` の真偽値と整数の取り違えを検出しない、親の `counts.unknown` が0でない場合の変換を試していない）は、iss-00759 の実装の中で埋める（759 がこの API を読むので、受け入れに入れる。別の Issue は立てない）。
  - iss-00761（循環の検出と表示）：マージ済み（PR #771、a2d995642、Issue completed）。本人の A 案（iss-00761/discussions/owner-decision-01.md）で回復 f96a0121a を revert（1c7ed6788）。同時同期の競合は後続 iss-00770（#770、epic-00080 の下、strict）。
  - epic-00750：子の 757・758 の完了で閉じた（completed）。
  - iss-00759：マージ済み（PR #773、0af6688a5、Issue completed）。ゲートは回復1回で P1 9件を解消、全 pytest 6105 passed、実 Chrome の試験合格。残る P2：開閉時のスクロール復元、尺度試験の初回表示待ち。epic-00751 も閉じた。
  - 版の公開：757〜759 と 761 がそろった。main には epic-00763 の 764・765（版の警告）も入っているため、0.9.18 を今出すと13の登録先すべてで閲覧の警告が出る。案A（今出し各 repository をすぐ更新）／案B（766・767 まで待ち1回の切替）を CTO 経由で本人に質問中（CTO の推奨は B）。承認の材料として画面の写し（`.workbench/coordinate/gantt-preview/`、http://100.85.74.8:8765/ ）を作成中。
  - iss-00774（外部 Issue の行で状態と診断を区切る）：マージ済み（PR #775、94c0b90b3）。
  - epic-00763：iss-00766（変更を実行前に止める）をマージ（PR #777、708f15795、Issue completed）。最後の iss-00767（手順の配布と結合の確認、strict）は仕様の審査に合格（主審・追加とも round 2 で合格。Gemini は別の Scope の canonical の変化で2回とも worktree_changed となり未取得）。Phase B は S-01〜04 を f4429dc77 で完了（全 pytest 6633 passed、隔離の見本で禁止発行0、更新と復旧の4検査が合格）。最終品質ゲートに合格し、マージ済み（PR #787、9a1176530、Issue completed）。epic-00763 を閉じた（764〜767 がすべて completed）。
  - 第13回の決定（`owner-decision-13.md`）：写しを見た本人が、Initiative・Epic を横に長いノード（帯）に、選択の矢印を両方向に、線と四角を構造の図と同じ部品にするよう求めた（0.9.18 の前）。第8回の帯と ◇ の表し方を置き換える。iss-00776（epic-00751 を再開して配下、standard）の Phase A を開始。直したら写しを撮り直して本人に見せる。
  - 第14回の決定（`owner-decision-14.md`）：第13回の「横に長いノードの中に情報」を本人が取り消し。情報は左の固定の列に集め、表の中は状態の色のバーと Orca の小さなアイコンだけ、横軸の「段n」をやめる、縦横の密度を上げる。矢印（両方向、構造の図の部品、直接は実線・2次以降は点線）は生きている。配置は CTO の案を採用。iss-00776 の仕様を書き直し中。写しで1画面の行数と537件の縦の長さの前後比較を出す。
  - 第15回の依頼（`owner-answers-15.md`）：仕様を固める前に、情報の配置の分析（棚卸し、要否と置き場所、状態の表し方の案、密度の数字、見本）を HTML で本人に見せる。iss-00776 の書き直しは止め、分析の資料（`.workbench/coordinate/gantt-layout/gantt-layout.html`）を作成中。
  - 第16回の決定（`owner-decision-16.md`）：資料は「かなり良くなっている」。状態は案A、矢印と範囲の切替は構造の図を再現（2次以降の線は構造の図の実装が正）、背景を合わせる。新しく、Initiative・Epic の入れ子の表し方を Web の調査と Gemini で分析して2〜3案。行の高さと公開の時期は未決。資料を第2版に更新した（札 `artifacts/gantt-layout.md`、第1版は `gantt-layout-v1.html`）。構造の図の実装は、終わった依存が破線・これからが実線で本人の記憶と一致、2次以降は薄い青の実線。入れ子は3案（枠＝推奨、括弧のまとめバー＝Gemini の推奨、内訳入りのまとめバー）。本人に決めてもらう点：行の高さ（22px は33行、28px は26行）、入れ子の表し方、矢印を選んだときだけ描くか、上の帯の状態の札。CTO に URL を送り、本人の選択待ち。iss-00776 は選択まで止める。
  - 第17回の決定（`owner-decision-17.md`）：入れ子は「枠」、行 22px、矢印は選んだときだけ。追加で、枠の中の薄いグリッド、セルの集まりとしてクリックで行と列を網掛け、Excel と同じ列・行・バーの選択、矢印は右の辺から出て上か下の辺で受け曲がりは1か所以下。未決：上の帯の状態の札、版の時期。iss-00776 の仕様の書き直しと審査を再開（ctx_cb62584ea4fc、codex astra xhigh）。仕様は第18回の凡例まで反映して審査に合格（Opus・Astra は round 2 で合格、Gemini は1回目合格・2回目は worktree_changed で未取得）。Phase B（S-01〜06）は bcc64cc4c で完了：1440×900 で5行6列・65,854px → 32行23列・13,024px、混み合う場面の矢印は右出・上下入・各1曲がり。速さは初期 221→474ms、選択 19→77ms に増え、退行かの判断を最終品質ゲート（ctx_4f5a06e63a51、codex astra high）に頼んだ。ゲートは回復で合格し、マージ済み（PR #788、d33e3df9a、Issue completed）。速さは初期 221→319ms、選択 19→83ms、通知中 33→196ms で、取りこぼし・端点ずれなく R-09 に適合。
  - 第18回の決定（`owner-decision-18.md`）：状態の札は上の帯の「?」のアイコン1つに隠し、選んだときに状態の札とほかの記号・線の説明をまとめて出す（iss-00776 に入れる）。版 0.9.18 は案B：iss-00767 と iss-00776 の完了を待って1つの版にし、導入の前に本人の承認を取る。
  - 第19回の依頼（`owner-answers-19.md`）：資料は改訂ごとに新しい版のファイルを作り、最新の見た目だけを載せ、古い版はリンクで残す（今後の資料も同じ）。配置の資料の第3版（`gantt-layout-v3.html`、第2版は `gantt-layout-v2.html`、入口 `gantt-layout.html` は版の一覧）を作成し、CTO に URL を送った（札 `artifacts/gantt-layout.md`）。
  - 第20回の答え（`owner-answers-20.md`）：第3版は「見た目はかなり良い」。枠の線をはっきり、◇ の意味を説明して残すか消すかを推奨、達成の状況の表し方の候補（CTO の見立ては左の列の「7/12」と輪＋終わったら枠を完了の色と ✓）。第4版（`gantt-layout-v4.html`）を作成し CTO に URL を送った。推奨は枠の線を濃く、◇ を消す（第8回の取り消し）、達成の状況は D（左の列の輪と数＋終わった枠を灰に）。本人の選択待ち。
  - 第21回の決定（`owner-decision-21.md`）：◇ を消す（第8回の取り消し）、達成の状況は D、枠の線はその Epic・Initiative の状態の色（構造の図にそろえる）、◇ の空白の段をなくす。追いの Issue iss-00779（epic-00751 の下、standard）を作成。iss-00776 のマージの後に仕様化・実装し、0.9.18 に入れる。直した後の見た目は `gantt-layout-v5.html` で見せる。iss-00776 のマージ後に Phase A を開始（ctx_d51d78ed4cc1）。決まったら iss-00776 のマージ後に追いの Issue で実装し、0.9.18 に入れる（予定）。
  - iss-00779：マージ済み（PR #797、9d28f6495、Issue completed）。◇0・親専用の列3→0・総列40→37、枠は状態の色、完了の配下は薄く、左列に輪と「完了/全体」と閉じ待ちの札。ゲートは2回目で合格（追加の P1 2件を修正）。速さは選択の中央値 80.3→121.8ms（数値の上限の規定なし、取りこぼし・端点ずれ0）。残る P2：通常幅で親の人数が出ない、進捗の試験の初期描画の競合。実際の画面の写しで第5版（`gantt-layout-v5.html`）を作り、CTO に URL を送った。決定21との食い違いなし。本人に確かめてもらう点：決定21の4点、枠の線が見本より細い（Epic 1px、Initiative 上辺 2px）、親の状態の印の位置、取りやめを含む親の輪、選択の速さ。0.9.18 の残り：iss-00791（試験が本物のジョブに触れない、優先）、iss-00793・00796（間に合えば）。そろったら版を作り、導入の前に本人の承認を取る。
  - 0.9.18 の Issue はすべてマージ済み：iss-00786（PR #790）、iss-00779（#797）、iss-00791（#801。Linux の試験が落ちたままマージした統括の誤りを #803 で直した、5f09acc74）、iss-00793（#802、d9ae11bf8）、iss-00796（#799、4e8e7b8c1）、iss-00795（#804、9612f8f0e、`work pause`）。PM-taikyohiyou の bug 1・3・4 は直ったと先方が受け取った。版の更新の Issue iss-00805（epic-00080、light、0.9.17 の iss-00756 と同じ形）を作り、仕様化と S-01 を ctx_066fb793d3f2（codex astra medium）に依頼。そのあと最終品質ゲート、PR、マージ、候補の wheel を隔離した環境で確かめ、導入の前に CTO 経由で本人の承認を取る。工程表の第5版の確認（todo t-p3er、出す／先に直す）は本人の答え待ち。
  - iss-00805：マージ済み（PR #806、42e65fb6d、ゲート1回目で合格、全 pytest 6717 passed）。main は 0.9.18。候補の wheel（`/private/tmp/spec-dock-0918/dist/`、sha256 66d5812c…）を launchctl を差し替えた隔離の環境で確かめた（版 0.9.18、新しい初期化が通る、本物のジョブは不変）。導入（共有の道具の入れ替えと登録先の installation update）の承認を CTO 経由で本人に依頼（msg_ef6e8e231908）。
  - 0.9.18 の導入：本人が承認（todo t-sq50、install、2026-12-17）。共有の道具を 0.9.18 にし（本物の canonical-sync は exit 0）、道具のリポジトリ5つを PR で更新（orca-web #127、shipcast #39、orca-telegram #10、sem-refactor #53、gemini-web-cli #49。spec-dock は版の PR で済み）。ほかの scope は各統括が更新する。0.9.17 の wheel は `tools/spec-dock/.workbench/release-0918/` に戻し用に保管。
  - 工程表の第5版：本人が「出す」と答えた（todo t-p3er、2026-12-17、CTO 経由）。使いながら直し、直したいことは後の版の新しい Issue にする。0.9.19 は予定どおり todo の画面（epic-00781）が最優先。init-00749 の子（epic-00750、00751）はすべて完了したので、init-00749 を completed で閉じた。
  - 第22回の指摘（`owner-answers-22.md`、17点、CTO の item 120）：init-00749 を再開し、epic-00809 の下に iss-00810（A1 帯のスクロールバー）、iss-00811（B1・B2・D1 1回目は選択・2回目で詳細）、iss-00812（C1〜C4 依存の線、811 の後）、iss-00813（E1〜E4 エージェントの表示）、iss-00814（G1〜G4 状態の色）、iss-00815（F1 外のエージェントの線、まず調査）。810・811・815 は仕様化を開始。813・814 は見本の第6版（`gantt-layout-v6.html`、作成中）で本人が選んでから。0.9.19 は epic-00781 が最優先で、これは並行。
  - 0.9.19：出した（2026-12-19）。版の PR #840（132c1013d、タグ v0.9.19）。内容は epic-00781（783〜785、todo の答える画面）、794、792、epic-00809（808、810〜814）、818、807、789 ほか。819〜821 は 0.9.20 へ。本人の承認（CTO 経由「iss-00785 を最優先にして 0.9.19 のリリースと手元への導入まで進める」）で共有の道具を 0.9.19 にし（wheel は `tools/spec-dock/.workbench/release-0919/`、sha256 7b01cf45…、0.9.18 は `release-0918/` に戻し用）、常駐の Dashboard は 0.9.19 で再起動済み。道具のリポジトリ6つを PR で更新してマージ済み（orca-web #128、shipcast #40、orca-telegram #11、sem-refactor #67、gemini-web-cli #105（CI なし）、orca-relay #23）。本人に実機の確認の todo t-ncb2（2タブ同時・iPhone）を追加。0.9.20 まで、Dashboard で答えた後は急ぐものだけ担当に一言送る（iss-00832 で自動化）。GitHub Release は iss-00736 の本人の答え待ちで作っていない。
  - 0.9.20 の進行（2026-12-19）：iss-00819 マージ済み（PR #841、d8daa01bb、ゲート第2系列で合格）。iss-00820 を実装中（ctx_621189df39cd）、821 は 820 のマージ後。iss-00839（index.lock の残留、自動では消さず案内）と iss-00832（答えたら --reply-to を起こす。送信元のハンドルを明示設定したときだけ送る。この Mac での設定はマージ後に統括が行う）は最終品質ゲート中。版の変更は 0.9.20 の版の Issue を別に立てる。
  - 予算のブレーキ（2026-12-19、CTO 経由、Back Office の全社配分 `content/knowledge/company/resource-and-token-allocation.md`）：OpenAI の週の予算のブレーキが 12-25 10:27 JST まで。それまで SpecDock は新しい specify・implement・gate を始めない。0.9.20 は出さない（マージ済みの部分が実際の障害を直す場合は CTO に先に聞く）。0.9.20 のマージ済み：819（#841）、839（#843）、842（#845）。止めたもの：iss-00832 のゲート（回復の回、両審査は合格、全 pytest の再実行の途中）、iss-00820 のゲート（第2回の新 P1：絞り込みを変えると保存した順が戻る、回復の修正の着手直後）。どちらも wip のローカルのコミットで止め、HEAD と残りは各 report・closure。未着手で保留：iss-00821、iss-00844（--by の既定）、0.9.20 の版の Issue。本人待ち：t-d7dh（iss-00736 の Release）、t-ncb2（実機の確認）。
  - ブレーキの解除と再マウントの障害（2026-12-19）：CTO 経由でブレーキを解除。再起動で外付けボリュームのデバイス番号が変わり、全リポジトリで `work start` が「selection physical identity mismatch」で止まる障害が起き、CTO が修正 A（iss-00847）を決めた。
  - レビューをやめる（本人の決定、2026-12-19、CTO 経由）：CTO 配下の社内ツールは仕様レビュー・コードレビュー・最終品質ゲートをやめ、実装者のテストと PR の CI（全件の pytest）の合格でマージする。過剰な安全の仕組みは足さない。公開リポジトリへの個人情報の grep は続ける。
  - 0.9.20：出した（2026-12-19）。版の PR #852（a07de5ceb、タグ v0.9.20）。内容は 819（#841）、839（#843）、842（#845）、832（#849）、847（#850。v2 の記録はボリューム UUID と inode で照合。GPT の追加審査の P1 5件（記録の解除中の common dir の切替、記録の差し替え、Git の置換参照、UUID の試験）は未修正で、困ったら後の Issue にする）。共有の道具を 0.9.20 にし（wheel は `tools/spec-dock/.workbench/release-0920/`、sha256 87d2deed…）、常駐の Dashboard は 0.9.20 で再起動、配信の app.js の一致を確認。SpecDock の worktree の古い選択の記録を `active clear --project ROOT --all` で解除。道具のリポジトリ5つを PR で更新しマージ済み（orca-web #129、shipcast #41、orca-telegram #12、sem-refactor #68、gemini-web-cli #106（CI なし）。orca-relay は作り直されて SpecDock がないので対象外）。CTO にほかの scope への周知を頼んだ。iss-00832 の送信元は、この Mac の専用の Orca 端末 `term_a48c320e…`（CTO の Home Chat は Orca が拒否）で、Dashboard からの疎通を確認済み。通知の文面の直しは iss-00853（0.9.21）。
  - 0.9.21：出した（2026-12-19）。版の PR #859（f99e9c63d、タグ v0.9.21）。内容：iss-00854（#855・#860。work start は、移行の有無や作業中の札に関係なく、兄弟の worktree の識別の合わない古い記録で止めず、パスを付けて警告する。taikyohiyou で 0.9.20 でも止まった障害）、iss-00844（#851、--json・--yes・--non-interactive・端末でない実行の todo は --by が必須。エージェントは --by agent）、iss-00853（#856、回答通知の文面）、iss-00820（#848、横断の並び順）。0.9.20 でも、移行前の worktree（local-macos-vm-ci）に残った v1 記録のせいで work start が止まった。CTO の承認でその記録を `/private/tmp/sd-stale-record-backup-20261219/` に退避した。共有の道具を 0.9.21 にし（wheel は `release-0921/`、sha256 23422e08…）、Dashboard の再起動と app.js の一致を確認した。道具のリポジトリ5つの更新 PR をマージ済み（orca-web #130、shipcast #42、orca-telegram #13、sem-refactor #69、gemini-web-cli #108）。CTO に報告した。
  - 0.9.22：出した（2026-12-20、CTO の指示）。版の PR #862（5dea923c1、タグ v0.9.22）。内容は iss-00821（#857、63ef405ba。歯車から開く全体の設定の画面で、終わった repository を表示しないにする）。共有の道具を 0.9.22 にし（wheel は `release-0922/`、sha256 6942e392…）、Dashboard の再起動、app.js の一致、/settings の 200 を確認した。道具のリポジトリ5つの更新 PR はマージ済み（orca-web #131、shipcast #43、orca-telegram #14、sem-refactor #70、gemini-web-cli #109）。CTO に報告した。いま動いている担当はいない。残りは iss-00736（本人の t-d7dh 待ち）。
- 次：工程表（757〜759、761）の後に、Structure View の範囲「今」の決定（第12回）の Issue を立てて実装する（いまは立てない）。
- 次（工程表）：757 の仕様の合格 → 実装（codex gpt-6.3-astra medium）→ 最終品質ゲート → PR・マージ。758、759 も同じ流れ。3つがそろったら1つの版にまとめ、導入の前に本人の承認を取る。
- サブ（決定済み、第12回）：Structure View の範囲「今」は、実施中・実施可能・ブロック中と、それらから上流へ全部たどってつながるもの（終わったものも含む）を表示し、つながらない終わったものは札にまとめる。Epic どうしの線は宣言された依存だけ。依存のない未完了は表示したまま。
- 開いている問い：なし。Structure View は移さず、段から外れた Epic が段1に並ぶ見え方も残す（第9回と追記、本人「修正不要です」）。進行：版の公開の時期の本人の答え待ち（そのあと導入前に本人の承認）（759 の仕様化で帯・並べ方（第8回）と循環のエラー表示・実ブラウザの試験を受け入れに入れる）。
- 守ること：Milestone の基盤と書き込みのコマンドは作らない。taikyohiyou_project は読むだけで、実データは外部に送らず Git の外に置く。ChatGPT・Oracle・Deep Research 系のスキルは使わない（本人の指示、2026-12-15）。
