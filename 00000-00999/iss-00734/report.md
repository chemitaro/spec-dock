---
種別: レポート（Issue）
ID: "iss-00734"
関連GitHub: ["#734"]
最終更新: "2026-12-13"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

S-01 実施中。まだ後続を解放しない。

## Verification

### R-01 / T-01　事前確認と初期状態

時刻は UTC。2026-12-13 に外部 CLI 0.9.15 で `spec-dock canonical link`、`spec-dock work start iss-00734 --base main` を実行。直接選択は iss-00734、ブランチは iss-00734、HEAD は Phase A と同じ。開始前の CUE 3件は末尾の SHA-256 と一致。設定変更なし。

- 本人の許可「許可します。実施してください。」を含む依頼 ctx_100f8ca68508 に基づき、検証先変更前に統括に質問 msg_d76245781586、回答 msg_6c497c753108 で承認。両方とも事前の `gh repo view` で未解決。`gh api user` は chemitaro、User、plan=null。Free は統括指定の比較条件で、実際の契約・残枠の確認には使えない。
- private の合成データ、既定 develop、自動クローズ切替・復元、親子・依存、ラベル、PR 編集・試験マージ、再開、dispatch・イベント・別 HEAD への投稿と、public の無害な再利用定義を対象とした。合計 Linux 30分以内、各 job 上限1分。月換算は10件 ×（100イベント＋31日）と2,000分を比較。画面操作は統括。証跡取得後または中断時に作成時 ID を照合し、この2件だけを削除。権限不足は統括へ返す。
- `gh api -X POST user/repos -f name=specdock-merge-gate-probe -F private=true -F auto_init=true` で 14:46:18 に chemitaro/specdock-merge-gate-probe（ID 1495138596）を作成。main の改名は HTTP 403。`gh api repos/chemitaro/specdock-merge-gate-probe/git/refs -f ref=refs/heads/develop -f sha=3111f8a2097ecaf178ac0604fbc2ee582a7d2d4a` で main と同じ位置に作成。既定変更の PATCH と GET actions/permissions、actions/permissions/workflow は HTTP 403。
- 同じ POST で name=specdock-reusable-probe、private=false、auto_init=false として 14:46:52 に chemitaro/specdock-reusable-probe（ID 1495139197）を作成。`gh api -X PUT repos/chemitaro/specdock-reusable-probe/contents/.github/workflows/probe.yml --input -` で workflow_call、permissions 空、ubuntu-latest、1分制限、true のみを登録。main の commit は `8565a6c3cad7b1bca45cf6e59dc4c39b83e726b1`。`gh api repos/chemitaro/specdock-reusable-probe/git/trees/8565a6c3cad7b1bca45cf6e59dc4c39b83e726b1?recursive=1` の唯一の blob は承認済み `773cae362214ee1606fc3070462bb9cbc2368afe`。
- 14:47:12 から `gh api repos/{owner}/{repo}`、同 branches、actions/runs を再照会。順に private/main（develop 作成済み）、public/main、実行各0件。

## Residual Risks / Follow-ups

## レビュー記録

2026-12-13 に epic-00733 の Phase A で一括レビューに合格。開始時点と検証時点の main は `b8f279b0b7acc7112f5917fcb161ddcc7af7d277`。正本は下の SHA-256 で固定し、自動保存を使用。8 Scope の scope check はエラー・警告ともにゼロ。

- 合否担当の第2回は `.workbench/spec-review/epic-00733/round-2.json`。exit 0、P0〜P3 各0件。
- 追加担当の第2回は `.workbench/spec-review/epic-00733/secondary/round-2.json`。exit 0、P0/P1 各0件、P2 2件、P3 0件。
- 第1回の追加 P1 は例外 PR の Epic・Initiative 識別漏れ。判定表と検査条件を修正し両担当が解消を確認。第1回を含む P2 は重複を除き3件（非既定宛ての定義、投稿直前のタイトル・本文照合、再発時の増分監査）。記録のみ。
- 両担当とも --resume を指定。合否担当は前セッションを取得できず review-run が同じモデルで指摘を引き継いで新規実行。追加担当は再開。両結果を validate-review.py で再確認。
- `.workbench/spec-review/epic-00733/packet.json` の SHA-256 は `f6a49f3518235749dc6c8aab411fefb470fcd89d795ca1df6f065cd6a062f675`。実機確認と製品実装は未実施。

| Scope | 正本 | SHA-256 |
|---|---|---|
| iss-00734 | requirement.cue | `a073956f006531ef14c6c17f45a4fdb3030a6442b5cc8da586c807173b193667` |
| iss-00734 | design.cue | `e6c2700224f614bbbdec37ff5ffb31bb6591cbfe9d00e03b09cba4ab925cd5b4` |
| iss-00734 | plan.cue | `a0a52b932f5d5835fec4a13dea725539ac40162929b89e6cfce82738a98eed93` |
