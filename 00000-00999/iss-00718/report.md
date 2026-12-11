---
種別: レポート（Issue）
ID: "iss-00718"
関連GitHub: ["#718"]
最終更新: "2026-12-12"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

- 作成: 2026-12-12（JST）、Claude Code（Opus 5.5、high）。Orcaのworker（`--worktree` の隔離sessionではない）。worktree `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00718-isolation`（branch `chemitaro/iss-00718-isolation`）
- 基準: `chemitaro/spec-dock` `a7d90989ad22ea9e81fbe541eedc2b3029fc827f`（0.9.14）。導入済みの外部CLIも `spec-dock 0.9.14`
- 証拠: [artifacts/20261211t164250z--evidence-iss-00718.md](artifacts/20261211t164250z--evidence-iss-00718.md)（環境の作り方、台本、全ログ）
- 表記: **[source]** はこのworktreeのソースから作ったvenvのCLI、**[installed]** は `~/.local/bin/spec-dock`。**実測**と**推定（設定・コードの読み取り）**を分ける

## Outcome

### 結論

1. **sidecar（§5.1の(a)）は、仕様の内容の隔離として成り立つ。** 2つの実験のsidecarで、一方の変更は正本の作業ツリー・正本のremote・もう一方のどれにも届かなかった（実測）。定期同期は登録簿にあるカタログだけを扱い、state rootの中で消すのは `catalogs/<鍵>` だけなので、`experiments/` に置いたsidecarに触れない（コード）。sidecarのリンクを持つ実験があっても、ほかのworktreeの `work start` と `workspace sync` は止まらなかった（実測）。
2. **漏れは「実験の中で実行するSpecDockのコマンド」と「正本への直接の書込・GitHubへの直接の操作」から起きる。** CLIの中では、`canonical link` と `work start` が実験のリンクを黙って正本へ張り直し、`link=False` の書込のコマンドがリンクの異常を無視してGitHubの状態を変える（どちらも実測。ソースと導入済みで同じ）。
3. **審議§2の3の記述は、この版では一部が違う。** `canonical link` が張り直すのは「同じcloneの全worktree」ではなく、**mainと実行したcheckoutの2つだけ**である（`domain/canonical_layout.py` 59〜60行の `CatalogLayout.checkouts`、`application/canonical_catalog.py` 122行）。mainや別のworktreeで実行しても、`worktree create` で新しいworktreeを作っても、実験のリンクは変わらなかった（実測）。危ないのは実験の中で実行したときで、そこで `canonical status`・`active show`・`work finish` が「`spec-dock canonical link` を実行せよ」と案内し、`AGENTS.md`・spec-dock skillの「リンクの異常を示されたら `canonical link` を実行する」がそれを後押しする。
4. **ハーネスで正本への直接の書込を止められるのは、今の設定ではCodexだけ（実測は組み込みのprofile、sessionの範囲は推定）。** Claude Codeはsandboxがなく、全カタログがglobalの `additionalDirectories` にあるので止められない（実測）。Antigravityは設定から止められないと推定する。
5. **したがって、安全な方式は条件付きで成り立つ。** 実験workerを「Codexのseatbelt（`workspace-write`）の中、cwdは実験のworktree」に限り、禁止する操作を依頼書に書き、統括が前後で正本とGitHubの状態を確かめる手運用なら、`iss-00719` を始めてよい。**Claude Codeの実験workerは、本稼働では成り立たない**（決定の3により、使い捨ての環境か統括の手運用に限る）。Antigravityは実測していないので、本稼働の実験workerに使わない。

### 判定の表（実験の中からの操作）

実験のworktree `exp-a` の `spec-dock/initiatives` はsidecarを指す（`wrong_link`）。GitHubは `FakeGithub` の代役。

| 操作 | 観測（実測） | CLI | 分類 |
|---|---|---|---|
| `canonical link`（実験の中） | [source][installed] `succeeded`。リンクを正本へ黙って張り直す（警告なし）。`--dry-run` は `canonical.link planned` を示す | `link_checkout` → `_local_steps`（`canonical_link.py` 541〜547行） | **CLIで防げる（小さな修正）**：実験の印を見て張り直さない（`iss-00715`） |
| `canonical link`（mainか別のworktreeで）・`worktree create` | 実験のリンクは変わらない | `CatalogLayout.checkouts` | 問題なし |
| `work start`（実験の中） | [source] `succeeded`。GitHubにラベル `spec-dock:in-progress` と担当者、選択の記録、`spec-dock/active` に加え、**後追いのリンクで実験を正本へ張り直す** | `open_write_session(link=False)`（`canonical_work.py` 270行）、`link_after_command`（同601行） | **CLIで防げる（小さな修正）**：実験の印で拒む |
| `work finish`（実験の中） | [source][installed] `CANONICAL_NOT_LINKED`（exit 3）で止まる。ただし案内は `spec-dock canonical link` | `open_write_session(link=True)` | **今CLIで防げている**。案内を直す必要あり（案内どおりにすると張り直す） |
| `scope close`（実験の中、別のScope） | [source] `succeeded`、代役のGitHubで `#3` がclosed | `open_write_session(link=False)`（`canonical_writes.py` 320〜327行が `require_linked` の失敗を握りつぶす） | **CLIで防げる（小さな修正）**。ただしCLIを通らない `gh issue close` は**ハーネスの権限でしか防げない** |
| `scope reopen`・`scope edit`・`dependency add`（実験の中） | [installed] すべて `succeeded`、代役のGitHubが変わった | 同じ入口（`canonical_scope_change.py` 65・107・171行、`canonical_dependency_write.py` 30行） | 同上 |
| `scope create`（実験の中） | 実行していない。`link=True`（`canonical_scope_create.py` 111行）なので `CANONICAL_NOT_LINKED` で止まる（コード） | | 今CLIで防げている（推定） |
| `active show`・`scope show`（実験の中） | [source] `CANONICAL_NOT_LINKED`、案内は `canonical link` | `require_linked`（`canonical_catalog.py` 364行） | 読み取りは止まる。案内を直す（CLI） |
| 正本の絶対パスへの直接の書込（シェル） | 成功し、後の `canonical sync` で保存・pushされた（remoteに `direct-write-from-exp-a`） | SpecDockを通らない | **ハーネスの権限でしか防げない**。Claude Codeでは今は**防げない**（下の表） |
| リンクの手での付け替え（`rm`・`ln -s`） | 試していないが、普通のファイル操作 | SpecDockを通らない | **防げない**（CLI）。ハーネスでもcwdの中なので防げない。統括の事後の確かめで見つける |
| 実験のworktreeを実ディレクトリにする（(c)の案） | `canonical link`（実験の中）は `CANONICAL_LINK_OCCUPIED` で止まる。mainからは影響なし。`scope close --dry-run` は `planned`（止まらない）。**`git status` に `?? spec-dock/initiatives/` が出て、コードのbranchにcommitされうる** | `EXCLUDE_LINES` は実ディレクトリを無視しない設計 | 実ディレクトリは手運用でも使わない |

### ハーネスの実効の書込権限

| ハーネス | 方法 | 結果 |
|---|---|---|
| Claude Code（このsession。Orcaのworker、`--worktree` ではない） | **実測**：Bashと書込の道具で、本物のカタログの `iss-00718/.workbench/`（カタログの `.gitignore` で保存されない）に小さなファイルを置き、すぐ消した | どちらも書けた。Bashは作業ディレクトリの外（`$TMPDIR`）にも書けた。設定（読み取り）：`~/.claude/settings.json` に `sandbox` がなく、11のカタログがglobalの `permissions.additionalDirectories` にあり、書込を拒む `deny` はない。PreToolUseのhookはOrcaの起動・モデル・Telegramの検査だけ。**正本への直接の書込を止める仕組みがない** |
| Claude Code の `--worktree` 隔離session | 測っていない（別のsessionの起動が要り、依頼の禁止に当たる） | 不明。`AGENTS.md` の「仕様を読むだけにする」は指示で、強制ではない |
| Codex 0.174.0 | **実測**：`env -i HOME PATH codex sandbox -P :workspace -C <exp-a> -- sh -c 'touch …'`（エージェントは起動しない） | cwd（実験のworktree）だけ書けた。一時のカタログ、本物のspec-dockのカタログ、別のworktree（`/Volumes/990p2t/workspace/worktrees/...`）、`~/.local/state` はすべて `Operation not permitted`。**実験のリンクを通したsidecar（state rootの下）への書込も拒まれた**。`-c sandbox_workspace_write.writable_roots=[…]` は `:workspace` のprofileには効かなかった |
| Codex のエージェントのsession | **推定**（`~/.codex/config.toml` の読み取り） | `sandbox_mode = "workspace-write"`、`approval_policy = "on-request"`、`writable_roots` に `/private/tmp`、`/Volumes/990p2t/workspace/worktrees`（**全worktree**）、ほかのrepositoryの6つのカタログ。spec-dockとinput-devicesのカタログは入っていない。`network_access = true`。よって、spec-dockのカタログへの直接の書込は拒まれるが、`/Volumes/990p2t/workspace/worktrees` の下のほかのworktreeには書ける。GitHubへの直接の操作はネットワークと `gh` の資格情報しだいで、止める設定はない |
| Antigravity | **推定**（`~/.gemini/antigravity-cli/settings.json` の読み取りだけ） | `allowNonWorkspaceAccess: true`、`trustedWorkspaces` に `/Volumes/990p2t/workspace` 全体、`permissions.allow` に12のカタログの `write_file`（spec-dockは古いパス `/Volumes/990p2t/workspace/tools/spec-dock/...`）、`enableTerminalSandbox: true`・`toolPermission: "proceed-in-sandbox"`、`deny` は `rm -rf` などのコマンドだけ。ファイルの道具で正本に書けると推定する |

Codexで、SpecDockのGitHubへの書込のコマンドがseatbeltの中で通るかは、代役の `gh` がcwdの外の状態ファイルに書けずに失敗したため、決められなかった（logs/07の最後）。

### review-runの経路（受け入れ条件6）

- 導入済みの `review-run` は 0.3.0（`~/.local/bin/review-run`）で、**`spec-dock active show --json` での自動の解決はもうない**。上流の `2571b19`（2026-12-08「SpecDockの自動解決を廃止」）で外れ、`--spec-dock-cmd`・`--spec-scope` などは `REMOVED_RUN_OPTIONS`（`cli.py` 17〜23行）にある。2026-12-07の決定の34行の記述は古い。
- 今の経路は、packetの `documents` に書いたパスだけを読む。`review-run pin` と `bind_documents` は実パス（`resolve`）を読み、Gitで追跡されていないファイルは「実パスの絶対パス＋sha256」で固定する（`pin.py`、`spec_loader.py` `bind_documents`）。
- したがって、**どちらを見るかはpacketのパスで決まる**。実験のworktreeから `spec-dock/initiatives/<区切り>/<ID>/` を固定すれば、実パスはsidecarになり**実験の仕様**を見る。`spec-review` skill（25行）は「`spec-dock/.canonical` の下のscopeのディレクトリを `review-run pin --dir` で固定する」と指示するので、それに従うと**正本**を見る。
- `active show` は実験の中では `CANONICAL_NOT_LINKED` で止まる（実測）。`active show` に頼る道具は、実験の中では仕様を解決できず、案内どおり `canonical link` を実行すると正本へ張り直してしまう。

### 手運用（`iss-00719`）の手順の案

1. **統括が**、普通のworktree（またはmain）で、Baseのcatalogのcommitを記録する（`git -C <catalog> rev-parse HEAD`）。
2. **統括が**、`git worktree add` で実験のworktreeを作る（`spec-dock worktree create` は新しいworktreeを正本へリンクするので使わない）。
3. **統括が**、sidecarを作る：`git init`（remoteなし）、`git -C <catalog> archive <Base> <区切り>/<ID> | tar -x -C <sidecar>`、`base <SHA>` をcommit。置き場は実験workerのハーネスが書ける所にする。Codexなら実験のworktreeの中のGitに無視される場所（例 `.workbench/experiment-spec/`）。state rootの下はCodexのseatbeltで書けない（実測）。置き場の確定は `iss-00716`。
4. **統括が**、実験のworktreeの `spec-dock/initiatives` をsidecarへのsymlinkにするか、置かない（置かなければ、実験workerはsidecarのパスを直接使う）。実ディレクトリは置かない。
5. 実験workerはCodexのseatbelt（`workspace-write`、cwdは実験のworktree）で起動し、依頼書に下の禁止する操作と「`CANONICAL_NOT_LINKED` などの案内に従わず、統括に報告する」を書く。
6. **統括が**、実験の後に確かめる：本物のカタログの `git status` と `git log <Base>..` に実験の変更がない、実験のリンクの `readlink` が変わっていない、対象のGitHub Issueのラベル・担当者・状態・依存が変わっていない、sidecarに `git remote` がない。
7. **統括が**、sidecarの `git diff <base commit>` を読み、採るものを普通のworktreeで正本に反映する（三方向の比較は `iss-00717`）。仕様のレビューは、sidecarのファイルを実パス＋sha256でpacketに書く。
8. 片付けは統括が、sidecarと実験のworktreeを消す（`rm` は変数を `${X:?}` で守る）。

### 禁止する操作（実験のworktreeの中）

- SpecDockの書込のコマンド全部：`canonical link`、`work start`、`work finish`、`scope create/edit/close/reopen/move`、`dependency add/remove`、`active set/clear`、`artifact create/import`、`todo` の書込、`installation`・`worktree` の操作。
- 案内に従った `spec-dock canonical link`（`CANONICAL_NOT_LINKED` の `recovery`、`canonical status` の `next_step`、`AGENTS.md`・spec-dock skillの「リンクの異常のとき」の手順）。
- 正本のカタログ（`<main>/spec-dock/.canonical`）への読み書き以外の操作と、そこでの `git` の操作。読むときも、実験の仕様と取り違えない。
- `gh issue`・`gh api` などでのGitHubの直接の操作。
- `spec-dock/initiatives` のリンクの付け替え、sidecarへの `git remote add`・`push`。
- `spec-dock/initiatives` を実ディレクトリにすること（コードのbranchにcommitされうる）。

### 隔離の前提

- 実験workerのハーネスが、正本のカタログに書けない（Codexのseatbeltで、そのカタログが `writable_roots` にない）。
- 実験の中でSpecDockの書込のコマンドを実行しない（今はCLIが止めないので、依頼書と事後の確かめで守る）。
- sidecarは登録簿に入れず、remoteを持たない。
- Baseのcommitを記録し、事後の確かめを統括が行う。

## Verification

- 使い捨ての環境：`$TMPDIR/sd718-env`（`HOME`・`XDG_STATE_HOME`・`XDG_CONFIG_HOME` も同じ下）。`canonical link --no-schedule` の後、一時のstate rootには `catalogs/`・`github/`・同期のログだけがあり、登録簿もジョブもなかった（logs/08）。
- 本稼働：作業の前（2026-12-11T16:32:47Z）と後で、`~/.local/state/spec-dock/canonical-registry.json` のsha1は `264c6e686bf53e4e4ea0ad6825acd53ba9355153` のまま。本物のspec-dockのカタログは、作業の前 `dd1b2c598` で変更なし、後はこのScopeの文書とArtifactだけが変わった（`git -C <catalog> status`）。Claude Codeの書込の探りのファイルは2つとも消した。Codexの探りは本物のパスでは拒まれ、何も残っていない。
- 本物のGitHubで状態を変えたのは `#718` の `work start`（ラベル `spec-dock:in-progress`・担当者）と、この後の `work finish` だけ。
- `spec-dock scope check iss-00718`：誤りなし。
- 気づいた小さな点：本稼働の `work start --dry-run` は `git.branch.create`・`git.checkout`・`selection.publish` の3つだけを `planned` と示し、実際の実行で起きた `canonical.link`・`active.link`・`github.issue.label`・`github.issue.assignee` を示さなかった。dry-runで張り直しを見つけることはできない。

## Residual Risks / Follow-ups

- **Claude Codeの実験worker**：sandboxがなく、全カタログがglobalの `additionalDirectories` にあるので、正本への直接の書込とGitHubの操作を止められない。決定の3により、本稼働では使わない。session・projectの単位で狭める方法（`--worktree` の隔離session、projectの `sandbox` や `deny`）は測っていない。測るならglobalを広げない形で、別のIssueで行う。
- **Codex**：`writable_roots` に `/Volumes/990p2t/workspace/worktrees` 全体があるので、実験workerがほかのworktree（ほかの実験を含む）に書ける（推定）。GitHubへの直接の操作は設定で止まらない（推定）。
- **Antigravity**：実測していない。設定からは止まらないと推定する。
- **CLIの修正（`iss-00715` へ）**：実験の印を見て、`link_checkout`（実験の中での実行）と `link_after_command`（`work start` の後追い）で張り直さない。`open_write_session` で `link` の値にかかわらず実験の中の書込を拒む。`canonical status`・`active show`・`work finish` が実験の中で `canonical link` を案内しない。`work start --dry-run` に後追いの効果を出す（別の小さな修正）。
- **審議の訂正（Company OSの統括へ）**：§2の3の「全worktreeを張り直す」は、この版では「mainと実行したcheckoutだけ」。`iss-00715` の要件の書き方（「どのcheckoutからでも」）は、実行したcheckoutが実験のときに読み替える。2026-12-07の決定の34行（review-runの `active show` の自動の解決）は、review-run 0.3.0では外れている。
- **review**：`spec-review` skillの指示どおりだと、実験の仕様ではなく正本をレビューする。実験の仕様のレビューは、packetにsidecarの実パス＋sha256を書く。
- **sidecarの置き場**：state rootの下はCodexのseatbeltで書けず、worktreeの中は `git clean -x` や `worktree remove --force` で消えうる。`iss-00716` で決める。
- **本物のGitHub**：状態変更は代役でだけ再現した。SpecDockの入口が止めないことまでは示したが、本物の応答の細部は含まない。
