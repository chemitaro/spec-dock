---
種別: レポート（Issue）
ID: "iss-00709"
関連GitHub: ["#709"]
最終更新: "2026-12-04"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

- PR #710 をマージ（マージコミット `205301353df4b88b42270423ede4d80566de7cb5`、2026-12-05）。横の欄の「VS Code で開く」、接続元の TCP のアドレスによる判定、設定の節 `vscode`、参照文書の節が入った。
- 実装：S-01〜S-03 と接続先の順の変更は Codex GPT-6.2 Sol / medium（ctx_6ddb26f5e9e7、ctx_72430a8ba7a9）、S-04〜S-06 は Claude Opus 5.5 / medium（ctx_6ff319d75088）。コミット：fcc6a34f6、d68ea2745、8e1e2c950、d2a4b1ea1、04ef35d6a、b048fcabe。

## Verification

- 最終品質ゲート：合格（b048fcabe）。レビュー P0〜P3 0、coverage complete。`make lint` 0、`uv run --python 3.12 pytest` 4807 passed（試行 2。試行 1 は既存の不安定なアニメーションのテスト 1 件で失敗）。記録は worktree の `.workbench/final-quality-gate/iss-00709-fqg-1/closure.md`。
- CI：PR #710 の head b048fcabe で OBSERVED_CI_PASS、merge_readiness READY。
- 実ブラウザー（S-06、ホスト）：(a) ボタンが Orca の並びに出る（Orca のボタンは確かめのサーバーの番号を orca-web が許さないため代役で並びを確認）、(b) ホストの VS Code で worktree が開き空のタブが出ない（VS Code の `window.openFoldersInNewWindow` が既定だと今の窓を置き換える）、(c) worktree のない Scope と 390px 以下で出ない、(d) `ssh-remote+…` の URL が受け入れられ Remote-SSH が接続を始める。写しは worktree の `.workbench/implement/iss-00709/s06-*.png`。

## Residual Risks / Follow-ups

- ほかの Mac の画面から押して Remote-SSH で開くことは未確認（人のタスク）。
- このホストは Tailscale の DNS を使わない設定（CorpDNS false）。接続先は画面を開いた Host を先に使うので、IP で開けば IP で接続する。
- 利用者の環境の spec-dock に届くのは、次のリリースの後。
- 範囲外の既存の問題：`test_dashboard_graph_arrange_screen.py::test_the_boxes_move_from_their_old_places_and_settle_in_200ms` が負荷で揺れる。手元の既定の Python 3.15.2 では `test_os_support_retirement.py` の 9 件が失敗する（CI は 3.11）。

## レビュー記録

### 仕様レビュー（2026-12-04）

- 結果：合格（1回目）。P0 0、P1 0、P2 2、P3 1。レビュアー：spec-reviewer（Opus 5.5 / medium）。
- 固定した文書（sha256）：
  - requirement.cue `891538f68a8ff820de0633a3de6d4451187e2b7e88993f278808022a6f6b4cad`
  - design.cue `c6049f0c6ad0c20f45185ea079707947b6038e395ff9f9e7c182ab665dfeb681`
  - plan.cue `f9eaf30f7fd1bdf233a0f3af1b5e8cbac684bd1ab807177e8faf6a9c75a72083`
- 結果の道筋：`.workbench/spec-review/iss-00709/round-1.json`（検証 `round-1.check.json`、status pass）。
- 実装担当への申し送り（P2/P3。仕様は変えず、実装で扱う）：
  - P2：panel.css の見出しの行は `.pn-orca` 専用の規則で並ぶ（`.pn-orca:not(:empty) + .pn-close`、`.pn-orca:empty`、全体の段の `order`）。`.pn-vscode` も同じ規則に入れ、空のときに場所を取らず、全体の段でも Orca の後に並ぶようにする。390px の判定は既存と同じ `@container app` で行う。
  - P2：S-02 の検証のコマンドの `-k dashboard` は `tests/unit/domain/test_vscode.py` を外す。そのファイルは `-k` なしで別に実行する。
  - P3：`ssh_host` の先頭の `-`（user の部分の `-x@host` を含む）は拒む方に揃える（ssh の引数として読まれないため）。

### 区切りのコードレビュー CP-1（S-01〜S-03、2026-12-04）

- 範囲：`8c22cf2e1..8e1e2c9503c6ea2d20fbe019f101b6f56bee75de`。実装担当：Codex GPT-6.2 Sol / medium（dispatch ctx_6ddb26f5e9e7）。
- レビュアー：code-reviewer 2人（観点 standards と spec、Opus 5.5 / medium）。結果：どちらも pass、P0〜P3 なし。
- 結果の道筋：worktree の `.workbench/code-review/iss-00709-cp1/round-1-{standards,spec}.json`（検証 `*.check.json`）。
- 全体の `uv run pytest` の既存の失敗（開始コミットでも失敗）：Python 3.15.2 の `pathlib` が `fcntl` を読むことによる非対応 OS のテスト 9 件と、アニメーションの中間時刻のテスト 1 件（実装担当の記録 `.workbench/implement/iss-00709/steps.md`）。

### 仕様の変更と再レビュー（2026-12-05）

- 理由：S-06 の実ブラウザーで、ホストが Tailscale の DNS を使わない設定（CorpDNS false）だと自分の MagicDNS の名前を引けず、`ssh-remote+<MagicDNS の名前>` が「ホスト名を解決できません」で止まった。
- 変更：R-03 の接続先の順を `ssh_host` > 要求の `Host`（Tailscale の IPv4 か MagicDNS の名前と一致するときだけ） > MagicDNS の名前 > Tailscale の IPv4 にした（R-03、decisions、D-04、T-04、T-05）。
- 再レビュー：合格（2回目、同じ spec-reviewer）。P0 0、P1 0、P2 3、P3 1。結果 `.workbench/spec-review/iss-00709/round-2.json`（主のチェックアウト）。
- 新しい合格の sha256：requirement.cue `e0485412288f43a1f5fbab539c67b411bccc795c7cedac20324146cbc3a70e8e`、design.cue `656b46b7194f28f7c1c8949064a5b9718f04304248a39c7e638007225e935956`、plan.cue `3cbd61e13bd5f59d31f06e887b473a552eb3c93a6d2cb0bc733ac76f1be4efee`。
- 解釈（P2）：plan.cue の S-06 (d) は MagicDNS の名前で開くことを書いているが、改めた R-03 の受け入れ（URL が受け入れられ接続を始める。ほかの Mac で開くのは人のタスク）を S-06 の完了の条件として扱う。セッションの値と手順の割り当ては変えない（追加の変更は impl_back が続けて行う）。
