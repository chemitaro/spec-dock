# 起こり

- CTO 経由（2026-12-16）。PM-taikyohiyou が 0.9.17 で発見。原本は http://100.85.74.8:8765/specdock-deps-20261216.html の不具合の節（退去費用の資料。ここには SpecDock の再現に要る部分だけを写す）。影響：実態と表示のずれで、本人の「何が止めているか分からない」の一因。
- 優先：通常。0.9.19。

## 再現と結果

- 選択肢2件と推奨がある todo で、`--kind check` に変えても選択肢と推奨キーが残る。
- `--option=''`、`--recommend='' --reason=''` は TODO_INVALID、`--clear-options`・`--clear-recommendation` は USAGE_ERROR（そういう指定がない）。
- 期待：使わなくなった選択肢と推奨を CLI で外せる（種類の変更のときに外すか、外す指定を足すかは仕様で決める）。
