# 起こり

- 本人の指摘（2026-12-17、0.9.18 の工程表と構造の図を使って、CTO の item 120 経由）の E1〜E4。原文の整理は `init-00749/discussions/owner-answers-22.md`（必読）。
- 親は epic-00809。0.9.19 は todo の画面（epic-00781）が最優先で、これはぶつからない所を並行する。

## 本人の決定（2026-12-17、第23回）

見た目の未決11問への本人の答えは `init-00749/discussions/owner-decision-23.md`（必読）。この Issue の仕様はこれに従う。実装の前に、決まった見た目だけを載せた仮の確定の見本（第8版、`.workbench/coordinate/gantt-layout/gantt-layout-v8.html`）を本人が確かめる。

## 本人の答え（2026-12-18、t-2csh、CTO 経由 msg_3f337ee35435）

- 見本 第9版のエージェントの点の色（C-1〜C-3）を、推奨どおりすべて採用（all-a）。
- 入力待ちは青。色と対応は orca-web に合わせる。点ごとに 1px の縁と輪を付ける。
- 実装の条件（第9版の本人の確認）は満たされた。

## 統括の判断（2026-12-18、最終品質ゲート第1回の追加 P1 FQG-001）

orca-web 730dc8c の summary（src/summary/model.ts）の agents には name がない（detail は URL）。この Issue は Orca と Dashboard の API を変えない範囲なので、名前は Orca が返すときだけ出し、返さないときは「名前不明」と agentType と ID を出す契約に改めた（R-03 の受け入れ条件と D-01 を更新）。名前を推測で作らない。orca-web が名前を返すようにするかは、この Issue の外で扱う。
