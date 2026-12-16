# 起こり

- CTO 経由（2026-12-16）。PM-taikyohiyou が 0.9.17 で発見。原本は http://100.85.74.8:8765/specdock-deps-20261216.html の不具合の節（退去費用の資料。ここには SpecDock の再現に要る部分だけを写す）。影響：実態と表示のずれで、本人の「何が止めているか分からない」の一因。
- 優先：通常。0.9.18 に間に合えば入れる。

## 再現と結果

- `dependency list <A> --view declared` で B が既にある状態で、`dependency add --from A --to B --dry-run --json` を実行。
- 期待：登録済み・変更不要の案内（unchanged）。
- 実際：2回とも終了値3、`PRECONDITION_FAILED: planned result cannot contain executed effects`。依存は1本のまま。
- 関連：統括も、作ったばかりの Issue に dependency add（dry-run なし）を最初に打ったとき failed が出て、後で確かめると一部は登録済みだった（2026-12-16）。
