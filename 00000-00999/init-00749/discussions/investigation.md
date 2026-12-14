# Milestone 機能と Roadmap View（Gantt）の事前調査

- 対象：依頼書 `.workbench/coordinate/milestone/request.md`（全23章）の22章の1〜6と8
- 固定点：`/Volumes/990p2t/workspace/company-os/tools/spec-dock`、branch `main`、HEAD `221949d5b00b168365162569442c263085491ec9`、作業ツリーは clean（調査の開始時）
- 調査日：2026-12-15（`gh api` の応答ヘッダーの日時は 2026-12-14T15:09Z）
- 方針：コード・テスト・仕様・GitHub は変えていない。GitHub は読み取りの `gh api` だけを使った（GraphQL の introspection、`rateLimit(dryRun:true)`、条件付き GET）
- 表記：**[事実]** はコード・文書・実測による。**[推測]** は根拠からの推論で、まだ確かめていない。path:line は上の HEAD のもの

---

## 0. 要点（統括向け）

1. **(a) order と実行の制御**：**表示だけに使う（A1）**のを勧める。最初に入れるのは、work start の警告（A2）までにする。readiness を変えると、work start・Dashboard・PR ゲート（epic-00733 の CI）の3か所が同時に変わる（`pr_gate.py:99`）。そのうえ GitHub の Web 画面の見え方ともずれる。
2. **(b) Initiative 単位と Epic 単位の共存**：**owner ごとに別の系列として扱い、系列をまたぐ順序は作らない（B1）**。所属する Issue は owner の子孫に限る。owner の外にある Issue は「系列外」の異常として表示する。割り当ての対象は Issue 種別の Scope だけにし、親（Epic・Initiative）への直接の割り当ては警告にとどめる。
3. **(c) CUE の未詳細化**：**Phase 4 に送る**。CUE の findings はどれもエラーとして扱われるので、「留保が残っている」を CUE の規則にすると、計画中の `scope check` が通らなくなる。完了のときの検査は、GitHub の状態（Milestone があるか、閉じているか）を要するので、Python 側に置くしかない。Phase 1・2 のあいだは、将来の Milestone を GitHub の description に書くだけで足りる。
4. **スナップショットへの載せ方**：既存の GraphQL の全件読み（`FULL_READ_QUERY`）の各 Issue に `milestone { number }` を足しても、コストは増えなかった（dry-run で 4→4）。Milestone の一覧は、別の GraphQL の問い合わせで読む。Issue の所属の変更は、既存の ETag の probe で拾える（実測で、Issue の `updatedAt` が milestoned の時刻と一致した）。一方、Milestone の題名・description の変更は拾えないので、Milestone の一覧にも条件付きの probe を1本足す必要がある。
5. **分け方**：新しい Initiative を1つ作り、その下に Epic を4つ置く。A（Phase 1、Issue 5件）、B（Phase 2、2〜3件）、C（Phase 3）、D（Phase 4）。必須の範囲は A と B。
6. **大きなリスク**：(1) SpecDock は「GitHub の本文に何も置かない」を原則としてきた（epic-00424 design.md:180,250-251）。description の機械メタデータは、その初めての例外になる。(2) 書き込み権限がないと、GitHub は milestone の変更を**黙って捨てる**（公式文書）。(3) スナップショットを版3に上げると、版の違う SpecDock が同じ state root を共有したとき、互いに読めずに取り直しを繰り返す。(4) description の長さの上限、HTML コメントの見え方、題名の一意性は、公式文書に書かれておらず、まだ実測していない（書き込みが要る）。

---

## 1. 現行の実装（依頼書19章）

### 1.1 ScopeKind と ID

- **[事実]** `ScopeKind = Literal["initiative", "epic", "issue"]`（`src/spec_dock/runtime/domain/selectors.py:9`）。種類はラベル `spec-dock:<kind>` から決まり（`domain/canonical_structure.py:19-26,70-75`）、ID は `format_id(prefix, number)` で5桁に0を埋める（`domain/ids.py:59-63`、`canonical_structure.py:78-81`）。
- **[事実]** canonical の ID の正規表現は `^(init|epic|iss)-(?:[0-9]{5}|[1-9][0-9]{5,})$`（`domain/ids.py:13`）。従来の解析（`ids.py:8`）には `adr` も入っている。
- **[事実]** 種類の設計の原則：「本文には何も置かない」「本文は読まない」（`spec-dock/initiatives/00000-00999/epic-00424/design.md:180,187,250-251`）、`IssueFacts` の docstring「SpecDock keeps nothing in the body, so it is never read」（`canonical_structure.py:119-121`）。
- **含意**：`ms-NNNNN` は、Scope の ID とは別の解析器にすべき。`CANONICAL_ID_RE` と `ScopeKind` には入れない。Milestone の番号は Issue の番号とは別の採番なので、`ms-00007` と `iss-00007` が同時にありうる（[事実] REST の応答で `number` は Milestone ごとの連番。例：microsoft/vscode の Milestone 474 と Issue #333778）。

### 1.2 GitHub 構造スナップショット

- **[事実]** モデル：`ScopeNode`（`canonical_structure.py:154-173`）、`StructureSnapshot`（`:243-298`）、版 `SNAPSHOT_VERSION = 2`、読める版は {1,2}（`:28-30`）。JSON のキーは完全に一致しなければ読めない（`_object` は `set(value) == keys` を求める。`:368-370`。ノードのキーは `_NODE_KEYS`、`:341-360`）。
- **[事実]** 組み立て：`build_snapshot`（`:694-738`）と `_finish`（`:757-786`）。構造の異常は `_structure_anomalies`（`:794-878`）で、PARENT_MISSING、PARENT_INVALID、DEPENDENCY_INVALID、DEPENDENCY_CYCLE を出す（`validate_dependency_graph` を使う）。
- **[事実]** 書き込みの反映：`UpsertIssue`、`SetParent`、`AddBlockedBy`、`RemoveBlockedBy`（`:927-952`）、`apply_changes`（`:959`）。取り直しの最中の書き込みは `merge_refresh` が上に重ねる（`:1074-1093`）。
- **[事実]** 保存と鮮度：`SnapshotStore`（`infra/github_snapshot.py:126`）。鮮度は display・decision・cycle の3段で、それぞれの最大の古さは 30分・5分・30分（`:52-61`）。probe は60秒ごと（`:55`）。取り直しは `_probe_and_fetch`（`:488-525`）。失敗したとき、display は古いものを `GITHUB_SNAPSHOT_STALE` の警告付きで返し、cycle は stale で返し、decision は止まる（`_degrade`、`:527-545`）。
- **[事実]** PR の情報は「任意の追加情報」として扱われている。`pull_requests_fetched_at` と `pull_requests_error` を持ち、None は「まだ読んでいない」を意味する（`canonical_structure.py:250-253`）。読むのは定期の同期だけで、2分間隔（`github_snapshot.py:56-57,430-450`）。**Milestone の取得の失敗を「Milestone がない」と取り違えないための型がすでにここにある。**
- **[事実]** Dashboard は `snapshot.json` を自分で読み、「無い」「壊れている」「版が分からない」を区別する（`domain/dashboard_snapshot.py:1-7,102`）。

### 1.3 API クライアント、書き込み後の検証、部分失敗

- **[事実]** `GithubApi.request`（`infra/github_structure.py:158-200`）：`gh api --include` を順番に1本ずつ呼ぶ。書き込みの間は1秒あける（`WRITE_INTERVAL`、`:43,202-207`）。読み取りは5xx とレート制限のとき再試行する（`READ_RETRIES=3`、待つのは60秒まで）。書き込みは再試行しない。応答が取れない書き込みは `GITHUB_EFFECT_UNKNOWN`（uncertain）になる（`:279-288`）。401/403/404 は `GITHUB_ACCESS_DENIED`、400/410/422 は `GITHUB_REQUEST_REJECTED`（`:242-255`）。
- **[事実]** レート制限の扱い：`retry-after` と `x-ratelimit-remaining=0` の両方を見る（`_rate_limit_wait`、`:258-276`）。
- **[事実]** 書き込みの型：`GithubStructureClient._write`（`:717-759`）は、結果が不確かなとき・応答が読めないとき・取り外しが404を返したときに、`confirm()` で読み直し、確かめられなければ `GITHUB_EFFECT_UNKNOWN` を出す。`update_issue` は、送った値（state_reason を含む）が読み直して見えることを確かめる（`:582-616`）。
- **[事実]** コマンドの側：`WriteSession.write`（`application/canonical_writes.py:210-225`）は Effect（succeeded/failed/unknown）を積む。`incomplete`（`:258-283`）は、適用したもの・不明なもの・試さなかったものを `partial`（exit 6）として報告し、**巻き戻さない**。確認の流れは `needs_confirmation` と `confirmed_interactively`（`:357-373`）、計画だけの結果は `planned`（`:382-393`）。
- **[事実]** 典型例は `dependency add/remove`（`application/canonical_dependency_write.py:27-81`）：読み直し（`reread`、`reread_blockers`）→違反の検査→dry-run なら `planned`→書き込み→反映、の順。
- **含意**：Milestone の作成・更新・割り当ては、この型にそのまま乗る。ただし「権限がないと**黙って捨てる**」（2.4）ので、割り当ては**いつも**読み直して確かめる必要がある。`confirm` を例外のときだけでなく、成功の応答のあとにも呼ぶ。

### 1.4 依存（Issue Dependencies）の取得と readiness

- **[事実]** 取得：`FULL_READ_QUERY` の `blockedBy(first:100)`（`infra/github_structure.py:313-331`）。あふれた分は REST で補う（`decode_structure_issue`、`:826-861`）。REST での書き込みは `add_blocked_by` と `remove_blocked_by`（`:643-662`）。
- **[事実]** readiness（`domain/canonical_readiness.py:61-112`）：対象と**祖先の連鎖**（`_chain`、`:119-141`）がどれも open であることを求め、連鎖の各要素が宣言した blocked_by の先が **closed かつ completed** であることを求める（`_prerequisite`、`:144-175`）。Scope でない Issue は open のあいだだけ妨げる。スナップショットにない依存は `DEPENDENCY_NOT_IN_SNAPSHOT` で UNKNOWN になる。状態は READY、BLOCKED、DOING、DONE、UNKNOWN の5つ。
- **[事実]** 依存の継承：`dependency_listing`（`domain/dependency_vnext.py:53-70`）の effective は、自分と祖先が宣言したものを合わせたもの。循環の検査は、effective の辺に親→子の辺を加えて見る（`:73-110`）。
- **[事実]** Dashboard は `_Graph.chain_prerequisites`（`domain/dashboard_model.py:239-244`）で、readiness と同じ連鎖の依存を持っている。一方、`child_stages`（`:421-471`）は別の射影を使う。兄弟の部分木の中の誰かが別の兄弟の部分木を待つなら、兄弟どうしの辺にする。
- **依頼書13.2への答え**：**Issue 自身の blocked_by だけでは足りない（矛盾する）。** [事実] readiness は、祖先の Epic や Initiative が宣言した依存も効かせる（`canonical_readiness.py:87-93`）。また、依存先が Epic なら、その Epic の Issue 自体が completed になるまで待つ。完了には子孫が片付いていることが要る（`application/canonical_work.py:833-849`、`scope_completion_plan.py:35`）。したがって Roadmap の段の計算には次を使う。
  - 前提の集合は `chain_prerequisites(issue)`（readiness と同じ）。
  - 前提が Epic・Initiative のときは、その子孫の Issue 全部を前提として展開する。子孫の Issue がないときは、その Scope を外部の前提として出す。
  - Scope でない Issue とスナップショットにない依存は、外部・不明として出す（どちらも readiness で BLOCKED または UNKNOWN になるもの）。

### 1.5 work start / work finish

- **[事実]** `start_work`（`application/canonical_work.py:253-`）：decision の鮮度で読む→連鎖の blocked_by を読み直す（`:279-282`）→`evaluate_readiness`→準備ができていなければ `ReadinessRefused`（`:285-287`）→in-progress なら警告 `SCOPE_IN_PROGRESS`（`:288-300`）。
- **[事実]** `finish_work`（`:690-786`）：`--yes` が必須。`_finish_rules`（`:833-849`）は、子孫が片付いていること、not-planned なら止めることを求め、`_check_before_finish`（`:788-830`）が `scope check` の結果を見る（open の Scope ではエラーがあれば止める）。そのあと保存を待ち、もう一度読んでから閉じる（`_close_and_release`、`:961-1058`）。
- **[事実]** readiness を使うのは、work start、scope show（`canonical_scope_read.py:159`）、Dashboard（`dashboard_model.py:282-334`）、**PR ゲート（`application/pr_gate.py:99`。epic-00733 の CI）** の4か所。PR ゲートも `FULL_READ_QUERY` で構造を読む（`infra/pr_gate.py:250-262`）。

### 1.6 canonical の保存・同期・検証

- **[事実]** 仕様の本文は `spec-dock/canonical` ブランチのカタログ `spec-dock/.canonical` にあり、`spec-dock/initiatives` はそこへのリンク（`domain/canonical_layout.py:17-24`）。Scope のディレクトリは `<区切り>/<ID>/` で、区切りは番号の千ごと（`:28-33`）。
- **[事実]** それ以外の場所にあるディレクトリは異常になる。カタログの根なら「root」、区切りの中で ID の形でなければ「name」、Scope の中の入れ子なら「nested」（`application/canonical_workspace.py:138-147`、`infra/catalog_tree.py:108`）。
- **[事実]** 定期の同期は、カタログの保存・マージ・push のあと、リポジトリごとに `ensure_fresh(repository, "cycle")` を呼ぶ（`application/canonical_sync.py:936-960`）。
- **含意**：Milestone ごとの仕様をカタログに置くには、カタログの配置規則（`ms-NNNNN/` を許すか、owner の Scope の中に置くか）を変える必要がある。これは Phase 4 の判断にする（3.4）。

### 1.7 CUE（plan.cue の slices とその検証）

- **[事実]** `slices: close({[=~"^(epic|iss)-[0-9]{5,}$"]: #Slice})`、`#Slice` は `covers!`、`text?`、`after?`、`session?`（`src/spec_dock/cue/v1/plan_type.cue:45-54`）。Issue では slices を、Epic・Initiative では steps と tests を禁じる（`:81-87`）。
- **[事実]** 規則（`src/spec_dock/cue/v1/rules.cue`）：slices の covers は「realized」と「verified」の両方に数える（`:26-35`）。`requirement-without-step` はどの級でも出る（`:92-101`）。standard 以上は `requirement-without-test`（`:110-119`）、strict 以上は `failure-without-test` と `orphan-step`（`:122-146`）。
- **[事実]** slices のキーと GitHub の実際の子を突き合わせる検査は、Python にも CUE にもない（`rg -i slice src/spec_dock/runtime` は表示だけ。`presentation/spec_page.py`）。
- **[事実]** 型の互換の約束：v1 は互換に育てるだけ（任意の項目を足すか、制約を緩めるか）。文書を通らなくする変更や findings を変える変更は `cue/v2/` に置く（`cue/v1/base.cue:9-11`）。型は開いていて、利用者は型にない項目を足してよい（`assets/spec_dock/docs/authoring/cue.md`「評価の単位」）。
- **[事実]** findings はどれもエラーとして `scope check` を失敗させる（`application/canonical_scope_check.py:494` の `_finding_errors`）。`work finish` は open の Scope でエラーがあれば止める（`canonical_work.py:788-830`）。
- **[事実]** 確かめた範囲（spec-dock、company-os、orca-web、shipcast、input-devices の各カタログ）では、トップレベルに `deferred:` や `milestones:` を書いた `.cue` は0件だった（`rg -l '^\s*(deferred|milestones)\s*:' <catalog> -g '*.cue'`）。

### 1.8 CLI（登録、JSON envelope、dry-run、確認）

- **[事実]** 末端のコマンドの一覧は `LEAF_PATHS`（`runtime/cli/catalog.py:36-`）、説明は `:115-`、引数は `:197-`、書き込むコマンドの集合は `MUTATING_LEAF_PATHS`（`:418-460`）、ヘルプの構造は `HelpSpec`（`:463-`）。canonical のコマンドの割り当ては `commands/canonical_dispatch.py:86-119`。
- **[事実]** envelope は `OperationResult`（`presentation/envelope.py:63-`）。status は succeeded・unchanged・planned・failed・partial、Effect の status は planned・succeeded・unchanged・failed・not_attempted・unknown（`:18-19`）。partial は exit 6（または7）（`:76-79`）。
- **[事実]** 確認の決まり：GitHub に書くコマンドは「TTY なら計画のあとで聞く。`--yes` で確定する。JSON と非対話のときは `--yes` が要る。dry-run は確認不要」（`catalog.py:939,951,979,989`）。
- **含意**：`milestone list|show|check|create|edit|assign|unassign|close|reopen` は、`dependency` のグループと同じ形で足せる。`reorder` は `edit --order` にまとめると、コマンドの数が減る。

### 1.9 Dashboard（データモデル、構造グラフ、レイアウト、状態管理）

- **[事実]** 構成の原則：「The model decides every state, order, stage and path … This module only places, routes and draws」（`assets/dashboard/views/graph.js:5-6`）。状態・順序・段は Python の `dashboard_model` が決め、JS は置くだけ。
- **[事実]** モデル：`build_model`（`domain/dashboard_model.py:282-334`）。状態は readiness から done・doing・blocked・ready・unknown を作る（`:39-48`）。API の文書は `structure_document`（`presentation/dashboard_api.py:254-319`、`API_SCHEMA = "specdock.dashboard/v1"`、`:41`）、Scope ごとの項目は `scope_item`（`:190-237`）、段の事実は `layout_facts`（`:145-165`）。
- **[事実]** 画面の差し込み口：`VIEWS = { graph, board, timeline, scope, overview, todos, allgraph }`（`assets/dashboard/views/index.js:26`）。差し込み口の約束（`render(root, ctx)`、`styles`、`dispose`）は `:3-16`。
- **[事実]** 構造グラフのレイアウトは `views/graph/layout.js`（971行）。依存でつながる兄弟を、段（左から右）と行の格子に置く（`:6-9`）。線の経路は `graph/router.js`。強調と淡色化は `is-dim` で行う（`graph.js:662-700`）。設定は localStorage の `specdock.graph.v3`（`graph/prefs.js:9`）。表示の範囲の選択は URL の引数に置く（`app.js` の `replaceParam`、`:57-64`）。大きいデータには仮想の描画がある（`views/allgraph/virtual.js`）。
- **[事実]** 時間の軸の画面（`views/timeline.js`）は、週ごとの作成数と完了数の累積だけ。工程表の画面はない。
- **[事実]** テスト：Python は `tests/{unit,cli_runtime,domain_runtime,presentation_runtime,integration}`。JS は `tests/js/*.mjs`（例：`dashboard_graph_arrange.mjs`）。CI は `make lint` と `uv run pytest`（AGENTS.md）。

---

## 2. GitHub Native Milestone の実際の制約

出典：REST [Milestones](https://docs.github.com/en/rest/issues/milestones)、REST [Issues](https://docs.github.com/en/rest/issues/issues)、[About milestones](https://docs.github.com/en/issues/using-labels-and-milestones-to-track-work/about-milestones)（どれも `https://docs.github.com/api/article/body?pathname=...` で 2026-12-15 に取得）。実測は 2026-12-14T15:09Z〜。

### 2.1 項目

- **[事実] REST**：`number`、`title`、`description`（string|null）、`state`（open|closed）、`open_issues`、`closed_issues`、`created_at`、`updated_at`、`closed_at`、`due_on`、`id`、`node_id`、`creator`、`html_url`（公式文書の応答の型。`GET repos/microsoft/vscode/milestones?state=all&per_page=1` の実測でも同じ）。
- **[事実] GraphQL**（introspection の実測）：`Milestone` の項目は `closed`、`closedAt`、`closedIssueCount`、`openIssueCount`、`progressPercentage`、`createdAt`、`creator`、`description`、`descriptionHTML`、`dueOn`、`id`、`issues(...)`、`pullRequests(...)`、`number`、`state`、`title`、`updatedAt`、`url`、`viewerCanClose`、`viewerCanReopen`。`Repository.milestones(first,after,states,orderBy,query)`、`Repository.milestone(number)`。並べ替えの欄（`MilestoneOrderField`）は `DUE_DATE`、`CREATED_AT`、`UPDATED_AT`、`NUMBER` だけ。
- **[事実] order にあたる欄はない。** REST の一覧の `sort` も `due_on|completeness` だけ（公式文書）。Milestone の中の Issue は Web 画面でドラッグして並べ替えられるが、500件までで（About milestones）、その順を読む API は見つからなかった。
- **[事実] 書き込みは REST だけ**：作成 `POST /repos/{o}/{r}/milestones`（title が必須、state、description、due_on）、更新 `PATCH …/milestones/{number}`、削除 `DELETE …/milestones/{number}`。GraphQL の Mutation に Milestone を作る・変えるものはない（introspection で名前に "ilestone" を含む mutation は0件）。Issue の所属は、REST の `PATCH …/issues/{n}` の `milestone`（番号、または null で外す）か、GraphQL の `updateIssue(milestoneId)`。
- **[事実]** `IssueStateReason` は `COMPLETED`、`NOT_PLANNED`、`DUPLICATE`、`REOPENED`（introspection）。現行の `observe_github_state` は `duplicate` を unknown に写す（`domain/lifecycle.py:69-79`）。

### 2.2 description

- **[事実]** description は任意の文字列で、Markdown として描かれる。GraphQL の `descriptionHTML` で実測すると、`**On Deck**` が `<strong>` になった（vscode #27）。
- **[推測]** HTML コメントは GFM の描画で消えるので、Milestone のページの本文には出ない。**[未確認]** 一覧のページや Issue の横の欄で、description の生の文字が見えるかどうか。
- **[未確認]** 長さの上限は公式文書に書かれていない。保存したときに空白や改行が変わるかも、まだ分からない。
- → 確かめるには、捨ててよいリポジトリで書き込む必要がある（本人に聞く Q6）。

### 2.3 番号の採番

- **[事実]** Milestone の番号は、リポジトリの中の Milestone だけの連番で、Issue の番号とは別。
- **[推測]** 削除した番号は再利用されない。**[未確認]**

### 2.4 Issue と PR の所属

- **[事実]** 1つの Issue・PR が持てる Milestone は1つ（REST の項目 `milestone` は1つの値）。
- **[事実]** 「Only users with push access can set the milestone for issues. Without push access to the repository, milestone changes are **silently dropped**.」（REST Issues の Update an issue。新しい Issue を作るときも同じ）。**→ 2xx が返っても、適用されたとは限らない。**
- **[事実]** PR も Milestone に所属し、件数に入る。vscode の Milestone 474 の実測：`openIssueCount=13`、`closedIssueCount=75`、`issues.totalCount=79`、`pullRequests.totalCount=9`。79+9=88=13+75 なので、**Open/Closed の件数には PR が入っている。**
- **[事実]** `progressPercentage = closed/(open+closed)`。実測で 75/88=85.227% となり、一致した。
- **[推測]** not_planned と duplicate で閉じた Issue も closed として数えられ、進捗率に入る（closed の件数は状態の理由で分かれていないため）。

### 2.5 変更の検出（probe）

- **[事実] Issue の所属の変更は、Issue の `updatedAt` を進める。** vscode の Milestone 474 の Issue のうち、最後の出来事が `MilestonedEvent` だった9件では、どれも `updatedAt` が milestoned の時刻と秒まで一致した（例：#180106 `updated=2026-12-14T14:58:25Z milestoned=2026-12-14T14:58:25Z`）。→ 既存の、種類のラベルごとの ETag の probe（`github_structure.py:517-531`、`sort=updated`）で拾える。
- **[事実]** その時刻（14:58:25）は、Milestone 474 と 8 の両方の `updatedAt` と一致した。
- **[推測]** 所属を移すと、移る前と後の両方の Milestone の `updatedAt` が進む。
- **[推測]** Milestone の題名・description・期限・状態の変更は、Issue の `updatedAt` を進めない。→ **既存の probe では拾えない。**
- **[事実]** Milestone の一覧への条件付き GET は 304 を返す（`gh api -i -H "If-None-Match: <etag>" 'repos/chemitaro/spec-dock/milestones?state=all&per_page=100'` → `HTTP/2.0 304 Not Modified`）。既存のコードは、304 が主のレート制限を使わない前提でいる（`github_structure.py:518`）。

### 2.6 ページネーション、権限、レート制限

- **[事実]** REST の一覧は `per_page` が最大100で、`page` で繰る。GraphQL は `first:100` と `pageInfo`。
- **[事実]** 一覧の読み取りに要る権限は、応答ヘッダーで `X-Accepted-Github-Permissions: issues=read; pull_requests=read`。REST の core の上限は 5000/h（`X-Ratelimit-Limit: 5000`）。
- **[事実]** chemitaro/spec-dock には今、Milestone が0件ある（`gh api 'repos/chemitaro/spec-dock/milestones?state=all&per_page=100' --jq length` → 0）。Scope の Issue は417件（GraphQL の totalCount）。

### 2.7 既存のスナップショットの取得への載せ方（実測）

- **[事実]** `rateLimit(dryRun:true)` で比べた。今の形の1ページ（`issues(first:100, labels:[3つの種類])` と labels・assignees・subIssues・blockedBy）は cost=4。各 Issue に `milestone{number title}` を足し、さらに `milestones(first:100){nodes{number description}}` を同じ問い合わせに足しても、**cost=4 のまま**だった。
- **勧める形**：
  1. `FULL_READ_QUERY` の各ノードに `milestone { number }` を足す。所属の正本は Issue の milestone の属性だけにする。
  2. Milestone の一覧は、別の `MILESTONES_QUERY` で読む（`milestones(first:100, after:$after, states:[OPEN,CLOSED], orderBy:{field:NUMBER, direction:ASC})`、`number title description state dueOn closedAt createdAt updatedAt url openIssueCount closedIssueCount`）。issues のページ送りと混ぜると、カーソルの扱いが複雑になるので分ける。
  3. probe に、Milestone の一覧の条件付き GET を1本足す。REST の一覧は updated で並べられないので、`per_page=1` ではなく1ページ全体の ETag を使う。
  4. 取得の状態は、PR と同じ形で持つ（`milestones_fetched_at` と `milestones_error`）。読めなかったときに「Milestone が0件」と区別できるようにする。所属（Issue の側）は全件読みと一緒に取れるので、いつも構造と揃っている。
  5. REST の `get_issue` の応答（`_facts_from_rest`、`github_structure.py:805`）から milestone を読み、`IssueFacts` と `ScopeNode` に持たせる。**これを忘れると、題名の変更などの書き込みを反映したときに、所属が消える。**
  6. スナップショットを版3にする。`_NODE_KEYS` は厳密に照合されるので、版を上げずに足すことはできない。

---

## 3. 依頼書と現行の設計の差分・衝突

### 3.1 (a) Milestone の order を、実行の開始の制御に使うか

| 案 | 内容 | 利点 | 欠点 | 既存への影響 |
|---|---|---|---|---|
| **A1 表示だけ** | order は Roadmap の配置と矛盾の警告（M1 の Issue が M2 の Issue を待つなど）にだけ使う。readiness と work start は変えない | 依頼書の「表示の順と実行の禁止を混同しない」にそのまま合う。Milestone を使わないリポジトリに影響しない。Milestone が読めなくても、作業は止まらない | M2 の Issue を、M1 が終わる前に始められる。直列は、見せるだけになる | なし |
| **A2 警告** | A1 に加え、`work start` と `scope show` と Dashboard の理由の欄に、「同じ系列の前の Milestone がまだ open」という警告（例 `MILESTONE_PREDECESSOR_OPEN`）を出す。状態は ready のまま | CLI でも気づける。止めない | work start が Milestone の情報も読む。警告が多すぎると無視されやすい | work start に読み取りが1つ増える（decision の鮮度で、Milestone の状態を含めて読む） |
| A3 強制 | readiness が、同じ系列で order の前にある open の Milestone の Issue を、暗黙の前提として扱う。BLOCKED にし、work start は止まる | 直列を機械的に守れる | readiness の意味（`canonical_readiness.py:1-7`「The rules are today's」）を変える。Dashboard の状態、`scope show`、**PR ゲートの CI（`pr_gate.py:99`）**が同時に変わる。GitHub の Web 画面の依存の表示とずれる。Milestone が読めないと、所属のある Issue が全部 UNKNOWN になり、作業が止まる。強制を外す手段も要る | 大きい。PR ゲートの CI の結果まで変わる |
| A4 系列ごとに選ぶ | description のメタデータに `gate: true` があるときだけ A3 にする | 必要なところだけ強制できる | メタデータと規則が増える。A3 の欠点も残る | 中 |

**推奨：A1 を Phase 1・2 に入れ、A2 は Phase 1 の CLI の Issue で入れるか、Phase 4 に送る。A3・A4 は Phase 4 で、要るかどうかを判断する。**

理由：
- 依頼書の4.2は、強制しないことを許している。
- 現行の readiness は GitHub の依存だけから決まり、Dashboard と PR ゲートと work start が同じ規則を使っている。ここに GitHub にない制約を入れると、「GitHub が唯一の正本」の見え方が崩れる。
- 直列を本当に強制したいところでは、Milestone の境目の Issue に、実際の GitHub Issue Dependency を1本張れば、今の readiness のまま守れる（依頼書12.4は、全部の Issue に張る必要はないと言うだけで、張ることは禁じていない）。

### 3.2 (b) Initiative 単位と Epic 単位の Milestone の共存

前提の事実：所属は1つだけ（2.4）。所有の情報は description のメタデータにしかない（依頼書7.2）。

| 案 | 内容 | 利点 | 欠点 |
|---|---|---|---|
| **B1 owner ごとの別系列** | owner（init か epic）ごとに1つの系列を作る。系列をまたぐ順序・依存は作らない。所属する Issue は owner の**子孫**に限り、外れたら異常 `MILESTONE_MEMBER_OUTSIDE_OWNER` にする。Roadmap は系列を1つ選んで描き、ほかの系列の Issue と未割当の Issue は「系列外」のまとまりと外部の前提として出す | 依頼書8.1の「どちらも使え、系列を区別する」「暗黙の順序を作らない」にそのまま合う。検査は単純 | Initiative の系列を見ているとき、Epic の系列に入った Issue は Initiative の段のどこにも置かれない（系列外として出る） |
| B2 部分木ごとに1つ | 同じ部分木の中では、Initiative と Epic のどちらか一方しか系列を持てない（両方あれば異常） | どの Issue にも、効く系列がちょうど1つに決まる。Roadmap が単純になる | 依頼書の「どちらも使える」を、同じ部分木では許さないことになる。後から Epic の系列を足すと、Initiative の系列が異常になる |
| B3 入れ子 | Epic の系列が、Initiative の Milestone の中に入る（例 `within: ms-00007`） | 上の段への集計ができる | 依頼書が初めは要らないとした入れ子にあたる。複雑 |
| B4 段階を分ける | Phase 1 は Initiative の owner だけ、Epic の owner は後で | 最初の範囲が小さい | 依頼書7.1の例の半分が使えない |

**推奨：B1。** 合わせて次を決める。
- 割り当ての対象は、**Issue 種別の Scope だけ**にする。`milestone assign` は、epic と init を拒む。GitHub の Web 画面で親の Issue に付いたものは、警告 `MILESTONE_ON_PARENT` にし、Spec-Dock の進捗には数えない。こうすると、依頼書8章・16章の二重計上が起きない。
- Initiative の owner の Milestone に所属できるのは、その Initiative の子孫の Issue だけにする（依頼書は Epic についてだけ書いているが、Initiative も同じにすると規則が1つで済む）。
- Spec-Dock の管理外の Milestone（メタデータのないもの）は、読むだけで変えない。そこに所属する Issue は「管理外の Milestone」と表示し、系列には入れない。

### 3.3 (c) CUE での未詳細化の計画と slices

前提の事実（1.7）：findings はどれもエラーになる。slices のキーを GitHub と突き合わせる検査はない。v1 は互換に育てる約束がある。CUE は GitHub の状態を知らない。

| 案 | 内容 | 利点 | 欠点 |
|---|---|---|---|
| C1 何もしない（Phase 1・2） | 将来の Milestone の範囲は GitHub の description に書く。plan.cue の slices は、今ある子だけを書く | CUE の変更がいらない | 詳細化していない要件は `requirement-without-step` のエラーになる。要件を書かないでおくか、別に回避するしかない |
| C2 仮の子 | 将来の段の要件を、仮の Epic（Issue を1つ作り、将来の Milestone に割り当てる）の slices に `covers` で任せる | 今の型と規則のままで、追跡もできる。完了の検査（子孫が片付いていること）もそのまま効く | 依頼書が避けたい「先に Issue を作る」を、段ごとに1つだけ行うことになる |
| C3 `deferred`（Milestone のキー） | `deferred: {"ms-00002": {covers: [...], text?}}` を v1 の任意の項目として足し、realized と verified に数える | 依頼書の案どおり。要件ごとに、どの段で扱うかが分かる | 「残っていないこと」は CUE の findings にできない（計画中にエラーになるため）。完了の検査を Python の `work finish`（と `scope check` の警告の段）に足す必要がある。Milestone があるか、閉じているかは GitHub を要するので、CUE では検査できない。v1 の約束の範囲（任意の項目と、緩める方向の規則）に入るかを確かめる必要がある |
| C4 `deferred`（要件のキー） | `deferred: {"R-02": {milestone: "ms-00002", text?}}` | 要件ごとの1か所で、二重の割り当てを防げる | C3 と同じ。slices と形がそろわない |

**推奨：C1 または C2 で Phase 1・2 を進め、C3 は Phase 4 の別の Epic にする。**

理由：
- C3 を正しく作るには、CUE の型・規則（`rules.cue:26-35,92-119`）、`scope check` の警告の段（今は findings がどれもエラー）、`work finish` の完了の検査（`canonical_work.py:788-830`）、Milestone の存在の照合（スナップショット）を、一緒に変える必要がある。これは Phase 1 の基盤ができた後でないと書けない。
- 依頼書10.2の末尾も、「影響が大きいなら、CUE の拡張は別の実装単位に分ける」と言っている。

### 3.4 そのほかの衝突

1. **本文に機械の情報を置く**：description の HTML コメントのメタデータは、「本文には何も置かない」（epic-00424 design.md:180,250-251）の初めての例外になる。ほかの置き場は見つからなかった。Milestone にはラベルの欄がない（`labels_url` は旧い名残）。order にあたる欄もない（2.1）。題名に埋め込む案は、依頼書が退けている。canonical に置く案は、「構造の正本は GitHub」（依頼書4.3）に反する。**推奨**：例外を明示して採る（本人に聞く Q1）。形は次のとおりにする。
   - 先頭に `<!-- spec-dock:milestone v1` で始まるコメントを1つだけ置く。
   - 中身は `owner:`・`order:` の2つのキーを `キー: 値` の行で書く。
   - 依存を増やさないため、YAML の解析器は使わない。今の依存は tomli だけ（`pyproject.toml`）。
   - 書き換えるときは、コメント以外の文字をそのまま残す。
2. **ID の形 `ms-<番号>`**：`format_id("ms", n)` で5桁に0を埋めると、現行の ID の作り方とそろう。入力は `ms-7` も受け付ける。`parse_scope_id`・`CANONICAL_ID_RE`・`ScopeKind` には入れない。Scope の選択子として渡されたら、`not a Scope ID` で止める。ブランチやディレクトリは持たない。
3. **ScopeKind に入れない**：依頼書5章のとおり。スナップショットの中では `milestones: {number: Milestone}` という別の表にする。
4. **Dashboard の構成**：新しい画面 `views/roadmap.js` を差し込み口（`views/index.js:26`）に足す。段・配置・矛盾は Python のドメイン（新しい `domain/roadmap.py`）で計算して、API の文書に載せる（`graph.js:5-6` の原則）。API は `specdock.dashboard/v1` に項目を足すだけにする。同じサーバーが配る画面だけが読むので、互換は保てる（[推測]）。
5. **canonical に Milestone ごとの仕様を置くか**：今のカタログは、`<区切り>/<ID>/` 以外の場所を異常にする（1.6）。置くなら、(i) `ms-NNNNN/` を Scope と並べる（配置の規則・同期・`scope check` の対象を変える）か、(ii) owner の Scope の中に `milestones/ms-NNNNN.md` を置く（入れ子の異常の規則を変える）か、(iii) owner の Scope の `artifacts/` に置く（今の規則のままで置ける）。**推奨：Phase 4 で必要が分かるまで作らない。要るなら (iii) から始める。**
6. **進捗の定義**：GitHub の進捗率は PR と not_planned を含む（2.4）。Spec-Dock の進捗は、所属する Issue 種別の Scope について、completed・not_planned（と duplicate）・open を分けて数える。GitHub の値は「GitHub の進捗率」として別に出す。
7. **Milestone を閉じる**：自動では閉じない。`milestone close --yes` は、所属が全部片付いていることを見る（not_planned が混じれば警告）。達成条件（description の完了条件）は人が判断する。`scope close` と同じ確認の型を使う。
8. **description の上書きの競合**：PATCH は description 全体を置き換える。Web 画面での編集と、読む→書くのあいだで重なると、どちらかの変更が消える。条件付きの更新（If-Match）があるかは未確認。**対策**：書く直前に読み直し、書いた後にもう一度読んで確かめる。order の振り直しは、1件ずつ PATCH し、結果を Effect で報告する（原子的でないことを前提にする。依頼書17章）。

---

## 4. 分け方の案

### 4.1 構成

新しい **Initiative「Milestone による段階的な計画と工程表」** を置く。理由：今ある Initiative（init-00079 保守、init-00423 カタログ、init-00468 設計の保守、init-00713 Experiment、init-00732 GitHub で守る流れ）は、どれも目的が違う。

| Epic | Phase | 範囲 | 必須 |
|---|---|---|---|
| **E-A Milestone の基盤** | 1 | 取得、ID、メタデータ、系列の検査、スナップショットへの統合、CLI | 必須 |
| **E-B Roadmap View** | 2 | 段の計算（ドメインと API）、工程表の画面 | 必須 |
| E-C 構造グラフへの重ね表示 | 3 | ラベル、凡例、選択の強調、親への集計、画面どうしの連携 | 別の Epic |
| E-D 段階的な詳細化 | 4 | CUE の `deferred`、完了の検査、Milestone ごとの仕様、（必要なら）開始の制御 | 別の Epic。判断を先に要する |

### 4.2 Issue（E-A・E-B）と依存の順

| Issue | 題名の案 | 範囲 | 前提 | assurance の目安 |
|---|---|---|---|---|
| A1 | GitHub Milestone の実測と、メタデータの形の確定 | 捨ててよいリポジトリで、description の長さ・HTML コメントの見え方・保存で文字が変わるか・題名の一意性・番号の再利用・push 権限のないときの捨て方を実測し、形を決める（コードは書かない） | 本人の許可（Q6） | light |
| A2 | Milestone のドメインモデルと系列の検査 | `ms-` の解析と表記、メタデータの解析と生成、系列の異常（order の重複・欠け・型、owner の欠け・不在・種類違い、版の未対応、壊れ、管理外、owner の外の所属、親への割り当て）。純粋な関数とその単体テスト | A1 | standard |
| A3 | 構造スナップショットへの Milestone の統合 | `FULL_READ_QUERY` の `milestone{number}`、`IssueFacts` と `ScopeNode`、`MILESTONES_QUERY` とページ送り、Milestone の probe、版3、取得の状態、書き込みの反映、Dashboard の版3の読み取り | A2 | **strict**（work start・PR ゲート・Dashboard の土台） |
| A4 | Milestone を読む CLI | `milestone list/show/check`、`scope show/list` に所属を出す、ヘルプの一覧 | A3 | standard |
| A5 | Milestone を書く CLI | `milestone create/edit(--order,--title,--due)/assign/unassign/close/reopen`、`scope create --milestone`。dry-run、`--yes`、書いた後の確かめ（黙って捨てられた場合を含む）、partial | A3（A4 と並行してよい） | **strict**（GitHub に書く） |
| B1 | Roadmap の段の計算 | 系列の選択、`chain_prerequisites` に基づく前提の集合、Epic・Initiative の前提を子孫の Issue に展開、Milestone の中の段、order による Milestone のずらし（`global = offset + level`）、未詳細の Milestone の仮の枠、矛盾・循環・不明・外部、同じ段の中の安定な順（例：Issue の番号の昇順）、API への載せ方 | A3 | standard（strict も考える。表示が正しくないと計画を誤らせる） |
| B2 | Roadmap の画面 | `views/roadmap.js`。左の一覧、バー、Milestone の帯と達成点、矢印、たたむ・広げる、仮の枠と「幅に意味はない」の表示、絞り込み、見出しと列の固定、GitHub への導線、JS のテスト | B1 | standard |
| （B3） | 大きい計画での操作 | 仮想の描画、依存の線の切り替え | B2 | B2 に含めてもよい |

依存の順：`A1 → A2 → A3 → {A4, A5, B1}`、`B1 → B2 (→ B3)`。A4・A5 と B1 は並行できる。
E-C の前提は A3（画面どうしの連携には B2 も要る）。E-D の前提は A5（完了の検査に GitHub の状態が要る）と、本人の判断（Q3・Q4）。

---

## 5. 再利用、影響範囲、互換性、運用のリスク

### 5.1 再利用するもの

- `GithubApi` と `GithubStructureClient._write`：再試行、レート制限、不確かな結果の読み直し。
- `WriteSession` の `write`・`incomplete`・`planned`・確認の流れ。
- `SnapshotStore` と鮮度の段、PR の情報の取得の状態の型。
- `_Graph.chain_prerequisites`・`descendants`、`dashboard_model` の Tarjan（`_cyclic`）、`evaluate_all`（Issue の状態の表示）。
- Dashboard の差し込み口、`is-dim` の強調、`virtual.js`。

### 5.2 影響を受けるもの

- `infra/github_structure.py`（問い合わせ、REST の読み取り）
- `domain/canonical_structure.py`（ノード、版、反映）
- `infra/github_snapshot.py`（probe）
- `domain/dashboard_snapshot.py`
- `infra/pr_gate.py`（同じ問い合わせを使うので、版3のノードを受ける）
- `cli/catalog.py`、`commands/canonical_dispatch.py`
- `presentation/dashboard_api.py`、Dashboard の画面の資産

### 5.3 互換性（Milestone を使わないプロジェクト）

- [推測] 全件読みの結果は `milestone: null` が増えるだけで、readiness・work start・finish・CUE の検査は変わらない（A1 を採るとき）。Milestone が0件なら、Roadmap は空の状態を出し、構造グラフは変わらない。
- 確かめ方：既存のテストに加えて、「Milestone の項目が空でも、Scope の結果が版2と同じになる」ことを比べるテストを A3 に入れる。

### 5.4 運用のリスク

1. **版3のスナップショットと、版の混在。** 古い SpecDock は版3を「版が分からない」として取り直し、版2で書き戻す（`canonical_structure.py:407-410`、`SnapshotFormatError` の扱い）。定期の同期・Dashboard のサービス・CLI の版がそろっていないと、互いに取り直しを繰り返す。PR の項目を足した版2（iss-00537）と同じ型の問題である。対策：リリースの記録に、そろえて更新することを書く。
2. **黙って捨てられる所属の変更**（2.4）。いつも読み直して確かめないと、成功と誤って報告する。
3. **description の上書きの競合**（3.4-8）。
4. **未確認の GitHub の仕様**（description の長さ、HTML コメントの見え方、題名の一意性、番号の再利用）。A1 で実測するまで、形を確定しない。
5. **Milestone の probe のコスト。** 一覧の ETag は所属の件数が変わるたびに変わる（[推測] 2.5）ので、取り直しが増える。304 なら主のレート制限を使わない。200 のときは GraphQL で数点を使う。
6. **リリースの時期。** 運用の記憶（memory `experiment-release-gate`）に、「iss-00747 をマージするまで、実験機能の版をリリース・導入しない」とある。Milestone の機能のリリースも、この順番の影響を受ける可能性がある（記憶によるもので、現状は未確認）。

---

## 本人に確かめたいこと

各問いに、選択肢と推奨を付ける。

**Q1. Milestone の description に、SpecDock の機械の情報（owner・order）を置いてよいか。**
これまでの「GitHub の本文には何も置かない」の初めての例外になる。
- (1) **置く**。HTML コメント1つに限り、ほかの文字はそのまま残す。**推奨**：ほかに置き場がない（3.4-1）。
- (2) 題名に埋め込む（例：`[init-00100/20] 共通基盤`）。
- (3) owner と order は canonical（owner の plan.cue）に置く。構造の正本が GitHub だけでなくなる。

**Q2. Milestone の order で、作業の開始を止めるか。**
- (1) **止めない**。Roadmap に見せ、順序と矛盾する依存を警告するだけ。**推奨**（3.1 A1）。
- (2) 止めないが、`work start` で警告を出す（A2）。
- (3) 止める（readiness に入れる）。PR ゲートの CI の結果も変わる。

**Q3. Initiative 単位と Epic 単位の Milestone をどう共存させるか。**
- (1) **owner ごとの別系列**。所属は owner の子孫の Issue だけ。親への直接の割り当ては警告にし、進捗に数えない。**推奨**（3.2 B1）。
- (2) 同じ部分木では、どちらか一方だけ（B2）。
- (3) 最初は Initiative 単位だけ（B4）。

**Q4. 未詳細化の計画を CUE で表す機能（`deferred`）を、今回の必須の範囲（Phase 1・2）に入れるか。**
- (1) **入れない**。Phase 4 の別の Epic にし、それまでは description と、必要なら段ごとに1つの仮の Epic で表す。**推奨**（3.3）。
- (2) Phase 1 に入れる。CUE の規則、完了の検査、`scope check` の警告の段を、一緒に変える。

**Q5. Milestone ごとの仕様書（canonical）を作るか。**
- (1) **今回は作らない**。要るとき、まず owner の Scope の `artifacts/` に置く。**推奨**（3.4-5）。
- (2) `ms-NNNNN/` の Scope と並ぶディレクトリを作る。カタログの配置の規則と同期を変える。

**Q6. GitHub の仕様を実測するため、捨ててよいリポジトリ（例：本人のアカウントの非公開の試験用リポジトリ）で、Milestone の作成・更新・削除と、Issue の割り当てをしてよいか。**
外部の状態の変更にあたる。
- (1) **してよい**。試験用のリポジトリを指定してもらい、終わったら消す。**推奨**：description の長さの上限、HTML コメントの見え方、題名の一意性、黙って捨てられる場合は、書かないと確かめられない。
- (2) しない。公式文書と公開リポジトリの読み取りだけで決め、未確認のまま、実装の中で守りに作る。

**Q7. 進め方：新しい Initiative を作り、E-A と E-B を必須にし、E-C と E-D は判断の後に別に起こす、という分け方でよいか。**
- (1) **よい**。**推奨**（4章）。
- (2) 既存の Initiative の下に置く（どれかを指定してもらう）。
