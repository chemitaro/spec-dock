# 起点：Company OS iss-00032 からの要件の引き継ぎ

2026-12-14、Pstack 後続の統括（Company OS iss-00032、orca_session_id 4d482a0e-1e7b-4aca-a5e0-cfa3fbeab1c1）から、CTO の指示で受けた（msg_dd21b588442f）。

## 原文の場所

`chemitaro/agents` の `skills/coordinate/references/method-selection.md` の「実験の依頼書（七つの欄）」と「試行と判断の記録」の節。PR https://github.com/chemitaro/agents/pull/27 （受領時 head 3d9a02c5fa2b9a1bffb5aa8b97b557ea59f13cf1、未マージ）。**仕様化の前に、マージ後の main で文面を確かめる。** 先行の決定は Company OS の content/governance/decisions/20261212-adaptive-sdd-pstack-initial-decisions.md の4。

## 要件（受領時の要約）

1. 実験の依頼書：実験ID、担当、基点（コードと仕様の版。完全な SHA か sha256）、専用の worktree、許可の根拠（決定・委任）と、七つの欄（目的、反証可能な仮説、変えてよい範囲、保つ条件、評価の方法、予算、停止の条件）を一つの版として固定する。一つでも空・未確定・観測できない・相互に矛盾するものは着手不可。差し替えは別の版。
2. 試行と判断の記録：一つの判断を一行で。時刻（時差つき）、判断者、段階、依頼 ID と版、試行 ID、判断、理由、証拠の参照（成果の版と測定の箇所）、基準値と実測、結果（支持・反証・判定不能）、消費と残りの予算、次の処置。
3. 統括の日誌には、その記録への参照だけを置く（正本は Experiment 側に1か所）。
4. 七つの欄がそろっても、それだけで実行の許可は生まれない。実験の経路の有効化は、iss-00718・00715・00719・00716・00717 の成果と隔離の確認の後に、別に決める。

## 扱い

iss-00716 は仕様・実装・最終品質ゲートを終えてマージの直前にあるため、ここに加えない。この Issue は iss-00716・00717 に依存し、それらの置き場と CLI の上に記録を載せる。

## 追記（2026-12-14）

PR chemitaro/agents#27 はマージ済み（merge commit 878ecf3e25932188838adb2b890652185bab1734）。仕様化の際は、このコミットか、その時点の main で method-selection.md を読む。
