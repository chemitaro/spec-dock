---
種別: レポート（Issue）
ID: "iss-00761"
関連GitHub: ["#761"]
最終更新: "2026-12-15"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# 依存の循環を見逃さないための仕様

本人は、コマンドで循環を防ぎ、同期したエージェントと両画面を見る人が気づけることを求めている。現行は取り込み時に異常を保存し、検査は終了7、本人や祖先に異常があれば開始不可。同期は循環だけでは失敗せず、構造の図は汎用の異常件数にとどまり、工程表は未実装。追加は同じ番号・コードのままの循環を見逃し、移動は付け替え後の依存を検査していない。

## Phase A

- 基点は `edf8ac8412d3e30bfc2c23a924c29ee4331d843c`、ブランチは `chemitaro/iss-00761`。外部 CLI 0.9.17 で直接選択と親 init-00079 / epic-00080 を確認。本人決定は init-00749/discussions/owner-decision-08.md の4。
- 依存追加は宣言と継承先を既存循環の前後まで検査する。移動は付け替え後の継承と親の完了待ちを検査する。両方とも予行を含む。import は既存関係の取り込みとして同期で通知する。
- 両同期とも他の観測と保存を続け、循環を終了7で報告する。保存失敗の3/6と観測不完全の主診断は維持する。常駐はログに記録して続行する。
- 統括回答 msg_7c1a63f278da、msg_57399608f8ae。構造の図と両画面共通の全体通知は本件。工程表の表示・実ブラウザ試験は統括が iss-00759 の受入に転記する（epic-00751/discussions/restructure-2026-12-15.md 末尾）。保存済みの dependency list --view effective で 759 が 758 と 761 を直接待ち、750 を継承することを確認。依存の追加は統括が実施。
- 今回は仕様のみ。実装、GitHub 変更、commit、push、マージ、work finish なし。サンドボックスの通常権限では canonical status が OS_ACCESS_DENIED。設定を変えず、承認付きで本 Issue の文書に限定して書き込んだ。

## レビュー記録

- `spec-dock scope check iss-00761 --json` は strict、CUE v0.17.1、valid=true、エラー・警告・指摘とも0件。
- `.workbench/spec-review/iss-00761/packet.json` を両審査に使用。review-run run --kind spec で並行実行し、第1回で合格。両方とも自動切替で subscription を使用。
- 主審 anthropic claude-opus-5-5 high は `round-1.json`、pass、終了0、P2 が3件。追加 openai gpt-6.3-astra high は `secondary/round-1.json`、pass、終了0、P2 が2件。両方とも P0・P1・P3 は0件、未確認範囲なし。validate-review.py の再検証結果は各 round-1.check.json と一致。
- 審査前後で packet と6文書の SHA-256 および worktree digest が一致。証跡以外の変更なし。git status は clean、git diff --name-status edf8ac841..HEAD は空。審査合格後はこの記録だけ追記。

### SHA-256

| 対象 | SHA-256 |
| --- | --- |
| `packet.json` | `b08499c48c7984eccc6be995eb180a8496e4ab75cbb1d50da9ca7873ca959a9a` |
| `owner-decision-08.md` | `510674dbe4e81e4308212d0b76728e64123cdf109d190705097dce74a0f5428e` |
| `restructure-2026-12-15.md` | `64df32b2100e5190dbf79a399daccf16e54bf0753cbe366cdc31bad774838106` |
| `explanation.html` | `7451439822007709d18f05c4f5ffe8dc06459aa402176e2ddd2f8914e6c6d36d` |
| `requirement.cue` | `07852c25794a52cf8598863fa0633e969c205d64a36181c597156993ef26ec90` |
| `design.cue` | `afe69f13312aa9027c2b2cd73b6c8d0133cb508f38ea3c05342a192c70aa12ef` |
| `plan.cue` | `b1bf70e37c33dd858c9e9d106cda7ccf49188421eadf3bb53284b8528bd18efc` |
| `round-1.json` | `957b369689600029d9034c1d384efaeeb8a5977f66a06e7dbb8e74219c40bbbd` |
| `secondary/round-1.json` | `e6491bdd6b6ebf8a27f8b31637f3d0a593d8330dca69346c219a2e47b5c96f5e` |

### P2 の記録

合格した仕様は変更していない。以下は実装担当と統括への注意点。

- 主審 D-06。配布する canonical.md の診断表（基点646行）は dependency add と構造の警告のみを記載。新しい終了値と移動の扱いが表に反映されないおそれがある。
- 主審 D-02。重複した依存追加の予行では基点が planned と unchanged の effect を組み合わせる。OperationResult の制約により終了3になり得るため、仕様の planned を現行動作と見なせない。
- 主審 R-02 の対象外。統括指示に従い import の予防は除外したが、canonical_scope_create.py の263〜293行では、親のない対象へ scope import github --parent で新しい親を書ける。継承で循環を生む余地があり、本件では同期で検知する。
- 追加 D-02。移動先の Initiative が通常 Issue や他リポジトリの親を持つとき、reread_parent が親なしへ変換し、再読前の異常が消える場合がある。
- 追加 D-03〜05。SnapshotStore が書込不能時にメモリへ退避すると、同じプロセスでの観測と別プロセスの画面・offline のディスク観測が異なり得る。

## 引き渡し

Phase A の未決の問いなし。実装と試験・配布確認は未着手。工程表側の受入は統括と iss-00759 の担当に引き継ぐ。
