# 起点：正本の index.lock の取り残し

## 依頼（2026-12-18、CTO の item 178。報告は taikyohiyou_project の M1 担当）

### 起きたこと（報告者の観測）

- 2026-12-18 22:31（JST）から、taikyohiyou_project の正本の git（`.git/worktrees/-canonical/index.lock`、worktree は `spec-dock/.canonical`）に中身0バイトの index.lock が残った。
- その後、担当の `canonical sync` も定期の `--registered` も `CANONICAL_GIT_IN_PROGRESS` で失敗し、iss-02745 の report.md の追記が保存されないまま残った。
- 23:07 に lsof で持ち主のプロセスがなく、その gitdir の git プロセスもないことを確かめ、PM の許可で消して保存し直し、成功した（3c308ea31）。

### 同じ症状の前例（統括の観測）

- 2026-12-18 の昼、spec-dock 自身の正本（`tools/spec-dock/.git/worktrees/-canonical/index.lock`）で、47分前の空の index.lock が使っているプロセスなしで残り、同期が止まった。canonical status の案内に従って統括が消し、13:40Z に同期が戻った。iss-00807 の work finish が CANONICAL_SAVE_UNCONFIRMED で partial になった原因でもある。
- 1日に2つの正本で起きたので、偶然ではなく SpecDock 側の経路の可能性が高い。

### 頼まれたこと

1. 原因を調べる。その時刻に正本へ保存した処理（担当の保存か定期の保存）が、中断・時間切れ・強制終了で終わった可能性。SpecDock の git の呼び出しに、時間切れで git を殺す経路（subprocess の timeout と kill など）がないかを見る。PC の再起動（12-18 に2回）との関係も見る。
2. 古い index.lock を見つけたときの扱いを決めて直す。候補：持ち主のプロセスの確かめ、一定時間より古く持ち主がないときの安全な片付け、または消してよいかが分かる案内。同じ正本を複数の担当と定期の保存が同時に使う前提で、保存中の git を壊さないこと。
3. 報告者から追加で集める情報があれば CTO に知らせる。

### 優先

0.9.19 の後でよい（CTO）。

## 統括の初見（2026-12-18、読むだけの確認。仮説）

- 定期の同期のログ `~/.local/state/spec-dock/canonical-sync.log`：taikyohiyou_project の正本は 13:27:34Z まで `result=ok`。13:30:10Z の前の行から 13:31:10Z まで約60秒かかって `result=error code=GIT_FAILED`、13:34:51Z 以降は `CANONICAL_GIT_IN_PROGRESS` が続く。最初の失敗は定期の保存の git の失敗で、そこで index.lock が残った可能性が高い。
- `src/spec_dock/runtime/infra/canonical_git.py` の `run_catalog_git` は `subprocess.run(..., timeout=timeout)`（既定30秒、push は60秒）で git を呼び、時間切れのとき Python が子の git を kill する（`TimeoutExpired`、`uncertain=mutation`）。index を書く git（add・commit など）を時間切れで殺すと index.lock が残る。この経路が原因の第一候補。時間切れでなく git 自身の失敗の可能性もあるので、どの git の呼び出しが何秒で失敗したかの記録がないことも課題。
- spec-dock 自身の正本の昼の例も同じ経路かを、同じログで確かめる。

## 報告者からの追加の事実（2026-12-18、CTO 経由）

- 22:29〜22:32 JST に、M1 担当も iss-02745 の担当も手で canonical sync や work finish を動かしていない（最後は 21時台の work finish iss-02751）。22:33 以降に担当が CANONICAL_SYNC_FAILED（CANONICAL_GIT_IN_PROGRESS）を見た。
- index.lock の作成時刻は 22:31:02 JST（13:31:02Z）。定期の同期の GIT_FAILED の記録は 13:31:10Z。
- Mac は高負荷だった：iss-02745 の担当が 21:50 から Docker の鍵を持って統合試験（3044件と実 worker 29件）を流し、22:26:54 から時間に依存する試験（5群×200要求）、ログの終わりは 22:33。同じ夜にメモリの圧迫も高かった。
- 定期の同期が高負荷で git の時間切れになり、子の git が殺されて index.lock が残った、という仮説に合う。lock の作成から失敗の記録まで約8秒なので、git が lock を取るまでに時間を使い、lock を取った後に殺された流れが考えられる（実装で確かめる）。
