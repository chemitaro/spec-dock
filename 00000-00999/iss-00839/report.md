---
種別: レポート（Issue）
ID: "iss-00839"
関連GitHub: ["#839"]
最終更新: "2026-12-19"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Phase A　仕様と実験

0.9.19 の 132c1013d24f5dc09d2b324e9b73e1cfbe84440d を起点に 時間切れ対策を設計。版上げは別 Issue。実装、work start、実環境の復旧は未実施。scope check は CUE v0.17.1 で valid、エラー・警告なし。HTMLParser で ds-source 一つと説明順を確認。ブラウザ描画は未検証。

### 再現

Darwin、Python 3.12.6、Git 2.56.0。各回 TemporaryDirectory に git init -q、x に data、.gitattributes に x filter=slow を置く。git -c 'filter.slow.clean=sleep 0.5 && cat' add x を subprocess.run(timeout=0.25) で実行すると3/3で TimeoutExpired、空の .git/index.lock が残り、次の git add x は128。Popen 後0.25秒で lock を確認して terminate と wait に替えると3/3で -15、残留なし、次は0。通常完了と存在しないパスでの通常失敗も各3/3で残留なし。reset に tree を渡した試行は commit が必要で128となり再現根拠から除外。

時間切れによる残留が可能と分かった。両事例の原因、再起動との関係は不明。起点のログには操作単位の秒数も再起動時刻もない。再発時は CTO 経由で対象時刻の同期ログの操作・期限・経過・強制終了、再起動時刻、同時操作の有無を照合する。所有者判定を自動化せず管理者が排他を確保する。

### spec-review 第1回

記録先 /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00839/.workbench/spec-review/iss-00839。主審 round-1.json、追加 secondary/round-1.json は審査開始時点で未確定。Gemini は説明資料と origin を除く CUE 3件で preview が worktree_changed（20）。plan.cue と正本 HEAD の blob 不一致を観測。未送信、予約取消済み、snapshot gc pending なし。

- packet.json SHA-256 f83eecafac9da97191242b0b6931dfcf919097027b3f7e8a2aca2f74ccfaea70
- gemini-packet.json SHA-256 803938d8b17859ddced83863a67eca6c8ac89e9583910448c2dff9cc777fa4e8
- explanation.html SHA-256 ba5dd7e5f34845d09c9cfe7107a95b8ff5a105b0ae9a97ab5dd3b012ff65d490
- origin.md SHA-256 79819d3396fcbdebcbedf3629922163791905d95873f0802fc9337cd136eb109
- requirement.cue SHA-256 5d11279dd4eda63b50c10a0084f66e7f79156acc5788055bd610b193f37f97dc
- design.cue SHA-256 8887181f1e97dab8030788a447f6671bef52ce47666ca765b37fd2d8e64ae0fa
- plan.cue SHA-256 ab80f81844677a4bd7d279990b135d0f7666ec53bcc0f3e571fd42aef58382fc

第1回追加 Astra high は secondary/round-1.json、検証済み exit 10。P1 は D-03 で _git_error に届かない時間切れが抜けること。canonical_sync.py の個別捕捉箇所を確認。主審結果と合わせた修正・再審査が必要。合格前。
