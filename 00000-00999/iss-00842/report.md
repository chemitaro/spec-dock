---
種別: レポート（Issue）
ID: "iss-00842"
関連GitHub: ["#842"]
最終更新: "2026-12-19"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

2026-12-19 Phase A 合格。0.9.20 向けに左列を図表に使い、段落は共有の measure に収める。判断例は配布ガイドと配布スキルの両方を同文で更新する。実装、実ブラウザー測定、写し更新、版変更は未実施。未決の問いなし。

## Verification

指定 main project の scope check は valid、エラー・警告なし。統括訂正後の基準 d8daa01bbba4452d8d0199a149ae56ff9d1a521c から HEAD 差分なし、作業ツリー clean。work start、Git 書き込みなし。説明 HTML はプロジェクトの薄い形式を検査し、実ブラウザー表示は未確認。

## レビュー記録

review-run 0.8.2。主審 Opus 5.5 high、追加 GPT-6.3 Astra high と Gemini 4 Neon。第1回の主審と GPT の P1 は判断例を共有する SKILL.md、inventory と写しの不足。既存の全文一致試験を確認し統括承認で範囲を補正。Gemini は両回とも正本 CUE 3件のみで origin.md と explanation.html、実装は対象外。第1回は実装照合不能で fail、第2回は仕様間の整合と検証可能性を評価。各回の原本、結果と検証は下記のディレクトリに保存。第2回は全員 pass、P0/P1 なし。Gemini の待機 ID は順に 5c9034c3-f41e-4988-b84f-831615c504e9、a57bc49f-7ff6-4143-ae20-73862bb0aad0。両回とも gate committed、snapshot gc pending なし。

基点 `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00842/.workbench/spec-review/iss-00842`。各結果の同名の .check.json と .meta.json を併置。対応記録は review-response.md。以下は SHA-256。

### 第1回

- `packet-1.json` 6f4838a7688c964293e60eb8a444462a7bbdc3b91849ba7f8f3720a13f12a7ee
  - `discussions/origin.md` 10a14e5c7298075166954ca1b7fbb9f634c0d5c588415bb42017229746b2216e
  - `explanation.html` 121f6255fbd46d28dd75170cdaed717a44d83121d3f461905e1d39d80ff99370
  - `requirement.cue` 2c52aeddbdc6a22f1ed191ea40a95b3931b4f9b16440598e4240b9030e2188d1
  - `design.cue` 58fa3c0e618779ba31e95482b4451be42b3814f68da85e2da50162a995f332b7
  - `plan.cue` dc78ff247fbf067bb2f6a58da7df85b2c046ee2f5424ff2615b2321111db9ece
- `gemini-packet-1.json` adbc0837179cbc38c38211fc050bf9209eb73426c21e01c7589704873d0228e2
- `round-1.json` fail {'P0': 0, 'P1': 1, 'P2': 1, 'P3': 1} bb8785c36cd0776e9a99e670cb6c8447e701dde0d2365c1c82747fa1ad48baa5
- `secondary/round-1.json` fail {'P0': 0, 'P1': 1, 'P2': 0, 'P3': 0} 0f461dba92a6cb3a740af69939b825e5dac20266e4a51adafa201e3aef5d9054
- `gemini/round-1.json` fail {'P0': 0, 'P1': 0, 'P2': 0, 'P3': 1} 53702e813aaa8c037ae492febb995c412a4569a196a235df3e57b3abe45335e4

### 第2回

- `packet.json` 9b9092d2d352650b9499c9ba1c9a7bd6437d76cd0621030902c4754297f4f5c3
  - `discussions/origin.md` 10a14e5c7298075166954ca1b7fbb9f634c0d5c588415bb42017229746b2216e
  - `explanation.html` 121f6255fbd46d28dd75170cdaed717a44d83121d3f461905e1d39d80ff99370
  - `requirement.cue` 96ed540bc73b4d26587c8cb545ad852f30879278fac3dd614ff18c86b2b90c2d
  - `design.cue` fab68b8d91eead1dccf0b12259fadc58cca46f18bd908b84f10f763b0d751879
  - `plan.cue` e0d714b581c7e3191247a76ac32cbcefda98b5319f190759eec5c9c517ad21e4
- `gemini-packet.json` a7f1a3042cb02990c5747b6123cf559661383cf57a7ed46677390541d357dbbb
- `round-2.json` pass {'P0': 0, 'P1': 0, 'P2': 1, 'P3': 1} cc114c02b0b9944cc56ab96f61f58d509dd8c7db32096ac1d847299efbc8e484
- `secondary/round-2.json` pass {'P0': 0, 'P1': 0, 'P2': 0, 'P3': 0} 034f5bc164483a65eb2c76c38cc4c0b0c7052e3ad4427c6ee5c6cebdeec2776f
- `gemini/round-2.json` pass {'P0': 0, 'P1': 0, 'P2': 0, 'P3': 1} c2a374ac982b63610f278067e1ecbabaa0721daeba7fcb2d3c7fe5c42f725cd6

## 実装記録（Phase B、Opus 5.5 medium、2026-12-19）

基点 d8daa01bb。試験は UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。仕様3件の SHA-256 は第2回の値と一致を確認して開始。

- S-01（95a252c10）：todos.css は app 幅900px超で .td-body を幅100%・上限なし。body.css は iframe 幅が726px（従来の内幅）を超えるとき main.ds-flow 直下の p、見出し、引用、通常のリスト（.ds-steps、.ds-sources を除く）を var(--ds-measure) に制限。試験は tests/integration/test_dashboard_todo_body.py::test_wide_layout（todo-body.mjs の layout）。Red は1440px で .td-body 760px、読む列 842.4px で失敗。変更前の測定は 390px 本文枠366・frame 332・段落332・部品332、1024px 583.4・549・549・549、1440px 760・726・726・726。Green は 390px 全項目同値、1024px 同値（frame 549 は726以下で measure なし）、1440px 本文枠842.4・frame 808・段落720（45rem）・cards、compare、通常表、pre、図とも808、回答欄は右。各幅で表、pre、拡大図の局所スクロール、親と frame の横溢れなし、390px で下部導線から入力欄へ移動と原文の展開、/todo-body の読込失敗で原文が自動で開くことを確認。関連の test_dashboard_todo_body.py と test_todo_consumer.py は 25 passed。初回の同時実行で3件失敗したのは、実行中に S-02 の文書を編集し wheel と inventory が不一致になったため（S-01 単独の再実行で全件合格）。
- S-02（78f6581b2、lint 修正 2eda5ede6）：todo.md の判断例の前に「本文で使える部品」（14の名前の表、開始・終了行、入れ子、図のフェンス、未対応は原文、秘密を書かない）と ````markdown の最小例。判断例は todo.md と SKILL.md で同文に、第1節に summary、第3節の表を compare で囲む（案の行は維持し推奨=は付けない）。導入文に部品一覧の所在と、選択肢と推奨はコマンドで渡すことを追記。試験は tests/unit/infra/test_issue842_todo_components_doc.py（body.js の名前と表の一致、各例の閉じ、callout、PlantUML、add/update --help に書式解説なし）、test_dashboard_todo_body.py::test_shipped_component_examples（全最小例と :::callout の実描画）、test_issue785_todo_example.py に show の本文全行・選択肢・推奨の突合、test_todo_consumer.py と todo-consumer.mjs に show の本文、summary、compare、原文の一致。Red は変更前の todo.md で guide_problems が no component list、判断例に summary と compare なし。Green は単体と CLI 23 passed、実描画 1 passed。make lint は初回 ruff の2件（型専用 import、未使用変数）で失敗しており、気付かずにコミットしたため 2eda5ede6 で修正。
- S-03（4612d930f）：static-inventory.json の todo.md と SKILL.md の sha256 を 1b2eb983…、c99174e6… に更新し、旧値 970334db…、51ed98c4… を known_old_sha256 の末尾に追加。Red は inventory 不一致（package static resource does not match its inventory）。候補は /private/tmp/iss842-s03-xeKp6r の wheel（0.9.19）と venv。launchctl、systemctl、loginctl の身代わりを PATH 先頭に置き command -v launchctl で確認。installation update --target をこの worktree の根、--backup-dir を同じ下の backup で --dry-run は planned_paths が2件のみ、--yes は終了0、changed_paths 同じ2件、backup_verified と restore_verified が true。新規の一時リポジトリへの installation init（一時 HOME、XDG）は終了0。新規導入先と写しの2件は配布元とバイト一致。wheel 内の todos.css と body.css は配布元と一致。T-05 の試験群（test_issue785_todo_answer_docs、test_issue785_todo_static_update、test_issue842_todo_components_doc、test_issue785_todo_example、test_todo_consumer、test_dashboard_todo_body）は 53 passed。

最終確認（HEAD 4612d930f）：make lint は終了0（ruff check、ruff format、mypy とも pass）。全 uv run pytest tests/ は背景実行の上限1時間で停止され、23%まで失敗0（同じ時間帯に別 worktree の全試験が並走）。全件は最終品質ゲートで実行が要る。一時環境 /private/tmp/iss842-s03-xeKp6r は削除済み。

仕様との差：compare は推奨の列を指定しない（既存試験が案を行に置く表を要求するため、狭幅のカードは観点ごと）。段落の上限は後勝ちの --ds-measure 45rem（720px）。

## Residual Risks / Follow-ups

参考指摘は未修正。主審 P2 は compare の狭幅カードが列単位で、既存の案を行に置く表では観点ごとのカードになる点。既存試験は案の行を要求する。主審 P3 は後勝ちの measure が45remで説明の46remは上限の目安。Gemini P3 は1024px の約593pxが左列の幅で内幅は約559px。実装時の実測で両者を区別する。
