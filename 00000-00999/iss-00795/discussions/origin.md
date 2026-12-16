# 起こり

- CTO 経由（2026-12-16）。PM-taikyohiyou が 0.9.17 で発見。原本は http://100.85.74.8:8765/specdock-deps-20261216.html の不具合の節（退去費用の資料。ここには SpecDock の再現に要る部分だけを写す）。影響：実態と表示のずれで、本人の「何が止めているか分からない」の一因。
- 優先：高（CTO の指定）。0.9.18 に間に合えば入れ、間に合わなければ 0.9.19。

## 再現と結果

- `spec-dock active clear --from <ID> --expect-current <ID>` の後、選択は empty だが `scope show` の in_progress は true のまま、GitHub に `spec-dock:in-progress` が残り、Dashboard でも doing。
- `active clear --help` は GitHub を変えないと書いており、仕様どおりではある。ただ、work には start と finish しかなく、途中で止めた Issue のラベルを CLI で外す方法がない（利用先は `gh issue edit --remove-label` で手で外した）。
- 期待：作業を途中で止める（休止する）操作が CLI にあり、ラベルと表示が実態に合う。
