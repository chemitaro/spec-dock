# Repository Guidelines

## Operating Mode

- This repository is now a `spec-dock` dogfooding repo: we develop `spec-dock` while also using `spec-dock` to manage this product's own specs and workflow.
- Treat repo documents as the source of truth.

## SpecDock Agent-First Operations

- Codex agents operate SpecDock through the installed external `spec-dock` package or its thin repository shim, which delegates through PATH. Inspect the verified candidate's current leaf help. Do not run the retired repository-local implementation as a fallback. When a user requests a SpecDock outcome or approves a plan that requires one, execute the in-scope commands and verify their results.
- The [Issue 413 requirement](docs/issue-plans/iss-00413-external-cli-state/requirement.md) and [implementation report](docs/issue-plans/iss-00413-external-cli-state/implementation-report.md) retain the dated 2026-10-03 rollout observations. PR #414 merged on 2026-10-04 at `0e7dc86841cb48d011270a1a2165cb6406ac0cea`; merge does not establish installation in any tool environment or worktree. Verify the external package, static assets in one explicit target, and its direct selection separately. Do not infer other-worktree migration, formal Issue 413 Start, or package publication from that historical handoff or merge.
- Treat the request or approved plan as authorization for the command's ordinary documented local, Git, and GitHub side effects. Inspect current root and leaf help, resolve exact targets, and preserve the CLI's fail-closed boundaries.
- Require an exact target and explicit destructive outcome in the request or approved plan before running `scope delete`, `installation uninstall`, `worktree remove`, `canonical remove`, or `canonical unregister`. For unregister, the request or approved plan must explicitly name the exact registered catalog path and authorize deleting its registration and sync state. A diagnostic or `--yes` alone grants no permission. Once authorized, execute and verify them rather than handing them back for manual entry.
- Use SpecDock commands instead of hand-editing metadata, active pointers, dependency storage, generated projections, or worktree records.
- Agents merge their own PRs in this repository without asking the owner, once the work's verification passes (the owner's instruction, 2026-12-12). Ordinary SpecDock operations (`scope create/import`, Artifact creation, `work start/finish`, `scope close/reopen`, `workspace sync`, `installation update`) are also agent work.

## 仕様の扱い

`spec-dock/workspace.json` の `schema_version` が 4 のリポジトリでは、次に従う。

- 仕様は `spec-dock/initiatives/` にある。普通のファイルとして読み書きする。
- 仕様は Git で扱わない（`git add`、`commit`、`stash`、`reset`、`checkout`、`clean` を仕様に使わない）。保存と共有は、1〜2分のうちに自動で行われる。
- 仕様が見えない、またはリンクの異常を示されたときは、`spec-dock canonical link` を実行する。サンドボックスの中で拒否されたら、利用者に、普通の端末での実行を頼む。
- 読み書きを拒否されたときは、`spec-dock canonical status` が示す1行の設定を、利用者に伝える。自分でツールの設定を変えない。
- 検索では、パスを明示する（`rg 語 spec-dock/initiatives/`、コードと一緒なら `rg 語 . spec-dock/initiatives/`）。
- Scope のディレクトリは `spec-dock/initiatives/<区切り>/<ID>/`（区切りは番号の千ごとの範囲。例 `spec-dock/initiatives/00000-00999/iss-00454/`）に平らに並ぶ。場所は `spec-dock scope show <ID> --json` の `path` で確かめる。親、子、依存は、ディレクトリの位置ではなく `spec-dock scope show <ID> --json` で確かめる。
- ID は `<種類>-<番号5桁>` で、コマンドの入力は0埋めしなくてよい（`iss-454` は `iss-00454`）。slug はなく、`scope create` と `scope import github` に `--slug` を付けない。題名は GitHub の題名が正本で、どの言語でもよい。既定のブランチ名は `<ID>`。
- 構造（作成、親子、依存、状態、題名、種類）は、SpecDock のコマンドだけで変える。Scope のディレクトリの名前を変えたり、別のディレクトリの下へ動かしたりしない。親の付け替えは `spec-dock scope move <ID> --parent <親>`（GitHub の親だけが変わり、ディレクトリは動かない）。
- `SCOPE_KIND_CHANGED` で止まったら、種類のラベルを戻すか作り直すかを利用者に確かめ、`recovery` の手順に従う。`work start` が警告 `SCOPE_IN_PROGRESS` を返したら、別のPCで作業中でないかを利用者に確かめる。
- `*.conflict-*` のファイルがあれば、中身を元のファイルに統合してから、そのファイルを消す。
- Claude Code の隔離セッション（`--worktree`）では、仕様を読むだけにする。
- 作業を終えるときは `spec-dock work finish` を使う。保存が確かめられるまで（最大180秒）待つ。確かめられずに止まったら、`spec-dock canonical status` を見る。
- リンクを消すときは `rm spec-dock/initiatives` と書く。末尾に `/` を付けない。mainのチェックアウトで `git clean -ff` を使わない。

利用者向けの用意、ツールの設定の1行、同期が止まったときの扱いは `spec-dock/docs/canonical.md` にある。

## Dogfooding Warning

- This repo contains both provider code and a local consumer workspace.
- `src/spec_dock/` is the provider-side source of truth.
- `spec-dock/` is the generated consumer-side workspace used for dogfooding, validation, and active docs.
- `src/spec_dock/assets/spec_dock/...` produces what later appears under `spec-dock/...`.
- Source edits or branch switches do not update the installed external package. A package update changes the user's tool environment; static installation/update changes only the explicitly targeted worktree.
- The ignored `spec-dock/.agent/work-target/` record belongs to that worktree at runtime. Its opaque file token is not a Scope ID and is not a provider or consumer static asset.
- When implementation and generated files look similar, edit the provider side first.
- Do not treat `spec-dock/` as the implementation source of truth unless the task is explicitly about dogfooding data or generated output.

## Canonical Paths

Read the canonical Requirement, Design, and Plan for the authorized work before changing code or tests.

- Resolve the current direct selection with `spec-dock active show --json`; resolve its current hierarchy and paths with `spec-dock scope show TARGET --json`.
- Read `requirement.md`, `design.md`, and `plan.md` under the returned Scope paths, including applicable Initiative and Epic documents.
- An explicitly authorized recovery planning pack remains authoritative when the consumer cannot resolve an active Scope. Keep that distinction in the implementation record; the pack is not evidence of a successful `work start`.
- With no selected context or explicit planning pack, read `spec-dock/system/active-none/`.
- Retained legacy `spec-dock/active/` links are not the new writer's direct selection. Observe the current record instead of guessing from a branch or old projection.

Accepted architecture and roadmap decisions are reflected in the current runtime structure and dogfooding workflow below.

## Project Structure & Module Organization

- `src/spec_dock/`: ordinary installed Python package for the public `spec-dock` CLI.
- `src/spec_dock/cli.py`: public console entrypoint; utilities run before project admission.
- `src/spec_dock/asset_layout.py`: shared shipped-asset path constants.
- `src/spec_dock/runtime/`: implementation of the installed CLI. Keep runtime code outside the consumer workspace.
- `src/spec_dock/shim_vnext.py`: source for the thin shim that delegates argv/cwd/exit to the external console.
- `src/spec_dock/assets/`: shipped scaffold assets copied into target repos.
- `src/spec_dock/assets/install_root/`: current provider-side authority for the two installed skills under `.agents/`.
  - `.agents/skills/spec-dock/SKILL.md`
  - `.agents/skills/spec-dock-grill-with-docs/SKILL.md`
  - Installation places them only under `.agents/skills/<name>/`. Claude Code reaches them through `.claude/skills/<name>` -> `../../.agents/skills/<name>` relative links created by the Claude Code side; SpecDock only retires the `.claude/skills/spec-dock*` copies that earlier versions installed. Edit only the `.agents` source.
- Legacy `src/spec_dock/assets/codex_skills/` tree was retired and removed from the current repo; use historical issue records under `spec-dock/initiatives/**` when legacy context is needed.
- `src/spec_dock/assets/spec_dock/`: provider-side scaffold source of truth for files that are generated into managed repos.
- `src/spec_dock/assets/spec_dock/scripts/spec-dock`: static repository shim; it does not import a checkout-local runtime.
- `spec-dock/`: local dogfooding workspace scaffolded into this repository. Use it for validation, dogfooding, and active docs, not as the primary implementation source.
- `tests/`: regression suite for installed CLI, static assets, safety boundaries, and real distribution behavior.

### Provider-Side Directory Map

```text
src/spec_dock/
|-- cli.py
|-- shim_vnext.py
|-- runtime/
|   |-- cli/
|   |-- commands/
|   |-- application/
|   |-- domain/
|   |-- infra/
|   `-- presentation/
|-- assets/
|   |-- install_root/
|   |   `-- .agents/
|   `-- spec_dock/
|       |-- docs/
|       |-- templates/
|       |-- system/
|       `-- scripts/
|           `-- spec-dock
`-- __init__.py

tests/
|-- cli_runtime/
|-- integration/
`-- unit/
```

Read it like this:

- Change distribution behavior: start at `pyproject.toml`, `setup.py`, and `src/spec_dock/cli.py`; verify a fresh wheel and non-editable external environment.
- Change static installation: start at `src/spec_dock/runtime/application/{direct_installation,direct_static_update}.py` and `src/spec_dock/runtime/infra/static_assets.py`.
- Change the two installed skills: start at `src/spec_dock/assets/install_root/`, then update the matching `.agents/skills/...` entries in `src/spec_dock/assets/static-inventory.json`.
- Treat `src/spec_dock/assets/install_root/` as the only current authority for the installed skills.
- Change shipped docs/templates/system files: start at `src/spec_dock/assets/spec_dock/{docs,templates,system}/`.
- Change runtime command entrypoints: start at `src/spec_dock/runtime/{cli,commands}/`.
- Change orchestration or use cases: start at `src/spec_dock/runtime/application/`.
- Change business rules or models: start at `src/spec_dock/runtime/domain/`.
- Change filesystem/git/github/persistence behavior: start at `src/spec_dock/runtime/infra/`.
- Change public JSON/text/diagnostic output: start at `src/spec_dock/runtime/presentation/`.
- Choose tests by surface: installer/scaffold in `tests/unit/infra/`, runtime in `tests/cli_runtime/`, application/domain/presentation in `tests/unit/{application,domain,presentation}/`, and external boundary smoke in `tests/integration/`.

### Runtime Architecture

The current runtime architecture is a hybrid layered architecture.

- `cli/`: current options, catalog, context-free utilities, and argument admission.
- `commands/`: user-facing command handlers and command contracts.
- `application/`: orchestration and use-case layer.
- `domain/`: core rules, models, status/deps/tree/validation logic.
- `infra/`: filesystem, Git/GitHub, worktree-local direct records, artifact publication, and OS adapters.
- `presentation/`: typed public JSON, text, and diagnostic rendering.

Do not collapse new work back into monolithic command files when a layer-specific home already exists.

## Dogfooding Rules

- Assume `spec-dock` in this repo is an active consumer of the shipped scaffold.
- Expect duplication-by-design for static assets between `src/spec_dock/assets/spec_dock/...` and `spec-dock/...`. Runtime implementation is shipped only in the installed package.
- For static changes, edit provider assets first and verify a fresh isolated consumer against them. Inspect the actual dogfood workspace and apply changes only in its approved installation/migration step.
- When changing shipped assets under `src/spec_dock/assets/`, consider the impact on both newly initialized repos and this local dogfooding repo.
- Prefer commands and flows that will also work for a real consumer repo; avoid one-off local shortcuts unless they are explicitly test-only.
- If a change affects scaffold structure, docs, templates, scripts, or runtime contracts, treat it as a shipped asset API change.

## Development Workflow

1. Read the canonical documents for the authorized plan, using the current direct selection when available.
2. Identify the layer or surface you are changing:
   - external CLI and distribution: `src/spec_dock/cli.py`, `pyproject.toml`, `setup.py`, and fresh wheel verification
   - static installation and migration: `src/spec_dock/runtime/application/{direct_installation,direct_static_update,direct_migration}.py` and guarded publication/backup adapters
   - installed skills: `src/spec_dock/assets/install_root/` is the current authority; use historical issue records for retired-artifact context
   - runtime command surface: `.../runtime/cli/` and `.../commands/`
   - orchestration or business logic: `.../application/` and `.../domain/`
   - external adapters or persistence: `.../infra/`
   - output/rendering: `.../presentation/`
3. Make the smallest coherent change in the correct layer.
4. Update tests that cover the changed contract or scaffold behavior.
5. Verify whether the local dogfooding workspace under `spec-dock/` should be refreshed, inspected, or intentionally left as-is.

## Build, Test, and Development Commands

```bash
# Run lint, then the tests for the changed behavior (distribution example).
make lint
uv run pytest tests/unit/infra/test_provider_distribution.py

# Choose unused absolute candidate directories outside all worktrees.
uv build --wheel --out-dir /private/tmp/spec-dock-candidate-dist
uv venv /private/tmp/spec-dock-candidate
# Replace this path with the actual wheel just built.
uv pip install --python /private/tmp/spec-dock-candidate/bin/python /absolute/path/spec_dock-VERSION-py3-none-any.whl
/private/tmp/spec-dock-candidate/bin/spec-dock help

# After the approved installation and migration, use the installed console or shim.
spec-dock workspace validate
```

Locally, run `make lint` and select tests for the changed layer, its callers and affected
public contracts using the surface map above. Pass the selected files or node IDs to
one pytest process. Do not split them into parallel groups to save time.

Push the branch and open or update the PR. Use Provider CI's Linux `provider-tests`
job (`uv run pytest`, about 44 minutes) for the full suite. Work on other tasks while
waiting for the result. If tests fail, reproduce them locally, fix the cause, rerun
the failing tests locally and push the fix for CI to verify.

Run the full suite locally only when CI cannot answer the question, such as a
macOS-only failure. Use the following command:

```sh
mac-reserve run --cores 2 --mem 2 -- uv run pytest
```

For related tests expected to take more than about a minute, use the same
`mac-reserve` command with the selected paths or node IDs appended, run it in
the background because it waits when the Mac is busy, and update the corresponding
value here if the last line recommends increasing `--cores` or `--mem`.
If you don't have `mac-reserve`, run `uv run pytest` directly with the same test selection.

Keep tests hermetic and verify installer basics on supported platforms. Agents merge a PR
themselves once its verification passes; no human merge is required.

## Testing Guidelines

- Framework: `pytest`.
- Installer/scaffold coverage: `tests/unit/infra/`.
- Runtime / CLI coverage: `tests/cli_runtime/`.
- Application/domain/presentation coverage: `tests/unit/{application,domain,presentation}/`.
- Keep tests hermetic: use temp directories and `gh` stubs instead of live network calls.
- When changing shipped scaffold behavior, update or add assertions for generated file structure, content, and runtime behavior.

## Coding Style & Change Boundaries

- Python 3.10+; use type hints and keep imports minimal and ordered.
- Prefer small helpers and explicit contracts over clever abstractions.
- Keep edits aligned with the accepted layered architecture.
- The implementation source of truth is under `src/spec_dock/`, especially `src/spec_dock/assets/spec_dock/...` for shipped scaffold behavior.
- For agent-tooling assets, `src/spec_dock/assets/install_root/` is the single current authority.
- `spec-dock/` is for dogfooding confirmation and consumer-side inspection.
- However, do inspect `spec-dock/` after scaffold-affecting changes because it is now part of dogfooding validation.

## Commit & Pull Request Guidelines

- Commits follow Conventional Commits in Japanese.
- Use a multi-line message: `type(scope): summary`, blank line, bullet body.
- Before committing, verify both `git config user.name` and `git config user.email` resolve to `chemitaro` and `84865385+chemitaro@users.noreply.github.com`.
- Preserve verified GitHub App, Bot, and third-party identities; never reassign them merely to increase contributions.
- PRs should include the problem statement, linked issue, test output, and notes on scaffold/template/runtime impact.

## Security & Configuration Tips

- Do not commit secrets, tokens, `.env`, or local experimental artifacts.
- Keep ad hoc experiments under `manual-tests/`.
- Avoid assuming the local dogfooding workspace is disposable; confirm before deleting or rewriting data under `spec-dock/`.
