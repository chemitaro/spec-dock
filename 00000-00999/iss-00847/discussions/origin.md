# 発端（2026-12-19、統括の観測と CTO の決定 msg_27debb3f6f5b）

## 観測

- 2026-12-19 の Orca の再起動の後、外付けの volume `/Volumes/990p2t` のデバイス番号が 16777244 から 16777240 に変わった（`stat -f '%d %i'`。inode は同じ。例：iss-00820 の worktree は 104177483 のまま）。
- 作業先の記録（`spec-dock/.agent/work-target/target-*.json` の `WorkTarget`）は `clone_identity` と `worktree_identity` を `PhysicalIdentity(platform, device, file_id)` で持つ。`runtime/application/worktree_observation.py` の `read_selection` は、どちらかが今の context と違うと `invalid`（reason「selection physical identity mismatch」）にする。
- `work start` は `canonical_work._check_selection` → `canonical_worktree_rows` で同じ clone の全 worktree の記録を読み、`check_inventory` が1件でも invalid なら `PRECONDITION_FAILED`「selection physical identity mismatch」で止まる。spec-dock では7つの worktree（epic-00781、iss-00736、00815、00819、00820、00832、00463）の記録が古いデバイス番号のままで、新しい Issue（iss-00846）の `work start` が止まった。
- 直す CLI（`active clear --all`）は 0.9.19 の checkout でしか動かず、4つは 0.9.18 のまま（SPEC_DOCK_VERSION_MISMATCH）。記録を手で消すのは repository の決まりで禁止。
- 同じ volume のほかの repository（taikyohiyou、company-os、businesses、tools）も、作業先を選んだ worktree があれば同じく止まる見込み。

## CTO の決定（要件）

- 同じ volume を付け直しても同一性が保たれること（volume の UUID を使う、またはデバイス番号をやめて inode とパスの検査を残す）。
- worktree が本当に差し替えられたとき、別の volume に移したときは、引き続き安全側に止まること。
- 同じ volume・同じ inode でデバイス番号だけが変わる場面を模した試験を足す。
- 古いデバイス番号で書かれた記録を受け入れるか、手での編集なしに CLI で直せること。
- worktree は消さない。
- 予算のブレーキ中の障害の修正として、1人ずつ（仕様・実装・ゲート）policy.md の推論レベルで進め、0.9.20（マージ済み＋この修正）を出して導入する。

## 版

0.9.20。
