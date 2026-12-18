---
種別: レポート（Issue）
ID: "iss-00832"
関連GitHub: ["#832"]
最終更新: "2026-12-19"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

## Verification

## Residual Risks / Follow-ups

## 2026-12-19 Phase A 第1回（判断待ち）

scope check valid、警告・所見なし。基点 132c1013d、Git clean、基点との差分なし。実装・実送信なし。審査資料は /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00832/.workbench/spec-review/iss-00832 。
- packet.json 8709964d5c84715803094ea01b6c7c69f58ea9b937ab72f38cab02a5bcb881e7
- gemini-packet.json 0af1a0c47a3426410d6e5e9f7235bee747cd90d28154415c3d2cf82cdd3cdd4f
- origin.md 72a23d77408f9e7ce6a7c42f919a499895b35de53890408084b516dd97dcf6cb
- discussions.md 445d06e9b1c4364fa1f532df9aa99a4a17614f48aa834cdb21057cdf9092827b
- explanation.html 28cec4313882470543ee4e87f0990833de8bb37b6c202dd3c568fd5d7641cbe2
- requirement.cue e300e7f105610caf155916236b7d0eafbe21572728c798061dcc4e400339eacb
- design.cue a8865a6c0bfaff737258ff8ad049e11c95cfeb71099c3712517ed436da0ba6dc
- plan.cue e8b3d72192b12a435891f148c3da7ac8d42f7baf615e85354a0cefb87f8b0579
主審 round-1.json 合格 P2 4件。追加 secondary/round-1.json 不合格 P1 1件。各 round-1.check.json は valid。送信者の誤帰属を review-response.md に記録。Gemini は CUE 3点のみ（説明・議論除外）、gemini/state.json に catalog_changed、exit 20、recoverable=false。再送なし、follow_up 空、gc pending なし。

## 2026-12-19 Phase A 第2回 合格

統括決定 msg_6d0aa49ba0d8 に従い専用送信元を dashboard sender --set で指定し、常に --from を渡す。未設定なら起動せず回答版に理由を記録・表示する。実機の有効化は統括の後続運用。版変更は別 Issue。実装・実送信なし。

scope check valid、エラー・警告・所見なし。基点 132c1013d24f5dc09d2b324e9b73e1cfbe84440d、Git clean、基点との差分なし。下記は審査ディレクトリからの相対パス。

- 主審 anthropic claude-opus-5-5 high は round-2.json、round-2.check.json が valid/pass。P2 は配布 CLI ガイドと consumer の一致試験。
- 追加 openai gpt-6.3-astra high は secondary/round-2.json、secondary/round-2.check.json が valid/pass。送信者の P1 解消。P2 は任意の --state-root への設定方法。
- Gemini は初回 catalog_changed で復旧不可。統括指示で理由記録のみ。第2回予約は未送信で取消、gc pending なし。
- 第1回の packet は packet-1.json と gemini-packet-1.json に保存。対応は review-response.md。

### 第2回の SHA-256

- /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00832/.workbench/spec-review/iss-00832/packet.json d1435f1f5812086603b4ab254d9ae39cf9386b9ba4151edb4afca36eaa0395f7
- /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00832/.workbench/spec-review/iss-00832/gemini-packet.json b3d316a9a868f57e871348afe1bd74114e285f2e986d2c85d6ced592d830bca7
- /Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical/00000-00999/iss-00832/discussions/origin.md 72a23d77408f9e7ce6a7c42f919a499895b35de53890408084b516dd97dcf6cb
- /Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/docs/rules/issue/discussions.md 445d06e9b1c4364fa1f532df9aa99a4a17614f48aa834cdb21057cdf9092827b
- /Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical/00000-00999/iss-00832/explanation.html a474249e2522fc35cb71c62c95f8ccdba4b0decbe99c4940bad35c7838073ca2
- /Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical/00000-00999/iss-00832/requirement.cue e6c8bf55f32cef5871ba8a66edca6cec30bdbdd8dba4e7a8cacbe72e8176ae6b
- /Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical/00000-00999/iss-00832/design.cue 372b44b62bd0cb544dee770787edf37cb3062a0b765430f1f93d15162e162a8f
- /Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical/00000-00999/iss-00832/plan.cue 1cad9dc0b73e8cea84494ffaf8a5cd4733782b0c06c420287c3c03cac58bfc72

## Phase B 実装開始（S-01、S-02）

統括の回答 msg_c71f88faf432 により、実装セッションの通常運用として計画の low より高い gpt-6.3-astra medium を使用。計画は変更しない。基点 132c1013d24f5dc09d2b324e9b73e1cfbe84440d は clean、第2回の CUE 3点の SHA-256 と一致。S-03 は別の UI 担当、S-04 と最終全件確認はその後の再派遣で行う。

### S-01 572e7dcd64e5f628d2b8b6fcacfd5622eff721a2

全試験で UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。基点 make lint 0、uv run pytest tests/ 0（6848 passed, 7 skipped、4862.06秒）。ログ .workbench/implement/iss-00832/start.md。
送信元 CLI、専用ファイル、宛先と送信元の許可形式、固定 argv と2秒制限を追加。Red は uv run pytest tests/cli_runtime/test_dashboard_sender.py -q が1（未登録）、uv run pytest tests/unit/infra/test_orca_handoff.py -q が2（未実装）。両者の初回結合は1、dry-run 共通項目を許容し指定の2項目を検査。Green は uv run pytest -q tests/cli_runtime/test_dashboard_sender.py tests/unit/infra/test_orca_handoff.py tests/unit/commands/test_issue765_routes.py tests/cli_runtime/test_{cli_vnext_contract,help_completion_vnext,issue440_schema3_stops,issue440_g1_contract,issue436_every_command}.py --tb=short が0（148 passed, 7 skipped）。変更18ファイルの uv run ruff check、uv run ruff format --check、uv run mypy は0。配布文書の87件目と版の確認表 independent、配布・consumer 照合は S-03、S-04 で確認。

### S-02 80aae5af109142bbbe9b9c524fe0e17a793ebc1b

保存成功・排他解放後だけ、確定した親と許可済み Origin から通知。POST、詳細 GET はトップレベル notification {status, recorded}。設定なし・不正は宛先より先に判定。通知例外と版別記録失敗を独立に扱い、履歴、版計算、CLI は維持した。合成 catalog、一時ポートと差し替えた Orca のみを使用。実機設定・送信なし。

- uv run pytest -q tests/integration/test_todo_answer_http.py -k notification --tb=short は Red 1（notification 欠落）→ Green 0（1 passed）。同じコマンドの -k 'notification or incomplete' は0（14 passed）。
- uv run pytest -q tests/unit/infra/test_orca_handoff.py -k root_link --tb=short は1（state_root 自体がリンクの場合に読めた）。root と子ディレクトリを各々 O_NOFOLLOW で開き、uv run pytest -q tests/unit/infra/test_orca_handoff.py tests/integration/test_todo_answer_http.py -k 'root_link or test_save' --tb=short は0（2 passed）。
- uv run pytest -q tests/integration/test_todo_answer_http.py tests/unit/application/test_dashboard_{http,todos}.py tests/unit/infra/test_orca_handoff.py tests/cli_runtime/test_dashboard_sender.py --tb=short は0（87 passed）。並行競合、別プロセスの排他取得、同文訂正と回収後追記、失敗別の show と collect、記録不能、別 repo、通知順逆転、応答喪失と再起動を確認。
- 変更7ファイルで uv run ruff check、uv run ruff format --check、uv run mypy、git diff --cached --check は0。コード移動・改名なし。CUE 3点の再照合一致。仕様との差なし。UI・配布ガイドと inventory は S-03、wheel と変更後の全件は S-04 に残る。tests/integration/test_issue748_distribution.py には実 consumer と provider のガイド一致検査があるため、実 consumer 未更新の条件で確認する。

### S-03 3a8da5e33328f66c9aa703a6b148a1507a0ca10a

ui セッション（claude-opus-5-5 medium、計画の値と一致）。開始時 HEAD 80aae5af1 clean、CUE 3点の SHA-256 は第2回の値と一致。全試験で UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。

- 画面：回収待ちの親だけに role=status の通知欄（担当への通知）。文言は logic.js notificationWords、未知・欠落は通知結果不明、未受理は「担当は回収待ち一覧から確認できます」。保存直後は POST の notification をその版に限り保持し、recorded=false なら「記録できませんでした」を併記。別の版・再表示は詳細 GET の結果。保存メッセージも同じ版の再読では残す。サブタスクの道には出さない。
- Red：uv run pytest -q tests/unit/infra/test_dashboard_todos_js.py -k notification は1（notificationWords なし）。uv run pytest -q tests/integration/test_todo_answer_http.py -k browser_notification は1（保存直後の通知欄なし）。uv run pytest -q tests/unit/infra/test_issue832_sender_docs.py は1（3件、C87 と回答の通知なし）。
- 途中の不具合：S.saved が null で doc.revision も未定義のとき一致と判定し test_dashboard_todo_body.py::test_old_todo が1。null を除いて0。
- 文書：reference_cli.md に C87 dashboard sender（設定・解除・dry-run・終了2・書く先・--state-root の扱い・未設定時）と「回答の通知」、independent の表に dashboard sender、公開87 leaf。README.md（配布とリポジトリ）と cli-redesign-guide.html の件数を87、C87 の行。test_issue436_docs.py の件数を87に更新。static-inventory.json の3件の sha256 を更新し旧値を known_old_sha256 に追加。
- dogfood の写し（統括の回答 msg_602211dd972e の (A)）：候補 wheel を /private/tmp/iss832-s03-3IK9FF/dist に作り、同じ下の venv に導入。launchctl・systemctl・loginctl の身代わりを PATH の先頭に置き command -v launchctl で確認。installation update --target /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00832 --backup-dir /private/tmp/iss832-s03-3IK9FF/backup の --dry-run は planned_paths が docs の3件、--yes は succeeded 0、changed_paths は同じ3件。版は 0.9.19 のまま、.agents の変更なし、3件は provider と同じ bytes。
- Green：uv run pytest -q tests/unit/infra/ tests/integration/test_cli_docs_vnext.py tests/unit/infra/test_issue511_docs_and_templates.py は0（980 passed）。uv run pytest -q tests/integration/test_todo_answer_http.py tests/integration/test_dashboard_todo_body.py tests/integration/test_issue748_distribution.py tests/unit/application/test_dashboard_http.py tests/unit/application/test_dashboard_todos.py tests/cli_runtime/test_dashboard_sender.py tests/cli_runtime/test_help_completion_vnext.py tests/cli_runtime/test_cli_vnext_contract.py は0（184 passed, 7 skipped）。import 整列後の uv run pytest -q tests/integration/test_todo_answer_http.py -k browser は0（7 passed）。make lint は0、git diff --check は0。
- 実 Orca・47800・本物の canonical の同期・実 todo に触れていない。コード移動・改名なし。仕様との差なし。全 pytest と wheel の T-06 は S-04 に残る。

### S-04 cd603ae93fd7e110bf157dee9bf00f5bceef645c

S-03 3a8da5e33328f66c9aa703a6b148a1507a0ca10a から開始。開始時 clean、CUE 3点の SHA-256 一致。統括指定の gpt-6.3-astra medium 継続。変更は tests/integration/test_todo_consumer.py のみ。版は 0.9.19 のまま。

T-06 は隔離した新規 wheel の sender help、起動済みの一時サーバーに対する設定反映、配布 logic.js と provider のバイト一致、ブラウザーでの保存直後と再表示の受理文言、stub の argv 全体と1回だけの呼び出し、CLI での回答履歴と pending を検証。HOME、XDG、repo、catalog とポートは使い捨て。launchctl、systemctl、loginctl、orca は PATH 先頭で差し替え。実送信・実機設定・常駐 Dashboard の操作なし。

UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311 で実施。

- Red（旧 wheel 0.9.18 を対照）uv run pytest -q tests/integration/test_todo_consumer.py -k answer_notification_wheel --tb=short は exit 1。sender 未対応で help が exit 2。
- Green（候補 0.9.19）uv run pytest -q tests/integration/test_todo_consumer.py -k answer_notification_wheel --tb=short --show-capture=no は exit 0（1 passed, 7 deselected）。
- uv run ruff format、uv run ruff check、uv run mypy はそれぞれ tests/integration/test_todo_consumer.py に対し exit 0。git diff --check と git diff --cached --check は exit 0。
- make lint は exit 0（ruff check、format 715ファイル、mypy 633ファイル）。uv run pytest tests/ は exit 0（6871 passed, 7 skipped、5910.35秒）。各1回。ログは .workbench/implement/iss-00832/s04-lint.log、s04-pytest.log。

仕様との差なし。レビュー、最終品質ゲート、PR、実機の有効化・疎通は統括に引き継ぐ。
