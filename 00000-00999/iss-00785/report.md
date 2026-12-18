---
種別: レポート（Issue）
ID: "iss-00785"
関連GitHub: ["#785"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

iss-00785 の Phase A は仕様審査初回合格。0.9.19 向け。782 の保存・回収 CLI、783 の本文、789 の表示、784 の回答経路を受けて、D1 で配布手順と CTO 引継ぎ、D2・D3 で使い捨ての新規・更新先での統合試験を担当する。実装・配布の合格は未判定。

## Verification

- chemitaro/iss-00785、8fa924ce41fea3faaa64f200ae96da312c14591a。clean、起点から差分なし。作業先は CANONICAL_NOT_LINKED。指定された main checkout を --project にして scope show と scope check を実施。外部 CLI・静的版とも0.9.18。CUE v0.17.1、valid=true、errors・warnings・findings なし。
- 記録基点は `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00785/.workbench/spec-review/iss-00785`。主審 `round-1.json`、追加 `secondary/round-1.json`、各同名の .meta.json・.check.json、対応記録 `review-response.md`。
- SHA-256（packet は記録基点、仕様は本 Scope 直下）

- `packet.json`  `54f84a141b1692e60470f0df7a73408a42e524fcb508d80598336b1dde3df8c4`
- `packet-gemini.json`  `3de3305a4a1b17879f032f92cee70b4f47c043ad336f55d81d292cf4cb4c7e68`
- `requirement.cue`  `c6884a36749263cf4f315a92f323f8148dadb508c63d672372ea965a1ff04dd1`
- `design.cue`  `fde022bad066f0365af748b569ec89754f9d5852056f387d2f381823a182418e`
- `plan.cue`  `425ef95186c083f42be307379ecdca5856bed4a5057243810fbab7373e368dcf`
- `explanation.html`  `6907714878c3f6c7d575d470c70cfb095d3464e792fafcad6f62d4f092edc4d1`

## レビュー記録

2026-12-17 第1回。対象は requirement.cue・design.cue・plan.cue。explanation.html は scope check の対象で、審査には送っていない。report.md と discussions も送信対象外。主審・追加とも同一 HEAD、各結果の再検証に成功。P0・P1 は各0件。指摘は記録のみで審査済みの仕様を保持した。

- Opus 5.5 high 主審は pass、P2 1件（後段で例を直す場合の D1 への差し戻し）、P3 1件（衝突コピーの注入は兄弟試験に残る）。
- GPT-6.3 Astra high 追加は pass、P2 1件（todo check の終了0だけでは CUE 実行を証明できない。実装時は cue.status=checked も確認）、P3 0件。両者とも review-run の設定による subscription への自動切替。
- Gemini 4 Neon は未取得。現行 review-execution §1 と review-run 0.5.0 の共有 FIFO を使用。専用 Chrome Beta と doctor 成功。gemini/previews/f22be192aac23881cc11cada76531165/ で canonical_head c999a4aeea47071e373d57b25647205d78f87a23、3件の git_blob、SHA、写し、manifest と prompt を照合し承認した。混雑通知後も送信前の waiting。両審査合格後すぐ終了する依頼と §1 の early exit に従い未送信の予約を解除した。queue gate は done / cancelled、承認コマンドは exit 20。時間切れではない。送信・再送・回答なし。

## Residual Risks / Follow-ups

未決の問いなし。784 完了と取込を待つ。work start・finish、実装、実環境操作、Git の変更操作は行っていない。CTO への引継ぎ内容は D-01・02 に定義し、実際の引渡しは D1。

## 実装 S-01（D1、docs セッション）

- 2026-12-18、Claude Opus 5.5 medium（plan の docs と一致）。起点 main `e68ec9c0d`（782・783・789・784 取込済み）、ブランチ chemitaro/iss-00785。仕様3件の SHA-256 は上の記録と一致。
- 配布元の変更：`docs/todo.md` に「本人に答えてもらう」（共通の decide 登録例、答えてもらう前に、本人の答え方、担当の回収と完了）。`install_root/.agents/skills/spec-dock/SKILL.md` の「人のタスク」に同じ例・同じ前提と手順。従来の `todo done --record` を「画面の回答歴がない親」と明記して分けた。`reference_cli.md` の C55（書込先と回答）、C63（回収済みは open・collected）、C86（回収結果の保持と完了）、サーバー契約「受け付けるもの」に回答の口。`cli-redesign-guide.html` の C55。`migration.md` は「版を切り替える前に」に #529・#554 の「見るだけ」と現行の差を添えた。
- 仕様との差：D-01 は「migration.md の過去の #529 に現行との差を添え」。#529・#554 の行は 0.9.18 以前の節にあり、既存の `test_issue805_release_0_9_18.py` が 0.9.17 時点の前置きのバイト一致を検査するため、その行は変えず、過去記事の扱いを述べる「版を切り替える前に」の段落に差を添えた。公開 leaf 数・引数・凍結規則は不変。
- inventory：5件の sha256 を配布元から計算し直し、変更前の値を known_old_sha256 に1回だけ追加。
- 試験（U に含まれる名前）：`tests/unit/infra/test_issue785_todo_answer_docs.py`（T-01・T-02。各検査は先に壊した例・順序違い・旗の欠けで失敗することを確認）、`tests/cli_runtime/test_issue785_todo_example.py`（todo.md の例を BODY_FILE・DUE・SCOPE だけ置換し shell なしで登録、本文原文・推奨・blocks・todo check を照合、過去の期限は TODO_INVALID で書込なし）、`tests/unit/infra/test_issue785_todo_static_update.py`（T-03。inventory の現行と変更前の1回、e68ec9c0d の bytes を持つ先の dry-run 不変・適用・バックアップ・再計画0件、未知編集の反例で終了3・effects なし・元 bytes 不変）。変更前 bytes は `tests/fixtures/issue785/*.base.txt`。
- D-05 の D1 静的更新：候補 wheel `spec_dock-0.9.18-py3-none-any.whl` SHA-256 `ac16dacbd93af050d362c1364e7fff7e3c97966cf9804c94494462eea07d4195`（S-01 の作業ツリーから作成）を /private/tmp の一時 venv に通常導入、import 元は venv の site-packages。launchctl・systemctl・loginctl は終了1の身代わりを PATH 先頭に置き、HOME・XDG・Git 設定は一時領域。使い捨て新規先の init は配布元と5件 bytes 一致。変更前 bytes の更新先は dry-run 予定5件・blockers なし、適用で同じ5件、作成・退役なし、適用後は新規先と .git 以外全一致、バックアップ5件は変更前 bytes と一致、再計画0件。
- 指定先（この D 実装 worktree）：事前に Git 差分なし、版 0.9.18 一致（relation match）、既知旧版は予定の5件だけ、保全先は全 worktree 外の未使用絶対パス。同じ候補 console で installation show → update --dry-run（予定5件）→ --yes（changed 5、created・retired なし）→ show（relation match、current 以外なし）→ 再計画0件。バックアップ5件は変更前 bytes と一致。dogfood の写しは手で写していない。
- 再開（2026-12-18、同じ docs セッション、所有者の停止後）：前回の未コミット作業を仕様と照合して保持し、`1e9fc3f59` でコミット。その SHA の全 pytest で `test_issue767_docs.py::test_the_spec_dock_skill_puts_the_ledger_and_diagnostics_first` が失敗（skill の「閉じる」の既存行を書き換えたため。iss-00767 は既存行の保持を検査）。既存行を元に戻し、回答歴がない親だけに使う旨を次の行に分けた（`0a62f9b3c`）。inventory の skill は現行 `d5778f2a…`、直前の未リリース値 `39b0da1b…` を known_old_sha256 に追加（dogfood の写しの静的更新のため）。
- dogfood の写しの再更新：`0a62f9b3c` の作業ツリーから候補 wheel（0.9.18、SHA-256 `4b54e032ea82fdb95cd492959ead24367bfa0ca39263e6164174bf9abca9ea43`）を /private/tmp の一時 venv に通常導入、import 元は venv の site-packages。launchctl・systemctl・loginctl は終了1の身代わりを PATH 先頭に置き `command -v` で確認。事前 Git 差分なし、show は relation match、dry-run 予定は skill 1件・blockers なし、--yes で changed 1・created/retired なし、再計画0件、バックアップは `39b0da1b…` で変更前と一致。コミット `4b9a00598`。手では写していない。
- 最終の検証（HEAD `4b9a00598`、UV_PYTHON=3.11）：`make lint` 終了0、`uv run pytest tests/` 終了0（6826 passed、7 skipped）。S-01 の4試験と test_issue767_docs は 32 passed。U（`-k 'todo or distribution'`）は再開前の作業ツリーで 105 passed。

## CTO への引継ぎ（D-02）

宛先は CTO。移し先は2か所：coordinate の `references/questions.md` と core-members §3 の6。外部 skill への反映は本 Issue の合否に含めない。正本は配布した `spec-dock/docs/todo.md` の「本人に答えてもらう」と spec-dock skill の「人のタスク」。

- 登録：判断を人に上げるのは統括だけ。`todo add --by agent --role coordinator --kind decide` に `--body-file`（①決めること ②背景・事実・出典 ③各案の費用・危険・戻しやすさ・仕事への影響の表 ④分析と推奨の理由 ⑤止まる仕事・続ける仕事 ⑥期限と回答後の担当・行動。図と長い資料へのリンク）、異なる `--option` 2件、`--recommend`、`--reason`、`--due`、`--effort`、`--blocks`、`--reply-to`（Dashboard のこの親の詳細）。返された親 ID の詳細 URL を本人に伝える。会話で答えが返る問い・PR 待ち・統括への連絡は登録しない。束は親で答える。
- 公開範囲と前提：本人だけが届く経路（loopback、Tailscale なら ACL 等）を確かめる。human は経路で決まり本人の認証はない。初回答前に全端末の CLI と Dashboard を対応版にそろえ常駐を再起動し、各作業先の静的文書は installation show で別に照合。保存成功はローカル、GitHub へ直接投稿しないが canonical 同期で訂正前の文も同じ repository の公開範囲に残り得る。秘密を書かない。
- 本人の答え方：単独の親詳細で自由文、札は入力補助、回収前は訂正、回収後は追記。埋込は閲覧のみ。
- 着手・再開：`todo list --status answered --all-repositories --json`（pending）と `--status open`（`derived.answer_state=collected`）の2検索。`counts.answered` は絞込前。unreadable・duplicate・警告を見て空だけで判断しない。登録外の作業先は個別に。
- 照合と回収：items の repository・ref、`todo show REF` と対象 checkout の `todo show ID --json` を突合。pending なら `todo collect ID --expect-revision HEX --json`（親 ID のみ）。成功結果の `todo.history[derived.answer_index].note` と `derived.collection_id` を組で保持。dry-run の予定や一覧の値は使わない。回収で open に戻る。
- 再開：回収済みは全回収区間と実際の反映先から。追記があれば前の ID が残っても pending を先に。別担当の再回収は ID だけ差し替えず未反映分を照合。
- 完了：反映後、子を処理して `todo done ID --by agent --expect-collection UUID --record PATH`。原文参照は必須、反映の事実は別に確認、`--choice` を推測しない。pending 中は閉じない。取消も `--expect-collection`。初回答後は延期・問いの差替え不可。画面の回答歴がない親は従来どおり `todo done ID --record` で回収 ID なし。
- 止まったとき：TODO_ANSWER_STALE・TODO_ANSWER_STATE・終了6・応答不明は再送せず show、todo check、canonical status、実体と effects を確認。TODO_CONFLICT_COPY は両原文を保全・統合し、検査が通るまで反映・完了を止める。

## Phase B S-02（2026-12-18）

- d 担当。開始 4b9a005985ae669c3f456f29a19f9cb3c0da90fe、実装 ee022c4f46aec6daf9b86ac86a0ae20d53cd6e2e。仕様3件の SHA-256 と直接選択を再照合。以下 UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。ログは .workbench/implement/iss-00785/。
- uv run pytest tests/integration/test_todo_consumer.py -xs は本文を missing と仮定して exit 1（red.log）。実本文との比較に直し、登録簿の main_checkout を実際の一時 checkout に修正。競合の判定を送信中の readOnly から照合画面と応答409に修正。uv run pytest tests/integration -k todo -s は exit 0、32 passed、538 deselected（s02.log）。新規候補 wheel 0.9.18 SHA-256 6956116d4bef196bba9529d7f6ccfddaccfaa9fbf1133d33d701584d6a4bca98、旧版 d5a86725477ab9d8b352acc341aba00b4f5f04b3d5c994f762577ddf06fca158。
- 390、1440 の Chrome で open/none → 甲 pending → 訂正乙 pending → 回収1 collected → 追記丙 pending → 回収2 collected → done/collected。旧版回収、未回収中と旧IDの完了は exit 3 で親と変更記録不変。反映は乙と丙。両先 cue.status=checked。別タブ409、異なる Origin 403、応答喪失後の下書きと1件保存、旧親、壊れた図、第三登録先、旧 reader 拒否も確認。専用 HOME・状態・登録簿・bare origin、--no-schedule、拒否 stub、使い捨て Chrome と PID 一致の一時サーバーを使用。require_escalated 指定は approval policy never で起動前に拒否。ホストが danger-full-access のため通常の隔離試験で実行。

## Phase B S-03（2026-12-18）

- ee022c4f46aec6daf9b86ac86a0ae20d53cd6e2e から 34ddd1d2734f90dbe0cf6d3c56c351a4d02d2d06。uv run pytest tests/integration/test_todo_consumer.py -xs -k '390 and updated' で旧版 init のままでは skill の SHA 不一致 exit 1（red3.log）。dry-run は changed_paths でなく planned_paths、差分なしでは同欄なしと確認し、適用を含めて exit 0、1 passed（green3c.log）。
- uv run pytest tests/integration -k todo -s は exit 0、34 passed、538 deselected（s03i.log）。uv run pytest tests/unit/infra tests/cli_runtime -k 'todo or distribution' は exit 0、105 passed、3239 deselected（s03u.log）。新規・更新とも 390 と1440で S-02 の状態列・拒否と障害例を再現。実機 iPhone と本番の到達制御、同期の動作は対象外。
- s03i.log の候補 0.9.18 SHA-256 9cf300eab416ef491f11d131304f2f79ae53acbeb2b2186b6d41e8ba0e3dcf07、固定旧版 42e65fb6d296ebf47fed87f65513da06cc3c2161 からの wheel d8c184159554b4489a452828ea185287bff18cd199355df1fc9656e547fa4249。圧縮後 3955269 → 3996827（+41558）、展開 14467227 → 14592788（+125561）bytes。@plantuml/core 1.2026.6、marked 18.0.14、MIT 表示と原本、重複なし、80経路で配信 bytes を検査。
- 98件の静的資産を照合。旧版からの差分は2 skill と docs の README.md、canonical.md、cli-redesign-guide.html、migration.md、reference_cli.md、todo.md の8件。予行の不変、既知旧版、外部退避の全 bytes、init_only と利用者ファイル保護、再計画0。実装 worktree の同期は S-01 で完了済み。今回の更新操作は使い捨てのみ。CUE 変更、コード移動・改名、追加の仕様差なし。
- 34ddd1d2734f90dbe0cf6d3c56c351a4d02d2d06 で make lint は exit 0（lint-d.log）。
- 同一 HEAD で uv run pytest tests/ は exit 0、6830 passed、7 skipped、5175.07秒（full-d.log）。test_todo_consumer.py は4件とも実行・合格。Phase C、PR、マージ、配布は統括の後続作業。

## Phase C 最終品質ゲート

記録先は .workbench/final-quality-gate/iss-00785/closure.md。

合格・PR HEAD は a68570dd89d6fae3367ff403753c57fbb025a3a8。記録専用 commit なし。固定 base e68ec9c0d84b80b3d4eeeadc0b1d03cb1b1f83e6 から全差分を8観点で確認。f5e9637eb で origin/main 7ee793f74（#831、#833）を統合し、競合した inventory に両親の旧値と統合後の3資産のハッシュを保持した。

|回・HEAD|主審|追加|lint / pytest|
|---|---|---|---|
|01 f5e9637eb|0、P2 1件|10、P1 4件とP2 1件|0 / 0|
|02 9e3671bd1|0、P3 1件|10、P1 1件|0 / 0|
|03 回復 a68570dd8|0、anthropic api_credit|0、openai subscription|0 / 0|

各 attempts/01、02、03 内の review.json・review.check.json・review.meta.json・review.validation.json と review-secondary.json・review-secondary.check.json・review-secondary.meta.json・review-secondary.validation.json が結果と検証。回復時の主審の形式不備（location 欠落、exit 20）は 03/invalid-format に保存し同条件で主審だけ再実行。両者とも全観点確認、最終 P0/P1 は0。各回の tests/manifest.json と tests/check.json、01.log・02.log は同じ候補の試験。回復回は以下のとおり。

- UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 make lint は exit 0。
- UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 uv run pytest tests/ は exit 0（6840 passed, 7 skipped）。
- Gemini は全回 preview.log の unsafe_input（exit 20）により未送信。予約取消済み、gc pending なし。別の原因分析は escalation/external-analysis.md と escalation/claude/answer.md を参照。Gemini の分析は recover 後も送信確認不能、再送なし。

### 指摘と承認
- 0.9.19 の Dashboard 回答と公開ヘルプの矛盾をなくすため、統括 msg_8dca95e328de の承認で catalog.py のヘルプ文言と試験に範囲を拡張した（主審 P2、追加 FQG-001 P1）。挙動は不変。
- FQG-002 の登録外検索と照合を両配布物で修正。同じ候補 wheel で隔離 init と更新を検証後、統括承認により当該 worktree だけ D-05 を再実施。todo.md と skill の2件、変更前 bytes と /private/tmp/sd785-c.S7fTVCfg/backup/static の一致、再計画0件。9e3671bd1 に写しも含む。
- FQG-003 は全段階の横断一覧を両 repository の保存内容と照合。FQG-004 は CDP pipe で起動中も終了を要求。終了要求への無応答は主審 P3、追加 P1。統括 msg_fca8051bd5ef が現行意図内の例外処理と回復1回を承認。15秒の独立期限超過時は PID と専用プロファイルの場所を出して exit 3、シグナルを送らず保全し、Python の両サーバーを停止。無応答後に自力終了する fake で確認。詳細は review-response.md。
- 残る初回 P2 FQG-005 は todo.md「記録の形」の status に answered の列挙がないこと。手順には明記。未解決の P3 なし。
- migration.md の #529/#554 注記は test_issue805 が固定する 0.9.18 前文を保ち「版を切り替える前に」に配置。実機 iPhone と本番同期は未検証。

### CTO への追補

登録済みは answered と open の横断検索後、repository・ref を確認し show REF と対象 checkout の show ID を突合。登録外は対象 checkout で spec-dock todo list --status answered --json と spec-dock todo list --status open --json の両方を実行する。pending と collected の未完了を区別し、REF は使わず repository と checkout を確かめ、一覧の親 ID・題名・回答履歴と同じ場所の show ID を照合してから版指定回収に進む。
