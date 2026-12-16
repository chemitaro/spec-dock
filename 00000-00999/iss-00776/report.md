---
種別: レポート（Issue）
ID: "iss-00776"
関連GitHub: ["#776"]
最終更新: "2026-12-16"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# 工程表の外観と両方向の依存

## レビュー記録

### 2026-12-16 Phase A 仕様審査の入力（審査前）

- chemitaro/iss-00776、基点と HEAD は 94c0b90b3cfea883533daebcb836e7beb2581bbe。直接選択 iss-00776、親 epic-00751、init-00749。spec-dock 0.9.17、cue v0.17.1。scope check は exit 0、errors・warnings・findings なし。Git の作業ツリーは clean、基点からの変更なし。
- 要件7件、失敗条件3件、設計7項、実装4手順、試験9件。第13回を優先し、親の作業範囲と完了段を共通箱に収める。旧写しの #60 は入出あり、#4 は入0・出5。直接の入出と間接の経路、子の完了説明を分ける。構造の図の現行の破線は終了を表すので、次数による点線は工程表にだけ適用する。実装・製品試験・再撮影・版更新なし。分割提案・未決の仕様判断なし。
- 依頼 ctx_07d2457a83a9 末尾の権限指定により review-run の実行は統括。下記は実体の SHA-256 から作成した packet 案。統括側で pin の照合と審査が必要。主審・追加とも未実行。Gemini も予約・送信前で、通常の packet の決定原文05・06・08・09・13は canonical の送信対象外のため除外。決定の要点は要件に記載。説明資料とこの記録は両方の packet の対象外。
- 合格の記録は未了。審査後、各結果パス、P0/P1の扱い、P2/P3件数、Gemini の結果または未取得理由、合格時の pin を追記する。

| 審査入力・説明資料 | SHA-256 |
|---|---|
| requirement.cue | `9238e6cdf723b94890200f931db386894dc74a04403ad5597f99c18edaa16324` |
| design.cue | `f6cdecf1b9fc9d6d17b80c4a588c5d017365c3f6956a2e19a84244b6eec88ca8` |
| plan.cue | `9991886fe7c3bc2bd357c6d994656501c22a7c167cf70e1dcd3e27e5c63afc79` |
| explanation.html | `97f4df9eb0870019b025a83858344533083e354cd1d0538bb5f6d5cdd6692f71` |
| .workbench/spec-review/iss-00776/packet.json | `b79d91f9d3de9a82b8d4a86254cada48a306d38f5030f40c160cc4545dda315c` |
| .workbench/spec-review/iss-00776/gemini-packet.json | `520580347d9cfa4aaf134feabb24d52546ccbdd8d0ef7da4db46c4f765d6be8f` |

### 2026-12-16 第13回に基づく旧版の審査と第15回による停止

**仕様未確定・旧版不合格。** 統括の停止指示 msg_c2b4744cd485 に従い、送信済みの旧版の第1回のみ完了。第14回の訂正と第15回の依頼（init-00749/discussions/owner-decision-14.md、owner-answers-15.md）を確認した時点で、要件・設計・計画・説明は4件とも書き直し前。上表の文書ハッシュのまま。第13回の親の箱内に情報を置く案は本人が撤回済みで、実装には使わない。情報配置の分析を本人が見て選択した後に、左列、状態と印を載せるバー、詳細、軸、密度と同一データでの表示行数・537件全展開高の比較を含む4文書の改訂、新しい packet と全範囲の審査が必要。新版の送信・旧版の再審査は行っていない。

- 担当 ctx_b45b7d1dd844 の Codex turn_context は sandbox_policy.type = danger-full-access。指定ブランチ・HEAD は上記のまま。開始時と結果照合時の worktree digest は一致、clean、基点差分なし。実装・試験・GitHub 操作なし。
- review-run 0.3.3。以下のパスはこの worktree の `.workbench/spec-review/iss-00776/` 起点。通常 packet は上表のまま、8文書の SHA-256 と正本の内容を照合。Gemini 用は worktree 値を実体の絶対パスに訂正し、`gemini-packet.json` の実行時 SHA-256 は `0f806f3a1f054390c82b7cf0d2ba4eb2cf5f7b416b93e04eb736d99dcbebe713`。3文書のみ、決定原文・説明・報告は送信外。正本の自動保存で旧 preview が失効し、未送信を確認して再準備。canonical_head `f555ce471b70e388cacf5b818d10280b7777af53`、各 blob・ハッシュ・写しを照合後に1回送信。回答確定後に予約を解放した。
- 主審 Claude Opus 5.5 high `round-1.json` は exit 10、P1 1件・P3 1件。P1 は未解消。構造の図は終了を破線で示す一方、工程表は次数で線種を変える。本人の決定と統括の適用範囲を区別し、init-00749 の線種一致の受入との優先関係、凡例の比較対象を次の仕様で明確にする必要がある。P3 は D-07 の別依頼の再撮影と要件の対応。
- 追加 GPT-6.3 Astra high `secondary/round-1.json` は exit 0、P2 1件（同一枠で印が折り返す場合の指揮線の端点）。追加 Gemini 4 Neon `gemini/spec-01.json` は exit 0、指摘なし。全結果を同一 HEAD で再検証し、各 check と meta・latest の一致を確認。旧版の結果を新版の合格には用いない。

### 2026-12-16 第14〜18回を反映した新系列の Phase A 合格

**仕様審査合格。実装・実画面の合否は未確認。** ctx_cb62584ea4fc、追加指示 msg_68059630be97。開始時に turn_context の sandbox_policy.type = danger-full-access、approval_policy = never を確認。chemitaro/iss-00776、直接選択 iss-00776（epic-00751、init-00749）、基点・審査・終了時の HEAD は同じ 94c0b90b3cfea883533daebcb836e7beb2581bbe。Git は clean、基点との名前差分なし。GitHub・実装・試験ファイル・他の Scope は変更していない。

- 第13回の情報入りの箱と次数別の点線を撤回。固定列、案A、親枠内の格子、22px、選択4種、行選択時だけの両方向の矢印、構造の図と同じ状態・効果・範囲・背景。次数は太さと色、終了は破線。旧系列の P1 は第16回の指定と現行 graph.css の照合により解消。第18回に従い上の「?」だけから凡例を開く。
- 設計上、バーは行選択、空きセルは位置の照合とした。未定や集約によって右から上下に一度で結べない実辺も、代理のバーを使って検査する。格子、選択、経路全数と密集例、凡例は実 DOM・写しで照合する計画。33行と約13,024pxは資料の予測。配布試験は design.cue D-08、別依頼の再撮影は reshoot を参照。
- 9要件・3失敗条件・8設計・6手順・10試験。spec-dock 0.9.17、cue v0.17.1 の scope check は両回 exit 0、errors・warnings・findings は空。共通の座標と試験を順に統合するため分割提案なし。本人への未決の問いなし。Phase B 冒頭で main（確認時 708f15795）を取り込み比較元を確定する。版の更新、導入、本人向け資料の再制作は別。Phase A の実装・製品試験・手動コミットなし。

#### spec-review（review-run 0.3.3）

パスはこの worktree の `.workbench/spec-review/iss-00776-v18/` 起点。旧系列の結果を流用していない。両回の通常2担当は review-run の自動切替で subscription（主審は circuit_open、追加は API 利用枠上限）。第2回は3担当とも --resume。有効な各結果を validate-review.py で再検証し、同一 HEAD、check・meta・latest、入力の SHA-256、作業ツリーの digest と Workbench の変更範囲を照合。

| 回 | 担当 | 結果 | 判定 | P0/P1/P2/P3 |
|---|---|---|---|---|
| 1 | Opus 5.5 high | `round-1.json` | pass（exit 0） | 0/0/1/1 |
| 1 | GPT-6.3 Astra high | `secondary/round-1.json` | fail（exit 10） | 0/1/0/0 |
| 1 | Gemini 4 Neon | `gemini/spec-01.json` | pass（exit 0） | 0/0/0/0 |
| 2 | Opus 5.5 high | `round-2.json` | pass（exit 0） | 0/0/1/1 |
| 2 | GPT-6.3 Astra high | `secondary/round-2.json` | pass（exit 0） | 0/0/0/0 |
| 2 | Gemini 4 Neon | `gemini/failed-runs/rr-0c6bef84af624f4cb1d5ab9515d6c8e8-spec-r2-google-4953e4df85e34ce3a9d533005c283fea.json` | 未取得（exit 20） | — |

- 第1回の追加 GPT の P1 は採用。基点では全展開が親の個別印も開く。S-01・T-10 だけを直し、同じ全展開操作の直後と、個別印6体・指揮5組をそろえた状態の2条件で比較する。第2回で解消。根拠は review-response.md。主審の P2（代理バーを押したときの扱い）と P3（範囲変更時の選択解除が D-03 にあり R-03 に明記なし）は両回とも記録のみ。
- Gemini は両回とも予約・診断後、preview の全入力と写しを照合して1回ずつ送信。第1回 canonical_head は 4b368b8b18410ccd9c4b84b9c336e94db4ecc75d、第2回は 139fdc8735dba3bb4094915a8e749b0d1ef24f51。各 git_blob とハッシュは第1回の .meta.json と第2回の failed-runs にある。対象は下記の正本3件。第2回は旧新計画の比較も照合。議論・資料札・説明・報告と他の審査の応答は送付外。各回答確定後に予約を解放。第2回は並行予約の競合で送信が通常2担当の終了後になった。担当・範囲の差し替えなし。
- Gemini 第2回は送信後の照合で worktree_changed、recover でも exit 20、invalid・recoverable=false・pendingなし。正本 HEAD は 139fdc873 から 31bb2b8a3 へ進み、差分は init-00749/discussions/README.md と owner-answers-19.md（別件の資料作成）のみ。審査対象14件のハッシュと開発側 HEAD・digest は不変。未検証回答の指摘欄は空だが、有効な審査結果に数えない。再送なし。review-execution.md §1・§4 と依頼書に従い第2回の主審と通常追加の有効結果で判定。

#### 入力の SHA-256

第2回の合格入力は packet-2.json と gemini-packet-2.json。通常の14文書のうち決定原文と配置の札11件は両回同一。説明は scope check の対象で、審査 packet には含めない。

| ファイル | SHA-256 |
|---|---|
| `packet.json` | `cee2a989aa1fc6e4b457eaefdc3c76e452655b529150e6a3fb4844522ccc64d0` |
| `gemini-packet.json` | `0d683a66cd1e91f5ad55e53365d72cc8c15d3ceef0d36df44200979248d4364f` |
| `packet-2.json` | `794fe5c4daeb13e34d476d3b0f90b7153bccb85c0f0a8ebb2d850d59c5341fc5` |
| `gemini-packet-2.json` | `eee7dd915bc2b0de3e76b5f1abb249092a10284f9f518cf25687262d4efde5ff` |
| `explanation.html` | `82e4e12c806d1f443f101d00037eb1960e7a92dbec97648e94927e7f158d4298` |
| `owner-decision-05.md` | `edd452507995cf4e50a887e7d2e588416166096cb723777f091a24caa41357eb` |
| `owner-decision-06.md` | `f89801aa17b1aed9ff2ab1c5175ba6c88e0bac4b06dccf7793dbdb2a3e13b49f` |
| `owner-decision-08.md` | `510674dbe4e81e4308212d0b76728e64123cdf109d190705097dce74a0f5428e` |
| `owner-decision-09.md` | `05f0327a8f0cba25770648dc56bc67fcaf836cdac83944a2f6e3eb5404578143` |
| `owner-decision-13.md` | `dfe1b471345ced76cdb95bed9bd785743a394a3ad2058afdb48b73d62471acac` |
| `owner-decision-14.md` | `069ded50c16a6d3a4c238a343919891c4412f223b6136801447c38ba4a2621b5` |
| `owner-decision-16.md` | `958842d70e2223ede161e1d454cab812d18e00e4790fd4dfd23f8ffb06b35d54` |
| `owner-decision-17.md` | `77959ef0e19c2f0bbf5eb74dec18a8a7322b13ad5a0c004ed113ca11357c228e` |
| `owner-decision-18.md` | `51e4c68ec165c19e49662806545b11c77c9313f17a0d8fb29f245bb68a29bbcd` |
| `owner-answers-15.md` | `b146904a2f2cfd8213981b48465f0836f2f796fd79d90fb2f9c62e2a31f158b1` |
| `gantt-layout.md` | `7e34355cd1fc74485f798a86b151bc0500e3bac4f7f102ccbbc3faea8877b41a` |
| `requirement.cue` | `90388105dbb129bf96e84acfcf06d38fb5aa342eb3edd3f7f9e892ffedfbf326` |
| `design.cue` | `f5278b79c4cafb2e7136e6def041b0378a48d8873e96767970434107b324146a` |
| `plan.cue` | `5ca82e0136d38d4c5382b8ff021fe7512398de0b0aac6d867f2f2535092c4c19` |
| 第1回のみの plan.cue | `7ac36a1ef6029e87b392f0f06da2d6ddaf5e8d77e311425d850eeaa2ade59d27` |

## Phase B 実装記録

固定3文書のSHA-256は第2回合格入力と一致。依頼に従い plan.cue の status は変更せず本欄で記録。Python は UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。全pytestは最終1回のみ。以下の配布試験は D-08 の4コマンド。初回 require_escalated は approval_policy=never で実行前に拒否。既に danger-full-access のため通常実行で sandbox 外、Chrome 専用プロファイル＋指定フラグ、CDP Browser.close。
 
### S-01 完了 8fdcdf0d8

開始94c0b90b3で make lint 0。git rebase --ff 708f15795bd7445365ca94444cdcbc71feb11eaa は fast-forward、clean。git diff --name-status 94c0b90b3..HEAD の22ファイルは版判定と試験（.workbench/implement/iss-00776/start.md）。工程表への変更なし。tests/browser/gantt.py・gantt.mjs に測定と写しを追加。D-08 測定関数なし exit 1 → 実装後0、make lint 0。基点 .workbench/gantt.mOezcM、wheel SHA-256 97b1eb45d28b917f336924f53605a81753f10277791930915306d855fe5a4101。base.log に全3回の値と機材、density.json とPNG、構造のDOM。1440×900、全体全展開、①②共通で537件＋集約54行、完全5行（Scope 4）6列、65854×7772px（縦×横）、軸39、印6体指揮5組。#59 直接3本はいずれも下出・上入、4曲がり。初期中央値221ms、展開113.8ms。新画面と比較はS-06。

### S-02 完了 d48583f57

views/gantt.js・css、graph/draw.js・router.js、tests/js/dashboard_gantt.mjs・browser/gantt.py。uv run pytest -q tests/unit/presentation/test_dashboard_gantt_view.py は凡例ボタンなし exit 1 → 1 passed 0。uv run pytest -q tests/unit/presentation -k dashboard は724 passed 0、make lint 0。D-08 狭幅のメニューが通知と重なり1 → 下開きに直して0（.workbench/gantt.gjT2FT）。明暗×2幅、凡例開閉、循環、履歴、埋め込みと構造側の写し。

### S-03 完了 51cd8be61

views/gantt.js・css、gantt/{rows,agents,commands}.js、tests/js/dashboard_gantt.mjs・browser/gantt.{mjs,py}。同じ単体で親枠なし、全展開時に個別印1体（期待0）各1 → 1 passed 0。終了と待ちが同居した集約先の指揮は個別展開後に確認。uv run pytest -q tests/unit/presentation -k dashboard は724 passed、make lint、D-08 は各0（.workbench/gantt.sjilpD、途中で試験関数の公開漏れとセレクタを修正）。1440×900で①32行（Scope 29）23列13024×2288、②30行（Scope 27）23列13144×2288。各指揮5組。591×22＋軸22、②印120。依存の経路はまだ旧方式。

### S-04 完了 3c991182d

views/gantt.js・css、gantt/{rows,agents,selection}.js、tests/js/dashboard_gantt.mjs・browser/gantt.py。単体で列帯なし、詳細GETなし各1 → 1 passed 0。uv run pytest -q tests/unit/presentation tests/integration -k dashboard 745 passed、make lint 0。D-08 は古い行中央クリック、狭幅で詳細が操作を覆う問題、模擬 open-button.js の応答を修正し1→0（.workbench/gantt.vDkU9l）。P3 は D-03 に従い範囲切替時に解除。版違いと遅着は破棄、再試行を表示。

### S-05 完了 6c5e92ae0

views/gantt.js・css、gantt/{rows,selection}.js、tests/js/dashboard_gantt.mjs・browser/gantt.{py,mjs}。単体の合流で3本（期待5本）、共通矢尻0（期待3）各1 → 1 passed 0。全体537/985辺・いま513/931辺・これから420/643辺の全1470選択を方向別の反復走査と比較。uv run pytest -q tests/unit/presentation tests/integration -k dashboard 745 passed、make lint、D-08 各0（.workbench/gantt.vzxEh7）。鎖#13 6本、密集#34 8本、#77 入7本、#85 上向き1本。右出22、上入21・下入1、全22本1曲がり。D-05のとおり中間バーを横切る場合と、幅が足りず矢尻の間隔が8px未満になる場合あり。内訳から単独強調。P2 は選択を増やさず、代理を押しても行・セルを変更しない。集約と未定は内訳から移動。

### S-06 完了 1c2036ba20c8c60654d1a9371684006a71ada1b3

tests/browser/{README.md,gantt.mjs,gantt.py,marks.mjs}、tests/js/dashboard_gantt.mjs。実クリックで行名・列・空きセル・バー、Space・Enter・Escape、欄を閉じた後、P2・P3 を確認。D-08 で負の対照の関数なし1、折返し後の指揮先 waiting-5 なし1 → 人工の親子を追加して全端を検査し0。矢尻の位置変更・追加の曲がり・三角の削除・線種反転・格子の重ね順反転の全5件で検査が拒否、復元後合格。単体1 passed 0、make lint は import順・型注釈を直し2→0。git diff --check 708f15795..HEAD は0、spec-dock scope check iss-00776 --offline --json は checked/valid true、0、3文書のハッシュ不変。

- S-06 当初の SHA の D-08 は全4コマンド exit 0。非 editable、JS/CSS 全数照合。配布試験と撮影の手順は tests/browser/README.md。候補 .workbench/gantt.JbMxzN、wheel SHA-256 a543fc3c0626c4eb96e7075d68cae312a3ce2ff3341c800ac27b68390b58163e。final.log と run.json、PNG 57枚、各 .state.json、選択・経路・密度の JSON と凡例 HTML。実案件への接続なし。本人向け再制作・版更新・導入なし。
- macOS 27.2.1 arm64 Apple M4、Chrome 159.0.8154.108、Python 3.11.10。人工537件、明1440×900、倍率1、キャッシュ無効、左上。基点は①②同じ全展開・個別印6体、完全5行（Scope 4）・6列・縦65854横7772px。候補は①階層全展開直後、配置6体・個別印なし、完全32行（Scope 29）・23列・縦13024横2288px。②さらに6体個別展開に40.2ms、完全30行（Scope 27）・23列・縦13144横2288px。全条件指揮5組。候補の内訳は537＋集約54＝591行×22＋軸22、②はさらに印120。予測33行との1行差は実画面の通知・上部操作と固定見出しを除いた完全表示領域による。候補の行・列・交点・地の明暗PNG画素と格子の縦横断面を検査。
- 同一 crowd の基点追加観測は .workbench/implement/iss-00776/before.py と基点wheel。旧ラベル中央が詳細に当たり1、題名を押して0、基点の before-{13,34,77,85}.json と PNG。#13 は2→6本、#34 は8→8本、#77 は7→7本、#85 は1→1本。合計は基点下出17・上出1・右出0、上入17下入1、全18本4曲がり → 候補右出22・上入21下入1、全22本1曲がり。#59 は3→43本、候補右出43上入43・各1曲がり。候補で逆走・左入・複数曲がり0。7本の入口の重なりは残るが、focus-77-* で各束を個別に識別できる。
- base.log と final.log に同条件の3回個別ms・中央値/最大・フレーム間隔。通知は #58→待機通知→#59→#60→稼働復帰、いま→待機通知→これから→全体→復帰、切断→復帰。中央値は初期221→175.8、全展開113.8→73.7、選択19.4→58.9、置換33.3→44.9、解除33.3→49.5、通知中33.1→107.8、候補の詳細完了151.1。50ms超の回数は中央値2→1、最長の最大83.4→50.1ms。新たに行選択ごとの詳細GET・欄の描画と表の幅変更、両側の間接辺と無関係な行の再描画を伴う。連続入力で待ち時間増加、最終選択の欠落・印や端点のずれなし。原因ごとの時間分解は未実施。
- 検査範囲の限界として全1470選択の辺集合はNodeで照合。実ブラウザの全線幾何は代表場面で検査し、全1470選択を実ブラウザでは巡回していない。構造の図は共通規則・既存試験と写しで確認し、全状態・全開閉の前後PNGを自動で全面差分比較していない。実画面の合否と最終品質ゲートは統括に引き継ぐ。


### S-06 全件試験と追加修正（最終 HEAD bcc64cc4c9c333f0ecd306a6fa8bd570ccebd93f）

- 依頼どおり全件は1回のみ。1c2036ba2 で UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest は exit 1、6618件中 6608 passed、7 skipped、3 failed、3731.35秒。ログ .workbench/implement/iss-00776/pytest.log、pytest.exit。最終 HEAD の全件合格は未確認。
- 失敗した tests/unit/infra/test_dashboard_orca_views_js.py の test_graph_boxes_and_frames_put_the_agents_on_a_row_of_their_own と tests/unit/infra/test_dashboard_state_marks.py の test_list_screens_never_ask_for_motion_and_every_screen_draws_with_state_mark は共通部品への切り出し前のソース形状を検査。前者は箱の末尾に配置欄を置き共通部品で閉じること、後者は状態印の motion:true と両画面からの呼び出しを照合するよう更新。test_slot_styles_stay_shared_and_leave_the_marks_to_orca_web は既存検査を維持し、views/gantt.css の .orca-marks 上書きを削除。
- 修正後 uv run pytest -q tests/unit/infra/test_dashboard_orca_views_js.py tests/unit/infra/test_dashboard_state_marks.py tests/unit/presentation/test_dashboard_gantt_view.py は42 passed exit 0。make lint exit 0。上記3ファイルを追加コミット。最終 HEAD の D-08 全手順 exit 0、7体折り返し後の指揮と復帰を再確認。git diff --check 708f15795..HEAD は0、clean。基点・候補ログ、写し、wheelを保全し、試験用venvのみ削除。
- **最終比較には .workbench/gantt.mnrmzy/verified.log と同ディレクトリの証跡を使う。** wheel SHA-256 55f073a8912f67b689b0b679a54b6d8823c8a063817ec4574c39009150ef24b9。全展開①32行（Scope 29）23列13024×2288、②30行（Scope 27）23列13144×2288、個別印の追加50ms。crowd 右出22・上入21下入1、#59 右出43・上入43、いずれも各1曲がり。密度と矢印は追加修正前の値と一致。3回中央値は初期473.7ms、展開86.9、選択76.6、詳細169.8、置換51.5、解除58.5、通知中114.2。50ms超中央値2回、最長最大66.7ms。初期の3回は473.7/474.3/241.3で変動が大きく、初期に遅くなった原因は切り分けられていない。追加修正の製品差分は個別展開時のスタイル1規則削除のみ。再計測で入力欠落なし。
- Phase C でこの最終 HEAD の全件と審査が必要。push・PR・マージ・版更新・導入・本人向け再制作は行っていない。
