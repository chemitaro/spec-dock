---
種別: レポート（Issue）
ID: "iss-00811"
関連GitHub: ["#811"]
最終更新: "2026-12-17"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

2026-12-17 Phase A は **spec-review 第1回合格**。基点と審査 SHA は `e0e8c16e312ed89c5efdaa1ea2cf3b62286b2eb7`。実装、実ブラウザー受け入れ、最終品質ゲートは未実施。担当1人、工程表と両図の2手順を計画した。

### 固定資料

審査記録の基準ディレクトリは `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/iss-00811/.workbench/spec-review/iss-00811`。各 packet は出力先だけを分け、同じ CUE 3件を固定した。説明 HTML は別途検査し、審査対象に含めていない。

| ファイル | SHA-256 |
|---|---|
| `requirement.cue` | `6f6b1593f35acf925ab160c5951fe21fd1f65eed1177df2b7f139ff4f5e17449` |
| `design.cue` | `bbc06d355ec7cf2a70f78bcee75c5760b99f243417e658c360624f4a4871ad62` |
| `plan.cue` | `eebbbe4c373f41972674270b4e8c37d746aa44679879d0fb5a63cb3122459b3d` |
| `explanation.html` | `40e6f9fb1d950cb434d502f2655719c15ffee9f51c5c3e61c84611b72cb967fb` |
| `packet.json` | `f03456f53c35893f550e4012d7699d264ba7502bcc6786d5a13ad8258d2a6c4b` |
| `secondary/packet.json` | `ed39d5e464576cb5e064766e8992089f182b8badc2afc027629c4ac7ac33c9b0` |
| `gemini-packet.json` | `3c8761dbcb809e17e7ac0c82d6e3d383d2991f1699bdb1a983bfb038de62d3ab` |

### 判定と申し送り

- 主審 anthropic claude-opus-5-5 high は `round-1.json`、追加 openai gpt-6.3-astra high は `secondary/round-1.json`。review-run 0.5.0 が両者を subscription に自動切替し、ともに exit 0。各 .meta.json と latest.meta.json が一致し、validate-review.py の再検査も pass。P0・P1 はともに0。
- 主審 P3 が1件。工程表で展開した .gt-tray 内の個別印を背景と見なす余地がある。追加 P2 が1件。初回描画で .gt-info の高さが変わると、同じ座標での高速連打を locator の再取得では検出できない場合がある。記録のみで仕様は変更していない。
- 主審が直接確認できなかった本人回答5・6は、仕様担当が init-00749/discussions/owner-answers-22.md 59–64行と統括連絡 msg_8d47b35c5543 で確認した。空マス再押下は両軸を保ち、iPhone も2段階、横断は複数リポジトリ。実機の合格は主張しない。回答2の黄色い線の変更は統括合意で 812・813 に渡す。811 の未決事項なし。
- Gemini 4 Neon は未取得。共通 FIFO で登録し、専用 Chrome Beta・ログイン・Neon・Desktop Commander、preview の prompt・manifest、全コピーと canonical_head `6d4f6367b9f2461a2d676fa59f0518571db6a293` の blob・SHA-256 を確認。説明、報告、discussions は送付対象外。承認送信1回、試行は sent / STALLED、queue gate は stalled。review-run の run と recover 各1回は exit 20、worktree_changed、sent unknown、late=true、follow_up=[]。共有カタログの HEAD は進んだが対象3件の blob とハッシュ、作業ブランチと HEAD、clean の digest は同一。原因は断定しない。
- 再送なし。照合可能な回答なし。回収状態は `gemini/state.json`（recoverable=true）、記録は `gemini/failed-runs/` の `rr-d80010e8800440c9b222784058519006-spec-r1-google-*.json` 2件と `review-response.md`。統括に引き継ぐ。後着時は同じ系列の recover のみ、重大指摘は別途報告する。
- spec-dock scope check iss-00811 は valid、errors=0、warnings=0。Git status clean、基点から HEAD の変更なし。ソース・試験・版・GitHub の変更なし。
