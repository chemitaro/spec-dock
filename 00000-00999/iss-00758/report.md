---
種別: レポート（Issue）
ID: "iss-00758"
関連GitHub: ["#758"]
最終更新: "2026-12-15"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

2026-12-15、iss-00758（A2）Phase A は第1回の仕様審査で合格。基点と HEAD は `687ea9002cc6b61d857fe0b7548c12072b165f8a`、ブランチは `chemitaro/iss-00758`。実装・製品試験は未着手。

- `spec-dock scope check iss-00758 --json` は valid、エラー・警告0件。作業ツリーは clean、基点からの Git 差分なし。
- この worktree の `.workbench/spec-review/iss-00758/packet.json` で `review-run run --kind spec` を並行実行。両者とも自動で subscription に切り替わり、指定のモデルと推論で完了。
- 主審 anthropic claude-opus-5-5 high は同じディレクトリの `round-1.json` で pass、exit 0。P0〜P3 は各0件。
- 追加 openai gpt-6.3-astra high は `secondary/round-1.json` で pass、exit 0。P0〜P3 は各0件。
- 両方の validate-review.py 再検証が各 round-1.check.json と一致。packet、15文書の SHA-256、worktree digest は審査前後で一致。審査対象外の変更なし。
- 主審は A1 の全試験の網羅性と JS layout の細部まで検査していない。今回の対象は A2 の仕様であり、必要な A1 の入出力・JS の対象例は両審査で照合済み。実 HTTP と JS の突合は Phase B に残る。

1 Issue のまま4手順・14テストで引き渡す。A1 の計算を各 GET で一度使い、同版の structure と照合する。全体の循環通知は iss-00761 の共通通知を通し、番号一覧の正本を structure に保つ。番号順と全子孫集計を維持し、Issue の帯・表示順は B1 に委ねる。未決の問いなし。

### 審査時の SHA-256

| 対象 | SHA-256 |
|---|---|
| `packet.json` | `4d054dba660569eaf1f1d9e2cd70bee3014f4b39c687caed577e4f2fb7fde5c1` |
| `iss-00758/explanation.html` | `9ed5406bfd4ffa87c08ced9c158236769be9679dceb0551bd0e353ed5d72e0a4` |
| `epic-00750/requirement.cue` | `77c87801eb70f583dbbb9e50809e9fbc24b43aea748f79997b022629497f4cb5` |
| `epic-00750/design.cue` | `8792be12b50fa90064e84edad4cf5fbba996e6710fcee165070bd52956a08324` |
| `epic-00750/plan.cue` | `7ce0c2f04a98719e057b25e3b6ee0db6be2c4c71da4ac1516fa4880c27a1a1ba` |
| `init-00749/design.cue` | `667588f9e94a733e4eb0d59c6a8c7c8259cee993df43e996fd8157f25a61d3fe` |
| `iss-00757/design.cue` | `dda50919371e2487000762b27fc69f9ca916f4da6ed5198948c89c8d0c8f3c71` |
| `iss-00761/design.cue` | `afe69f13312aa9027c2b2cd73b6c8d0133cb508f38ea3c05342a192c70aa12ef` |
| `init-00749/discussions/owner-decision-04.md` | `c1e321d26dcae41948226b241175c00ddabd7ed90f4993147b41a89721f270f5` |
| `init-00749/discussions/owner-decision-05.md` | `edd452507995cf4e50a887e7d2e588416166096cb723777f091a24caa41357eb` |
| `init-00749/discussions/owner-decision-06.md` | `f89801aa17b1aed9ff2ab1c5175ba6c88e0bac4b06dccf7793dbdb2a3e13b49f` |
| `init-00749/discussions/owner-decision-08.md` | `510674dbe4e81e4308212d0b76728e64123cdf109d190705097dce74a0f5428e` |
| `init-00749/discussions/owner-decision-09.md` | `05f0327a8f0cba25770648dc56bc67fcaf836cdac83944a2f6e3eb5404578143` |
| `iss-00758/requirement.cue` | `06c912f212d2f682391f6c2f32c4250048465fca8cc96a01b8d568dc8efc197f` |
| `iss-00758/design.cue` | `033ad5bce9b08eb3227a29156ec71203e931118ddbfc30de7364ce585954b355` |
| `iss-00758/plan.cue` | `6c3f9c78a90f07c79c63e7eabe4cefe3157db7dc873ef7509c2b4d8f992b40c2` |

## Outcome

## Verification

## Residual Risks / Follow-ups

## Phase B 実装の記録（ワーカーの代替記録 .workbench/implement/iss-00758/report.md から統括が転記、2026-12-15）

## Phase B
基点と環境は start.md 参照。正本は OS_ACCESS_DENIED のためこのファイルを統括が転記する。依頼書どおり plan.cue の status を含め契約3点は固定し、進捗はここに記録する。区切りの審査なし。

### S-01 done 1c1268aee
uv run pytest -q tests/unit/presentation/test_dashboard_gantt.py は gantt_document がなく2 failed exit 1 → 明示的な変換を追加し2 passed exit 0。T-01〜05 を共通の GanttExamples にまとめ、uv run pytest tests/unit/presentation tests/unit/domain -k gantt は41 passed、1671 deselected、exit 0。make lint と spec-dock scope check iss-00758 --json は各 exit 0。

### S-02 done 3e9292317
uv run pytest -q tests/integration/test_dashboard_gantt.py は404で1 failed → GET 追加で1 passed。uv run pytest -q tests/unit/application/test_dashboard_gantt.py は取得不能500で1 failed → summary と503を共有し1 passed。-k rejections は余分な階層で view 1回のため1 failed → 受付で404とし1 passed。各 Red exit 1、Green exit 0。T-06〜09、uv run pytest tests/unit/application tests/integration tests/cli_runtime/test_issue529_dashboard_server.py -k dashboard は190 passed、585 deselected、exit 0。make lint と spec-dock scope check iss-00758 --json は各 exit 0。

### S-03 done 18858119c
既存挙動の回帰試験。T-01〜05 共通8例を実 HTTP でも確認。T-10〜12 の負の対照として uv run python 内だけで build_gantt を常に all に固定し pytest.main の -k layout_membership で4件余分と検出、1 failed exit 1。通常の実装で uv run pytest tests/unit/application tests/unit/presentation tests/integration -k 'dashboard or gantt' は914 passed、616 deselected、exit 0。JS が3範囲を全て返す検査を追加後も同数。make lint と spec-dock scope check iss-00758 --json は各 exit 0。製品の追加変更なし。

### B1（iss-00759）への引き渡し
tests/support/dashboard_gantt.py の large_observation() は実データを使わない StructureSnapshot を返す。tests/integration/test_dashboard_gantt.py の server fixture は一時作業場所に隔離し、register で github.com/o/r と別リポジトリを登録、DashboardServer(port=0, probe=Probe(None)) を起動し固定時計 NOW に設定する。同テストの write_snapshot(server.site.state_root, large_observation()) で配置し、paired(server, span) で同版の structure と工程表文書を取得する。実行例は uv run pytest tests/integration/test_dashboard_gantt.py -k 'large_observation or work_band'。終了時は finally で stop。画面担当が同じ観測で試す場合も一時 state_root と人工カタログだけを使う。
- GET /api/v1/r/github.com/o/r/structure と同じ接頭辞の gantt?range=all、now、next を使う。repository と revision が共に一致する文書だけを併用し、Scope は id と number で照合する。external と missing は照合しない。全体通知は structure、範囲内の原因は nodes[].diagnostics。worktree と進捗は structure にあり、Orca は別の購読を使う。
- 3 Initiative × 18 Epic、各根の16 Epic に9 Issue、2 Epic に8 Issue。合計537。宣言は同親 Issue 417、同親 Epic 40、同じ根で別 Epic の Issue 間156、Issue が Epic を待つ3、Epic が Issue を待つ1、別の根の Issue 間9。計626。親から展開した363のうち4組は本人宣言を優先し、継承は359。全体で985本。all、now、next の順に nodes と focus は各537、513、420件、edges は985、931、643本、最大段は40、40、19。親子の完了は parent から復元し、edges に加算しない。
- band_observation() の全体は番号順に1,2,3。Initiative 1 の summary は全子孫の段1〜2。parent をたどって kind=issue の確定段だけを集めた作業の帯は1〜1で、本人の stage が◇3。sibling_observation() の兄弟 Epic 2,4,6 の完了段は3,2,1。6 は子なしで作業の帯がなく◇1だけ。表示順は B1 が決める。focus の direct と indirect は互いに素で、childrenOfPrerequisites は説明の印なので再加算しない。

### S-04 done ab72f9bed638ac8df28870508ea0cee2c4016b94
uv run pytest -q tests/integration/test_dashboard_gantt.py -k large_observation は生成入口なしで1 failed exit 1 → 1 passed exit 0。-k 'large_observation or work_band' は帯の入口なしで1 failed 1 passed exit 1 → 2 passed exit 0。make lint は zip-instead-of-pairwise で exit 2 → pairwise に整理し exit 0。spec-dock scope check iss-00758 --json は exit 0。uv run pytest tests/unit/application tests/unit/presentation tests/integration は1532 passed、exit 0。T-01〜14 必須例の skip なし。契約3点の SHA-256 は実装後も一致し、画面、構造の図、ドメイン計算、静的資産は変更なし。
最終 HEAD の uv run pytest は exit 0。================= 5910 passed, 7 skipped in 3164.40s (0:52:44) =================

## 変更と引き継ぎ
- src/spec_dock/runtime/presentation/dashboard_api.py と src/spec_dock/runtime/application/dashboard_http.py が製品の変更。tests/support/dashboard_gantt.py、tests/unit/presentation/test_dashboard_gantt.py、tests/unit/application/test_dashboard_gantt.py、tests/integration/test_dashboard_gantt.py が試験。
- 基点5878 passed、7 skipped → 最終5910 passed、7 skipped。Python 3.11.10、UV_PYTHON=3.11 UV_PROJECT_ENVIRONMENT=.venv-py311。git diff --check は exit 0。最終 HEAD clean。仕様との差なし。正本の設定案内は [sandbox_workspace_write] の writable_roots = ["/Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical"]。設定変更なし。進捗はこの記録のみ。Phase C と正本への転記は統括側。
