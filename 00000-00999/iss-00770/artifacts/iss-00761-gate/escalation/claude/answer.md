# iss-00761 escalation: root cause of the two open P1s

**Paths read** (nothing else, and no commands run):
- `.workbench/final-quality-gate/iss-00761/escalation/dossier.md`
- `.workbench/final-quality-gate/iss-00761/escalation/question.md`
- `src/spec_dock/runtime/infra/github_snapshot.py`
- `src/spec_dock/runtime/domain/canonical_structure.py`
- `tests/unit/infra/test_github_snapshot.py`

I read the working tree. At session start it was clean at HEAD `6b136f8d5`, which is the fixed commit. I didn't re-check that with git.

## Verdict

- **Primary: design defect** in how a refresh merges with writes made during the fetch.
- **Secondary: test error.** The regression test only covers one interleaving, and in that interleaving the defect has no visible effect.
- **Secondary: specification gap.** Timestamps are in whole seconds and the format can't change, but the spec doesn't say what to do when two events in the same second can't be ordered. A human decision is needed only for this. The two open P1s can be fixed without one.
- **Not a reviewer misreading.** I traced both open P1s through the code and both hold.

**Why the review didn't converge:** each round changed which log entries count as recent, but the merge still replaces whole nodes using one shared log. The round 1 fix caused FQG-003. FQG-001 in round 2 has nothing to do with same-second timing.

## Evidence

**FQG-001 (round 2): confirmed. It is about merge granularity, not same-second timing.**
- A dependency write marks both ends as touched, including the blocker (`canonical_structure.py:1029-1034`, `1035-1040`). A parent move marks the child, the old parent and the new parent (`canonical_structure.py:1083-1095`).
- `merge_refresh` replaces every touched number with the whole node from `current` (`canonical_structure.py:1111-1117`).
- In the varied test, `AddBlockedBy(3,6)` touches #6. The stored #6 is from before the fetch and has no blockers. The fetch saw 6→4, but the merge replaces fetched #6 with the stored one, so 6→4 is lost and `dependency_violations(…, 4, 5)` finds no cycle.
- `recent` keeps every write at or after the fetch start (`at >= started`, `canonical_structure.py:1107`). So the same loss happens when the write lands a second or more after the fetch starts.
- The same mechanism also drops fetched edges on the written node itself. For example, if GitHub already had 3→5 and a concurrent add of 3→6 arrives, the merge keeps only 6.

**FQG-003: confirmed. It is a regression from the round 1 fix.**
- The guard against an older refresh overwriting a newer one uses a strict `>` (`github_snapshot.py:159-162`). Two refreshes that started in the same second are not guarded.
- The round 1 fix rewrites `current.local_writes` to drop the entries this refresh already saw (`github_snapshot.py:163-171`). `merge_refresh` then saves only the log it is given (`canonical_structure.py:1107`, `1120`). So when refresh B commits, write W is deleted from the stored log.
- Refresh A then commits. It started in the same second, so the guard doesn't stop it. A's log from before its fetch no longer matches the start of the stored log, so nothing is protected. `recent` is empty, and A's old fetch replaces #3, losing 3→4.
- Before round 1, B would have kept W (it was at or after the fetch start), and A would have kept #3 from B's result. The round 1 fix stored something only that one refresh needed to know ("I already saw these writes") in the shared log, and deleted the entries other in-flight refreshes rely on.

**Why some cases can't be decided (format constraints):**
- Timestamps are whole seconds (`canonical_structure.py:102`).
- A log entry holds only `at`, `command` and `numbers` (`canonical_structure.py:186-190`). Readers require exactly those keys (`canonical_structure.py:442`) and exact snapshot keys (`canonical_structure.py:408`).
- So the log records neither the order within a second nor which relationship a write changed.

**Test error:**
- `tests/unit/infra/test_github_snapshot.py:716-737` only adds blocker #4, and #4 has no fetched relationships, so replacing #4 wholesale changes nothing visible.
- No test interleaves two refreshes. That is why both gate runs passed (5960, then 5962) while the manual reproductions lose edges.

## Smallest fix (no format or public contract change)

**1. Keep the log entries; only skip overlaying the ones this fetch already saw.** This fixes FQG-003.
- In `commit_refresh`, delete the log rewrite at `github_snapshot.py:166-171`.
- Instead, set `observed = len(before.local_writes)` when the stored log starts with `before.local_writes`, otherwise 0. Pass `before` and `observed` to `merge_refresh(current, fresh, *, before=None, observed=0)`.
- In `merge_refresh`, keep the log it stores exactly as today (`recent`, `1107`).
- Overlay only the entries in `recent` that come after the first `observed` entries, plus entries timestamped later than the fetch start. The second rule keeps the behaviour that `test_a_failed_second_file_write_keeps_one_reflection_in_memory` (`test_github_snapshot.py:396-425`) relies on.
- Result: B keeps W in the log, and A then treats W as a write it didn't see.

**2. For writes the fetch didn't see, merge relationship by relationship instead of whole nodes.** This fixes FQG-001 round 2 and the #3 variant. For each overlaid node present in `before`, `current` and `fresh`, start from the fetched node, then:
- `blocked_by`: remove what the stored node lost since `before`, and add what it gained.
- `parent`: use the stored value if it changed since `before`, otherwise the fetched one.
- `sub_issues`: apply the same add/remove difference, keeping the fetched order.
- Issue fields (title, labels, state, assignees and so on): use the stored set if any of them changed, otherwise the fetched set. Element anomalies follow the same choice. Clear `PARENT_FOREIGN_REPOSITORY` when the parent comes from the stored node, as `_set_parent` does at `canonical_structure.py:1096-1098`.
- Leave `blocking` out of the comparison. It is recomputed in `_finish` (`canonical_structure.py:763-770`) and changes on #6 when 3→6 is added, so comparing it would wrongly mark #6 as changed.
- Use today's whole-node overlay when `before` is `None` (direct callers, as in `test_github_snapshot.py:318`), when a node is missing from any of the three snapshots, or for a write that was already in `before` but timestamped after the fetch start.

This is about 30–40 lines in `canonical_structure.py` and a net reduction in `github_snapshot.py`.

Where the information really is missing (one edge added then removed during a single fetch, or a `before` that doesn't match the stored log), this rule only drops a fetched edge when a write the fetch didn't see removed it. Remaining errors therefore tend toward an extra edge: a dependency add or move is wrongly rejected as a cycle until the next refetch, rather than a real cycle being accepted.

## Verification

Tests to add in `tests/unit/infra/test_github_snapshot.py`:
1. Run the test at `test_github_snapshot.py:716` with the concurrent blocker set to both 4 and 6. Check that #6 still has `blocked_by == (4,)`, that #3 has the added blocker, and that adding 4 blocked-by 5 is still rejected as `DEPENDENCY_CYCLE`.
2. Source-side case: GitHub has 3→5 before the refresh, and 3→6 is added during the fetch. Expect #3 to have `(5, 6)`.
3. FQG-003: in A's fetch wrapper, run the old fetch, then `fake.block(3, by=4)` and reflect the add, then run a nested `service.refresh()` (B), all without advancing the fake clock. Check that both B's and A's results keep `(4,)` and that the stored log still contains the dependency-add entry.
4. Concurrent removal: the fetch sees 3→4 and `RemoveBlockedBy(3,4)` is reflected during it. The result must not have 4.
5. Concurrent move: a `SetParent` during the fetch, where the fetch also saw a new dependency on the moved node. Both must survive, and `move_violations` must report the cycle they form.

Existing tests that must still pass unchanged: `203-226`, `308-321`, `396-425`, `657-666`, and the original `716-737`. Then run both gate lanes and re-run the secondary reviewer on the two reproductions.

## Human decision needed

**What to decide:** the acceptance rule for same-second cases the current format can't order. Without it, a round 3 reviewer can always build another one (for example, two refreshes starting in the same second that saw different outside edits).

**Who decides:** the owner of the iss-00761 spec, meaning whoever set "no snapshot format or public contract changes."

**Options:**
- **A (recommended):** keep the format and write this rule into the spec: "in undecidable cases the snapshot may keep an extra dependency or parent edge until the next refetch, but must never lose an edge that was observed or reflected." Limit review to that property.
- **B:** change the format in a follow-up issue, by adding a sequence number or sub-second time to log entries, or recording each change. This makes the result exact. But it breaks this issue's constraint, and because readers check keys exactly (`canonical_structure.py:408`, `442`), older readers would reject the new snapshot and refetch.
- **C:** merge as-is with a follow-up issue. Your earlier decision to merge with remaining P1s covered findings that were on the safe side and not yet released. These two lose edges, so dependency add and scope move could accept a real cycle. That earlier decision doesn't cover them, and this option would need a new explicit decision. I don't recommend it.
