---
種別: レポート（Issue）
ID: "iss-00792"
関連GitHub: ["#792"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Phase A 仕様化（0.9.19 向け）

通常の矢印ラベルに限り誤検知を取り除く。非 UML 図種の追加は見送り、参照・前処理の拒否、隔離、CSP と SVG の検査を維持する。

2026-12-17、chemitaro/iss-00792 の 66b22984d8db2db85a841d8227c30865e5843c80（clean）で仕様審査に初回合格。work start、実装、実データの操作、コミットは行っていない。

## 検証と審査対象

外部 spec-dock 0.9.18、cue v0.17.1。作業ツリーには canonical リンクがないため、指定の spec-dock scope show / scope check iss-00792 --project /Volumes/990p2t/workspace/company-os/tools/spec-dock --json で確認。checked・valid とも true、エラー・警告・指摘なし。explanation.html は共有 DS の雛形を使い構造を検査した。ブラウザでの表示検証は未実施。

review-run 0.5.0 の spec 審査。下表の審査ファイルは /Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00792/.workbench/spec-review/iss-00792 を基準とする。正本は /Volumes/990p2t/workspace/company-os/tools/spec-dock/spec-dock/.canonical/00000-00999/iss-00792。審査対象は CUE 3点で、説明資料、報告、discussions は送信対象外。

| ファイル | SHA-256 |
|---|---|
| packet.json | `aa807cd666689f7dec14df91eff251b4a1defeabcc614bb2b8c1d03d42d695aa` |
| gemini-packet.json | `6b5a2ad2b9c81452167d894b5e0d486468426426699f0151b526c8f822e81ca7` |
| requirement.cue | `00cf058181f62ea7bed32353f3ad00d674354a39e054a75a0fc2cc4b734398ad` |
| design.cue | `9bee577948c025c516a45d7ffdf7b40ef7fd9f91fe4880f1a1fd2a36b4e75454` |
| plan.cue | `c603e0c571bfaaf2e2cb5adf10fbb6adbf06b97523ada1bee632b54a7a554f22` |
| explanation.html | `367bf2739682b03fd1cfd73f25e5cba016ac526b9f407b40f75d7634d0f35bcd` |

## 結果

- anthropic claude-opus-5-5 high は pass（P0 0件、P1 0件、P2 1件、P3 1件）。結果 `round-1.json`、検証 `round-1.check.json`、実行記録 `round-1.meta.json`。
- openai gpt-6.3-astra high は pass（P0 0件、P1 0件、P2 0件、P3 0件）。結果 `secondary/round-1.json`、検証 `secondary/round-1.check.json`、実行記録 `secondary/round-1.meta.json`。
- 主審と GPT の結果を validate-review.py で再検証し、同一 SHA、各 latest.meta.json、文書ハッシュの一致を確認。両者とも review-run が自動で subscription を選択。
- Gemini 4 Neon は review-execution §1 の共通キューで並行予約。各 preview の canonical_head・git_blob・全コピー・SHA-256 とプロンプトを確認。初回は待機中にカタログ HEAD が進み stale_preview（送信なし）。同一内容を再固定し残り時間で再度準備。gemini: queue_timeout（exit 20、未送信・結果なし）。記録は gemini/state.json と次の manifest。
  - gemini/previews/4a7d229e6957033abfe90a35d9f783f6/manifest.json、canonical_head 4a6a7ace94f458e04de1d21c93cba3086b2e7193
  - gemini/previews/2f5049d9c6f6637876c4ccf827310d64/manifest.json、canonical_head fda2d327121af111bb8691f80436429740679bd4

## 引き継ぎ

未決の問い・P0/P1 なし。次は統括による開始と実装。以下は審査時の参考指摘で、仕様への修正は行っていない。

- `[P2] R-01の「名前・語を変えても同じ」がD-01/D-02の制限と食い違う`
- `[P3] D-02の免除境界（命令語の列挙・<<include>>の大小文字）が閉じていない`
