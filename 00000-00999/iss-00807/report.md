---
種別: レポート（Issue）
ID: "iss-00807"
関連GitHub: ["#807"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)


## Phase A の結果

2026-12-17、0.9.19 向けの仕様審査に第2回で合格。未決の問いなし。退避期間・容量・権限を利用先で選べるように既定先を設けず、installation update の明示先の親までを解決する。末尾は未使用名に限り、保護領域の重なりと作成時の親の置換を拒否する。uninstall は現行のまま。

**互換性への影響**　登録済みの別 worktree が消失するなど保護根が確認できない場合は、従来通った実パス直指定も止まる。診断に出た根の接続・登録を確認して再計画する。登録を自動削除しない。

## 検証

- chemitaro/iss-00807、HEAD 66b22984d8db2db85a841d8227c30865e5843c80。両回の前後で worktree-digest は clean、起点からの Git 差分なし。
- 外部 spec-dock 0.9.18、cue v0.17.1。指定の main checkout を --project にして scope show で init-00079 / epic-00080 / iss-00807 を照合。両回 scope check は errors=0、warnings=0。
- 説明資料は SpecDock の共有デザインシステムを使う薄い HTML。隔離した Chrome で幅390px・1280px とも表3行、終了6の案内、横溢れなし、未知の部品0を確認。外部公開なし。
- Phase A のみ。実装、製品試験、work start、installation update、版上げ、Git への記録・公開は行っていない。

## 仕様審査

記録の基点は `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00807/.workbench/spec-review/iss-00807`。各結果の隣に同名の .meta.json と .check.json、対応は `review-response.md`。両回とも review-run 0.5.0 で指定モデルを使用し、CLI が主審は circuit_open、追加は API 上限により subscription に切り替えた。

- 第1回 主審 claude-opus-5-5 high　`round-1.json`　fail、P0=0、P1=1、P2=0、P3=0。
- 第1回 追加 gpt-6.3-astra high　`secondary/round-1.json`　pass、P0=0、P1=0、P2=2、P3=0。
- 第2回 主審 claude-opus-5-5 high　`round-2.json`　pass、P0=0、P1=0、P2=0、P3=1。
- 第2回 追加 gpt-6.3-astra high　`secondary/round-2.json`　pass、P0=0、P1=0、P2=0、P3=0。

第1回の主審 P1 は保護根を確認できないときの互換性と復旧手順の欠落。R-01〜03、F-03、D-01・03、手順、T-08 と説明資料で明文化し、第2回に解消を確認した。追加の P2 は同じ復旧案内と、例外変換を必要とする手順の順序。再審査では両件とも解消。第2回主審の P3 は T-02 の「根の消失」の対応先が F-01 のままという指摘。F-03 は T-08 で検証する。指摘は記録のみで、審査済み仕様は変更していない。

### Gemini 4 Neon

実行規則 §1 の現行版に従い、旧 review-slot の代わりに共通 FIFO を利用。許容対象の CUE 3点だけを含め、explanation.html、report.md、discussions を除外。両回とも preview の manifest、prompt、canonical_head、git_blob、SHA-256 と全文の写しを確認して承認した。第1回は自動保存前の preview が worktree_changed で停止し、保存後に再準備。canonical_head は 63fa72de6326af486cca5fec65b0c1819cd00e24、queue gate は done / queue_timeout、未送信。第2回は c19222a7e21e3bd58d9a5b4914b277e17477c5b8。混雑待ちの後、送信前の再検査で stale_preview（exit 20、queue gate は done / stale）。両回とも未送信で回答・結果ファイル・回収待ちなし。準備記録は gemini/previews/ に保存。

### SHA-256

第1回

- `packet.json`　`be54fbb0e4fa0e39e4358ca3fe5e6bc98c8642d7a5fc99da039ca0e2f5285044`
- `packet-gemini.json`　`87c5946c2d8a0af18784fb68e12249639d08cf7fa13e6dcc3e8ef879ee8f7daf`
- `explanation.html`　`7e78605320d52226c8db36cacd5fa6a35b8ce5fe7a7879c53bef442bdf7c8ab8`
- `discussions/origin.md`　`0fc1d49c9867e9ff712a8c2d869e3134d0a5c98d142a827364660d8e37899152`
- `discussions/rules.md（リンク先 /Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/docs/rules/issue/discussions.md）`　`445d06e9b1c4364fa1f532df9aa99a4a17614f48aa834cdb21057cdf9092827b`
- `requirement.cue`　`a0f5a65ddbb00f7e12d8f57ecdb16f06322e1a14cf50bf4958022ed9f8c8bea9`
- `design.cue`　`49ade0677305203657a0623f8879d8f25fce1b76e18f6fbcf4817ff0ed5e392b`
- `plan.cue`　`18658c41c3247c8457057a8f26c19541afbdbfb6dc516a930cbbe8fd56b07b03`

第2回

- `packet-2.json`　`65b672254797a02e03ca90f1ba09d0ca1b5fa33bd8de1f82620a76b1e67b7408`
- `packet-gemini-2.json`　`ebeb4fd1fb4403f66e4b3e5ba3beb151c4b5263456f2e462b2a556c2e0484d50`
- `explanation.html`　`4f1c12e07cdd2fb03c888deec1b94feed212a79b4797be0e753170c4bd9665e1`
- `discussions/origin.md`　`0fc1d49c9867e9ff712a8c2d869e3134d0a5c98d142a827364660d8e37899152`
- `discussions/rules.md（リンク先 /Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/docs/rules/issue/discussions.md）`　`445d06e9b1c4364fa1f532df9aa99a4a17614f48aa834cdb21057cdf9092827b`
- `requirement.cue`　`876d54f940c48b16eea53e0b6b17202b6f8dba0cd6ab1ca0d8cdec8a786f65c8`
- `design.cue`　`2394fd219be6385a7c7748f4ac5522ec8bacbcd9f3b43826b355bbe6b65d30c1`
- `plan.cue`　`f3dc4fef6a0f3017108f361c995b60655a5675e79cac72b5bd05879b99cd9703`


## Phase B 実装

2026-12-17、chemitaro/iss-00807。開始時に 66b22984d8db2db85a841d8227c30865e5843c80、clean、active の iss-00807 と上位2件、第2回の CUE 3点の SHA-256 を照合。impl は gpt-6.3-astra medium。全試験は UV_PYTHON=3.11、UV_PROJECT_ENVIRONMENT=.venv-py311。手動の外部 CLI 照会前に launchctl・systemctl・loginctl を表示して終了1の代替にし、command -v launchctl で確認した。

### S-01　8bebc5f3c6ddb10be5a0a73e0707c3ea1f5b538e

update の明示先だけ実親と保護根の識別子を記録し、作成時の親 fd と照合した。末尾は追跡せず、実親を使って計画・退避・検証・報告する。uninstall は旧判定を維持。T-01〜04 では実親と相対多段リンク、保護根の別表記、既存末尾、差し替え、競合、復元比較と公開の失敗を確認。消失した登録先の扱いは F-03 として T-08 でも検証する。

- 起点の `uv run pytest tests/integration/test_issue413_assets.py` は終了0、76件合格。依頼の全件1回を最後に充て、起点は関連試験に限定。
- Red　`uv run pytest tests/integration/test_issue807_backup.py -q --tb=short` は終了1、6件失敗・4件合格。安全な別名を拒否し、実親のディレクトリ置換を見逃し、リンク置換と mkdir 拒否は終了5。`uv run pytest tests/integration/test_issue807_backup.py -k invalid --tb=short -q` は終了1、欠損親が終了4。
- Green　`uv run pytest tests/unit/application/test_issue807_backup.py tests/unit/infra/test_issue440_g4_migration_backup.py tests/integration/test_issue807_backup.py tests/integration/test_issue413_assets.py -q --tb=short` は終了0、98件合格。変更5ファイルの ruff format、ruff check --fix、mypy は終了0。

### S-02　公開案内と互換性

- `uv run pytest tests/integration/test_issue807_backup.py -k 'help or confirmation or missing_worktree' --tb=short -q` は Red で終了1、4件失敗。help と引数不足の説明、prunable・locked の復旧案内が不足。修正後は同じコマンドで終了0、4件合格。
- update の help・JSON・通常表示に条件と例を追加。作成前のエラーだけを分類し、作成後の partial と他の操作を維持。配布文書と inventory に変更なし。コードの移動・改名に伴う参照変更なし。
- S-02 のコミットは `df61be5daac8b2e1b7703f95dd3085248e8d2422`。自動生成された本文の「必須化」は差分のある適用で従来から必須だった引数の案内を指す。未指定計画・差分なし適用の条件は変えていない。
- `uv run pytest tests/unit/application/test_issue807_backup.py tests/unit/infra/test_issue440_g4_migration_backup.py tests/integration/test_issue807_backup.py tests/integration/test_issue413_assets.py tests/integration/test_issue413_wheel.py tests/integration/test_issue764_installation.py -q --tb=short` は終了0、187件合格。T-05〜08 と既存回帰を含む。新規 wheel を隔離環境へ非 editable 導入した外部 console で内部への別名を拒否し、外部への別名で旧 shim の保全と実パスを確認した。
- 変更5ファイルの ruff format、ruff check --fix は終了0。`make lint` は終了0（ruff check、ruff format --check 700ファイル、mypy 618ファイル）。
- clean な df61be5daac8b2e1b7703f95dd3085248e8d2422 で `uv run pytest tests/` を1回実行。終了0、収集6,773件、合格6,766件、スキップ7件、3881.83秒。ログは `.workbench/implement/iss-00807/full.log`。起点からの git diff --check は終了0。
- CUE 3点の変更なし。仕様との差・未解決の試験失敗なし。設計どおり、開いた親自体の並行移動や特権での mount 変更を完全に防ぐ保証はない。Phase C の審査、最終品質ゲート、PR とマージは統括担当。

## iss-00807 Phase C 最終品質ゲート（合格）

合格コミットは 1c19236b9dea647cab345a7e3ac2d64fca2cf6bb。第2回の追加審査後に一度停止し、下記の統括判断で同じ候補を合格とした。記録専用コミットなし。

- 起点 66b22984d8db2db85a841d8227c30865e5843c80。Phase B の df61be5da に origin/main 1374ecc8c（PR #823、取得時 #824 未収録）を競合なく merge した。変更のある配布文書・skill 5点は dogfood とバイト一致。
- 試行 1 は 8877e555a0ee109d3424a8ee477e5d27990c10a0。主審合格 0、追加 10（P1 2件）。make lint 0、uv run pytest tests/ 0（6771 passed、7 skipped）。
- 試行 2 は 1c19236b9dea647cab345a7e3ac2d64fca2cf6bb。主審合格 0、追加 10（P1 1件）。make lint 0、uv run pytest tests/ 0（6779 passed、7 skipped）。前後の HEAD、digest は一致。
- 証跡は各 attempts/01、attempts/02 の review.check.json、review-secondary.check.json、各 .meta.json、tests/manifest.json、tests/manifest.check.json。両回とも全範囲確認。主審 anthropic / subscription / claude-opus-5-5 high、追加 openai / subscription / gpt-6.3-astra high。Gemini 4 Neon は両回とも queue_timeout、未送信、exit 20（gemini-not-obtained.md）。試験環境は UV_PYTHON=3.11、UV_PROJECT_ENVIRONMENT=.venv-py311。
- FQG-002 は統括承認の逸脱として presentation/envelope.py を修正範囲に追加。実操作のパスを維持し、JSON と通常表示で伏字後に不正バイトをエスケープする。診断を補った試験で8件 Red、修正後は版診断込み65件 Green。追加審査で closed。
- FQG-001 は統括回答済み。既存の Linux bind mount の扱いは iss-00826（GitHub #826）へ移管し、本件で mountinfo 検査を追加しない。例として /work/cache が /external に bind 済みなら /external/new の直指定は旧版の字面検査でも通る。現行の祖先 dev/ino 比較でも /work は現れない。さらに旧版で拒否した途中リンクから /external を経由できるため、移管後も追加審査は R-02 未達の P1（still_open）と判定した。主審は同じ制約を P2 と判定。P3 は字面だけが保護領域内で実体が外部の別名に対する拒否試験の不足。CUE 変更なし。

証跡の基点は `.workbench/final-quality-gate/iss-00807/`。

### 統括の最終判断（第2回の停止を解除）

> Coordinator decision on FQG-001: it is rebutted, not open. Evidence from your closure.md: with /work/cache bind-mounted at /external, the old lexical check already accepted /external/new given directly. A middle symlink that resolves into /external therefore reaches only real destinations the old version already accepted, so iss-00807 does not widen the set of accepted real backup locations; it only accepts another spelling of them. The bind-mount gap itself is pre-existing and handled in iss-00826 (#826). The deciding reviewer (Opus high) passed round 2 and rated it P2; the additional reviewer P1 is answered with this evidence, which the review contract allows.

追加審査の原記録（exit 10、still_open）は保存した。統括が受け入れる実際の退避先の集合を基準に FQG-001 へ反論し、ゲートで未処理の P0/P1 は0件となった。既存の bind mount の検出は未実装で、#826 で扱う。P3 は後続試験として、保護領域内のリンクが外部を指すときも指定の字面で拒否されることを確認する。今回の候補に試験やコミットは追加しない。
