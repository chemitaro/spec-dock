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

記録先 /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00839/.workbench/spec-review/iss-00839。主審 round-1.json は exit 10（P1 1件、P2 1件）。Gemini は説明資料と origin を除く CUE 3件で preview が worktree_changed（20）。plan.cue と正本 HEAD の blob 不一致を観測。未送信、予約取消済み、snapshot gc pending なし。

- packet.json SHA-256 f83eecafac9da97191242b0b6931dfcf919097027b3f7e8a2aca2f74ccfaea70
- gemini-packet.json SHA-256 803938d8b17859ddced83863a67eca6c8ac89e9583910448c2dff9cc777fa4e8
- explanation.html SHA-256 ba5dd7e5f34845d09c9cfe7107a95b8ff5a105b0ae9a97ab5dd3b012ff65d490
- origin.md SHA-256 79819d3396fcbdebcbedf3629922163791905d95873f0802fc9337cd136eb109
- requirement.cue SHA-256 5d11279dd4eda63b50c10a0084f66e7f79156acc5788055bd610b193f37f97dc
- design.cue SHA-256 8887181f1e97dab8030788a447f6671bef52ce47666ca765b37fd2d8e64ae0fa
- plan.cue SHA-256 ab80f81844677a4bd7d279990b135d0f7666ec53bcc0f3e571fd42aef58382fc

第1回追加 Astra high は secondary/round-1.json、検証済み exit 10。P1 は D-03 で _git_error に届かない時間切れが抜けること。canonical_sync.py の個別捕捉箇所を確認。主審も同じ P1。P2 は lexists による検査失敗の見落とし。

### spec-review 第2回　合格

D-03 は _cycle の全体で Git が時間切れを通知し、例外の個別捕捉・抑制に先立って1回だけ記録する。T-05 に fetch、merge、reset、競合解決などの経路表を追加。D-02 は lstat の FileNotFoundError に限り不存在とする。統括指示で版上げと版検証を除外。scope check は valid、エラー・警告なし。仕様4件は正本 HEAD と追跡先 ff040ad107ececc78583d8712015f3f0b0407f5b の blob と一致。

以下のパスは第1回と同じ記録先からの相対パス。両者とも --resume、同一の5文書と実装 HEAD 132c1013d24f5dc09d2b324e9b73e1cfbe84440d。validate-review.py の再検証も成功。

- anthropic claude-opus-5-5 high は round-2.json、round-2.check.json。exit 0、P0〜P3 各0件。
- openai gpt-6.3-astra high は secondary/round-2.json、secondary/round-2.check.json。exit 0、P0〜P3 各0件。
- google gemini-web neon は CUE 3件だけ。explanation.html と origin.md は送信対象外。preview で正本 HEAD、各 blob、SHA-256 と全コピーを照合。審査中に正本 HEAD が移動し worktree_changed / catalog_changed、recover でも exit 20、late、invalid。再送なし。gemini/failed-runs/rr-90ae22310c5c4c4fb491d599e9cb53b2-spec-r1-google-4e2a6140a2604b2e8442fc88f11df3a7.json に記録。対象 Scope の内容は不変。元回答の P1 候補「T-04 の資料が未定義」は review-response.md で反論。Phase A で作成済みで、spec-dock/docs/authoring/explanation.md が配置と DOM を定義する。実物の ds-source は1件、本文中の停止・排他・再同期はこの順。ack-late 後の snapshot gc は pending なし。

#### 第2回 SHA-256

- packet-2.json ecbabff5230821f892f687ea10e833dcd06c7779186e6d297cc1b0d4e22d0a84
- gemini-packet-2.json 73f9c17aa2618debf1ff5a79f5a4e1b49756cde964d17ef6b031f12886ded387
- explanation.html af7d903d407ea36a002b4e51d88d2022674c69c8fcc18218ffa336e9c5929991
- origin.md 79819d3396fcbdebcbedf3629922163791905d95873f0802fc9337cd136eb109
- requirement.cue 43c1f44d7e48acde9b7f5eb4162fa5481d026a8761d7ac9d069ff9c3cf5be1a0
- design.cue 1eebe024825695c3c907d4da426632ac5066a80cd583eb4029db403c7d4dd570
- plan.cue 1b5eef72be6020fa03ee487e1ca12a8b06e6ab8da88d81cb028f1ff13fdbe49e

## Phase B 実装

第2回の CUE 3件の SHA-256 一致を確認。統括指定 ctx_2b0a828d2603 により impl は計画の low から gpt-6.3-astra medium に変更して実行。計画の変更なし。

### S-01 3bba0d708d108c2f7d8461818c2a4a65efa99a8b

全試験共通で UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。依頼どおり全件と lint は最後の1回。開始時 uv run pytest tests/unit/infra/test_canonical_git{,_sync}.py -q は43件 exit 0。
- uv run pytest tests/unit/infra/test_canonical_git.py -q -k real_index は lock 残留で exit 1 → 1件 exit 0。-k reaps は3件 exit 0。TERM 無視・遅い成功・孫の pipe を確認。
- uv run pytest tests/cli_runtime/test_issue839_canonical.py -q --tb=short は1件 exit 0。update-ref 後の reset を強制終了しても次周期の HEAD は同一。T-02 は T-01 の実装後に追加し初回から成功。
- uv run pytest tests/unit/infra/test_canonical_git{,_sync}.py tests/cli_runtime/test_issue839_canonical.py -q は48件 exit 0。対象の uv run mypy と ruff check は整形・import 修正後に合格。単調時計の計測は通知先を含めて S-03 で実装する。

### S-02 b1c5e0001831abf3b23c73f8d0e60ac2c0aef7b9

- uv run pytest tests/cli_runtime/test_issue839_canonical.py -q --tb=short で -k exclusive は絶対パスなし exit 1 → 1件 exit 0、-k 'unreadable or legacy' は GIT_FAILED と旧削除案内の漏れで exit 1 → 2件 exit 0。テストの型・lint 修正後 -k legacy も exit 0。対象5ファイルの uv run ruff check と uv run mypy は exit 0。
- uv run pytest tests/cli_runtime/test_issue839_canonical.py tests/cli_runtime/test_issue430_canonical_{sync,status}.py tests/unit/infra/test_canonical_git_sync.py -q --tb=short は94件 exit 0。管理者役が静止後の lock だけを退避し保存と保留を確認。実在の lock は操作していない。
- Python HTMLParser で explanation.html の ds-source 1個と書き込み停止・排他・canonical sync の順を確認、exit 0。身代わりを PATH 先頭で確認後 spec-dock scope check iss-00839 --json は valid、exit 0。

### S-03 857fd499e7d9dbe3544ee3d91ef63dc65f9ea185

- uv run pytest tests/cli_runtime/test_issue839_canonical.py -q -k timeout_log_routes --tb=short は専用行の欠落と結果未確定の案内不足で10件 exit 1 → 10件 exit 0。通常失敗との比較、同時実行、例外後の通知解除、ログ書込失敗、lock 停止の案内を加え uv run pytest tests/cli_runtime/test_issue839_canonical.py -q --tb=short は27件 exit 0。対象の uv run ruff check、uv run mypy も exit 0。
- make lint は1回、exit 2。ruff check と mypy は合格、ruff format --check は canonical_git.py のリスト整形1件で exit 1。uv run ruff format src/spec_dock/runtime/infra/canonical_git.py を実行し Python ast.dump の前後一致を確認。uv run ruff check src/spec_dock tests、uv run ruff format --check src/spec_dock tests、uv run mypy src/spec_dock tests を個別に再確認し全て exit 0。make lint 自体の再実行なし。
- uv run pytest tests/ は1回、exit 0。6886件中6879 passed、7 skipped、4909.78秒。ログはこの worktree の .workbench/implement/iss-00839/full.log。実行開始後の変更は上記の AST 不変の整形のみ。
- 3件の CUE の SHA-256 は第2回と再一致。版変更、移動・改名、実在の lock の操作、push なし。計測の実装順以外に仕様との差は確認していない。強制終了後の残存物は自動削除せず、孫の停止は保証しない。Phase C・PR は統括担当。
