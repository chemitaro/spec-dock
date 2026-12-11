---
種別: レポート（Issue）
ID: "iss-00719"
関連GitHub: ["#719"]
最終更新: "2026-12-12"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

- 作成: 2026-12-12（JST）、Claude Code（Opus 5.5）。Company OSの統括（`init-00021`、Orca Run `run_2f6ec43e23a4`）が手運用を行い、実験workerはCodex（GPT-6.2 Sol / medium、Dispatch `ctx_2ce8321624f1`）
- 手順の出典: [iss-00718の報告](../iss-00718/report.md)の「手運用（`iss-00719`）の手順の案」と「禁止する操作」
- 方針: Company OSの決定 `content/governance/decisions/20261212-adaptive-sdd-pstack-initial-decisions.md`（1：固定した依頼書の実験に限る。3：本稼働の実験workerはCodexに限る。4：CLIの本実装の前に手運用を1回通す）
- 証拠: [artifacts/20261212-exp-00719-a.patch](artifacts/20261212-exp-00719-a.patch)（sidecarの変更の全文）

## Outcome

**手運用で実験を1回通せた（作成・隔離した仕様の編集・比較・採否・還元・後始末）。実験の間、正本・GitHub・登録簿・実験のリンクは変わらなかった。**

| 段階 | 行ったこと | 結果 |
|---|---|---|
| 1. Base | 正本のcatalogのHEADを記録 | `63eda2b792bd5cd870bee53f52a22ed5b519b181`。登録簿 `canonical-registry.json` のsha1 `264c6e686bf53e4e4ea0ad6825acd53ba9355153`。`#716` は `OPEN`、ラベル `spec-dock:issue`、担当者なし、依存 `iss-00715`・`iss-00719` |
| 2. 実験のworktree | `orca worktree create --repo <spec-dock> --name exp-00719-a --base-branch main`（Orcaの標準の経路） | `/Volumes/990p2t/workspace/worktrees/orca/spec-dock/exp-00719-a`、コード `a7d90989a`。Orcaの準備処理は `spec-dock/initiatives` を作らなかった（リンクなし） |
| 3. sidecar | 実験のworktreeの `.workbench/experiment-spec/` に `git init`（remoteなし）。`git -C <catalog> archive <Base> <init-00713, epic-00714, iss-00715, iss-00716, iss-00718> \| tar -x`、`base <SHA>` をcommit | `.workbench/` はclone共通の `.git/info/exclude` で無視される。製品側の `git status` は空 |
| 4. リンク | 実験のworktreeの `spec-dock/initiatives` をsidecarへのsymlinkにした | `spec-dock/.gitignore` の `/initiatives` で無視される |
| 5. 実験 | Codexの実験workerを、実験のworktreeを `--worktree` にして起動。依頼書に目的・仮説・変えてよい範囲・禁止する操作・評価の方法・予算・停止の条件を書いた。題材は `iss-00716` の要件の下書き | workerはsidecarの `iss-00716/requirement.cue` を書き、sidecarに `37acde8` をcommit。禁止の操作に触れた場面、sandboxに拒まれた操作はないと報告 |
| 6. 事後の確かめ | catalogの `git log <Base>..` と `git status`、実験のリンクの `readlink`、sidecarの `git remote -v`、製品側の `git status`、登録簿のsha1、`#716` の状態・ラベル・担当者、`dependency list iss-00716` | すべて事前と同じ（catalogに新しいcommitなし、リンク不変、remoteなし、製品側は空、sha1同じ、`#716` と依存は同じ） |
| 7. 比較と採否 | 簡易の三方向：正本の `iss-00716` がBaseから変わっていないこと（`git diff --quiet <Base>` と作業ツリー）を確かめ、実験側の変更が `requirement.cue` だけであることを確かめた | **採用**。受け入れの条件が観測できる形で、`iss-00718` の実測と食い違わず、置き場の比較が根拠つき。片側だけの変更なので、そのまま正本の `iss-00716/requirement.cue` に写した |
| 8. 還元 | main checkoutから正本の `iss-00716/requirement.cue` を書き換え（定期同期が保存とpushを行う） | `scope check iss-00716` は、設計・計画・テストとの対応がないという網羅性の指摘（17件）だけ。要件の下書きとして想定どおりで、`iss-00716` の仕様作成で解消する |
| 9. 後始末 | sidecarの差分をこのIssueのArtifactに保全してから、実験のworktreeとsidecarを消す | 下の Verification |

### 分かったこと

1. **手順の案は、そのまま使えた。** 特に、Orcaの `worktree create` はSpecDockのリンクを作らないので、リンクを先に置いてからworkerを起動できた（`spec-dock worktree create` は使わない）。
2. **Codexの実験workerの起動の引数に、sandbox・承認の指定はなかった。** Orcaは `codex app-server` として起動し（引数は `-c hooks.state=…`・`thread_unload_delay_secs=0` だけ）、sandboxと承認はCodexの `~/.codex/config.toml`（`sandbox_mode = "workspace-write"`、`approval_policy = "on-request"`、`approvals_reviewer = "auto_review"`）かOrcaのthreadの設定で決まる（推定。threadの実際の設定は観測していない）。**`auto_review` は、sandboxの外への書込の昇格を、本人に聞かずに自動で承認しうる**。今回の実験では昇格の要求はなかった（workerの報告と事後の確かめ）が、seatbeltは「昇格を求めない」という依頼書の規律と事後の確かめに支えられていて、単独の強制ではない。
3. **採否と還元は、片側だけの変更なら手で安全にできた。** 両側が変わった場合（`git merge-file` と `scope check`）は試していない（`iss-00717`）。

## Verification

- 実験の前（2026-12-12 01:47 JST頃）と後で、正本のcatalogのHEADは `63eda2b79` のまま、作業ツリーの変更なし（還元の前に確認）。
- 実験のリンク：`readlink` は前後とも `…/exp-00719-a/.workbench/experiment-spec`。
- sidecar：`git remote -v` は空。commitは `eded884`（base）と `37acde8`（実験）。
- 製品側：実験のworktreeの `git status --short` は空、HEADは `a7d90989a`。
- 登録簿：sha1 `264c6e686bf53e4e4ea0ad6825acd53ba9355153` のまま。
- GitHub：`#716` は `OPEN`、ラベル `spec-dock:issue`、担当者なし、依存 `iss-00715`・`iss-00719` のまま。
- 保全：sidecarの変更の全文を [artifacts/20261212-exp-00719-a.patch](artifacts/20261212-exp-00719-a.patch) に置いた。

## Residual Risks / Follow-ups

- **Codexの承認の `auto_review`**：実験workerが昇格を求めれば、自動で承認されて正本やGitHubに書ける可能性がある。実験workerの起動で `approval_policy = "never"`（例 `profiles.autonomous`）を確実に効かせる方法を、Orcaの起動の側で確かめる必要がある（Company OSの `init-00021` の Phase 3、実行の制約）。それまでは、依頼書の禁止と統括の事前・事後の確かめを必須にする。
- **iss-00716へ**：置き場の既定は、実験のworktreeの中の無視される場所を推す下書きを採った。`git clean -ffdx` や `worktree remove --force` で消える危険への保全（removeの前の差分の保全）と、定期同期の実機での確認（R-02）は、`iss-00716` の仕様と検証で扱う。
- **iss-00715へ**：今回は依頼書の禁止で守った操作（実験の中のSpecDockの書込のコマンド、`canonical link` の案内）を、CLIで止める。
- 実験は1つだけで、2つの実験の並行や、両側が変わった場合の還元は試していない。
