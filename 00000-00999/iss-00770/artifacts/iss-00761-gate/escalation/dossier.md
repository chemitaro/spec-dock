## Purpose and fixed point
iss-00761 at 6b136f8d5ecff26f155645910f9baef3438accc0. Dependency add and scope move must reject newly created cycles using all relationships observed in the full fetch. Both sync routes must retain observations and concurrent reflected changes. No snapshot format or public contract changes.
## Course
Relative to campaign root, attempts/01/review.json and attempts/02/review.json passed. attempts/01/review-secondary.json and attempts/02/review-secondary.json each reported two P1.
## P0/P1 history
|ID|Round|Reviewer|Claim|Handling|Outcome|
|---|---|---|---|---|---|
|FQG-001|1|secondary|same-second prior reread hides fetched 6→4|exclude previous log prefix|single case fixed|
|FQG-002|1|secondary|deep sibling chain HTTP 500|iterative SCC and stages|closed|
|FQG-001|2|secondary|concurrent AddBlockedBy(3,6) overlays old #6 despite unchanged 6→4 in fetch|reproduced by varying test_refresh_distinguishes_prior_reread_from_concurrent_write_in_same_second|open|
|FQG-003|2|secondary|A fetches old data, W reflects 3→4, B starts and saves 3→4, A commits last, all same second|reproduced via nested service.refresh with fake clock, B (4,), A ()|open|
## Fixes tried
Before fetch read local_writes, remove matching same-second prefix on commit, retain later writes and appended suffix. Existing merge_refresh overlays whole nodes.
## Test failures
Neither gate test lane failed. 5960 then 5962 passed, 7 skipped each. Manual cases above show missing edges.
## Hypotheses
Need field-level or relation-level reconciliation and to retain a fence against stale outstanding refreshes. Consider identical timestamps, multiple actions on the same source, removals and parent changes.
