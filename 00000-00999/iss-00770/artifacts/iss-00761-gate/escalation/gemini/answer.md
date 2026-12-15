## Files Read (Evidence)

1. `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00761/.workbench/final-quality-gate/iss-00761/escalation/dossier.md` (17 lines)
* Line 1: `## Purpose and fixed point`
* Line 2: `iss-00761 at 6b136f8d5ecff26f155645910f9baef3438accc0. Dependency add and scope move must reject newly created cycles using all relationships observed in the full fetch. Both sync routes must retain observations and concurrent reflected changes. No snapshot format or public contract changes.`


2. `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00761/.workbench/final-quality-gate/iss-00761/escalation/question.md` (2 lines)
* Line 1: `This review did not converge in two rounds. Read the dossier and the repository at the fixed commit. Choose the root cause, one primary and any secondary, from: specification contradiction, gap, or unrealistic premise / design defect / serious code bug / test error / reviewer misreading / scope too large / human-only decision. Give file-and-line evidence for each claim, the smallest fix, and how to verify it. When a human decision is needed, say what must be decided, by whom, and the options.`
* Line 2: `Read only. No commands or changes. Restrict reading to ...`


3. `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00761/src/spec_dock/runtime/infra/github_snapshot.py` (575 lines)
* Line 1: `"""The per-user GitHub structure snapshot (contract C10): storage, freshness levels and write reflection.`
* Line 3: `Network calls happen outside the directory lock; inside it the store only re-reads, merges and renames.`


4. `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00761/src/spec_dock/runtime/domain/canonical_structure.py` (1226 lines)
* Line 1: `"""GitHub structure representation for canonical mode: labels, IDs, kind changes and the structure snapshot."""`


5. `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00761/tests/unit/infra/test_github_snapshot.py` (737 lines)
* Line 1: `"""Structure snapshot store and freshness levels, with an injected clock and the shared fake GitHub."""`



## Facts (File and Line)

* **Requirements & constraints** (`dossier.md:2`): Both sync routes must retain full-fetch observations and concurrent reflected changes, with **"No snapshot format or public contract changes."**
* **Open Round-2 P1s** (`dossier.md:10-11`):
* `FQG-001`: Concurrent `AddBlockedBy(3, 6)` during a fetch overlays old `#6`, erasing newly fetched `6 -> 4`.
* `FQG-003`: In the same second, refresh `A` fetches old data, `W` reflects `3 -> 4`, refresh `B` starts and saves `3 -> 4`, then `A` commits last and overwrites `#3` back to `()`.


* **Coarse `LocalWrite` schema** (`canonical_structure.py:201-205`, `320-332`, `442-450`):
* `LocalWrite` stores only `(at, command, numbers)` with no operation or field-level delta.
* `StructureSnapshot.from_json` strictly validates `SNAPSHOT_VERSION = 2` (`25`, `27`), `_SNAPSHOT_KEYS_BY_VERSION` (`320-332`), and `LocalWrite` keys `{"at", "command", "numbers"}` (`444`).


* **Over-broad `touched` set and whole-node overlay**:
* `_apply` (`canonical_structure.py:1029-1040`) adds both `change.number` and `change.blocker` to `touched` for `AddBlockedBy` (`1034`) and `RemoveBlockedBy` (`1040`), even though `AddBlockedBy(3, 6)` only modifies `issues[3].blocked_by` (`1031`) and `issues[6].blocking` is always recomputed from all `blocked_by` tuples in `_finish` (`783-789`).
* `_set_parent` (`1076-1091`) similarly adds `child`, old parent, and new parent to `touched`.
* `merge_refresh` (`canonical_structure.py:1094-1113`) replaces the entire `ScopeNode` (`issues[number] = current.issues[number]` at `1105`) for every number in `recent` `local_writes`.


* **Second-resolution timestamp fencing**:
* `format_timestamp` (`canonical_structure.py:105-108`) formats UTC timestamps to 1-second resolution (`%Y-%m-%dT%H:%M:%SZ`).
* `_probe_and_fetch` (`github_snapshot.py:526-540`) records `started` and `before` before `fetch_structure()`, outside the directory lock (`3`), then calls `store.commit_refresh(fresh, ..., before=before)` (`540`).
* `commit_refresh` (`github_snapshot.py:162-175`) rejects a stale refresh only when `parse_timestamp(current.fetch_started_at) > parse_timestamp(fresh.fetch_started_at)` (`162-165`, strict `>`).
* When `B` commits in the same second `T`, `commit_refresh` strips `before.local_writes` (`W`) from `current.local_writes` (`169-174`), persisting `S2` with `fetch_started_at = T` and `local_writes = ()`. When `A` (`fetch_started_at = T`) commits afterward, `T > T` is `False` and `S2.local_writes` is empty, so `merge_refresh(S2, A)` overwrites `S2` with `A`'s stale data.


* **Strict store-file constraints in code and tests**:
* `ProbeRecord.from_json` (`github_snapshot.py:100-124`) strictly validates `{"version", "checked_at", "etags", "last_error"}`.
* `test_github_snapshot.py:61` asserts second-resolution `fetched_at` (`"2026-10-26T00:00:00Z"`).
* `test_github_snapshot.py:67` asserts the store directory contains only `["probe.json", "snapshot.json"]`.
* `test_github_snapshot.py:714-737` runs sequential `service.refresh()`, `reread`, and `refresh()` within the same fake-clock second, so a naive `>=` check on `fetch_started_at` would break legitimate same-second sequential refreshes.



## Inference & Root Cause

* **Primary root cause: `design defect**`
The snapshot reconciliation model has two structural flaws that prevent retaining both full-fetch observations and concurrent reflected writes under concurrency:
1. **Node-level dirty tracking + whole-node replacement** (`LocalWrite.numbers` + `merge_refresh`): Without operation/relation-level deltas, any concurrent write touching a node clobbers all unrelated fields and newly fetched relationships on that node.
2. **1-second timestamp-only fencing without a refresh generation/revision token**: Stripping `before.local_writes` on commit removes the only record of `W`, while strict `>` on second-precision `fetch_started_at` cannot distinguish an older in-flight refresh `A` from a newer same-second refresh `B`.


* **Secondary root cause: `specification contradiction, gap, or unrealistic premise**`
`dossier.md:2` simultaneously requires retaining all full-fetch observations and concurrent reflected changes across sync routes (including same-second concurrent refreshes and same-node concurrent edits/relations) **and** forbids any snapshot format or public contract changes. Because `snapshot.json`, `probe.json`, and even the directory file list (`test_github_snapshot.py:67`) are strictly locked down, a complete multi-process fix (operation-level replay + monotonic refresh revision fence) cannot be persisted without relaxing that constraint.
* **Contributing local defect (`serious code bug`)**: Recording `change.blocker` in `touched` (`canonical_structure.py:1034, 1040`) when `change.blocker` is an in-repo `ScopeNode` is an unnecessary bug that directly triggers the Round-2 `FQG-001` reproducer.

## Smallest Fix

Because the format constraint conflicts with a complete fix, there are two tiers depending on the human decision below:

### Option 1: Smallest contract-preserving patch (no format/file changes, partial closure)

1. **Fix `FQG-001` (blocker target clobbering)** in `src/spec_dock/runtime/domain/canonical_structure.py:1029-1040`:
* In `AddBlockedBy`, record `touched.add(change.number)` and add `change.blocker` only when `change.blocker not in issues and change.external is not None` (so external blocker metadata is still preserved by `merge_refresh`, while in-repo blocker nodes are not overwritten and their `blocking` is recomputed by `_finish`).
* In `RemoveBlockedBy`, record only `touched.add(change.number)`.


2. **Fix `FQG-003` (same-second stale refresh after `B` commits)** in `src/spec_dock/runtime/infra/github_snapshot.py:154-176`:
* When `current is not None` and `parse_timestamp(current.fetch_started_at) == parse_timestamp(fresh.fetch_started_at)`, reject `fresh` (return `current, current_probe`) if `before` shows another refresh committed while `fresh` was in flight:
* `before is None`, or
* `before.fetch_started_at != current.fetch_started_at`, or
* `current.local_writes[:len(before.local_writes)] != before.local_writes`, or
* `len(current.local_writes) == len(before.local_writes)` and `(current.issues, current.external, current.anomalies) != (before.issues, before.external, before.anomalies)`.




3. **Known residual gaps under Option 1**:
* Same-source concurrent writes (e.g., concurrent `AddBlockedBy(6, 7)`, `SetParent(6, ...)`, or `UpsertIssue(6)` during a fetch that observed `6 -> 4`) still clobber `6 -> 4` because `merge_refresh` still overlays whole nodes.
* A same-second sequence `S0 -> A starts -> B commits S2 (local_writes=()) -> W2 reflects on S2 (local_writes=(W2,)) -> A commits` still cannot be distinguished from `S0 -> W2` without a monotonic revision counter.



### Option 2: Smallest complete fix (requires relaxing the snapshot format / internal storage constraint)

1. **Operation-level `local_writes` + replay**: Persist serialized `StructureChange` entries in `local_writes` (snapshot v3, keeping v1/v2 readable) and have `merge_refresh` replay recent changes onto `fresh` via `apply_changes_lenient` instead of copying whole `ScopeNode`s from `current`.
2. **Monotonic refresh fence**: Persist an integer `refresh_seq` (incremented on every `commit_refresh`) in the snapshot (or a store-internal fence file if directory contents are relaxed) and reject `commit_refresh` whenever `current.refresh_seq != (before.refresh_seq if before else 0)` and `parse_timestamp(current.fetch_started_at) >= parse_timestamp(fresh.fetch_started_at)`.

## How to Verify

Add targeted unit tests in `tests/unit/infra/test_github_snapshot.py` (and `canonical_structure` unit tests if applying Option 2) and run `pytest`:

1. **FQG-001 reproducer**: Variant of `test_refresh_distinguishes_prior_reread_from_concurrent_write_in_same_second` where concurrent write is `AddBlockedBy(3, 6)` while GitHub fetch observes `6 -> 4`. Assert `observed.issues[3].blocked_by == (6,)`, `observed.issues[6].blocked_by == (4,)`, `observed.issues[6].blocking == (3,)`, and `dependency_violations(observed, 4, 5)` reports `DEPENDENCY_CYCLE`.
2. **External blocker preservation**: Concurrent `AddBlockedBy(3, <plain_issue>, external=...)` during a fetch still retains the external blocker in `observed.external`.
3. **FQG-003 reproducer**: Nested `service.refresh()` under frozen fake clock where `A` fetches old `#3.blocked_by == ()`, `W` reflects `AddBlockedBy(3, 4)`, `B` starts/fetches/commits `(4,)`, then `A` commits last. Assert stored snapshot retains `#3.blocked_by == (4,)`.
4. **Sequential same-second refresh regression check**: Existing `test_refresh_distinguishes_prior_reread_from_concurrent_write_in_same_second` still passes (same-second sequential refresh when `current == before` + appended writes is not falsely rejected).
5. **If Option 2 is chosen**: Add tests for same-source concurrent `AddBlockedBy(6, 7)` / `UpsertIssue(6)` / `SetParent(6, ...)` alongside fetched `6 -> 4`, and same-second `S0 -> A starts -> B commits -> W2 reflects -> A commits`, plus v1/v2 backward-compatibility loading tests.

## Human Decision Needed

* **What must be decided**: Whether `iss-00761` keeps the strict **"no snapshot format or public contract changes"** rule (accepting the residual same-source and `S0 -> B -> W2 -> A` same-second concurrency windows) or relaxes internal snapshot/store format to solve both FQG-001 and FQG-003 completely.
* **By whom**: The SpecDock maintainer / contract C10 owner for `iss-00761`.
* **Options**:
1. **Keep format frozen (Option 1 above)**: Ship the smallest patch fixing `AddBlockedBy`/`RemoveBlockedBy` `touched` sets and `before`-based same-second refresh rejection, and explicitly document/accept the remaining same-source and same-second `B -> W2 -> A` edge cases as out of scope for v2.
2. **Allow internal storage/format evolution (Option 2 above)**: Introduce snapshot v3 (keeping v1/v2 readable) with structured `local_writes` replay and a monotonic `refresh_seq` fence (or an internal store sidecar file, updating `test_github_snapshot.py:67`).
3. **Serialize refreshes under the lock**: Hold the directory lock across `fetch_structure()` so concurrent `A`/`B` refreshes cannot overlap (eliminates FQG-003 without format changes, but contradicts `github_snapshot.py:3` and blocks other processes during network I/O, and still does not solve same-node `merge_refresh` clobbering on its own).