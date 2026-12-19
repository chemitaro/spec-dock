# 発端（2026-12-19）

0.9.20（iss-00847 の再マウントの修正を含む）を導入した後も、spec-dock の clone では `work start` が「selection physical identity mismatch」で止まった。

## 原因

7週間前の worktree `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/local-macos-vm-ci` に、v1 の記録が1件残っていた。

- 記録は iss-00463、2026-10-29 に選択したもの。再起動前のデバイス番号 16777244 を持つ。
- この worktree は移行していない（workspace の schema 3）。
- そのため `active clear --project ROOT --all` は CANONICAL_NOT_MIGRATED で拒否する。iss-00847 の旧版での解除も、この場合を扱わない。

## その場の処置（CTO の承認 msg_d4ec497c46e2）

- 元のパス：`/Volumes/990p2t/workspace/worktrees/orca/spec-dock/local-macos-vm-ci/spec-dock/.agent/work-target/target-18762d22368c77fd1df3778671387687.json`
- 退避先：`/private/tmp/sd-stale-record-backup-20261219/target-18762d22368c77fd1df3778671387687.json`
- SHA-256：`449593d73e7a1075acd82431ffc11e7cb0661bce59c324ac2d5ff6e04f7b7075`

退避の後、iss-00821 の `work start` は成功した。戻すときは、退避先のファイルを元のパスへ移す。

## 直すこと（0.9.21、CTO の指示）

次の2案のうち、変更の小さいほうを選ぶ。

1. `work start` の照合（`canonical_worktree_rows`・`check_inventory`）で、移行していない worktree（schema < 4）の記録を対象から外す。
2. `active clear --project ROOT --all` で、移行していない worktree の、識別の合わない記録も解除できるようにする。

方針は quick とする。レビューとゲートは行わず、実装者の試験と CI の合格でマージする。ほかの scope は 0.9.20 に更新済みで予行も空だったので、修正で手順が変わらない限り周知は要らない。

## 追加（2026-12-19、CTO msg_f724fd158963）

taikyohiyou_project でも、0.9.20 で同じ停止が起きた（work start iss-02775）。古いデバイス番号の記録を持つ worktree が多数あり、エラーの details が空だったため、担当がどの記録が原因かを探すのに時間がかかった。

追加の要件：止めたときのエラーの details に、原因の記録のパス（と、その worktree のパス）を出す。0.9.21 は iss-00854 を最優先で出す。

## 追加 2（2026-12-19、CTO msg_b3427386a7dc）

taikyohiyou_project には、移行していない worktree が1つもなかった。それでも `active clear` で無効な選択 48 件を消した後も、work start は止まったままだった。

原因は、移行済みの worktree に残った v1 の記録 13 件（古いデバイス 16777244）だった。どれも Issue に spec-dock:in-progress が付いているため、`active clear` が残していた。これらを退避すると、work start が通るようになった。一覧は https://github.com/chemitaro/taikyohiyou_project/issues/2775#issuecomment-7867458328 にある。

追加の要件：work start の照合では、移行の有無や作業中の札に関係なく、識別が合わない兄弟の worktree の古い記録で止めない。

PR #855 の `ignore_identity_mismatch` は、移行前の worktree（schema 3）だけに限っている。この限定を外し、work start のときはすべての兄弟に適用する。外した記録は警告などで示してよい。0.9.21 に入れる。
