# 札：工程表の画面の写し（承認の材料、2026-12-16）

- 実体（Git の外）：`.workbench/coordinate/gantt-preview/gantt-preview.html` と `shots/` の14枚。配信 http://100.85.74.8:8765/gantt-preview/gantt-preview.html
- 元：main `0af6688a5` の wheel を一時環境に非 editable で入れ、iss-00759 の実ブラウザの試験と同じ人工データ・固定時計で隔離した Dashboard を起動して撮影（実データは使っていない）。作成は Orca の worker（claude-opus-5-5 high、task_c4e8f37dca9e）。
- 内容：3範囲、選択行の両方向、Issue だけの作業帯と親の ◇、Orca のエージェント、循環の通知、537件。案C（gantt-design.html）との違いの表つき。
- 537件の再測定（1回）：初期 194ms、全展開 115.8ms、通知中の選択 33.6ms。
- 見つかった不具合：欠けている Issue・外部の Issue の行で、左の列の状態と診断が区切られずに「unknownDEPENDENCY_NOT_IN_SNAPSHOT #999」と出る（`src/spec_dock/assets/dashboard/views/gantt/rows.js:121`）。
- 気になる点（不具合ではない）：「入 0」の折り返し、循環の診断名が英語で各行に並ぶ、a4→a59 の指揮線が a58 のカードの横を通る、537件を全展開すると 65,854×7,772px（40段）。
