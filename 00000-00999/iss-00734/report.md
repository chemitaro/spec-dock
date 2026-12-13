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

S-01、S-02 完了。S-03 の採否は未確定。

## Verification

### R-01 / T-01　事前確認と初期状態

時刻は UTC。2026-12-13 に外部 CLI 0.9.15 で `spec-dock canonical link`、`spec-dock work start iss-00734 --base main` を実行。直接選択は iss-00734、ブランチは iss-00734、HEAD は Phase A と同じ。開始前の CUE 3件は末尾の SHA-256 と一致。設定変更なし。

- 本人の許可「許可します。実施してください。」を含む依頼 ctx_100f8ca68508 に基づき、検証先変更前に統括に質問 msg_d76245781586、回答 msg_6c497c753108 で承認。両方とも事前の `gh repo view` で未解決。`gh api user` は chemitaro、User、plan=null。Free は統括指定の比較条件で、実際の契約・残枠の確認には使えない。
- private の合成データ、既定 develop、自動クローズ切替・復元、親子・依存、ラベル、PR 編集・試験マージ、再開、dispatch・イベント・別 HEAD への投稿と、public の無害な再利用定義を対象とした。合計 Linux 30分以内、各 job 上限1分。月換算は10件 ×（100イベント＋31日）と2,000分を比較。画面操作は統括。証跡取得後または中断時に作成時 ID を照合し、この2件だけを削除。権限不足は統括へ返す。
- `gh api -X POST user/repos -f name=specdock-merge-gate-probe -F private=true -F auto_init=true` で 14:46:18 に chemitaro/specdock-merge-gate-probe（ID 1495138596）を作成。main の改名は HTTP 403。`gh api repos/chemitaro/specdock-merge-gate-probe/git/refs -f ref=refs/heads/develop -f sha=3111f8a2097ecaf178ac0604fbc2ee582a7d2d4a` で main と同じ位置に作成。既定変更の PATCH と GET actions/permissions、actions/permissions/workflow は HTTP 403。
- 同じ POST で name=specdock-reusable-probe、private=false、auto_init=false として 14:46:52 に chemitaro/specdock-reusable-probe（ID 1495139197）を作成。`gh api -X PUT repos/chemitaro/specdock-reusable-probe/contents/.github/workflows/probe.yml --input -` で workflow_call、permissions 空、ubuntu-latest、1分制限、true のみを登録。main の commit は `8565a6c3cad7b1bca45cf6e59dc4c39b83e726b1`。`gh api repos/chemitaro/specdock-reusable-probe/git/trees/8565a6c3cad7b1bca45cf6e59dc4c39b83e726b1?recursive=1` の唯一の blob は承認済み `773cae362214ee1606fc3070462bb9cbc2368afe`。
- 14:47:12 から `gh api repos/{owner}/{repo}`、同 branches、actions/runs を再照会。順に private/main（develop 作成済み）、public/main、実行各0件。

- 統括の画面記録 msg_8e1bba3e905d で private の既定を develop に変更。14:49:05 に API で ID、private、develop を確認。自動クローズは初期オン、Actions は Allow all actions and reusable workflows、SHA 強制と fork PR 実行はオフ、既定の workflow 権限は contents/packages 読取、PR 作成・承認はオフ、Access は Not accessible。Actions 設定は変更なし。上記公開 commit の固定呼出は同回答で承認済み。S-01 完了。

### R-02 / T-02　関連付け、マージ、再開

以下は 2026-12-13 UTC。以降の `R` は `chemitaro/specdock-merge-gate-probe`。PR 画面は `https://github.com/chemitaro/specdock-merge-gate-probe/pull/<番号>`。検証はすべて使い捨ての合成データ。例外・競合等の製品判定は実装していない。

- `gh api repos/$R/issues -f title="Probe $case"` で #1〜10、`POST git/refs` と `PUT contents/<case>.txt` で検証枝とコミット、`POST pulls` で #11〜20 を作成。#13 には POST labels と POST issues/13/labels で spec-dock:no-close を設定。
- `gh api graphql -f query='query{repository(owner:"chemitaro",name:"specdock-merge-gate-probe"){databaseId pullRequest(number:12){state baseRefName headRefOid body closingIssuesReferences(first:100,excludeUserLinked:false){totalCount pageInfo{hasNextPage} nodes{repository{databaseId} number state}} manual:closingIssuesReferences(first:100,userLinkedOnly:true){totalCount pageInfo{hasNextPage} nodes{number}}}}}'` を各番号で照合。全件が1ページ、hasNextPage=false、件数一致、全参照先の repository.databaseId=1495138596。C は全件、手動は manual。14:50:27 時点で #12 は両方空。統括の画面記録 msg_5a9166f8e7a2 で #12 の Development は None yet から歯車で同じリポジトリの Probe manual だけを選択、再表示で1件。本文は空のまま。14:52:12 の API と各画面を下表に照合。
- `gh api -X PUT repos/$R/pulls/$n/merge -f sha=$head -f merge_method=merge` 直前にも C を確認。`gh api repos/$R/pulls/$n` の merged_at、`gh api repos/$R/issues/$i` の state、state_reason、closed_at、同 /events の closed、reopened を取得。既定宛ては develop。時刻の左がマージ、右が Issue の closed イベント。open の初期理由は null。

|PR・入力|C / 手動|Development|時刻・Issue 結果|マージ SHA|
|---|---|---|---|---|
|#11 本文 Closes #1|1 / 空|Probe body|14:52:16 → 14:52:17 closed/completed|fa725930377128c3f6db4edf02e3b541d31fe0ea|
|#12 手動のみ|2 / 2|Probe manual|14:52:20 → 14:52:21 closed/completed|4d20cc4bb0f49cc9fffac1e765c4fd65edb287f8|
|#13 例外 Refs #3|空 / 空|なし|14:52:23 → 14:52:46 も #3 open|449efbc5cfffcccc7e7a8ba15fc68a373e4471b0|
|#15 コミットのみ Fixes #5|空 / 空|なし|14:52:27 → 14:52:28 closed/completed。closed.commit_id は 0f93dbad8110766f87c9cfb2ca0da69d96699889|ce3386fd33d5be612dbf6e6c851cd93386a2e4a9|
|#16 非既定 main 宛て Closes #6|空 / 空|なし|14:52:30 → 14:52:47 も #6 open|f7e3c81bbcf6134bdb286e28a03f5f6ff0f6fba7|
|#17、#18 競合 Closes #3|各3 / 空|両方 Probe exception|両方 OPEN を確認後 PATCH pulls で未マージ close|両方 merged_at=null|

- #11 の本文を `gh api -X PATCH repos/$R/pulls/11 -f body=...` で2周変更。2周目は 14:50:40 に Closes #6 でも C=[1]、14:50:45 に [6]。14:50:46 に本文空でも [6]、14:50:50 に空。14:50:52 に Closes #1 でも空、14:50:56 に [1]。本文と C の反映に時間差があり、即時の結果だけでは判定を誤り得る。これは待ち時間の上限を示さない。
- 14:52:44 に `gh api -X PATCH repos/$R/issues/1 -f state=open` で #1 が open/reopened、closed_at=null、reopened イベントあり。14:52:45 に #11 は MERGED のまま C=[1 OPEN]。#12 は MERGED、C=[2 CLOSED]。ここまで workflow 未設置、実行0件。

- #14 の対照。統括の画面記録 msg_95cadff3298c で自動クローズのみオフ（issues_auto_close が checked=false）、Development は Probe disabled のまま。14:53:59 に本文 Closes #4、C=[4 OPEN]、手動なし。14:54:01 に develop にマージ（`48b0c0c0a1f6e9e6c94a0f647c637873eb5061a2`）。14:54:03 と 14:54:15 に #4 は open/null、closed イベントなし。14:54:16 に MERGED かつ C=[4 OPEN]。統括が同設定を初期オンに復元、再表示で checked=true（msg_4ebd33779ea6）。14:54:53 にも #4 は open/null。関連付けだけでは完了を保証できない。
- 同回答の画面記録と 14:54:54 の API で #19 は Probe dependent（C=[10]）、#20 は Probe blocker（C=[7]）、ともに手動なしを確認。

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
